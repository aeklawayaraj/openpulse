"""Repository ORM model."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.health_report import HealthReport

JsonType = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Repository(Base):
    """Tracked public GitHub repository metadata."""

    __tablename__ = "repositories"
    __table_args__ = (
        UniqueConstraint("owner_lower", "name_lower", name="uq_repositories_owner_name_lower"),
        Index("ix_repositories_last_analyzed_at", "last_analyzed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    github_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True, unique=True)

    owner: Mapped[str] = mapped_column(String(39), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    owner_lower: Mapped[str] = mapped_column(String(39), nullable=False)
    name_lower: Mapped[str] = mapped_column(String(100), nullable=False)

    html_url: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    primary_language: Mapped[str | None] = mapped_column(String(64), nullable=True)
    topics: Mapped[list[Any]] = mapped_column(JsonType, nullable=False, default=list)
    license_spdx: Mapped[str | None] = mapped_column(String(64), nullable=True)
    default_branch: Mapped[str | None] = mapped_column(String(128), nullable=True)

    stars_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    forks_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    watchers_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    open_issues_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    size_kb: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_fork: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_issues: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    created_at_gh: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    pushed_at_gh: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at_gh: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Community profile booleans (nullable when GitHub community endpoint unavailable)
    community_health_pct: Mapped[int | None] = mapped_column(Integer, nullable=True)
    has_readme: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    has_contributing: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    has_code_of_conduct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    has_issue_template: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    has_pr_template: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utcnow, onupdate=_utcnow
    )
    last_analyzed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    health_reports: Mapped[list[HealthReport]] = relationship(
        back_populates="repository",
        cascade="all, delete-orphan",
        order_by="HealthReport.analyzed_at.desc()",
    )
