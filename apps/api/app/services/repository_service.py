"""Read-side repository query service and ORM-to-schema serialization."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import cast

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import RepositoryNotFoundError
from app.core.url_validator import validate_owner_name
from app.metrics.constants import SCORE_DISCLAIMER
from app.models import HealthReport, Repository
from app.schemas.health import (
    DimensionBreakdownSchema,
    HealthHistoryPointSchema,
    HealthReportResponse,
    RecommendationDimension,
    RecommendationItemSchema,
    RecommendationSeverity,
    RecommendationsResponse,
)
from app.schemas.repository import (
    ActivityResponse,
    ContributorItemSchema,
    ContributorsResponse,
    IssueSummarySchema,
    PullRequestSummarySchema,
    RepositoryListResponse,
    RepositoryMetadataSchema,
    RepositoryOverviewResponse,
    RepositorySummaryItemSchema,
    WeeklyCommitPointSchema,
)


def ensure_utc(dt: datetime | None) -> datetime | None:
    """Normalize SQLite naive datetimes back to UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def serialize_repository(repo: Repository) -> RepositoryMetadataSchema:
    return RepositoryMetadataSchema(
        owner=repo.owner,
        name=repo.name,
        full_name=f"{repo.owner}/{repo.name}",
        html_url=repo.html_url,
        description=repo.description,
        primary_language=repo.primary_language,
        topics=list(repo.topics or []),
        license_spdx=repo.license_spdx,
        default_branch=repo.default_branch,
        stars_count=repo.stars_count,
        forks_count=repo.forks_count,
        watchers_count=repo.watchers_count,
        open_issues_count=repo.open_issues_count,
        size_kb=repo.size_kb,
        is_archived=repo.is_archived,
        is_fork=repo.is_fork,
        has_issues=repo.has_issues,
        created_at_gh=ensure_utc(repo.created_at_gh),
        pushed_at_gh=ensure_utc(repo.pushed_at_gh),
        updated_at_gh=ensure_utc(repo.updated_at_gh),
        community_health_pct=repo.community_health_pct,
        has_readme=repo.has_readme,
        has_contributing=repo.has_contributing,
        has_code_of_conduct=repo.has_code_of_conduct,
        has_issue_template=repo.has_issue_template,
        has_pr_template=repo.has_pr_template,
        last_analyzed_at=ensure_utc(repo.last_analyzed_at),
    )


def serialize_health_report(
    repo: Repository,
    report: HealthReport,
    history_reports: list[HealthReport],
    *,
    cached: bool = False,
) -> HealthReportResponse:
    dimensions = [DimensionBreakdownSchema.model_validate(d) for d in report.dimensions_json]
    history = [
        HealthHistoryPointSchema(
            report_id=item.id,
            analyzed_at=ensure_utc(item.analyzed_at) or datetime.now(UTC),
            overall_score=item.overall_score,
            data_completeness_pct=item.data_completeness_pct,
            methodology_version=item.methodology_version,
        )
        for item in history_reports
    ]
    return HealthReportResponse(
        repository=f"{repo.owner}/{repo.name}",
        report_id=report.id,
        methodology_version=report.methodology_version,
        analysis_window_days=report.analysis_window_days,
        analyzed_at=ensure_utc(report.analyzed_at) or datetime.now(UTC),
        cached=cached,
        overall_score=report.overall_score,
        data_completeness_pct=report.data_completeness_pct,
        available_dimensions=report.available_dimensions,
        total_dimensions=report.total_dimensions,
        disclaimer=SCORE_DISCLAIMER,
        dimensions=dimensions,
        warnings=list(report.warnings_json or []),
        github_api_calls=report.github_api_calls,
        rate_limit_remaining=report.rate_limit_remaining,
        history=history,
    )


def serialize_contributors(repo: Repository, report: HealthReport) -> ContributorsResponse:
    items = [
        ContributorItemSchema(
            login=c.login,
            contributions=c.contributions,
            is_bot=c.is_bot,
            rank=c.rank,
            share_pct=c.share_pct,
            avatar_url=c.avatar_url,
        )
        for c in report.contributors
    ]
    return ContributorsResponse(
        repository=f"{repo.owner}/{repo.name}",
        report_id=report.id,
        analyzed_at=ensure_utc(report.analyzed_at) or datetime.now(UTC),
        total_fetched=report.contributors_total_fetched,
        human_contributors=report.contributors_human_count,
        bot_contributors=report.contributors_bot_count,
        truncated=report.contributors_truncated,
        total_human_contributions=report.contributors_total_human_commits,
        top_contributor_share_pct=report.top_contributor_share_pct,
        bus_factor_50=report.bus_factor_50,
        effective_contributors=report.effective_contributors,
        hhi_index=report.hhi_index,
        contributors=items,
        note=report.contributors_note,
    )


def serialize_activity(repo: Repository, report: HealthReport) -> ActivityResponse:
    activity = report.activity
    if activity is None:
        return ActivityResponse(
            repository=f"{repo.owner}/{repo.name}",
            report_id=report.id,
            analyzed_at=ensure_utc(report.analyzed_at) or datetime.now(UTC),
            analysis_window_days=report.analysis_window_days,
            commit_activity_available=False,
            commit_activity_note="Activity snapshot is unavailable for this report.",
            total_commits_12w=None,
            active_weeks_12w=None,
            total_commits_52w=None,
            weekly_commits=[],
            issues=IssueSummarySchema(
                sample_size=0,
                open_count=0,
                closed_count=0,
                closure_ratio_pct=None,
                median_close_days=None,
                stale_open_count=0,
                stale_open_pct=None,
                truncated=False,
                issues_enabled=repo.has_issues,
                note="No issue snapshot stored.",
            ),
            pull_requests=PullRequestSummarySchema(
                sample_size=0,
                open_count=0,
                closed_count=0,
                merged_count=0,
                draft_open_count=0,
                merge_ratio_pct=None,
                median_close_hours=None,
                median_first_review_hours=None,
                first_review_sample_size=0,
                stale_open_count=0,
                stale_open_pct=None,
                truncated=False,
                note="No pull request snapshot stored.",
            ),
        )

    return ActivityResponse(
        repository=f"{repo.owner}/{repo.name}",
        report_id=report.id,
        analyzed_at=ensure_utc(report.analyzed_at) or datetime.now(UTC),
        analysis_window_days=report.analysis_window_days,
        commit_activity_available=activity.commit_activity_available,
        commit_activity_note=activity.commit_activity_note,
        total_commits_12w=activity.total_commits_12w,
        active_weeks_12w=activity.active_weeks_12w,
        total_commits_52w=activity.total_commits_52w,
        weekly_commits=[
            WeeklyCommitPointSchema.model_validate(item)
            for item in (activity.weekly_commits_json or [])
        ],
        issues=IssueSummarySchema.model_validate(activity.issue_summary_json),
        pull_requests=PullRequestSummarySchema.model_validate(activity.pr_summary_json),
    )


def serialize_recommendations(repo: Repository, report: HealthReport) -> RecommendationsResponse:
    items = [
        RecommendationItemSchema(
            rule_id=rec.rule_id,
            severity=cast(RecommendationSeverity, rec.severity),
            dimension=cast(RecommendationDimension, rec.dimension),
            title=rec.title,
            summary=rec.summary,
            evidence=dict(rec.evidence_json or {}),
            suggested_action=rec.suggested_action,
        )
        for rec in report.recommendations
    ]
    return RecommendationsResponse(
        repository=f"{repo.owner}/{repo.name}",
        report_id=report.id,
        analyzed_at=ensure_utc(report.analyzed_at) or datetime.now(UTC),
        methodology_version=report.methodology_version,
        recommendations=items,
    )


def get_repository_and_latest_report(
    db: Session,
    owner: str,
    name: str,
    *,
    load_details: bool = True,
) -> tuple[Repository, HealthReport]:
    parsed = validate_owner_name(owner, name)
    repo = db.scalar(
        select(Repository).where(
            Repository.owner_lower == parsed.owner_lower,
            Repository.name_lower == parsed.name_lower,
        )
    )
    if repo is None:
        raise RepositoryNotFoundError(
            f"Repository '{parsed.full_name}' has not been analyzed yet. "
            "Submit its GitHub URL to run an analysis."
        )

    stmt = (
        select(HealthReport)
        .where(HealthReport.repository_id == repo.id)
        .order_by(desc(HealthReport.analyzed_at), desc(HealthReport.id))
        .limit(1)
    )
    if load_details:
        stmt = stmt.options(
            selectinload(HealthReport.contributors),
            selectinload(HealthReport.activity),
            selectinload(HealthReport.recommendations),
        )

    report = db.scalar(stmt)
    if report is None:
        raise RepositoryNotFoundError(
            f"No health report is available yet for '{repo.owner}/{repo.name}'."
        )
    return repo, report


def get_report_history(db: Session, repository_id: int, limit: int = 12) -> list[HealthReport]:
    rows = db.scalars(
        select(HealthReport)
        .where(HealthReport.repository_id == repository_id)
        .order_by(desc(HealthReport.analyzed_at), desc(HealthReport.id))
        .limit(limit)
    ).all()
    return list(reversed(rows))


def list_analyzed_repositories(db: Session, limit: int = 20) -> RepositoryListResponse:
    safe_limit = max(1, min(100, limit))
    ranked_reports = (
        select(
            HealthReport.id.label("report_id"),
            func.row_number()
            .over(
                partition_by=HealthReport.repository_id,
                order_by=[HealthReport.analyzed_at.desc(), HealthReport.id.desc()],
            )
            .label("rn"),
        )
        .subquery()
    )
    rows = db.execute(
        select(Repository, HealthReport)
        .join(HealthReport, HealthReport.repository_id == Repository.id)
        .join(ranked_reports, ranked_reports.c.report_id == HealthReport.id)
        .where(
            Repository.last_analyzed_at.is_not(None),
            ranked_reports.c.rn == 1,
        )
        .order_by(desc(Repository.last_analyzed_at), desc(Repository.id))
        .limit(safe_limit)
    ).all()

    items = [
        RepositorySummaryItemSchema(
            owner=repo.owner,
            name=repo.name,
            full_name=f"{repo.owner}/{repo.name}",
            html_url=repo.html_url,
            description=repo.description,
            primary_language=repo.primary_language,
            stars_count=repo.stars_count,
            forks_count=repo.forks_count,
            open_issues_count=repo.open_issues_count,
            is_archived=repo.is_archived,
            overall_score=latest.overall_score,
            data_completeness_pct=latest.data_completeness_pct,
            available_dimensions=latest.available_dimensions,
            total_dimensions=latest.total_dimensions,
            methodology_version=latest.methodology_version,
            last_analyzed_at=ensure_utc(repo.last_analyzed_at)
            or ensure_utc(latest.analyzed_at)
            or datetime.now(UTC),
        )
        for repo, latest in rows
    ]
    return RepositoryListResponse(items=items, total=len(items))


def get_repository_overview(db: Session, owner: str, name: str) -> RepositoryOverviewResponse:
    repo, report = get_repository_and_latest_report(db, owner, name, load_details=False)
    history = get_report_history(db, repo.id)
    return RepositoryOverviewResponse(
        repository=serialize_repository(repo),
        latest_report=serialize_health_report(repo, report, history, cached=False),
    )


def get_repository_health(db: Session, owner: str, name: str) -> HealthReportResponse:
    repo, report = get_repository_and_latest_report(db, owner, name, load_details=False)
    history = get_report_history(db, repo.id)
    return serialize_health_report(repo, report, history, cached=False)


def get_repository_contributors(db: Session, owner: str, name: str) -> ContributorsResponse:
    repo, report = get_repository_and_latest_report(db, owner, name, load_details=True)
    return serialize_contributors(repo, report)


def get_repository_activity(db: Session, owner: str, name: str) -> ActivityResponse:
    repo, report = get_repository_and_latest_report(db, owner, name, load_details=True)
    return serialize_activity(repo, report)


def get_repository_recommendations(db: Session, owner: str, name: str) -> RecommendationsResponse:
    repo, report = get_repository_and_latest_report(db, owner, name, load_details=True)
    return serialize_recommendations(repo, report)
