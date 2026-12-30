"""Application configuration using Pydantic v2 Settings."""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment-backed configuration. Never stores secrets in DB or logs."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "OpenPulse API"
    app_version: str = "0.1.0"
    app_env: str = Field(default="development")
    log_level: str = Field(default="INFO")

    database_url: str = Field(
        default="postgresql+psycopg://openpulse:change_me_local_dev@localhost:5432/openpulse",
    )

    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        description="Comma-separated list of allowed CORS origins.",
    )

    github_token: SecretStr | None = Field(default=None)
    github_timeout_seconds: float = Field(default=15.0, ge=1.0, le=60.0)
    github_max_retries: int = Field(default=2, ge=0, le=5)
    github_max_contributor_pages: int = Field(default=2, ge=1, le=10)
    github_max_issue_pages: int = Field(default=2, ge=1, le=10)
    github_max_pr_pages: int = Field(default=2, ge=1, le=10)
    github_max_pr_review_lookups: int = Field(default=5, ge=0, le=30)

    analysis_cache_ttl_seconds: int = Field(default=600, ge=0, le=86400)
    analysis_window_days: int = Field(default=90, ge=30, le=365)

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: str) -> str:
        origins = [item.strip() for item in value.split(",") if item.strip()]
        if not origins:
            raise ValueError("CORS_ORIGINS must specify at least one origin.")
        return ",".join(origins)

    @model_validator(mode="after")
    def validate_production_security(self) -> Settings:
        if self.app_env.lower() == "production":
            origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
            if "*" in origins or "null" in origins:
                raise ValueError(
                    "Wildcard '*' and 'null' CORS origins are not permitted in production."
                )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def github_token_value(self) -> str | None:
        if self.github_token is None:
            return None
        raw = self.github_token.get_secret_value().strip()
        return raw if raw else None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
