"""Activity snapshot ORM model."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.health_report import HealthReport

JsonType = JSON().with_variant(JSONB(), "postgresql")


class ActivitySnapshot(Base):
    """Aggregated commit, issue, and pull request metrics for a report."""

    __tablename__ = "activity_snapshots"
    __table_args__ = (
        UniqueConstraint("report_id", name="uq_activity_snapshots_report_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("health_reports.id", ondelete="CASCADE"),
        nullable=False,
    )

    commit_activity_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    commit_activity_note: Mapped[str | None] = mapped_column(String(500), nullable=True)
    total_commits_12w: Mapped[int | None] = mapped_column(Integer, nullable=True)
    active_weeks_12w: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_commits_52w: Mapped[int | None] = mapped_column(Integer, nullable=True)

    weekly_commits_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JsonType, nullable=False, default=list
    )
    issue_summary_json: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False)
    pr_summary_json: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False)

    report: Mapped[HealthReport] = relationship(back_populates="activity")
