"""Contributor snapshot ORM model (stores minimal public non-PII fields)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Float, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.health_report import HealthReport


class ContributorSnapshot(Base):
    """Minimal public contributor aggregate for a single health report."""

    __tablename__ = "contributor_snapshots"
    __table_args__ = (
        UniqueConstraint("report_id", "login", name="uq_contributor_snapshots_report_login"),
        Index("ix_contributor_snapshots_report_rank", "report_id", "rank"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("health_reports.id", ondelete="CASCADE"),
        nullable=False,
    )

    login: Mapped[str] = mapped_column(String(100), nullable=False)
    contributions: Mapped[int] = mapped_column(Integer, nullable=False)
    is_bot: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    share_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avatar_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    report: Mapped[HealthReport] = relationship(back_populates="contributors")
