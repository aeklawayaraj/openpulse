"""End-to-end FastAPI endpoint tests using real SQLite persistence + mocked GitHub client."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from app.core.config import Settings
from app.core.exceptions import GitHubRateLimitError, GitHubUpstreamError, RepositoryNotFoundError
from app.core.url_validator import ParsedGitHubRepository
from app.integrations.github.types import GitHubRepositoryBundle
from tests.conftest import make_healthy_bundle


class FakeGitHubClient:
    def __init__(
        self,
        bundle: GitHubRepositoryBundle | None = None,
        error: Exception | None = None,
    ):
        self.bundle = bundle
        self.error = error
        self.calls = 0

    async def fetch_repository_bundle(
        self,
        _parsed_repo: ParsedGitHubRepository,
    ) -> GitHubRepositoryBundle:
        self.calls += 1
        if self.error is not None:
            raise self.error
        assert self.bundle is not None
        return self.bundle


def test_health_endpoint(api_client_factory: Any, fixed_now: datetime) -> None:
    client = api_client_factory(FakeGitHubClient(make_healthy_bundle(fixed_now)))
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"
    assert body["methodology_version"] == "1.0.0"
    assert body["github_auth_configured"] is False


def test_analyze_and_read_full_repository_flow(api_client_factory: Any) -> None:
    fake = FakeGitHubClient(make_healthy_bundle(datetime.now(UTC)))
    client = api_client_factory(fake)

    # First analyze persists data
    resp = client.post(
        "/api/v1/repositories/analyze",
        json={"url": "https://github.com/acme/pulse-core"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["repository"]["full_name"] == "acme/pulse-core"
    assert data["health"]["cached"] is False
    assert data["health"]["overall_score"] is not None
    assert data["health"]["data_completeness_pct"] == 100
    assert fake.calls == 1

    # Immediate repeat analyze hits idempotency cache (0 extra GitHub calls)
    resp_cached = client.post(
        "/api/v1/repositories/analyze",
        json={"url": "https://github.com/acme/pulse-core/"},
    )
    assert resp_cached.status_code == 200
    assert resp_cached.json()["health"]["cached"] is True
    assert fake.calls == 1

    # force_refresh bypasses cache and appends a second report snapshot
    resp_refresh = client.post(
        "/api/v1/repositories/analyze",
        json={"url": "https://github.com/acme/pulse-core", "force_refresh": True},
    )
    assert resp_refresh.status_code == 200
    assert resp_refresh.json()["health"]["cached"] is False
    assert len(resp_refresh.json()["health"]["history"]) == 2
    assert fake.calls == 2

    # List endpoint
    list_resp = client.get("/api/v1/repositories")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # Individual read endpoints
    assert client.get("/api/v1/repositories/acme/pulse-core").status_code == 200
    health_resp = client.get("/api/v1/repositories/acme/pulse-core/health")
    assert health_resp.status_code == 200
    assert len(health_resp.json()["dimensions"]) == 4

    contrib_resp = client.get("/api/v1/repositories/acme/pulse-core/contributors")
    assert contrib_resp.status_code == 200
    assert contrib_resp.json()["human_contributors"] == 10
    assert contrib_resp.json()["bot_contributors"] == 1

    activity_resp = client.get("/api/v1/repositories/acme/pulse-core/activity")
    assert activity_resp.status_code == 200
    assert activity_resp.json()["commit_activity_available"] is True
    assert activity_resp.json()["issues"]["sample_size"] == 10
    assert activity_resp.json()["pull_requests"]["sample_size"] == 10

    recs_resp = client.get("/api/v1/repositories/acme/pulse-core/recommendations")
    assert recs_resp.status_code == 200
    assert isinstance(recs_resp.json()["recommendations"], list)


def test_api_error_mapping(api_client_factory: Any) -> None:
    # Invalid URL -> 422
    client = api_client_factory(FakeGitHubClient())
    bad = client.post("/api/v1/repositories/analyze", json={"url": "https://evil.com/a/b"})
    assert bad.status_code == 422
    assert bad.json()["error"]["code"] == "invalid_repository_url"

    # Unanalyzed repo GET -> 404
    missing = client.get("/api/v1/repositories/acme/unknown")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "repository_not_found"

    # GitHub 404 -> 404
    client_404 = api_client_factory(FakeGitHubClient(error=RepositoryNotFoundError("Not found")))
    nf = client_404.post("/api/v1/repositories/analyze", json={"url": "https://github.com/acme/nope"})
    assert nf.status_code == 404

    # GitHub 429 -> 429 + Retry-After header
    client_rl = api_client_factory(
        FakeGitHubClient(
            error=GitHubRateLimitError("Rate limited", details={"retry_after_seconds": 60})
        )
    )
    rl = client_rl.post("/api/v1/repositories/analyze", json={"url": "https://github.com/acme/demo"})
    assert rl.status_code == 429
    assert rl.headers.get("retry-after") == "60"

    # GitHub 502 -> 502
    client_up = api_client_factory(FakeGitHubClient(error=GitHubUpstreamError("Outage")))
    up = client_up.post("/api/v1/repositories/analyze", json={"url": "https://github.com/acme/demo"})
    assert up.status_code == 502


def test_security_headers_and_production_cors_validation(api_client_factory: Any) -> None:
    client = api_client_factory(FakeGitHubClient())
    resp = client.get("/api/v1/health")
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("cache-control") == "no-store"

    with pytest.raises(ValueError, match="Wildcard"):
        Settings(app_env="production", cors_origins="*")
    with pytest.raises(ValueError, match="null"):
        Settings(app_env="production", cors_origins="null")


def test_renamed_repo_preserves_history_and_truncates_notes(api_client_factory: Any) -> None:
    first_bundle = make_healthy_bundle(datetime.now(UTC))
    first_bundle.repository.github_id = 999001
    first_bundle.weekly_commits.note = "x" * 700
    fake_first = FakeGitHubClient(first_bundle)
    client = api_client_factory(fake_first)

    r1 = client.post(
        "/api/v1/repositories/analyze",
        json={"url": "https://github.com/acme/pulse-core"},
    )
    assert r1.status_code == 200
    assert len(r1.json()["activity"]["commit_activity_note"]) == 500

    renamed_bundle = make_healthy_bundle(datetime.now(UTC))
    renamed_bundle.repository.github_id = 999001
    renamed_bundle.repository.owner = "acme-org"
    renamed_bundle.repository.name = "pulse-v2"
    renamed_bundle.repository.html_url = "https://github.com/acme-org/pulse-v2"
    client_renamed = api_client_factory(FakeGitHubClient(renamed_bundle))

    r2 = client_renamed.post(
        "/api/v1/repositories/analyze",
        json={"url": "https://github.com/acme-org/pulse-v2", "force_refresh": True},
    )
    assert r2.status_code == 200
    assert r2.json()["repository"]["full_name"] == "acme-org/pulse-v2"
    assert len(r2.json()["health"]["history"]) == 2
    assert client_renamed.get("/api/v1/repositories").json()["total"] == 1
