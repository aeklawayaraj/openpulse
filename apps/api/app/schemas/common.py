"""Shared API response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel


class ApiErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] | None = None


class ApiErrorResponse(BaseModel):
    error: ApiErrorDetail


class SystemHealthResponse(BaseModel):
    status: Literal["healthy", "degraded"]
    app: str
    version: str
    methodology_version: str
    database: Literal["connected", "unavailable"]
    github_auth_configured: bool
    timestamp: datetime
