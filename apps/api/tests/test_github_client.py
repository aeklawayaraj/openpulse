"""Tests for GitHub REST API client (mocked transport, zero live calls)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

import httpx
import pytest
from app.core.exceptions import (
    GitHubRateLimitError,
    GitHubTimeoutError,
    GitHubUpstreamError,
    RepositoryNotFoundError,
)
from app.core.logging import JsonLogFormatter
from app.core.url_validator import parse_github_repo_url
from app.integrations.github.client import (
    GitHubClient,
    _parse_next_link,
    _parse_retry_after_seconds,
)
from app.integrations.github.normalizer import extract_first_review_timestamp


def _repo_json(owner: str = "acme", name: str = "demo", **overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "id": 42,
        "name": name,
        "owner": {"login": owner},
        "html_url": f"https://github.com/{owner}/{name}",
        "description": "Demo repo",
        "language": "Python",
        "topics": ["cli"],
        "license": {"spdx_id": "MIT"},
        "default_branch": "main",
        "stargazers_count": 100,
        "forks_count": 10,
        "subscribers_count": 5,
        "open_issues_count": 3,
        "size": 500,
        "archived": False,
        "fork": False,
        "has_issues": True,
        "created_at": "2024-01-01T00:00:00Z",
        "pushed_at": "2026-06-10T00:00:00Z",
        "updated_at": "2026-06-10T00:00:00Z",
    }
    base.update(overrides)
    return base


@pytest.mark.asyncio
async def test_fetches_bundle_with_pagination_and_pr_filtering() -> None:
    now_ts = int(datetime(2026, 6, 1, tzinfo=UTC).timestamp())
    requests_seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests_seen.append(str(request.url))
        path = request.url.path
        headers = {"X-RateLimit-Remaining": "49"}

        if path == "/repos/acme/demo":
            return httpx.Response(200, json=_repo_json(), headers=headers)
        if path == "/repos/acme/demo/community/profile":
            return httpx.Response(
                200,
                json={"health_percentage": 85, "files": {"readme": {}, "contributing": {}}},
                headers=headers,
            )
        if path == "/repos/acme/demo/stats/commit_activity":
            return httpx.Response(200, json=[{"week": now_ts, "total": 12}], headers=headers)
        if path == "/repos/acme/demo/contributors":
            page = request.url.params.get("page")
            if page == "2":
                return httpx.Response(
                    200,
                    json=[{"login": "bob", "contributions": 5, "type": "User"}],
                    headers=headers,
                )
            headers["Link"] = (
                "<https://api.github.com/repos/acme/demo/contributors"
                '?per_page=100&anon=false&page=2>; rel="next"'
            )
            return httpx.Response(
                200,
                json=[{"login": "alice", "contributions": 20, "type": "User"}],
                headers=headers,
            )
        if path == "/repos/acme/demo/issues":
            return httpx.Response(
                200,
                json=[
                    {
                        "number": 1,
                        "state": "closed",
                        "created_at": "2026-06-01T00:00:00Z",
                        "updated_at": "2026-06-02T00:00:00Z",
                        "closed_at": "2026-06-02T00:00:00Z",
                    },
                    {
                        "number": 2,
                        "state": "open",
                        "pull_request": {"url": "https://api.github.com/repos/acme/demo/pulls/2"},
                        "created_at": "2026-06-03T00:00:00Z",
                        "updated_at": "2026-06-04T00:00:00Z",
                    },
                ],
                headers=headers,
            )
        if path == "/repos/acme/demo/pulls":
            return httpx.Response(
                200,
                json=[
                    {
                        "number": 2,
                        "state": "closed",
                        "draft": False,
                        "user": {"login": "contributor1"},
                        "created_at": "2026-06-01T00:00:00Z",
                        "updated_at": "2026-06-02T00:00:00Z",
                        "closed_at": "2026-06-02T00:00:00Z",
                        "merged_at": "2026-06-02T00:00:00Z",
                    }
                ],
                headers=headers,
            )
        if path == "/repos/acme/demo/pulls/2/reviews":
            return httpx.Response(
                200,
                json=[
                    {
                        "user": {"login": "contributor1"},
                        "state": "COMMENTED",
                        "submitted_at": "2026-06-01T01:00:00Z",
                    },
                    {
                        "user": {"login": "maintainer"},
                        "state": "APPROVED",
                        "submitted_at": "2026-06-01T05:00:00Z",
                    },
                ],
                headers=headers,
            )
        return httpx.Response(404, json={"message": "Not Found"})

    client = GitHubClient(
        max_contributor_pages=2,
        max_retries=0,
        transport=httpx.MockTransport(handler),
    )
    bundle = await client.fetch_repository_bundle(parse_github_repo_url("https://github.com/acme/demo"))

    assert [c.login for c in bundle.contributors.items] == ["alice", "bob"]
    assert len(bundle.issues.items) == 1  # PR #2 filtered out
    assert bundle.pull_requests.items[0].first_review_at == datetime(2026, 6, 1, 5, 0, tzinfo=UTC)
    assert bundle.repository.has_contributing is True
    assert bundle.repository.has_code_of_conduct is False
    assert all(url.startswith("https://api.github.com/") for url in requests_seen)


@pytest.mark.asyncio
async def test_handles_404_not_found() -> None:
    transport = httpx.MockTransport(lambda _req: httpx.Response(404, json={"message": "Not Found"}))
    client = GitHubClient(max_retries=0, transport=transport)
    with pytest.raises(RepositoryNotFoundError):
        await client.fetch_repository_bundle(parse_github_repo_url("https://github.com/acme/missing"))


@pytest.mark.asyncio
async def test_handles_403_and_429_rate_limit() -> None:
    def rl_403(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            headers={"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1893456000"},
            json={"message": "API rate limit exceeded"},
        )

    client_403 = GitHubClient(max_retries=0, transport=httpx.MockTransport(rl_403))
    with pytest.raises(GitHubRateLimitError):
        await client_403.fetch_repository_bundle(parse_github_repo_url("https://github.com/acme/demo"))

    def rl_429(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            headers={"Retry-After": "120"},
            json={"message": "Too Many Requests"},
        )

    client_429 = GitHubClient(max_retries=0, transport=httpx.MockTransport(rl_429))
    with pytest.raises(GitHubRateLimitError) as exc_info:
        await client_429.fetch_repository_bundle(parse_github_repo_url("https://github.com/acme/demo"))
    assert exc_info.value.details == {"retry_after_seconds": 120}


@pytest.mark.asyncio
async def test_retries_transient_503_then_succeeds() -> None:
    calls = {"repo": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/repos/acme/demo":
            calls["repo"] += 1
            if calls["repo"] == 1:
                return httpx.Response(503, json={"message": "Service Unavailable"})
            return httpx.Response(200, json=_repo_json())
        if request.url.path.endswith("/stats/commit_activity"):
            return httpx.Response(202, json={})
        return httpx.Response(204)

    client = GitHubClient(
        max_retries=1,
        max_pr_review_lookups=0,
        transport=httpx.MockTransport(handler),
    )
    bundle = await client.fetch_repository_bundle(
        parse_github_repo_url("https://github.com/acme/demo")
    )
    assert calls["repo"] == 2
    assert bundle.weekly_commits.available is False
    assert any("202" in w for w in bundle.warnings)


@pytest.mark.asyncio
async def test_handles_timeout_and_external_redirect_block() -> None:
    def timeout_handler(_req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    client_timeout = GitHubClient(max_retries=0, transport=httpx.MockTransport(timeout_handler))
    with pytest.raises(GitHubTimeoutError):
        await client_timeout.fetch_repository_bundle(parse_github_repo_url("https://github.com/acme/demo"))

    def evil_redirect(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(301, headers={"Location": "https://evil.example.com/steal"})

    client_redir = GitHubClient(max_retries=0, transport=httpx.MockTransport(evil_redirect))
    with pytest.raises(GitHubUpstreamError):
        await client_redir.fetch_repository_bundle(parse_github_repo_url("https://github.com/acme/demo"))


def test_parse_next_link_blocks_non_github_host() -> None:
    assert _parse_next_link('<https://evil.example.com/page=2>; rel="next"') is None
    assert _parse_next_link('<http://api.github.com/page=2>; rel="next"') is None
    assert (
        _parse_next_link('<https://api.github.com/repos/a/b/issues?page=2>; rel="next"')
        == "https://api.github.com/repos/a/b/issues?page=2"
    )


def test_json_log_formatter_redacts_secrets() -> None:
    formatter = JsonLogFormatter()
    record = logging.LogRecord(
        name="openpulse.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Header leak Bearer ghp_1234567890abcdefghij1234567890",
        args=(),
        exc_info=None,
    )
    record.authorization = "Bearer secret-token"
    record.github_token = "ghp_1234567890abcdefghij1234567890"
    rendered = formatter.format(record)
    assert "secret-token" not in rendered
    assert "ghp_1234567890abcdefghij1234567890" not in rendered
    assert "[REDACTED]" in rendered

    db_record = logging.LogRecord(
        name="openpulse.test",
        level=logging.ERROR,
        pathname=__file__,
        lineno=2,
        msg="Failed connecting to postgresql+psycopg://admin:supersecret@db.local:5432/openpulse",
        args=(),
        exc_info=None,
    )
    db_record.database_url = "postgresql+psycopg://admin:supersecret@db.local:5432/openpulse"
    db_rendered = formatter.format(db_record)
    assert "supersecret" not in db_rendered
    assert "[REDACTED]" in db_rendered


def test_bot_reviews_excluded_from_first_review_timestamp() -> None:
    reviews = [
        {
            "user": {"login": "coderabbitai[bot]", "type": "Bot"},
            "state": "COMMENTED",
            "submitted_at": "2026-06-01T00:01:00Z",
        },
        {
            "user": {"login": "auto-reviewer", "type": "Bot"},
            "state": "APPROVED",
            "submitted_at": "2026-06-01T00:02:00Z",
        },
        {
            "user": {"login": "alice", "type": "User"},
            "state": "APPROVED",
            "submitted_at": "2026-06-01T04:00:00Z",
        },
    ]
    assert extract_first_review_timestamp(reviews, "author") == datetime(
        2026, 6, 1, 4, 0, tzinfo=UTC
    )


def test_parse_next_link_rfc8288_variants_and_retry_after_http_date() -> None:
    assert (
        _parse_next_link(
            '<https://api.github.com/repos/a/b/issues?page=2>; title="next page"; rel="next"'
        )
        == "https://api.github.com/repos/a/b/issues?page=2"
    )
    assert (
        _parse_next_link("<https://api.github.com/repos/a/b/issues?page=3>; rel=next")
        == "https://api.github.com/repos/a/b/issues?page=3"
    )
    assert (
        _parse_retry_after_seconds(httpx.Headers({"Retry-After": "45"})) == 45
    )
    assert (
        _parse_retry_after_seconds(
            httpx.Headers({"Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"})
        )
        == 0
    )


@pytest.mark.asyncio
async def test_malformed_json_maps_to_upstream_error() -> None:
    def bad_json(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>Bad Gateway proxy page</html>")

    client = GitHubClient(max_retries=0, transport=httpx.MockTransport(bad_json))
    with pytest.raises(GitHubUpstreamError):
        await client.fetch_repository_bundle(parse_github_repo_url("https://github.com/acme/demo"))


@pytest.mark.asyncio
async def test_pr_crowding_warning_and_review_prioritization() -> None:
    requested_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        requested_paths.append(path)
        if path == "/repos/old/name":
            return httpx.Response(200, json=_repo_json(owner="neworg", name="newname"))
        if path == "/repos/neworg/newname/community/profile":
            return httpx.Response(200, json={"health_percentage": 100, "files": {}})
        if path == "/repos/neworg/newname/issues":
            return httpx.Response(
                200,
                headers={
                    "Link": (
                        "<https://api.github.com/repos/neworg/newname/issues"
                        '?page=2>; rel="next"'
                    )
                },
                json=[
                    {"number": 1, "state": "open", "pull_request": {}},
                    {"number": 2, "state": "open", "pull_request": {}},
                    {"number": 3, "state": "open"},
                ],
            )
        if path == "/repos/neworg/newname/pulls":
            return httpx.Response(
                200,
                json=[
                    {
                        "number": 10,
                        "state": "open",
                        "draft": False,
                        "user": {"login": "dev"},
                    },
                    {
                        "number": 11,
                        "state": "closed",
                        "draft": False,
                        "merged_at": "2026-06-05T00:00:00Z",
                        "user": {"login": "dev"},
                    },
                ],
            )
        if path == "/repos/neworg/newname/pulls/11/reviews":
            return httpx.Response(200, json=[])
        return httpx.Response(204)

    client = GitHubClient(
        max_retries=0,
        max_issue_pages=1,
        max_pr_review_lookups=1,
        transport=httpx.MockTransport(handler),
    )
    bundle = await client.fetch_repository_bundle(parse_github_repo_url("https://github.com/old/name"))
    assert "/repos/neworg/newname/community/profile" in requested_paths
    assert "/repos/neworg/newname/pulls/11/reviews" in requested_paths
    assert "/repos/neworg/newname/pulls/10/reviews" not in requested_paths
    assert any("pull request(s)" in w for w in bundle.warnings)
