"""Shared pytest fixtures for OpenPulse API tests (no live GitHub calls)."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from app.core.config import Settings, get_settings
from app.db.session import create_db_engine, get_db
from app.integrations.github.types import (
    FetchResult,
    GitHubRepositoryBundle,
    NormalizedContributor,
    NormalizedIssue,
    NormalizedPullRequest,
    NormalizedRepository,
    NormalizedWeeklyCommit,
)
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

API_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture()
def migrated_engine(tmp_path: Path) -> Generator[Engine, None, None]:
    db_file = tmp_path / "test_openpulse.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    alembic_cfg = Config(str(API_ROOT / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(API_ROOT / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    alembic_cfg.cmd_opts = type("Opts", (), {"x": [f"sqlalchemy_url={db_url}"]})()
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(db_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def db_session(migrated_engine: Engine) -> Generator[Session, None, None]:
    factory = sessionmaker(
        bind=migrated_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        class_=Session,
    )
    session = factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def test_settings() -> Settings:
    return Settings(
        app_env="test",
        database_url="sqlite:///:memory:",
        cors_origins="http://localhost:3000",
        github_token=None,
        analysis_cache_ttl_seconds=600,
        analysis_window_days=90,
    )


@pytest.fixture()
def fixed_now() -> datetime:
    return datetime(2026, 6, 15, 12, 0, 0, tzinfo=UTC)


def make_healthy_bundle(now: datetime) -> GitHubRepositoryBundle:
    repo = NormalizedRepository(
        github_id=123456,
        owner="acme",
        name="pulse-core",
        html_url="https://github.com/acme/pulse-core",
        description="High-signal open-source telemetry toolkit.",
        primary_language="Python",
        topics=["observability", "python"],
        license_spdx="Apache-2.0",
        default_branch="main",
        stars_count=4200,
        forks_count=310,
        watchers_count=90,
        open_issues_count=18,
        size_kb=2048,
        is_archived=False,
        is_fork=False,
        has_issues=True,
        created_at_gh=now - timedelta(days=900),
        pushed_at_gh=now - timedelta(days=2),
        updated_at_gh=now - timedelta(days=1),
        community_health_pct=100,
        has_readme=True,
        has_contributing=True,
        has_code_of_conduct=True,
        has_issue_template=True,
        has_pr_template=True,
    )
    contributors = [
        NormalizedContributor(login=f"dev{i}", contributions=20 - i, is_bot=False, avatar_url=None)
        for i in range(10)
    ] + [
        NormalizedContributor(
            login="dependabot[bot]", contributions=40, is_bot=True, avatar_url=None
        )
    ]
    weekly_commits = [
        NormalizedWeeklyCommit(
            week_start=(now - timedelta(weeks=52 - i)).strftime("%Y-%m-%d"),
            total=6,
        )
        for i in range(52)
    ]
    issues = [
        NormalizedIssue(
            number=i,
            state="closed" if i <= 8 else "open",
            created_at=now - timedelta(days=20 + i),
            updated_at=now - timedelta(days=5),
            closed_at=(now - timedelta(days=18 + i)) if i <= 8 else None,
        )
        for i in range(1, 11)
    ]
    prs = [
        NormalizedPullRequest(
            number=i,
            state="closed" if i <= 8 else "open",
            is_draft=False,
            author_login=f"ext{i}",
            created_at=now - timedelta(days=10 + i),
            updated_at=now - timedelta(days=3),
            closed_at=(now - timedelta(days=10 + i) + timedelta(hours=10)) if i <= 8 else None,
            merged_at=(now - timedelta(days=10 + i) + timedelta(hours=10)) if i <= 7 else None,
            first_review_at=(now - timedelta(days=10 + i) + timedelta(hours=4)) if i <= 5 else None,
        )
        for i in range(1, 11)
    ]
    return GitHubRepositoryBundle(
        repository=repo,
        contributors=FetchResult(items=contributors, truncated=False, available=True),
        weekly_commits=FetchResult(items=weekly_commits, truncated=False, available=True),
        issues=FetchResult(items=issues, truncated=False, available=True),
        pull_requests=FetchResult(items=prs, truncated=False, available=True),
        warnings=[],
        api_calls=7,
        rate_limit_remaining=53,
        fetched_at=now,
    )


@pytest.fixture()
def api_client_factory(
    db_session: Session,
    test_settings: Settings,
) -> Generator[Any, None, None]:
    def _build(fake_github_client: Any) -> TestClient:
        from app.api.v1.repositories import get_github_client

        app = create_app()
        app.dependency_overrides[get_db] = lambda: db_session
        app.dependency_overrides[get_settings] = lambda: test_settings
        app.dependency_overrides[get_github_client] = lambda: fake_github_client
        return TestClient(app)

    yield _build
