"""Repository, contributor, and activity Pydantic v2 schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.health import HealthReportResponse, RecommendationsResponse


class AnalyzeRepositoryRequest(BaseModel):
    url: str = Field(
        min_length=1,
        max_length=256,
        description="Canonical public GitHub repository URL (https://github.com/owner/repo).",
    )
    force_refresh: bool = Field(
        default=False,
        description="Bypass recent idempotency cache and fetch fresh data from GitHub.",
    )


class RepositoryMetadataSchema(BaseModel):
    owner: str
    name: str
    full_name: str
    html_url: str
    description: str | None = None
    primary_language: str | None = None
    topics: list[str] = Field(default_factory=list)
    license_spdx: str | None = None
    default_branch: str | None = None
    stars_count: int = 0
    forks_count: int = 0
    watchers_count: int = 0
    open_issues_count: int = 0
    size_kb: int = 0
    is_archived: bool = False
    is_fork: bool = False
    has_issues: bool = True
    created_at_gh: datetime | None = None
    pushed_at_gh: datetime | None = None
    updated_at_gh: datetime | None = None
    community_health_pct: int | None = None
    has_readme: bool | None = None
    has_contributing: bool | None = None
    has_code_of_conduct: bool | None = None
    has_issue_template: bool | None = None
    has_pr_template: bool | None = None
    last_analyzed_at: datetime | None = None


class ContributorItemSchema(BaseModel):
    login: str
    contributions: int
    is_bot: bool
    rank: int
    share_pct: float
    avatar_url: str | None = None


class ContributorsResponse(BaseModel):
    repository: str
    report_id: int
    analyzed_at: datetime
    total_fetched: int
    human_contributors: int
    bot_contributors: int
    truncated: bool
    total_human_contributions: int
    top_contributor_share_pct: float | None = None
    bus_factor_50: int | None = None
    effective_contributors: float | None = None
    hhi_index: float | None = None
    contributors: list[ContributorItemSchema]
    note: str | None = None


class WeeklyCommitPointSchema(BaseModel):
    week_start: str
    total: int


class IssueSummarySchema(BaseModel):
    sample_size: int
    open_count: int
    closed_count: int
    closure_ratio_pct: float | None = None
    median_close_days: float | None = None
    stale_open_count: int
    stale_open_pct: float | None = None
    truncated: bool
    issues_enabled: bool
    note: str | None = None


class PullRequestSummarySchema(BaseModel):
    sample_size: int
    open_count: int
    closed_count: int
    merged_count: int
    draft_open_count: int
    merge_ratio_pct: float | None = None
    median_close_hours: float | None = None
    median_first_review_hours: float | None = None
    first_review_sample_size: int
    stale_open_count: int
    stale_open_pct: float | None = None
    truncated: bool
    note: str | None = None


class ActivityResponse(BaseModel):
    repository: str
    report_id: int
    analyzed_at: datetime
    analysis_window_days: int
    commit_activity_available: bool
    commit_activity_note: str | None = None
    total_commits_12w: int | None = None
    active_weeks_12w: int | None = None
    total_commits_52w: int | None = None
    weekly_commits: list[WeeklyCommitPointSchema]
    issues: IssueSummarySchema
    pull_requests: PullRequestSummarySchema


class RepositorySummaryItemSchema(BaseModel):
    owner: str
    name: str
    full_name: str
    html_url: str
    description: str | None = None
    primary_language: str | None = None
    stars_count: int
    forks_count: int
    open_issues_count: int
    is_archived: bool
    overall_score: float | None = None
    data_completeness_pct: int
    available_dimensions: int
    total_dimensions: int
    methodology_version: str
    last_analyzed_at: datetime


class RepositoryListResponse(BaseModel):
    items: list[RepositorySummaryItemSchema]
    total: int


class RepositoryOverviewResponse(BaseModel):
    repository: RepositoryMetadataSchema
    latest_report: HealthReportResponse | None = None


class AnalyzeRepositoryResponse(BaseModel):
    repository: RepositoryMetadataSchema
    health: HealthReportResponse
    contributors: ContributorsResponse
    activity: ActivityResponse
    recommendations: RecommendationsResponse
