"""Unit tests for deterministic health scoring and weight renormalization."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from app.integrations.github.types import (
    FetchResult,
    GitHubRepositoryBundle,
    NormalizedContributor,
    NormalizedIssue,
    NormalizedRepository,
)
from app.metrics.constants import METHODOLOGY_VERSION
from app.metrics.scoring import compute_health_score
from tests.conftest import make_healthy_bundle


def test_healthy_repository_scores_all_dimensions(fixed_now: datetime) -> None:
    bundle = make_healthy_bundle(fixed_now)
    result = compute_health_score(bundle, now=fixed_now, window_days=90)

    assert result.methodology_version == METHODOLOGY_VERSION
    assert result.available_dimensions == 4
    assert result.total_dimensions == 4
    assert result.data_completeness_pct == 100
    assert result.overall_score is not None
    assert result.overall_score >= 85.0

    dims = {d.key: d for d in result.dimensions}
    assert sum(d.effective_weight or 0 for d in result.dimensions) == pytest.approx(1.0, abs=1e-4)
    assert dims["maintenance"].score == pytest.approx(100.0, abs=0.2)
    assert dims["contributor_diversity"].status == "available"
    # Bot (dependabot[bot]) must be excluded from human diversity calculations.
    assert result.contributor_metrics.bot_contributors == 1
    assert result.contributor_metrics.human_contributors == 10
    bot_entries = [
        share for c, _rank, share in result.contributor_metrics.ranked_contributors if c.is_bot
    ]
    assert bot_entries == [0.0]
    assert dims["issue_management"].score is not None
    assert dims["pr_responsiveness"].score is not None

    # Verify exact weighted combination H = 0.30M + 0.25C + 0.25I + 0.20P
    expected = (
        0.30 * (dims["maintenance"].score or 0)
        + 0.25 * (dims["contributor_diversity"].score or 0)
        + 0.25 * (dims["issue_management"].score or 0)
        + 0.20 * (dims["pr_responsiveness"].score or 0)
    )
    assert result.overall_score == pytest.approx(expected, abs=0.2)


def test_empty_repository_returns_unavailable_not_zero(fixed_now: datetime) -> None:
    repo = NormalizedRepository(
        github_id=1,
        owner="acme",
        name="empty-repo",
        html_url="https://github.com/acme/empty-repo",
        description=None,
        primary_language=None,
        topics=[],
        license_spdx=None,
        default_branch="main",
        stars_count=0,
        forks_count=0,
        watchers_count=0,
        open_issues_count=0,
        size_kb=0,
        is_archived=False,
        is_fork=False,
        has_issues=True,
        created_at_gh=fixed_now,
        pushed_at_gh=None,
        updated_at_gh=fixed_now,
    )
    bundle = GitHubRepositoryBundle(
        repository=repo,
        contributors=FetchResult(items=[], available=False, note="Empty repository."),
        weekly_commits=FetchResult(items=[], available=False, note="Empty repository."),
        issues=FetchResult(items=[], available=True),
        pull_requests=FetchResult(items=[], available=True),
        fetched_at=fixed_now,
    )
    result = compute_health_score(bundle, now=fixed_now)

    assert result.overall_score is None
    assert result.available_dimensions == 0
    assert result.data_completeness_pct == 0
    for dim in result.dimensions:
        assert dim.status == "unavailable"
        assert dim.score is None
        assert dim.effective_weight is None


def test_missing_dimensions_renormalize_weights(fixed_now: datetime) -> None:
    bundle = make_healthy_bundle(fixed_now)
    # Disable issues and omit PRs -> only Maintenance (0.30) and Contributor Diversity (0.25) remain
    bundle.repository.has_issues = False
    bundle.issues = FetchResult(items=[], available=False, note="Issues disabled.")
    bundle.pull_requests = FetchResult(items=[], available=True)  # 0 PRs < MIN_PR_SAMPLE

    result = compute_health_score(bundle, now=fixed_now)
    dims = {d.key: d for d in result.dimensions}

    assert result.available_dimensions == 2
    assert result.data_completeness_pct == 55  # (0.30 + 0.25) * 100
    assert dims["issue_management"].score is None
    assert dims["issue_management"].status == "unavailable"
    assert dims["pr_responsiveness"].score is None
    assert dims["pr_responsiveness"].status == "unavailable"

    assert dims["maintenance"].effective_weight == pytest.approx(0.30 / 0.55, abs=1e-4)
    assert dims["contributor_diversity"].effective_weight == pytest.approx(0.25 / 0.55, abs=1e-4)
    assert any("renormalized" in w.lower() for w in result.warnings)


def test_partial_maintenance_when_commit_stats_unavailable(fixed_now: datetime) -> None:
    bundle = make_healthy_bundle(fixed_now)
    bundle.weekly_commits = FetchResult(
        items=[],
        available=False,
        note="GitHub HTTP 202 computing stats.",
    )
    result = compute_health_score(bundle, now=fixed_now)
    maint = next(d for d in result.dimensions if d.key == "maintenance")

    assert maint.status == "partial"
    assert maint.score == pytest.approx(100.0, abs=0.1)  # recency only (pushed 2d ago)
    assert result.data_completeness_pct < 100


def test_small_issue_sample_not_treated_as_zero(fixed_now: datetime) -> None:
    bundle = make_healthy_bundle(fixed_now)
    bundle.issues = FetchResult(
        items=[
            NormalizedIssue(
                number=1,
                state="open",
                created_at=fixed_now - timedelta(days=5),
                updated_at=fixed_now - timedelta(days=1),
                closed_at=None,
            ),
            NormalizedIssue(
                number=2,
                state="open",
                created_at=fixed_now - timedelta(days=2),
                updated_at=fixed_now - timedelta(days=1),
                closed_at=None,
            ),
        ],
        available=True,
    )
    result = compute_health_score(bundle, now=fixed_now)
    issue_dim = next(d for d in result.dimensions if d.key == "issue_management")
    assert issue_dim.status == "unavailable"
    assert issue_dim.score is None


def test_single_human_contributor_reflects_high_concentration(fixed_now: datetime) -> None:
    bundle = make_healthy_bundle(fixed_now)
    bundle.contributors = FetchResult(
        items=[
            NormalizedContributor(login="solo", contributions=100, is_bot=False, avatar_url=None),
            NormalizedContributor(
                login="renovate[bot]", contributions=80, is_bot=True, avatar_url=None
            ),
        ],
        available=True,
    )
    result = compute_health_score(bundle, now=fixed_now)
    c_dim = next(d for d in result.dimensions if d.key == "contributor_diversity")

    assert result.contributor_metrics.top_contributor_share_pct == 100.0
    assert result.contributor_metrics.bus_factor_50 == 1
    assert result.contributor_metrics.effective_contributors == pytest.approx(1.0, abs=0.01)
    assert c_dim.score is not None
    assert c_dim.score < 20.0


def test_bus_factor_exact_integer_half_boundary(fixed_now: datetime) -> None:
    bundle = make_healthy_bundle(fixed_now)
    # 2 + 1 = 3 out of 6 commits (exact 50% boundary with repeating binary fraction 1/3 + 1/6).
    bundle.contributors = FetchResult(
        items=[
            NormalizedContributor(login="a", contributions=2, is_bot=False, avatar_url=None),
            NormalizedContributor(login="b", contributions=1, is_bot=False, avatar_url=None),
            NormalizedContributor(login="c", contributions=1, is_bot=False, avatar_url=None),
            NormalizedContributor(login="d", contributions=1, is_bot=False, avatar_url=None),
            NormalizedContributor(login="e", contributions=1, is_bot=False, avatar_url=None),
        ],
        available=True,
    )
    result = compute_health_score(bundle, now=fixed_now)
    assert result.contributor_metrics.bus_factor_50 == 2
