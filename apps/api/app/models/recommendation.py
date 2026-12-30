"""Recommendation ORM model."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.health_report import HealthReport

JsonType = JSON().with_variant(JSONB(), "postgresql")


class Recommendation(Base):
    """Evidence-backed deterministic recommendation attached to a health report."""

    __tablename__ = "recommendations"
    __table_args__ = (
        UniqueConstraint("report_id", "rule_id", name="uq_recommendations_report_rule"),
        Index("ix_recommendations_report_sort", "report_id", "sort_order"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[int] = mapped_column(
        ForeignKey("health_reports.id", ondelete="CASCADE"),
        nullable=False,
    )

    rule_id: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    dimension: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[dict[str, Any]] = mapped_column(JsonType, nullable=False, default=dict)
    suggested_action: Mapped[str] = mapped_column(Text, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    report: Mapped[HealthReport] = relationship(back_populates="recommendations")
