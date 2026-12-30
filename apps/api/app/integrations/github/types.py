"""Internal typed structures for normalized GitHub API data."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class NormalizedRepository:
    github_id: int | None
    owner: str
    name: str
    html_url: str
    description: str | None
    primary_language: str | None
    topics: list[str]
    license_spdx: str | None
    default_branch: str | None
    stars_count: int
    forks_count: int
    watchers_count: int
    open_issues_count: int
    size_kb: int
    is_archived: bool
    is_fork: bool
    has_issues: bool
    created_at_gh: datetime | None
    pushed_at_gh: datetime | None
    updated_at_gh: datetime | None
    community_health_pct: int | None = None
    has_readme: bool | None = None
    has_contributing: bool | None = None
    has_code_of_conduct: bool | None = None
    has_issue_template: bool | None = None
    has_pr_template: bool | None = None


@dataclass(slots=True)
class NormalizedContributor:
    login: str
    contributions: int
    is_bot: bool
    avatar_url: str | None


@dataclass(slots=True)
class NormalizedWeeklyCommit:
    week_start: str  # YYYY-MM-DD (UTC)
    total: int


@dataclass(slots=True)
class NormalizedIssue:
    number: int
    state: str
    created_at: datetime | None
    updated_at: datetime | None
    closed_at: datetime | None


@dataclass(slots=True)
class NormalizedPullRequest:
    number: int
    state: str
    is_draft: bool
    author_login: str | None
    created_at: datetime | None
    updated_at: datetime | None
    closed_at: datetime | None
    merged_at: datetime | None
    first_review_at: datetime | None = None


@dataclass(slots=True)
class FetchResult[T]:
    items: list[T]
    truncated: bool = False
    available: bool = True
    note: str | None = None


@dataclass(slots=True)
class GitHubRepositoryBundle:
    repository: NormalizedRepository
    contributors: FetchResult[NormalizedContributor]
    weekly_commits: FetchResult[NormalizedWeeklyCommit]
    issues: FetchResult[NormalizedIssue]
    pull_requests: FetchResult[NormalizedPullRequest]
    warnings: list[str] = field(default_factory=list)
    api_calls: int = 0
    rate_limit_remaining: int | None = None
    fetched_at: datetime | None = None
