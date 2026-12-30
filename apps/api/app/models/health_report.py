"""HealthReport ORM model."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.activity import ActivitySnapshot
    from app.models.contributor import ContributorSnapshot
    from app.models.recommendation import Recommendation
    from app.models.repository import Repository

JsonType = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(UTC)


class HealthReport(Base):
    """Point-in-time heuristic repository health assessment."""

    __tablename__ = "health_reports"
    __table_args__ = (
        UniqueConstraint(
            "repository_id",
            "idempotency_key",
            name="uq_health_reports_repo_idempotency",
        ),
        Index("ix_health_reports_repo_analyzed_at", "repository_id", "analyzed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    repository_id: Mapped[int] = mapped_column(
        ForeignKey("repositories.id", ondelete="CASCADE"),
        nullable=False,
    )
    idempotency_key: Mapped[str] = mapped_column(String(64), nullable=False)

    methodology_version: Mapped[str] = mapped_column(String(32), nullable=False)
    analysis_window_days: Mapped[int] = mapped_column(Integer, nullable=False)
    analyzed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )

    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    data_completeness_pct: Mapped[int] = mapped_column(Integer, nullable=False)
    available_dimensions: Mapped[int] = mapped_column(Integer, nullable=False)
    total_dimensions: Mapped[int] = mapped_column(Integer, nullable=False, default=4)

    maintenance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    contributor_diversity_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    issue_management_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    pr_responsiveness_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    dimensions_json: Mapped[list[dict[str, Any]]] = mapped_column(JsonType, nullable=False)
    warnings_json: Mapped[list[str]] = mapped_column(JsonType, nullable=False, default=list)

    # Lightweight operational metadata (never stores secrets or raw tokens)
    github_api_calls: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rate_limit_remaining: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Contributor diversity rollups for quick API reads
    contributors_total_fetched: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    contributors_human_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    contributors_bot_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    contributors_truncated: Mapped[bool] = mapped_column(nullable=False, default=False)
    contributors_total_human_commits: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    top_contributor_share_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    bus_factor_50: Mapped[int | None] = mapped_column(Integer, nullable=True)
    effective_contributors: Mapped[float | None] = mapped_column(Float, nullable=True)
    hhi_index: Mapped[float | None] = mapped_column(Float, nullable=True)
    contributors_note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    repository: Mapped[Repository] = relationship(back_populates="health_reports")
    contributors: Mapped[list[ContributorSnapshot]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="ContributorSnapshot.rank.asc()",
    )
    activity: Mapped[ActivitySnapshot | None] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        uselist=False,
    )
    recommendations: Mapped[list[Recommendation]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="Recommendation.sort_order.asc()",
    )
