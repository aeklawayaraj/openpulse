"""Repository analysis and health reporting endpoints (thin route handlers)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.integrations.github.client import GitHubClient
from app.schemas.common import ApiErrorResponse
from app.schemas.health import HealthReportResponse, RecommendationsResponse
from app.schemas.repository import (
    ActivityResponse,
    AnalyzeRepositoryRequest,
    AnalyzeRepositoryResponse,
    ContributorsResponse,
    RepositoryListResponse,
    RepositoryOverviewResponse,
)
from app.services import analysis_service, repository_service

router = APIRouter(prefix="/repositories", tags=["repositories"])


def get_github_client(
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> GitHubClient:
    """Construct GitHubClient from settings (overridable in tests)."""
    return GitHubClient(
        token=settings.github_token_value,
        timeout_seconds=settings.github_timeout_seconds,
        max_retries=settings.github_max_retries,
        max_contributor_pages=settings.github_max_contributor_pages,
        max_issue_pages=settings.github_max_issue_pages,
        max_pr_pages=settings.github_max_pr_pages,
        max_pr_review_lookups=settings.github_max_pr_review_lookups,
    )


@router.get("", response_model=RepositoryListResponse)
def list_repositories(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),  # noqa: B008
) -> RepositoryListResponse:
    """List recently analyzed repositories."""
    return repository_service.list_analyzed_repositories(db, limit=limit)


@router.post(
    "/analyze",
    response_model=AnalyzeRepositoryResponse,
    status_code=status.HTTP_200_OK,
    responses={
        404: {"model": ApiErrorResponse},
        422: {"model": ApiErrorResponse},
        429: {"model": ApiErrorResponse},
        502: {"model": ApiErrorResponse},
        504: {"model": ApiErrorResponse},
    },
)
async def analyze_repository(
    payload: AnalyzeRepositoryRequest,
    db: Session = Depends(get_db),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
    github_client: GitHubClient = Depends(get_github_client),  # noqa: B008
) -> AnalyzeRepositoryResponse:
    """Validate a public GitHub repository URL, fetch telemetry, score, and persist."""
    return await analysis_service.analyze_repository(
        db,
        raw_url=payload.url,
        force_refresh=payload.force_refresh,
        settings=settings,
        github_client=github_client,
    )


@router.get(
    "/{owner}/{name}",
    response_model=RepositoryOverviewResponse,
    responses={404: {"model": ApiErrorResponse}, 422: {"model": ApiErrorResponse}},
)
def get_repository(
    owner: str,
    name: str,
    db: Session = Depends(get_db),  # noqa: B008
) -> RepositoryOverviewResponse:
    """Return metadata and latest health report summary for an analyzed repository."""
    return repository_service.get_repository_overview(db, owner, name)


@router.get(
    "/{owner}/{name}/health",
    response_model=HealthReportResponse,
    responses={404: {"model": ApiErrorResponse}, 422: {"model": ApiErrorResponse}},
)
def get_repository_health(
    owner: str,
    name: str,
    db: Session = Depends(get_db),  # noqa: B008
) -> HealthReportResponse:
    """Return detailed dimension scores, signal breakdown, and history trend."""
    return repository_service.get_repository_health(db, owner, name)


@router.get(
    "/{owner}/{name}/contributors",
    response_model=ContributorsResponse,
    responses={404: {"model": ApiErrorResponse}, 422: {"model": ApiErrorResponse}},
)
def get_repository_contributors(
    owner: str,
    name: str,
    db: Session = Depends(get_db),  # noqa: B008
) -> ContributorsResponse:
    """Return contributor counts, concentration indicators, and top contributors."""
    return repository_service.get_repository_contributors(db, owner, name)


@router.get(
    "/{owner}/{name}/activity",
    response_model=ActivityResponse,
    responses={404: {"model": ApiErrorResponse}, 422: {"model": ApiErrorResponse}},
)
def get_repository_activity(
    owner: str,
    name: str,
    db: Session = Depends(get_db),  # noqa: B008
) -> ActivityResponse:
    """Return commit cadence, issue summary, and pull request responsiveness summary."""
    return repository_service.get_repository_activity(db, owner, name)


@router.get(
    "/{owner}/{name}/recommendations",
    response_model=RecommendationsResponse,
    responses={404: {"model": ApiErrorResponse}, 422: {"model": ApiErrorResponse}},
)
def get_repository_recommendations(
    owner: str,
    name: str,
    db: Session = Depends(get_db),  # noqa: B008
) -> RecommendationsResponse:
    """Return deterministic, evidence-backed recommendations for the latest report."""
    return repository_service.get_repository_recommendations(db, owner, name)
