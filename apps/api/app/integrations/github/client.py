"""Hardened async client strictly pinned to https://api.github.com."""

from __future__ import annotations

import asyncio
import logging
import random
import re
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import quote

import httpx

from app.core.exceptions import (
    GitHubRateLimitError,
    GitHubTimeoutError,
    GitHubUpstreamError,
    RepositoryNotFoundError,
)
from app.core.url_validator import ParsedGitHubRepository
from app.integrations.github.normalizer import (
    extract_first_review_timestamp,
    normalize_contributors,
    normalize_issues,
    normalize_pull_requests,
    normalize_repository,
    normalize_weekly_commits,
)
from app.integrations.github.types import (
    FetchResult,
    GitHubRepositoryBundle,
    NormalizedContributor,
    NormalizedIssue,
    NormalizedPullRequest,
    NormalizedWeeklyCommit,
)

logger = logging.getLogger(__name__)

GITHUB_API_BASE_URL = "https://api.github.com"
_GITHUB_API_HOST = "api.github.com"
_LINK_REL_NEXT_RE = re.compile(r';\s*rel\s*=\s*(?:"next"|next)(?:\s*;|\s*$)', re.IGNORECASE)
_REPO_REDIRECT_RE = re.compile(r"^/repositories/\d+(?:/.*)?$")


def _assert_official_github_api_url(url: str) -> httpx.URL:
    """Block any outbound request not targeting https://api.github.com."""
    parsed = httpx.URL(url)
    if parsed.scheme != "https":
        raise GitHubUpstreamError("Refusing non-HTTPS outbound GitHub API request.")
    if parsed.host != _GITHUB_API_HOST:
        raise GitHubUpstreamError("Refusing outbound request outside api.github.com.")
    if parsed.port is not None and parsed.port != 443:
        raise GitHubUpstreamError("Refusing outbound request on non-standard port.")
    if parsed.username or parsed.password:
        raise GitHubUpstreamError("Refusing outbound request containing userinfo.")
    return parsed


def _parse_next_link(link_header: str | None) -> str | None:
    """Parse RFC 8288 Link header and only return validated https://api.github.com URLs."""
    if not link_header:
        return None
    for part in link_header.split(","):
        segment = part.strip()
        if not segment.startswith("<"):
            continue
        end_idx = segment.find(">")
        if end_idx <= 1:
            continue
        candidate = segment[1:end_idx].strip()
        params = segment[end_idx + 1 :]
        if not _LINK_REL_NEXT_RE.search(params):
            continue
        try:
            _assert_official_github_api_url(candidate)
        except GitHubUpstreamError:
            return None
        return candidate
    return None


def _parse_retry_after_seconds(headers: httpx.Headers) -> int | None:
    """Parse RFC 9110 Retry-After as either delta-seconds or HTTP-date."""
    raw = headers.get("retry-after")
    if not raw:
        return None
    cleaned = raw.strip()
    try:
        return max(0, int(cleaned))
    except ValueError:
        pass
    try:
        target = parsedate_to_datetime(cleaned)
        if target.tzinfo is None:
            target = target.replace(tzinfo=UTC)
        return max(0, int((target - datetime.now(UTC)).total_seconds()))
    except (TypeError, ValueError):
        return None


def _parse_int_header(headers: httpx.Headers, name: str) -> int | None:
    raw = headers.get(name)
    if raw is None:
        return None
    try:
        return int(raw.strip())
    except ValueError:
        return None


def _safe_json(response: httpx.Response, label: str) -> Any:
    """Decode JSON safely so malformed upstream responses map to GitHubUpstreamError."""
    try:
        return response.json()
    except ValueError as exc:
        raise GitHubUpstreamError(
            f"GitHub returned an invalid JSON payload while fetching {label}."
        ) from exc


class GitHubClient:
    """Bounded, retry-aware, rate-limit-aware GitHub REST API client."""

    def __init__(
        self,
        *,
        token: str | None = None,
        timeout_seconds: float = 15.0,
        max_retries: int = 2,
        max_contributor_pages: int = 2,
        max_issue_pages: int = 2,
        max_pr_pages: int = 2,
        max_pr_review_lookups: int = 5,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._token = token
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        self._max_contributor_pages = max_contributor_pages
        self._max_issue_pages = max_issue_pages
        self._max_pr_pages = max_pr_pages
        self._max_pr_review_lookups = max_pr_review_lookups
        self._transport = transport

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "OpenPulse/0.1.0 (+https://github.com/aeklawayaraj/openpulse)",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def _build_rate_limit_error(self, response: httpx.Response) -> GitHubRateLimitError:
        reset_epoch = _parse_int_header(response.headers, "x-ratelimit-reset")
        retry_after = _parse_retry_after_seconds(response.headers)
        details: dict[str, Any] = {}
        message = "GitHub API rate limit exceeded. Please wait before retrying."
        if retry_after is not None:
            details["retry_after_seconds"] = retry_after
            message = f"GitHub API rate limit exceeded. Retry after {retry_after} seconds."
        elif reset_epoch is not None:
            reset_dt = datetime.fromtimestamp(reset_epoch, tz=UTC)
            wait_seconds = max(0, int((reset_dt - datetime.now(UTC)).total_seconds()))
            details["reset_at"] = reset_dt.isoformat()
            details["retry_after_seconds"] = wait_seconds
            message = (
                f"GitHub API rate limit exceeded. Quota resets at {reset_dt.strftime('%H:%M UTC')}."
            )
        return GitHubRateLimitError(message, details=details or None)

    async def _request(
        self,
        client: httpx.AsyncClient,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        retry_on_202: bool = False,
        state: dict[str, int | None],
        allow_same_host_redirect: bool = True,
    ) -> httpx.Response:
        safe_url = _assert_official_github_api_url(url)
        attempts = self._max_retries + 1
        last_error: Exception | None = None

        for attempt in range(attempts):
            try:
                state["api_calls"] = (state["api_calls"] or 0) + 1
                response = await client.get(safe_url, params=params, headers=self._headers())
            except httpx.TimeoutException as exc:
                last_error = exc
                if attempt < attempts - 1:
                    await self._sleep_backoff(attempt)
                    continue
                raise GitHubTimeoutError(
                    "Timed out while contacting the GitHub API. Please try again."
                ) from exc
            except httpx.HTTPError as exc:
                last_error = exc
                if attempt < attempts - 1:
                    await self._sleep_backoff(attempt)
                    continue
                raise GitHubUpstreamError(
                    "Could not reach the GitHub API due to a network error."
                ) from exc

            remaining = _parse_int_header(response.headers, "x-ratelimit-remaining")
            if remaining is not None:
                state["rate_limit_remaining"] = remaining

            # Follow rename 301/307/308 ONLY inside api.github.com/repositories/<id>
            if response.status_code in {301, 307, 308} and allow_same_host_redirect:
                location = response.headers.get("location")
                if location:
                    try:
                        redirect_url = _assert_official_github_api_url(location)
                    except GitHubUpstreamError:
                        raise GitHubUpstreamError(
                            "GitHub returned an unexpected redirect target."
                        ) from None
                    if _REPO_REDIRECT_RE.match(redirect_url.path):
                        return await self._request(
                            client,
                            str(redirect_url),
                            params=params,
                            retry_on_202=retry_on_202,
                            state=state,
                            allow_same_host_redirect=False,
                        )
                raise GitHubUpstreamError("GitHub returned a redirect that could not be followed.")

            if response.status_code == 202 and retry_on_202 and attempt < attempts - 1:
                await self._sleep_backoff(attempt, base_delay=0.6)
                continue

            if response.status_code == 429:
                raise self._build_rate_limit_error(response)

            if response.status_code == 403:
                body_lower = response.text.lower()
                if remaining == 0 or "rate limit" in body_lower or "secondary rate" in body_lower:
                    raise self._build_rate_limit_error(response)
                return response

            if response.status_code in {500, 502, 503, 504}:
                if attempt < attempts - 1:
                    await self._sleep_backoff(attempt)
                    continue
                raise GitHubUpstreamError(
                    f"GitHub API is currently unavailable (HTTP {response.status_code})."
                )

            return response

        raise GitHubUpstreamError("GitHub API request failed.") from last_error

    async def _sleep_backoff(self, attempt: int, *, base_delay: float = 0.35) -> None:
        # Bounded exponential backoff with jitter
        delay = min(4.0, base_delay * (2**attempt) + random.uniform(0.05, 0.2))  # noqa: S311
        await asyncio.sleep(delay)

    async def _fetch_paginated(
        self,
        client: httpx.AsyncClient,
        initial_url: str,
        *,
        params: dict[str, Any],
        max_pages: int,
        state: dict[str, int | None],
        label: str,
    ) -> tuple[list[dict[str, Any]], bool, bool, str | None]:
        items: list[dict[str, Any]] = []
        next_url: str | None = initial_url
        current_params: dict[str, Any] | None = params
        truncated = False

        for page in range(max_pages):
            if next_url is None:
                break
            response = await self._request(
                client,
                next_url,
                params=current_params,
                state=state,
            )
            current_params = None  # Link header already includes query parameters.

            if response.status_code == 204:
                return [], False, True, f"No {label} data returned by GitHub (empty repository)."
            if response.status_code == 409:
                return [], False, True, f"GitHub reported an empty repository for {label}."
            if response.status_code in {403, 404}:
                return (
                    [],
                    False,
                    False,
                    f"Unable to read {label} from GitHub (HTTP {response.status_code}).",
                )
            if response.status_code >= 400:
                return (
                    [],
                    False,
                    False,
                    f"GitHub returned HTTP {response.status_code} while fetching {label}.",
                )

            payload = _safe_json(response, label)
            if not isinstance(payload, list):
                return [], False, False, f"Unexpected {label} response format from GitHub."
            items.extend(row for row in payload if isinstance(row, dict))

            following = _parse_next_link(response.headers.get("link"))
            if following is None:
                next_url = None
                break
            if page == max_pages - 1:
                truncated = True
                next_url = None
            else:
                next_url = following

        return items, truncated, True, None

    async def fetch_repository_bundle(
        self,
        parsed_repo: ParsedGitHubRepository,
    ) -> GitHubRepositoryBundle:
        """Fetch repository metadata, community profile, stats, contributors, issues, and PRs."""
        owner = quote(parsed_repo.owner, safe="")
        name = quote(parsed_repo.name, safe="")
        repo_base = f"{GITHUB_API_BASE_URL}/repos/{owner}/{name}"

        state: dict[str, int | None] = {"api_calls": 0, "rate_limit_remaining": None}
        warnings: list[str] = []

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout_seconds),
            follow_redirects=False,
            transport=self._transport,
        ) as client:
            repo_resp = await self._request(client, repo_base, state=state)
            if repo_resp.status_code == 404:
                raise RepositoryNotFoundError(
                    f"Public repository '{parsed_repo.full_name}' was not found on GitHub "
                    "(it may be deleted, renamed, or private)."
                )
            if repo_resp.status_code == 403:
                raise GitHubUpstreamError(
                    f"Access to '{parsed_repo.full_name}' was denied by GitHub (HTTP 403)."
                )
            if repo_resp.status_code >= 400:
                raise GitHubUpstreamError(
                    f"GitHub returned HTTP {repo_resp.status_code} for repository metadata."
                )

            raw_repo = _safe_json(repo_resp, "repository metadata")
            if not isinstance(raw_repo, dict):
                raise GitHubUpstreamError("Unexpected repository metadata format from GitHub.")

            # Resolve canonical owner/name before follow-up calls to avoid extra rename redirects.
            preliminary_repo = normalize_repository(raw_repo)
            canonical_owner = quote(preliminary_repo.owner or parsed_repo.owner, safe="")
            canonical_name = quote(preliminary_repo.name or parsed_repo.name, safe="")
            canonical_base = f"{GITHUB_API_BASE_URL}/repos/{canonical_owner}/{canonical_name}"

            # Community profile (best effort; non-fatal if unavailable or 404 on forks/empty repos)
            community_profile: dict[str, Any] | None = None
            try:
                community_resp = await self._request(
                    client, f"{canonical_base}/community/profile", state=state
                )
                if community_resp.status_code == 200:
                    data = _safe_json(community_resp, "community profile")
                    if isinstance(data, dict):
                        community_profile = data
            except (GitHubTimeoutError, GitHubUpstreamError):
                warnings.append("Community profile files could not be retrieved from GitHub.")

            normalized_repo = normalize_repository(raw_repo, community_profile)

            is_empty_repo = normalized_repo.size_kb == 0 and normalized_repo.pushed_at_gh is None

            # 1) Commit activity (52 weekly buckets)
            weekly_commits_result: FetchResult[NormalizedWeeklyCommit]
            if is_empty_repo:
                weekly_commits_result = FetchResult(
                    items=[],
                    available=False,
                    note="Repository appears empty; commit activity is unavailable.",
                )
            else:
                try:
                    stats_resp = await self._request(
                        client,
                        f"{canonical_base}/stats/commit_activity",
                        retry_on_202=True,
                        state=state,
                    )
                    if stats_resp.status_code == 200:
                        raw_stats = _safe_json(stats_resp, "commit activity")
                        if isinstance(raw_stats, list):
                            weekly_commits_result = FetchResult(
                                items=normalize_weekly_commits(raw_stats),
                                available=True,
                            )
                        else:
                            weekly_commits_result = FetchResult(
                                items=[],
                                available=False,
                                note="Unexpected commit activity payload returned by GitHub.",
                            )
                    elif stats_resp.status_code == 202:
                        msg = (
                            "GitHub is still computing commit statistics (HTTP 202). "
                            "Retry shortly to include commit volume and consistency."
                        )
                        warnings.append(msg)
                        weekly_commits_result = FetchResult(items=[], available=False, note=msg)
                    elif stats_resp.status_code in {204, 409}:
                        weekly_commits_result = FetchResult(
                            items=[],
                            available=False,
                            note="No commit activity available (repository may be empty).",
                        )
                    else:
                        msg = (
                            f"Commit activity unavailable (GitHub HTTP {stats_resp.status_code})."
                        )
                        warnings.append(msg)
                        weekly_commits_result = FetchResult(items=[], available=False, note=msg)
                except (GitHubTimeoutError, GitHubUpstreamError):
                    msg = "Commit activity could not be fetched due to a transient GitHub error."
                    warnings.append(msg)
                    weekly_commits_result = FetchResult(items=[], available=False, note=msg)

            # 2) Contributors
            contributors_result: FetchResult[NormalizedContributor]
            if is_empty_repo:
                contributors_result = FetchResult(
                    items=[],
                    available=False,
                    note="Repository appears empty; no contributors available.",
                )
            else:
                try:
                    raw_contribs, contrib_trunc, contrib_ok, contrib_note = (
                        await self._fetch_paginated(
                            client,
                            f"{canonical_base}/contributors",
                            params={"per_page": 100, "anon": "false"},
                            max_pages=self._max_contributor_pages,
                            state=state,
                            label="contributors",
                        )
                    )
                    contributors_result = FetchResult(
                        items=normalize_contributors(raw_contribs),
                        truncated=contrib_trunc,
                        available=contrib_ok,
                        note=contrib_note,
                    )
                    if contrib_note:
                        warnings.append(contrib_note)
                    if contrib_trunc:
                        warnings.append(
                            f"Contributor sample capped at top {len(contributors_result.items)} "
                            "accounts to respect GitHub API rate limits."
                        )
                except (GitHubTimeoutError, GitHubUpstreamError):
                    msg = "Contributor data could not be fetched due to a transient GitHub error."
                    warnings.append(msg)
                    contributors_result = FetchResult(items=[], available=False, note=msg)

            # 3) Issues (excluding PRs)
            issues_result: FetchResult[NormalizedIssue]
            if not normalized_repo.has_issues:
                issues_result = FetchResult(
                    items=[],
                    available=False,
                    note="Issues are disabled on this repository.",
                )
            else:
                try:
                    raw_issues, issues_trunc, issues_ok, issues_note = await self._fetch_paginated(
                        client,
                        f"{canonical_base}/issues",
                        params={
                            "state": "all",
                            "sort": "updated",
                            "direction": "desc",
                            "per_page": 100,
                        },
                        max_pages=self._max_issue_pages,
                        state=state,
                        label="issues",
                    )
                    issues_result = FetchResult(
                        items=normalize_issues(raw_issues),
                        truncated=issues_trunc,
                        available=issues_ok,
                        note=issues_note,
                    )
                    pr_items_in_issues = len(raw_issues) - len(issues_result.items)
                    if issues_ok and issues_trunc and pr_items_in_issues > len(issues_result.items):
                        warnings.append(
                            f"GitHub's /issues response included {pr_items_in_issues} pull "
                            f"request(s) in the capped sample, leaving {len(issues_result.items)} "
                            "non-PR issue(s) for scoring."
                        )
                    if issues_note:
                        warnings.append(issues_note)
                except (GitHubTimeoutError, GitHubUpstreamError):
                    msg = "Issue data could not be fetched due to a transient GitHub error."
                    warnings.append(msg)
                    issues_result = FetchResult(items=[], available=False, note=msg)

            # 4) Pull Requests
            prs_result: FetchResult[NormalizedPullRequest]
            if is_empty_repo:
                prs_result = FetchResult(
                    items=[],
                    available=False,
                    note="Repository appears empty; no pull requests available.",
                )
            else:
                try:
                    raw_prs, prs_trunc, prs_ok, prs_note = await self._fetch_paginated(
                        client,
                        f"{canonical_base}/pulls",
                        params={
                            "state": "all",
                            "sort": "updated",
                            "direction": "desc",
                            "per_page": 100,
                        },
                        max_pages=self._max_pr_pages,
                        state=state,
                        label="pull requests",
                    )
                    prs_result = FetchResult(
                        items=normalize_pull_requests(raw_prs),
                        truncated=prs_trunc,
                        available=prs_ok,
                        note=prs_note,
                    )
                    if prs_note:
                        warnings.append(prs_note)
                except (GitHubTimeoutError, GitHubUpstreamError):
                    msg = "Pull request data could not be fetched due to a transient GitHub error."
                    warnings.append(msg)
                    prs_result = FetchResult(items=[], available=False, note=msg)

            # 5) Sampled PR first-review timestamps (bounded to protect API quota)
            remaining = state["rate_limit_remaining"]
            review_budget = self._max_pr_review_lookups
            if remaining is not None and remaining < 15:
                review_budget = 0
                warnings.append(
                    "Skipped PR review sampling to preserve remaining GitHub API quota."
                )

            if review_budget > 0 and prs_result.available and prs_result.items:
                # Prefer non-draft closed/merged PRs first to avoid biasing toward brand-new PRs.
                non_draft_prs = [pr for pr in prs_result.items if not pr.is_draft]
                candidates = sorted(
                    non_draft_prs,
                    key=lambda pr: (
                        0 if pr.merged_at is not None else 1 if pr.state == "closed" else 2
                    ),
                )[:review_budget]
                for pr in candidates:
                    try:
                        rev_resp = await self._request(
                            client,
                            f"{canonical_base}/pulls/{pr.number}/reviews",
                            params={"per_page": 30},
                            state=state,
                        )
                        if rev_resp.status_code == 200:
                            raw_reviews = _safe_json(rev_resp, "pull request reviews")
                            if isinstance(raw_reviews, list):
                                pr.first_review_at = extract_first_review_timestamp(
                                    raw_reviews,
                                    pr.author_login,
                                )
                    except GitHubRateLimitError:
                        warnings.append(
                            "Stopped PR review sampling early because GitHub rate limit was hit."
                        )
                        break
                    except (GitHubTimeoutError, GitHubUpstreamError):
                        continue

        logger.info(
            "Fetched GitHub repository bundle",
            extra={
                "repository": normalized_repo.owner + "/" + normalized_repo.name,
                "api_calls": state["api_calls"],
                "rate_limit_remaining": state["rate_limit_remaining"],
                "warnings_count": len(warnings),
            },
        )

        return GitHubRepositoryBundle(
            repository=normalized_repo,
            contributors=contributors_result,
            weekly_commits=weekly_commits_result,
            issues=issues_result,
            pull_requests=prs_result,
            warnings=warnings,
            api_calls=int(state["api_calls"] or 0),
            rate_limit_remaining=state["rate_limit_remaining"],
            fetched_at=datetime.now(UTC),
        )
