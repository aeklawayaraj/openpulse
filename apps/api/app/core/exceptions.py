"""Application domain exceptions mapped cleanly to HTTP responses."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base error with safe public error code and HTTP status."""

    status_code: int = 500
    error_code: str = "internal_error"

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        self.details = details


class InvalidRepositoryURLError(AppError):
    status_code = 422
    error_code = "invalid_repository_url"


class RepositoryNotFoundError(AppError):
    status_code = 404
    error_code = "repository_not_found"


class GitHubRateLimitError(AppError):
    status_code = 429
    error_code = "github_rate_limited"


class GitHubTimeoutError(AppError):
    status_code = 504
    error_code = "github_timeout"


class GitHubUpstreamError(AppError):
    status_code = 502
    error_code = "github_upstream_error"


class DatabaseUnavailableError(AppError):
    status_code = 503
    error_code = "database_unavailable"
