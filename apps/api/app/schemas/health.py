"""Health score, dimension breakdown, and recommendation Pydantic v2 schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

DimensionKey = Literal[
    "maintenance",
    "contributor_diversity",
    "issue_management",
    "pr_responsiveness",
]
DimensionStatus = Literal["available", "partial", "unavailable"]
RecommendationSeverity = Literal["critical", "high", "medium", "low", "info"]
RecommendationDimension = Literal[
    "maintenance",
    "contributor_diversity",
    "issue_management",
    "pr_responsiveness",
    "governance",
    "data_quality",
]


class SignalScoreSchema(BaseModel):
    key: str
    label: str
    score: float | None = None
    weight: float
    effective_weight: float | None = None
    raw_value: float | int | str | None = None
    unit: str | None = None
    sample_size: int | None = None
    status: DimensionStatus
    explanation: str


class DimensionBreakdownSchema(BaseModel):
    key: DimensionKey
    label: str
    score: float | None = None
    base_weight: float
    effective_weight: float | None = None
    status: DimensionStatus
    sample_size: int | None = None
    measurement_window_days: int
    explanation: str
    unavailable_reason: str | None = None
    signals: list[SignalScoreSchema]


class HealthHistoryPointSchema(BaseModel):
    report_id: int
    analyzed_at: datetime
    overall_score: float | None = None
    data_completeness_pct: int
    methodology_version: str


class HealthReportResponse(BaseModel):
    repository: str
    report_id: int
    methodology_version: str
    analysis_window_days: int
    analyzed_at: datetime
    cached: bool
    overall_score: float | None = None
    data_completeness_pct: int
    available_dimensions: int
    total_dimensions: int
    disclaimer: str
    dimensions: list[DimensionBreakdownSchema]
    warnings: list[str]
    github_api_calls: int
    rate_limit_remaining: int | None = None
    history: list[HealthHistoryPointSchema]


class RecommendationItemSchema(BaseModel):
    rule_id: str
    severity: RecommendationSeverity
    dimension: RecommendationDimension
    title: str
    summary: str
    evidence: dict[str, Any]
    suggested_action: str


class RecommendationsResponse(BaseModel):
    repository: str
    report_id: int
    analyzed_at: datetime
    methodology_version: str
    recommendations: list[RecommendationItemSchema]
