"""Normalization layer for raw GitHub REST API JSON payloads."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.integrations.github.types import (
    NormalizedContributor,
    NormalizedIssue,
    NormalizedPullRequest,
    NormalizedRepository,
    NormalizedWeeklyCommit,
)


def parse_iso_datetime(raw: Any) -> datetime | None:
    """Safely parse ISO-8601 timestamps returned by GitHub (e.g., 2025-01-01T12:00:00Z)."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt.replace(tzinfo=UTC)
        return dt.astimezone(UTC)
    except ValueError:
        return None


def _safe_int(raw: Any, default: int = 0) -> int:
    if isinstance(raw, bool):
        return default
    if isinstance(raw, int):
        return raw
    try:
        return int(raw)
    except (TypeError, ValueError):
        return default


def _safe_str(raw: Any) -> str | None:
    if isinstance(raw, str):
        cleaned = raw.strip()
        return cleaned if cleaned else None
    return None


def _is_bot_account(login: str, user_type: Any) -> bool:
    if isinstance(user_type, str) and user_type.lower() == "bot":
        return True
    lower = login.lower()
    return lower.endswith("[bot]") or lower in {"dependabot", "renovate-bot"}


def normalize_repository(
    payload: dict[str, Any],
    community_profile: dict[str, Any] | None = None,
) -> NormalizedRepository:
    """Convert GitHub /repos/{owner}/{name} (plus optional community profile) into domain model."""
    raw_owner = payload.get("owner")
    owner_obj: dict[str, Any] = raw_owner if isinstance(raw_owner, dict) else {}
    owner_login = _safe_str(owner_obj.get("login")) or ""
    repo_name = _safe_str(payload.get("name")) or ""

    raw_license = payload.get("license")
    license_obj: dict[str, Any] = raw_license if isinstance(raw_license, dict) else {}
    spdx_id = _safe_str(license_obj.get("spdx_id"))
    if spdx_id and spdx_id.upper() == "NOASSERTION":
        spdx_id = "NOASSERTION"

    raw_topics = payload.get("topics")
    topics = (
        [str(topic).strip() for topic in raw_topics if isinstance(topic, str) and topic.strip()]
        if isinstance(raw_topics, list)
        else []
    )

    repo = NormalizedRepository(
        github_id=payload.get("id") if isinstance(payload.get("id"), int) else None,
        owner=owner_login,
        name=repo_name,
        html_url=_safe_str(payload.get("html_url"))
        or f"https://github.com/{owner_login}/{repo_name}",
        description=_safe_str(payload.get("description")),
        primary_language=_safe_str(payload.get("language")),
        topics=topics[:20],
        license_spdx=spdx_id,
        default_branch=_safe_str(payload.get("default_branch")),
        stars_count=max(0, _safe_int(payload.get("stargazers_count"))),
        forks_count=max(0, _safe_int(payload.get("forks_count"))),
        watchers_count=max(
            0, _safe_int(payload.get("subscribers_count", payload.get("watchers_count")))
        ),
        open_issues_count=max(0, _safe_int(payload.get("open_issues_count"))),
        size_kb=max(0, _safe_int(payload.get("size"))),
        is_archived=bool(payload.get("archived", False)),
        is_fork=bool(payload.get("fork", False)),
        has_issues=bool(payload.get("has_issues", True)),
        created_at_gh=parse_iso_datetime(payload.get("created_at")),
        pushed_at_gh=parse_iso_datetime(payload.get("pushed_at")),
        updated_at_gh=parse_iso_datetime(payload.get("updated_at")),
    )

    if isinstance(community_profile, dict):
        health_pct = community_profile.get("health_percentage")
        if isinstance(health_pct, int) and not isinstance(health_pct, bool):
            repo.community_health_pct = max(0, min(100, health_pct))
        files = community_profile.get("files")
        if isinstance(files, dict):
            repo.has_readme = files.get("readme") is not None
            repo.has_contributing = files.get("contributing") is not None
            repo.has_code_of_conduct = files.get("code_of_conduct") is not None
            repo.has_issue_template = files.get("issue_template") is not None
            repo.has_pr_template = files.get("pull_request_template") is not None

    return repo


def normalize_contributors(items: list[dict[str, Any]]) -> list[NormalizedContributor]:
    """Normalize contributor list while keeping minimal non-PII public fields."""
    seen: set[str] = set()
    normalized: list[NormalizedContributor] = []
    for raw in items:
        if not isinstance(raw, dict):
            continue
        login = _safe_str(raw.get("login"))
        if not login or login in seen:
            continue
        contributions = max(0, _safe_int(raw.get("contributions")))
        if contributions <= 0:
            continue
        seen.add(login)
        avatar = _safe_str(raw.get("avatar_url"))
        if avatar and not avatar.startswith("https://"):
            avatar = None
        normalized.append(
            NormalizedContributor(
                login=login,
                contributions=contributions,
                is_bot=_is_bot_account(login, raw.get("type")),
                avatar_url=avatar,
            )
        )
    normalized.sort(key=lambda item: (-item.contributions, item.login.lower()))
    return normalized


def normalize_weekly_commits(items: list[dict[str, Any]]) -> list[NormalizedWeeklyCommit]:
    """Normalize /stats/commit_activity weekly buckets."""
    normalized: list[NormalizedWeeklyCommit] = []
    for raw in items:
        if not isinstance(raw, dict):
            continue
        week_ts = raw.get("week")
        total = raw.get("total")
        if not isinstance(week_ts, int) or isinstance(week_ts, bool):
            continue
        if not isinstance(total, int) or isinstance(total, bool):
            continue
        week_start = datetime.fromtimestamp(week_ts, tz=UTC).strftime("%Y-%m-%d")
        normalized.append(NormalizedWeeklyCommit(week_start=week_start, total=max(0, total)))
    normalized.sort(key=lambda item: item.week_start)
    return normalized


def normalize_issues(items: list[dict[str, Any]]) -> list[NormalizedIssue]:
    """Normalize /issues response and exclude pull requests (which GitHub includes in /issues)."""
    normalized: list[NormalizedIssue] = []
    seen_numbers: set[int] = set()
    for raw in items:
        if not isinstance(raw, dict):
            continue
        if "pull_request" in raw:
            continue
        number = _safe_int(raw.get("number"), default=-1)
        if number <= 0 or number in seen_numbers:
            continue
        seen_numbers.add(number)
        state = (_safe_str(raw.get("state")) or "open").lower()
        normalized.append(
            NormalizedIssue(
                number=number,
                state=state,
                created_at=parse_iso_datetime(raw.get("created_at")),
                updated_at=parse_iso_datetime(raw.get("updated_at")),
                closed_at=parse_iso_datetime(raw.get("closed_at")),
            )
        )
    return normalized


def normalize_pull_requests(items: list[dict[str, Any]]) -> list[NormalizedPullRequest]:
    """Normalize /pulls response."""
    normalized: list[NormalizedPullRequest] = []
    seen_numbers: set[int] = set()
    for raw in items:
        if not isinstance(raw, dict):
            continue
        number = _safe_int(raw.get("number"), default=-1)
        if number <= 0 or number in seen_numbers:
            continue
        seen_numbers.add(number)
        raw_user = raw.get("user")
        user_obj: dict[str, Any] = raw_user if isinstance(raw_user, dict) else {}
        state = (_safe_str(raw.get("state")) or "open").lower()
        normalized.append(
            NormalizedPullRequest(
                number=number,
                state=state,
                is_draft=bool(raw.get("draft", False)),
                author_login=_safe_str(user_obj.get("login")),
                created_at=parse_iso_datetime(raw.get("created_at")),
                updated_at=parse_iso_datetime(raw.get("updated_at")),
                closed_at=parse_iso_datetime(raw.get("closed_at")),
                merged_at=parse_iso_datetime(raw.get("merged_at")),
            )
        )
    return normalized


def extract_first_review_timestamp(
    reviews: list[dict[str, Any]],
    author_login: str | None,
) -> datetime | None:
    """Return earliest non-author, non-bot submitted review timestamp."""
    author_lower = author_login.lower() if author_login else None
    candidates: list[datetime] = []
    for raw in reviews:
        if not isinstance(raw, dict):
            continue
        raw_user = raw.get("user")
        user_obj: dict[str, Any] = raw_user if isinstance(raw_user, dict) else {}
        reviewer = _safe_str(user_obj.get("login"))
        if reviewer and author_lower and reviewer.lower() == author_lower:
            continue
        if reviewer and _is_bot_account(reviewer, user_obj.get("type")):
            continue
        state = (_safe_str(raw.get("state")) or "").upper()
        if state == "PENDING":
            continue
        submitted = parse_iso_datetime(raw.get("submitted_at"))
        if submitted is not None:
            candidates.append(submitted)
    return min(candidates) if candidates else None
