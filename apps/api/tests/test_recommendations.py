"""Unit tests for deterministic recommendation rules."""

from __future__ import annotations

from datetime import datetime, timedelta

from app.integrations.github.types import (
    FetchResult,
    NormalizedContributor,
    NormalizedIssue,
    NormalizedPullRequest,
)
from app.metrics.recommendations import generate_recommendations
from app.metrics.scoring import compute_health_score
from tests.conftest import make_healthy_bundle


def test_healthy_complete_repo_has_minimal_recommendations(fixed_now: datetime) -> None:
    bundle = make_healthy_bundle(fixed_now)
    result = compute_health_score(bundle, now=fixed_now)
    recs = generate_recommendations(bundle.repository, result)
    assert recs == []


def test_risk_signals_trigger_evidence_backed_recommendations(fixed_now: datetime) -> None:
    bundle = make_healthy_bundle(fixed_now)
    bundle.repository.is_archived = True
    bundle.repository.license_spdx = None
    bundle.repository.has_contributing = False
    bundle.repository.has_code_of_conduct = False
    bundle.repository.has_issue_template = False
    bundle.repository.has_pr_template = True

    bundle.contributors = FetchResult(
        items=[
            NormalizedContributor(login="solo", contributions=95, is_bot=False, avatar_url=None),
            NormalizedContributor(login="other", contributions=5, is_bot=False, avatar_url=None),
        ],
        available=True,
    )
    bundle.issues = FetchResult(
        items=[
            NormalizedIssue(
                number=i,
                state="open",
                created_at=fixed_now - timedelta(days=200),
                updated_at=fixed_now - timedelta(days=150),
                closed_at=None,
            )
            for i in range(1, 6)
        ],
        available=True,
    )
    bundle.pull_requests = FetchResult(
        items=[
            NormalizedPullRequest(
                number=i,
                state="closed" if i <= 2 else "open",
                is_draft=False,
                author_login="ext",
                created_at=fixed_now - timedelta(days=60),
                updated_at=fixed_now - timedelta(days=45),
                closed_at=(fixed_now - timedelta(days=40)) if i <= 2 else None,
                merged_at=None,
                first_review_at=(fixed_now - timedelta(days=50)) if i <= 2 else None,
            )
            for i in range(1, 6)
        ],
        available=True,
    )

    result = compute_health_score(bundle, now=fixed_now)
    recs = generate_recommendations(bundle.repository, result)
    ids = {r.rule_id for r in recs}

    assert "repo_archived" in ids
    assert "low_contributor_diversity" in ids
    assert "high_issue_backlog" in ids
    assert "slow_pr_turnaround" in ids
    assert "slow_first_review" in ids
    assert "stale_open_prs" in ids
    assert "missing_contributing_guide" in ids
    assert "missing_license" in ids
    assert "missing_code_of_conduct" in ids
    assert "missing_templates" in ids

    for rec in recs:
        assert rec.evidence
        assert rec.suggested_action
