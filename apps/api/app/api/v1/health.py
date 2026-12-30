"""System health endpoint."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import check_database_connectivity, get_db
from app.metrics.constants import METHODOLOGY_VERSION
from app.schemas.common import SystemHealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=SystemHealthResponse)
def get_health(
    response: Response,
    db: Session = Depends(get_db),  # noqa: B008
    settings: Settings = Depends(get_settings),  # noqa: B008
) -> SystemHealthResponse:
    """Report service and database readiness without leaking sensitive details."""
    db_ok = check_database_connectivity(db)
    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return SystemHealthResponse(
        status="healthy" if db_ok else "degraded",
        app=settings.app_name,
        version=settings.app_version,
        methodology_version=METHODOLOGY_VERSION,
        database="connected" if db_ok else "unavailable",
        github_auth_configured=settings.github_token_value is not None,
        timestamp=datetime.now(UTC),
    )
