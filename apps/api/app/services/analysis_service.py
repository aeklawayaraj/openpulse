"""Orchestration service for analyzing and persisting GitHub repository health."""

from __future__ import annotations

import hashlib
import logging
from datetime import UTC, datetime

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import Settings
from app.core.url_validator import parse_github_repo_url
from app.integrations.github.client import GitHubClient
from app.integrations.github.types import NormalizedRepository
from app.metrics.constants import METHODOLOGY_VERSION
from app.metrics.recommendations import generate_recommendations
from app.metrics.scoring import compute_health_score
from app.models import (
    ActivitySnapshot,
    ContributorSnapshot,
    HealthReport,
    Recommendation,
    Repository,
)
from app.schemas.repository import AnalyzeRepositoryResponse
from app.services.repository_service import (
    ensure_utc,
    get_report_history,
    serialize_activity,
    serialize_contributors,
    serialize_health_report,
    serialize_recommendations,
    serialize_repository,
)

logger = logging.getLogger(__name__)


def _build_idempotency_key(
    owner_lower: str,
    name_lower: str,
    *,
    now: datetime,
    cache_ttl_seconds: int,
    force_refresh: bool,
) -> str:
    if force_refresh or cache_ttl_seconds <= 0:
        seed = f"{owner_lower}/{name_lower}:{METHODOLOGY_VERSION}:refresh:{now.isoformat()}"
    else:
        bucket = int(now.timestamp()) // cache_ttl_seconds
        seed = f"{owner_lower}/{name_lower}:{METHODOLOGY_VERSION}:{bucket}"
    return hashlib.sha256(seed.encode("utf-8")).hexdigest()


def _truncate(value: str | None, max_length: int) -> str | None:
    """Guard VARCHAR-bounded columns against PostgreSQL truncation errors."""
    if value is None or len(value) <= max_length:
        return value
    return value[: max_length - 1] + "…"


def _upsert_repository(
    db: Session,
    normalized: NormalizedRepository,
    analyzed_at: datetime,
) -> Repository:
    owner_lower = normalized.owner.lower()
    name_lower = normalized.name.lower()

    repo: Repository | None = None
    if normalized.github_id is not None:
        repo = db.scalar(select(Repository).where(Repository.github_id == normalized.github_id))
    if repo is None:
        repo = db.scalar(
            select(Repository).where(
                Repository.owner_lower == owner_lower,
                Repository.name_lower == name_lower,
            )
        )
    if repo is None:
        repo = Repository(
            owner=normalized.owner,
            name=normalized.name,
            owner_lower=owner_lower,
            name_lower=name_lower,
            html_url=normalized.html_url,
        )
        db.add(repo)

    repo.github_id = normalized.github_id
    repo.owner = normalized.owner
    repo.name = normalized.name
    repo.owner_lower = owner_lower
    repo.name_lower = name_lower
    repo.html_url = normalized.html_url
    repo.description = normalized.description
    repo.primary_language = normalized.primary_language
    repo.topics = list(normalized.topics)
    repo.license_spdx = normalized.license_spdx
    repo.default_branch = normalized.default_branch
    repo.stars_count = normalized.stars_count
    repo.forks_count = normalized.forks_count
    repo.watchers_count = normalized.watchers_count
    repo.open_issues_count = normalized.open_issues_count
    repo.size_kb = normalized.size_kb
    repo.is_archived = normalized.is_archived
    repo.is_fork = normalized.is_fork
    repo.has_issues = normalized.has_issues
    repo.created_at_gh = normalized.created_at_gh
    repo.pushed_at_gh = normalized.pushed_at_gh
    repo.updated_at_gh = normalized.updated_at_gh
    repo.community_health_pct = normalized.community_health_pct
    repo.has_readme = normalized.has_readme
    repo.has_contributing = normalized.has_contributing
    repo.has_code_of_conduct = normalized.has_code_of_conduct
    repo.has_issue_template = normalized.has_issue_template
    repo.has_pr_template = normalized.has_pr_template
    repo.last_analyzed_at = analyzed_at
    db.flush()
    return repo


def _load_full_report(db: Session, report_id: int) -> HealthReport:
    report = db.scalar(
        select(HealthReport)
        .where(HealthReport.id == report_id)
        .options(
            selectinload(HealthReport.contributors),
            selectinload(HealthReport.activity),
            selectinload(HealthReport.recommendations),
        )
    )
    if report is None:
        raise RuntimeError(f"Expected persisted health report {report_id} to exist.")
    return report


def _find_cached_report(
    db: Session,
    owner_lower: str,
    name_lower: str,
    *,
    now: datetime,
    cache_ttl_seconds: int,
) -> tuple[Repository, HealthReport] | None:
    if cache_ttl_seconds <= 0:
        return None
    repo = db.scalar(
        select(Repository).where(
            Repository.owner_lower == owner_lower,
            Repository.name_lower == name_lower,
        )
    )
    if repo is None:
        return None
    report = db.scalar(
        select(HealthReport)
        .where(
            HealthReport.repository_id == repo.id,
            HealthReport.methodology_version == METHODOLOGY_VERSION,
        )
        .order_by(desc(HealthReport.analyzed_at), desc(HealthReport.id))
        .limit(1)
        .options(
            selectinload(HealthReport.contributors),
            selectinload(HealthReport.activity),
            selectinload(HealthReport.recommendations),
        )
    )
    if report is None:
        return None
    analyzed_at = ensure_utc(report.analyzed_at)
    if analyzed_at is None:
        return None
    age_seconds = (now - analyzed_at).total_seconds()
    if age_seconds <= cache_ttl_seconds:
        return repo, report
    return None


def _build_analyze_response(
    db: Session,
    repo: Repository,
    report: HealthReport,
    *,
    cached: bool,
) -> AnalyzeRepositoryResponse:
    history = get_report_history(db, repo.id)
    return AnalyzeRepositoryResponse(
        repository=serialize_repository(repo),
        health=serialize_health_report(repo, report, history, cached=cached),
        contributors=serialize_contributors(repo, report),
        activity=serialize_activity(repo, report),
        recommendations=serialize_recommendations(repo, report),
    )


async def analyze_repository(
    db: Session,
    *,
    raw_url: str,
    force_refresh: bool,
    settings: Settings,
    github_client: GitHubClient,
) -> AnalyzeRepositoryResponse:
    """Validate URL, fetch GitHub telemetry (or reuse recent cache), score, and persist."""
    parsed = parse_github_repo_url(raw_url)
    now = datetime.now(UTC)

    if not force_refresh:
        cached = _find_cached_report(
            db,
            parsed.owner_lower,
            parsed.name_lower,
            now=now,
            cache_ttl_seconds=settings.analysis_cache_ttl_seconds,
        )
        if cached is not None:
            cached_repo, cached_report = cached
            logger.info(
                "Returning cached health report",
                extra={"repository": parsed.full_name, "report_id": cached_report.id},
            )
            return _build_analyze_response(db, cached_repo, cached_report, cached=True)

    bundle = await github_client.fetch_repository_bundle(parsed)
    analyzed_at = bundle.fetched_at or datetime.now(UTC)
    score_result = compute_health_score(
        bundle,
        now=analyzed_at,
        window_days=settings.analysis_window_days,
    )
    rec_drafts = generate_recommendations(bundle.repository, score_result)

    idempotency_key = _build_idempotency_key(
        bundle.repository.owner.lower(),
        bundle.repository.name.lower(),
        now=analyzed_at,
        cache_ttl_seconds=settings.analysis_cache_ttl_seconds,
        force_refresh=force_refresh,
    )

    dim_scores = {d.key: d.score for d in score_result.dimensions}
    cm = score_result.contributor_metrics
    am = score_result.activity_metrics

    try:
        repo = _upsert_repository(db, bundle.repository, analyzed_at)
        report = HealthReport(
            repository_id=repo.id,
            idempotency_key=idempotency_key,
            methodology_version=score_result.methodology_version,
            analysis_window_days=score_result.analysis_window_days,
            analyzed_at=analyzed_at,
            overall_score=score_result.overall_score,
            data_completeness_pct=score_result.data_completeness_pct,
            available_dimensions=score_result.available_dimensions,
            total_dimensions=score_result.total_dimensions,
            maintenance_score=dim_scores.get("maintenance"),
            contributor_diversity_score=dim_scores.get("contributor_diversity"),
            issue_management_score=dim_scores.get("issue_management"),
            pr_responsiveness_score=dim_scores.get("pr_responsiveness"),
            dimensions_json=[d.to_dict() for d in score_result.dimensions],
            warnings_json=score_result.warnings,
            github_api_calls=bundle.api_calls,
            rate_limit_remaining=bundle.rate_limit_remaining,
            contributors_total_fetched=cm.total_fetched,
            contributors_human_count=cm.human_contributors,
            contributors_bot_count=cm.bot_contributors,
            contributors_truncated=cm.truncated,
            contributors_total_human_commits=cm.total_human_contributions,
            top_contributor_share_pct=cm.top_contributor_share_pct,
            bus_factor_50=cm.bus_factor_50,
            effective_contributors=cm.effective_contributors,
            hhi_index=cm.hhi_index,
            contributors_note=_truncate(cm.note, 500),
        )
        db.add(report)
        db.flush()

        for contributor, rank, share_pct in cm.ranked_contributors[:100]:
            db.add(
                ContributorSnapshot(
                    report_id=report.id,
                    login=contributor.login,
                    contributions=contributor.contributions,
                    is_bot=contributor.is_bot,
                    rank=rank,
                    share_pct=share_pct,
                    avatar_url=contributor.avatar_url,
                )
            )

        db.add(
            ActivitySnapshot(
                report_id=report.id,
                commit_activity_available=am.commit_activity_available,
                commit_activity_note=_truncate(am.commit_activity_note, 500),
                total_commits_12w=am.total_commits_12w,
                active_weeks_12w=am.active_weeks_12w,
                total_commits_52w=am.total_commits_52w,
                weekly_commits_json=am.weekly_commits,
                issue_summary_json=am.issue_summary,
                pr_summary_json=am.pr_summary,
            )
        )

        for sort_order, draft in enumerate(rec_drafts):
            db.add(
                Recommendation(
                    report_id=report.id,
                    rule_id=draft.rule_id,
                    severity=draft.severity,
                    dimension=draft.dimension,
                    title=_truncate(draft.title, 160) or draft.rule_id,
                    summary=draft.summary,
                    evidence_json=draft.evidence,
                    suggested_action=draft.suggested_action,
                    sort_order=sort_order,
                )
            )

        db.commit()
        persisted_report = _load_full_report(db, report.id)
        logger.info(
            "Persisted repository health report",
            extra={
                "repository": f"{repo.owner}/{repo.name}",
                "report_id": persisted_report.id,
                "overall_score": persisted_report.overall_score,
                "completeness_pct": persisted_report.data_completeness_pct,
            },
        )
        return _build_analyze_response(db, repo, persisted_report, cached=False)
    except IntegrityError:
        db.rollback()
        conflict_repo = db.scalar(
            select(Repository).where(
                Repository.owner_lower == bundle.repository.owner.lower(),
                Repository.name_lower == bundle.repository.name.lower(),
            )
        )
        if conflict_repo is not None:
            conflict_report = db.scalar(
                select(HealthReport)
                .where(
                    HealthReport.repository_id == conflict_repo.id,
                    HealthReport.idempotency_key == idempotency_key,
                )
                .options(
                    selectinload(HealthReport.contributors),
                    selectinload(HealthReport.activity),
                    selectinload(HealthReport.recommendations),
                )
            )
            if conflict_report is not None:
                return _build_analyze_response(db, conflict_repo, conflict_report, cached=True)
        existing = _find_cached_report(
            db,
            bundle.repository.owner.lower(),
            bundle.repository.name.lower(),
            now=datetime.now(UTC),
            cache_ttl_seconds=max(settings.analysis_cache_ttl_seconds, 60),
        )
        if existing is not None:
            existing_repo, existing_report = existing
            return _build_analyze_response(db, existing_repo, existing_report, cached=True)
        raise
