"""Deterministic, explainable OpenPulse health scoring engine (v1.0.0).

Formula:
    H = 0.30 * M + 0.25 * C + 0.25 * I + 0.20 * P

When any dimension cannot be reliably calculated due to missing or insufficient
data, it is marked 'unavailable' (never treated as 0) and weights are
renormalized across the remaining available dimensions.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from app.integrations.github.types import (
    GitHubRepositoryBundle,
    NormalizedContributor,
    NormalizedIssue,
    NormalizedPullRequest,
)
from app.metrics.constants import (
    COMMIT_ACTIVITY_WEEKS,
    DIMENSION_LABELS,
    DIMENSION_WEIGHTS,
    ISSUE_STALE_DAYS,
    METHODOLOGY_VERSION,
    MIN_CLOSED_FOR_MEDIAN,
    MIN_ISSUE_SAMPLE,
    MIN_PR_SAMPLE,
    MIN_REVIEWS_FOR_MEDIAN,
    PR_STALE_DAYS,
)


def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, value))


def _piecewise_linear(value: float, points: list[tuple[float, float]]) -> float:
    """Linearly interpolate a value against sorted (x, y) control points."""
    if value <= points[0][0]:
        return _clamp(points[0][1])
    if value >= points[-1][0]:
        return _clamp(points[-1][1])
    for idx in range(len(points) - 1):
        x0, y0 = points[idx]
        x1, y1 = points[idx + 1]
        if x0 <= value <= x1:
            if x1 == x0:
                return _clamp(y1)
            ratio = (value - x0) / (x1 - x0)
            return _clamp(y0 + ratio * (y1 - y0))
    return _clamp(points[-1][1])


def _round1(value: float | None) -> float | None:
    return round(value, 1) if value is not None else None


@dataclass(slots=True)
class SignalResult:
    key: str
    label: str
    score: float | None
    weight: float
    effective_weight: float | None
    raw_value: float | int | str | None
    unit: str | None
    sample_size: int | None
    status: str  # "available" | "partial" | "unavailable"
    explanation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "score": _round1(self.score),
            "weight": self.weight,
            "effective_weight": round(self.effective_weight, 4)
            if self.effective_weight is not None
            else None,
            "raw_value": self.raw_value,
            "unit": self.unit,
            "sample_size": self.sample_size,
            "status": self.status,
            "explanation": self.explanation,
        }


@dataclass(slots=True)
class DimensionResult:
    key: str
    label: str
    score: float | None
    base_weight: float
    effective_weight: float | None
    status: str  # "available" | "partial" | "unavailable"
    sample_size: int | None
    measurement_window_days: int
    explanation: str
    unavailable_reason: str | None
    signals: list[SignalResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "score": _round1(self.score),
            "base_weight": self.base_weight,
            "effective_weight": round(self.effective_weight, 4)
            if self.effective_weight is not None
            else None,
            "status": self.status,
            "sample_size": self.sample_size,
            "measurement_window_days": self.measurement_window_days,
            "explanation": self.explanation,
            "unavailable_reason": self.unavailable_reason,
            "signals": [sig.to_dict() for sig in self.signals],
        }


@dataclass(slots=True)
class ContributorMetrics:
    total_fetched: int
    human_contributors: int
    bot_contributors: int
    truncated: bool
    total_human_contributions: int
    top_contributor_share_pct: float | None
    bus_factor_50: int | None
    effective_contributors: float | None
    hhi_index: float | None
    ranked_contributors: list[tuple[NormalizedContributor, int, float]]
    note: str | None


@dataclass(slots=True)
class ActivityMetrics:
    commit_activity_available: bool
    commit_activity_note: str | None
    total_commits_12w: int | None
    active_weeks_12w: int | None
    total_commits_52w: int | None
    weekly_commits: list[dict[str, Any]]
    issue_summary: dict[str, Any]
    pr_summary: dict[str, Any]


@dataclass(slots=True)
class HealthScoreResult:
    methodology_version: str
    analysis_window_days: int
    analyzed_at: datetime
    overall_score: float | None
    data_completeness_pct: int
    available_dimensions: int
    total_dimensions: int
    dimensions: list[DimensionResult]
    contributor_metrics: ContributorMetrics
    activity_metrics: ActivityMetrics
    warnings: list[str]


def _combine_signals(signals: list[SignalResult]) -> tuple[float | None, str]:
    """Renormalize weights across available signals and return (score, status)."""
    available = [sig for sig in signals if sig.score is not None]
    if not available:
        for sig in signals:
            sig.effective_weight = None
        return None, "unavailable"

    total_weight = sum(sig.weight for sig in available)
    if total_weight <= 0:
        return None, "unavailable"

    weighted_sum = 0.0
    for sig in signals:
        if sig.score is not None:
            eff = sig.weight / total_weight
            sig.effective_weight = eff
            weighted_sum += eff * sig.score
        else:
            sig.effective_weight = None

    status = "available" if len(available) == len(signals) else "partial"
    return round(weighted_sum, 1), status


def _score_maintenance(
    bundle: GitHubRepositoryBundle,
    *,
    now: datetime,
    window_days: int,
) -> tuple[DimensionResult, dict[str, Any]]:
    repo = bundle.repository
    signals: list[SignalResult] = []

    # Signal 1: Push recency
    if repo.pushed_at_gh is not None:
        days_since_push = max(0.0, (now - repo.pushed_at_gh).total_seconds() / 86400.0)
        recency_score = _piecewise_linear(
            days_since_push,
            [
                (0.0, 100.0),
                (7.0, 100.0),
                (30.0, 80.0),
                (90.0, 50.0),
                (180.0, 20.0),
                (365.0, 5.0),
                (730.0, 0.0),
            ],
        )
        signals.append(
            SignalResult(
                key="push_recency",
                label="Push recency",
                score=recency_score,
                weight=0.35,
                effective_weight=None,
                raw_value=round(days_since_push, 1),
                unit="days",
                sample_size=1,
                status="available",
                explanation=f"Last repository push was {days_since_push:.1f} days ago.",
            )
        )
    else:
        signals.append(
            SignalResult(
                key="push_recency",
                label="Push recency",
                score=None,
                weight=0.35,
                effective_weight=None,
                raw_value=None,
                unit="days",
                sample_size=0,
                status="unavailable",
                explanation="GitHub did not report a last push timestamp.",
            )
        )

    # Signals 2 & 3: Commit volume and weekly consistency (last 12 weeks)
    commit_stats = bundle.weekly_commits
    recent_weeks = commit_stats.items[-COMMIT_ACTIVITY_WEEKS:] if commit_stats.available else []
    total_commits_12w: int | None = None
    active_weeks_12w: int | None = None
    total_commits_52w: int | None = None

    if commit_stats.available and commit_stats.items:
        total_commits_12w = sum(w.total for w in recent_weeks)
        active_weeks_12w = sum(1 for w in recent_weeks if w.total > 0)
        total_commits_52w = sum(w.total for w in commit_stats.items)
        week_count = len(recent_weeks)

        volume_score = _piecewise_linear(
            float(total_commits_12w),
            [
                (0.0, 0.0),
                (1.0, 10.0),
                (4.0, 30.0),
                (12.0, 55.0),
                (24.0, 75.0),
                (60.0, 100.0),
            ],
        )
        consistency_score = _clamp((active_weeks_12w / max(1, week_count)) * 100.0)

        signals.append(
            SignalResult(
                key="commit_volume_12w",
                label="Commit volume (12w)",
                score=volume_score,
                weight=0.35,
                effective_weight=None,
                raw_value=total_commits_12w,
                unit="commits",
                sample_size=week_count,
                status="available",
                explanation=(
                    f"{total_commits_12w} commits recorded over the last {week_count} weeks."
                ),
            )
        )
        signals.append(
            SignalResult(
                key="commit_consistency_12w",
                label="Weekly consistency (12w)",
                score=consistency_score,
                weight=0.30,
                effective_weight=None,
                raw_value=f"{active_weeks_12w}/{week_count}",
                unit="active_weeks",
                sample_size=week_count,
                status="available",
                explanation=(
                    f"{active_weeks_12w} of the last {week_count} weeks had at least 1 commit."
                ),
            )
        )
    else:
        unavailable_msg = (
            commit_stats.note or "Weekly commit activity is unavailable for this repository."
        )
        signals.append(
            SignalResult(
                key="commit_volume_12w",
                label="Commit volume (12w)",
                score=None,
                weight=0.35,
                effective_weight=None,
                raw_value=None,
                unit="commits",
                sample_size=0,
                status="unavailable",
                explanation=unavailable_msg,
            )
        )
        signals.append(
            SignalResult(
                key="commit_consistency_12w",
                label="Weekly consistency (12w)",
                score=None,
                weight=0.30,
                effective_weight=None,
                raw_value=None,
                unit="active_weeks",
                sample_size=0,
                status="unavailable",
                explanation=unavailable_msg,
            )
        )

    score, status = _combine_signals(signals)
    if status == "unavailable":
        explanation = (
            "Maintenance activity cannot be evaluated because no push or commit data is available."
        )
        unavailable_reason: str | None = explanation
    elif status == "partial":
        explanation = (
            "Computed from push recency only because weekly commit statistics were unavailable. "
            "Weights were renormalized across available signals."
        )
        unavailable_reason = None
    else:
        explanation = (
            "Measures push recency, 12-week commit volume, and weekly commit consistency."
        )
        unavailable_reason = None

    if repo.is_archived and score is not None:
        explanation += " Note: this repository is archived on GitHub."

    dim = DimensionResult(
        key="maintenance",
        label=DIMENSION_LABELS["maintenance"],
        score=score,
        base_weight=DIMENSION_WEIGHTS["maintenance"],
        effective_weight=None,
        status=status,
        sample_size=len(recent_weeks) if recent_weeks else (1 if repo.pushed_at_gh else 0),
        measurement_window_days=window_days,
        explanation=explanation,
        unavailable_reason=unavailable_reason,
        signals=signals,
    )
    commit_meta = {
        "commit_activity_available": bool(commit_stats.available and commit_stats.items),
        "commit_activity_note": commit_stats.note,
        "total_commits_12w": total_commits_12w,
        "active_weeks_12w": active_weeks_12w,
        "total_commits_52w": total_commits_52w,
        "weekly_commits": [
            {"week_start": w.week_start, "total": w.total} for w in commit_stats.items
        ],
    }
    return dim, commit_meta


def _score_contributor_diversity(
    bundle: GitHubRepositoryBundle,
    *,
    window_days: int,
) -> tuple[DimensionResult, ContributorMetrics]:
    contrib_result = bundle.contributors
    all_contribs = contrib_result.items
    humans = [c for c in all_contribs if not c.is_bot]
    bots = [c for c in all_contribs if c.is_bot]
    total_human_commits = sum(c.contributions for c in humans)

    ranked: list[tuple[NormalizedContributor, int, float]] = []
    for idx, contributor in enumerate(all_contribs, start=1):
        if contributor.is_bot or total_human_commits <= 0:
            share_pct = 0.0
        else:
            share_pct = round((contributor.contributions / total_human_commits) * 100.0, 2)
        ranked.append((contributor, idx, share_pct))

    if not contrib_result.available or not humans or total_human_commits <= 0:
        reason = contrib_result.note or (
            "No human contributor statistics are available to assess diversity."
        )
        metrics = ContributorMetrics(
            total_fetched=len(all_contribs),
            human_contributors=len(humans),
            bot_contributors=len(bots),
            truncated=contrib_result.truncated,
            total_human_contributions=total_human_commits,
            top_contributor_share_pct=None,
            bus_factor_50=None,
            effective_contributors=None,
            hhi_index=None,
            ranked_contributors=ranked,
            note=reason,
        )
        dim = DimensionResult(
            key="contributor_diversity",
            label=DIMENSION_LABELS["contributor_diversity"],
            score=None,
            base_weight=DIMENSION_WEIGHTS["contributor_diversity"],
            effective_weight=None,
            status="unavailable",
            sample_size=0,
            measurement_window_days=window_days,
            explanation="Insufficient contributor data to measure distribution.",
            unavailable_reason=reason,
            signals=[],
        )
        return dim, metrics

    shares = [c.contributions / total_human_commits for c in humans]
    top_share = max(shares)
    top_share_pct = round(top_share * 100.0, 1)
    hhi = sum(s * s for s in shares)
    effective_n = 1.0 / hhi if hhi > 0 else 1.0

    # Bus factor (50%): integer comparison avoids floating-point rounding drift.
    cumulative_commits = 0
    bus_factor = 0
    for c in sorted(humans, key=lambda item: item.contributions, reverse=True):
        cumulative_commits += c.contributions
        bus_factor += 1
        if cumulative_commits * 2 >= total_human_commits:
            break

    top_share_score = _piecewise_linear(
        top_share,
        [
            (0.0, 100.0),
            (0.25, 100.0),
            (0.50, 70.0),
            (0.75, 35.0),
            (0.90, 15.0),
            (1.0, 5.0),
        ],
    )
    effective_n_score = _piecewise_linear(
        effective_n,
        [
            (1.0, 10.0),
            (2.0, 25.0),
            (4.0, 55.0),
            (8.0, 80.0),
            (15.0, 100.0),
        ],
    )
    bus_factor_map = {1: 15.0, 2: 45.0, 3: 70.0, 4: 85.0}
    bus_factor_score = bus_factor_map.get(bus_factor, 100.0)

    signals = [
        SignalResult(
            key="top_contributor_share",
            label="Top contributor share",
            score=top_share_score,
            weight=0.40,
            effective_weight=None,
            raw_value=top_share_pct,
            unit="%",
            sample_size=len(humans),
            status="available",
            explanation=(
                f"Largest human contributor accounts for {top_share_pct:.1f}% of sampled commits."
            ),
        ),
        SignalResult(
            key="effective_contributors",
            label="Effective contributors (1/HHI)",
            score=effective_n_score,
            weight=0.35,
            effective_weight=None,
            raw_value=round(effective_n, 2),
            unit="contributors",
            sample_size=len(humans),
            status="available",
            explanation=(
                f"Contribution concentration corresponds to ~{effective_n:.1f} equally active "
                "contributors."
            ),
        ),
        SignalResult(
            key="bus_factor_50",
            label="Bus factor (50% threshold)",
            score=bus_factor_score,
            weight=0.25,
            effective_weight=None,
            raw_value=bus_factor,
            unit="contributors",
            sample_size=len(humans),
            status="available",
            explanation=(
                f"{bus_factor} top human contributor(s) account for at least 50% of "
                "sampled commits."
            ),
        ),
    ]
    score, status = _combine_signals(signals)
    note: str | None = None
    if contrib_result.truncated:
        status = "partial"
        note = (
            f"Sample capped at top {len(all_contribs)} contributors; "
            "long-tail contributors are excluded."
        )
    if bots:
        bot_note = f"{len(bots)} bot account(s) excluded from diversity scoring."
        note = f"{note} {bot_note}" if note else bot_note

    explanation = (
        "Evaluates all-time contribution concentration across sampled human contributors using "
        "top share, effective contributor count (inverse HHI), and 50% bus factor."
    )
    if contrib_result.truncated:
        explanation += " Calculated on the capped top-contributor sample."

    metrics = ContributorMetrics(
        total_fetched=len(all_contribs),
        human_contributors=len(humans),
        bot_contributors=len(bots),
        truncated=contrib_result.truncated,
        total_human_contributions=total_human_commits,
        top_contributor_share_pct=top_share_pct,
        bus_factor_50=bus_factor,
        effective_contributors=round(effective_n, 2),
        hhi_index=round(hhi, 4),
        ranked_contributors=ranked,
        note=note,
    )
    dim = DimensionResult(
        key="contributor_diversity",
        label=DIMENSION_LABELS["contributor_diversity"],
        score=score,
        base_weight=DIMENSION_WEIGHTS["contributor_diversity"],
        effective_weight=None,
        status=status,
        sample_size=len(humans),
        measurement_window_days=window_days,
        explanation=explanation,
        unavailable_reason=None,
        signals=signals,
    )
    return dim, metrics


def _compute_issue_metrics(
    issues: list[NormalizedIssue],
    *,
    now: datetime,
    issues_enabled: bool,
    available: bool,
    truncated: bool,
    note: str | None,
) -> dict[str, Any]:
    open_issues = [item for item in issues if item.state == "open"]
    closed_issues = [item for item in issues if item.state == "closed"]
    sample_size = len(issues)

    closure_ratio_pct: float | None = None
    if sample_size > 0:
        closure_ratio_pct = round((len(closed_issues) / sample_size) * 100.0, 1)

    close_durations_days: list[float] = []
    for item in closed_issues:
        if item.created_at is not None and item.closed_at is not None:
            delta_days = (item.closed_at - item.created_at).total_seconds() / 86400.0
            if delta_days >= 0:
                close_durations_days.append(delta_days)
    median_close_days: float | None = (
        round(statistics.median(close_durations_days), 1)
        if len(close_durations_days) >= MIN_CLOSED_FOR_MEDIAN
        else None
    )

    stale_open_count = 0
    for item in open_issues:
        ref_dt = item.updated_at or item.created_at
        if ref_dt is not None and (now - ref_dt).total_seconds() / 86400.0 > ISSUE_STALE_DAYS:
            stale_open_count += 1
    stale_open_pct: float | None = None
    if open_issues:
        stale_open_pct = round((stale_open_count / len(open_issues)) * 100.0, 1)
    elif sample_size > 0:
        stale_open_pct = 0.0

    return {
        "sample_size": sample_size,
        "open_count": len(open_issues),
        "closed_count": len(closed_issues),
        "closure_ratio_pct": closure_ratio_pct,
        "median_close_days": median_close_days,
        "stale_open_count": stale_open_count,
        "stale_open_pct": stale_open_pct,
        "truncated": truncated,
        "issues_enabled": issues_enabled,
        "available": available,
        "note": note,
        "_close_sample_count": len(close_durations_days),
    }


def _score_issue_management(
    bundle: GitHubRepositoryBundle,
    *,
    now: datetime,
    window_days: int,
) -> tuple[DimensionResult, dict[str, Any]]:
    repo = bundle.repository
    issue_result = bundle.issues
    summary = _compute_issue_metrics(
        issue_result.items,
        now=now,
        issues_enabled=repo.has_issues,
        available=issue_result.available,
        truncated=issue_result.truncated,
        note=issue_result.note,
    )
    close_sample_count = summary.pop("_close_sample_count")
    summary.pop("available", None)

    if not repo.has_issues:
        reason = "Issues are disabled for this repository."
        return (
            DimensionResult(
                key="issue_management",
                label=DIMENSION_LABELS["issue_management"],
                score=None,
                base_weight=DIMENSION_WEIGHTS["issue_management"],
                effective_weight=None,
                status="unavailable",
                sample_size=0,
                measurement_window_days=window_days,
                explanation="Issue management cannot be scored when GitHub Issues are disabled.",
                unavailable_reason=reason,
                signals=[],
            ),
            summary,
        )

    if not issue_result.available or summary["sample_size"] < MIN_ISSUE_SAMPLE:
        reason = issue_result.note or (
            f"Insufficient issue sample size ({summary['sample_size']} found; "
            f"minimum {MIN_ISSUE_SAMPLE} required)."
        )
        return (
            DimensionResult(
                key="issue_management",
                label=DIMENSION_LABELS["issue_management"],
                score=None,
                base_weight=DIMENSION_WEIGHTS["issue_management"],
                effective_weight=None,
                status="unavailable",
                sample_size=summary["sample_size"],
                measurement_window_days=window_days,
                explanation="Insufficient issue history to compute a reliable score.",
                unavailable_reason=reason,
                signals=[],
            ),
            summary,
        )

    signals: list[SignalResult] = []
    closure_ratio = float(summary["closure_ratio_pct"]) / 100.0
    closure_score = _piecewise_linear(
        closure_ratio,
        [
            (0.0, 0.0),
            (0.20, 30.0),
            (0.40, 55.0),
            (0.60, 80.0),
            (0.80, 100.0),
        ],
    )
    signals.append(
        SignalResult(
            key="issue_closure_ratio",
            label="Issue closure ratio",
            score=closure_score,
            weight=0.40,
            effective_weight=None,
            raw_value=summary["closure_ratio_pct"],
            unit="%",
            sample_size=summary["sample_size"],
            status="available",
            explanation=(
                f"{summary['closed_count']} closed out of {summary['sample_size']} sampled issues "
                f"({summary['closure_ratio_pct']:.1f}%)."
            ),
        )
    )

    if summary["median_close_days"] is not None:
        res_score = _piecewise_linear(
            float(summary["median_close_days"]),
            [
                (0.0, 100.0),
                (3.0, 100.0),
                (14.0, 80.0),
                (30.0, 60.0),
                (90.0, 30.0),
                (180.0, 10.0),
                (365.0, 5.0),
            ],
        )
        signals.append(
            SignalResult(
                key="issue_resolution_speed",
                label="Median close time",
                score=res_score,
                weight=0.35,
                effective_weight=None,
                raw_value=summary["median_close_days"],
                unit="days",
                sample_size=close_sample_count,
                status="available",
                explanation=(
                    f"Median time to close is {summary['median_close_days']:.1f} days "
                    f"across {close_sample_count} closed issues."
                ),
            )
        )
    else:
        signals.append(
            SignalResult(
                key="issue_resolution_speed",
                label="Median close time",
                score=None,
                weight=0.35,
                effective_weight=None,
                raw_value=None,
                unit="days",
                sample_size=close_sample_count,
                status="unavailable",
                explanation=(
                    f"Need at least {MIN_CLOSED_FOR_MEDIAN} closed issues to estimate "
                    "median close time."
                ),
            )
        )

    stale_ratio = float(summary["stale_open_pct"]) / 100.0
    stale_score = _piecewise_linear(
        stale_ratio,
        [
            (0.0, 100.0),
            (0.20, 85.0),
            (0.50, 50.0),
            (0.80, 20.0),
            (1.0, 0.0),
        ],
    )
    signals.append(
        SignalResult(
            key="stale_open_issues",
            label=f"Open issues inactive >{ISSUE_STALE_DAYS}d",
            score=stale_score,
            weight=0.25,
            effective_weight=None,
            raw_value=summary["stale_open_pct"],
            unit="%",
            sample_size=summary["open_count"],
            status="available",
            explanation=(
                f"{summary['stale_open_count']} of {summary['open_count']} sampled open issues "
                f"have not been updated in over {ISSUE_STALE_DAYS} days."
            ),
        )
    )

    score, status = _combine_signals(signals)
    explanation = (
        f"Evaluated over the {summary['sample_size']} most recently updated non-PR issues "
        "(closure ratio, median close time, and stale open ratio)."
    )
    if issue_result.truncated:
        explanation += " Sample capped at the most recently updated issues."

    return (
        DimensionResult(
            key="issue_management",
            label=DIMENSION_LABELS["issue_management"],
            score=score,
            base_weight=DIMENSION_WEIGHTS["issue_management"],
            effective_weight=None,
            status=status,
            sample_size=summary["sample_size"],
            measurement_window_days=window_days,
            explanation=explanation,
            unavailable_reason=None,
            signals=signals,
        ),
        summary,
    )


def _compute_pr_metrics(
    prs: list[NormalizedPullRequest],
    *,
    now: datetime,
    truncated: bool,
    note: str | None,
) -> dict[str, Any]:
    open_prs = [item for item in prs if item.state == "open"]
    closed_prs = [item for item in prs if item.state == "closed"]
    merged_prs = [item for item in prs if item.merged_at is not None]
    draft_open = sum(1 for item in open_prs if item.is_draft)

    merge_ratio_pct: float | None = None
    if closed_prs:
        merge_ratio_pct = round((len(merged_prs) / len(closed_prs)) * 100.0, 1)

    close_hours: list[float] = []
    for item in closed_prs:
        end_dt = item.merged_at or item.closed_at
        if item.created_at is not None and end_dt is not None:
            delta_h = (end_dt - item.created_at).total_seconds() / 3600.0
            if delta_h >= 0:
                close_hours.append(delta_h)
    median_close_hours: float | None = (
        round(statistics.median(close_hours), 1)
        if len(close_hours) >= MIN_CLOSED_FOR_MEDIAN
        else None
    )

    review_hours: list[float] = []
    for item in prs:
        if item.created_at is not None and item.first_review_at is not None:
            delta_h = (item.first_review_at - item.created_at).total_seconds() / 3600.0
            if delta_h >= 0:
                review_hours.append(delta_h)
    median_first_review_hours: float | None = (
        round(statistics.median(review_hours), 1)
        if len(review_hours) >= MIN_REVIEWS_FOR_MEDIAN
        else None
    )

    stale_open_count = 0
    for item in open_prs:
        ref_dt = item.updated_at or item.created_at
        if ref_dt is not None and (now - ref_dt).total_seconds() / 86400.0 > PR_STALE_DAYS:
            stale_open_count += 1
    stale_open_pct: float | None = None
    if open_prs:
        stale_open_pct = round((stale_open_count / len(open_prs)) * 100.0, 1)
    elif prs:
        stale_open_pct = 0.0

    return {
        "sample_size": len(prs),
        "open_count": len(open_prs),
        "closed_count": len(closed_prs),
        "merged_count": len(merged_prs),
        "draft_open_count": draft_open,
        "merge_ratio_pct": merge_ratio_pct,
        "median_close_hours": median_close_hours,
        "median_first_review_hours": median_first_review_hours,
        "first_review_sample_size": len(review_hours),
        "stale_open_count": stale_open_count,
        "stale_open_pct": stale_open_pct,
        "truncated": truncated,
        "note": note,
        "_close_sample_count": len(close_hours),
    }


def _score_pr_responsiveness(
    bundle: GitHubRepositoryBundle,
    *,
    now: datetime,
    window_days: int,
) -> tuple[DimensionResult, dict[str, Any]]:
    pr_result = bundle.pull_requests
    summary = _compute_pr_metrics(
        pr_result.items,
        now=now,
        truncated=pr_result.truncated,
        note=pr_result.note,
    )
    close_sample_count = summary.pop("_close_sample_count")

    if not pr_result.available or summary["sample_size"] < MIN_PR_SAMPLE:
        reason = pr_result.note or (
            f"Insufficient pull request sample size ({summary['sample_size']} found; "
            f"minimum {MIN_PR_SAMPLE} required)."
        )
        return (
            DimensionResult(
                key="pr_responsiveness",
                label=DIMENSION_LABELS["pr_responsiveness"],
                score=None,
                base_weight=DIMENSION_WEIGHTS["pr_responsiveness"],
                effective_weight=None,
                status="unavailable",
                sample_size=summary["sample_size"],
                measurement_window_days=window_days,
                explanation="Insufficient pull request history to compute a reliable score.",
                unavailable_reason=reason,
                signals=[],
            ),
            summary,
        )

    signals: list[SignalResult] = []
    if summary["median_close_hours"] is not None:
        turnaround_score = _piecewise_linear(
            float(summary["median_close_hours"]),
            [
                (0.0, 100.0),
                (12.0, 100.0),
                (48.0, 85.0),
                (168.0, 65.0),
                (720.0, 35.0),
                (2160.0, 15.0),
                (4320.0, 5.0),
            ],
        )
        signals.append(
            SignalResult(
                key="pr_turnaround_hours",
                label="Median merge/close time",
                score=turnaround_score,
                weight=0.45,
                effective_weight=None,
                raw_value=summary["median_close_hours"],
                unit="hours",
                sample_size=close_sample_count,
                status="available",
                explanation=(
                    f"Median PR merge/close time is {summary['median_close_hours']:.1f} hours "
                    f"across {close_sample_count} closed pull requests."
                ),
            )
        )
    else:
        signals.append(
            SignalResult(
                key="pr_turnaround_hours",
                label="Median merge/close time",
                score=None,
                weight=0.45,
                effective_weight=None,
                raw_value=None,
                unit="hours",
                sample_size=close_sample_count,
                status="unavailable",
                explanation=(
                    f"Need at least {MIN_CLOSED_FOR_MEDIAN} closed/merged PRs "
                    "to estimate turnaround."
                ),
            )
        )

    if summary["median_first_review_hours"] is not None:
        review_score = _piecewise_linear(
            float(summary["median_first_review_hours"]),
            [
                (0.0, 100.0),
                (8.0, 100.0),
                (24.0, 88.0),
                (72.0, 65.0),
                (168.0, 40.0),
                (720.0, 15.0),
            ],
        )
        signals.append(
            SignalResult(
                key="pr_first_review_hours",
                label="Median time to first review",
                score=review_score,
                weight=0.30,
                effective_weight=None,
                raw_value=summary["median_first_review_hours"],
                unit="hours",
                sample_size=summary["first_review_sample_size"],
                status="available",
                explanation=(
                    "Median first non-author review took "
                    f"{summary['median_first_review_hours']:.1f} hours "
                    f"(sampled from {summary['first_review_sample_size']} reviewed PRs)."
                ),
            )
        )
    else:
        signals.append(
            SignalResult(
                key="pr_first_review_hours",
                label="Median time to first review",
                score=None,
                weight=0.30,
                effective_weight=None,
                raw_value=None,
                unit="hours",
                sample_size=summary["first_review_sample_size"],
                status="unavailable",
                explanation=(
                    f"Fewer than {MIN_REVIEWS_FOR_MEDIAN} sampled PRs had non-author reviews; "
                    "signal omitted and remaining weights renormalized."
                ),
            )
        )

    stale_ratio = float(summary["stale_open_pct"]) / 100.0
    stale_pr_score = _piecewise_linear(
        stale_ratio,
        [
            (0.0, 100.0),
            (0.20, 85.0),
            (0.50, 50.0),
            (1.0, 0.0),
        ],
    )
    signals.append(
        SignalResult(
            key="stale_open_prs",
            label=f"Open PRs inactive >{PR_STALE_DAYS}d",
            score=stale_pr_score,
            weight=0.25,
            effective_weight=None,
            raw_value=summary["stale_open_pct"],
            unit="%",
            sample_size=summary["open_count"],
            status="available",
            explanation=(
                f"{summary['stale_open_count']} of {summary['open_count']} sampled open PRs "
                f"have not been updated in over {PR_STALE_DAYS} days."
            ),
        )
    )

    score, status = _combine_signals(signals)
    explanation = (
        f"Evaluated over {summary['sample_size']} recently updated pull requests "
        "(turnaround time, sampled first-review latency, and stale open PR ratio)."
    )
    if pr_result.truncated:
        explanation += " Sample capped at the most recently updated PRs."

    return (
        DimensionResult(
            key="pr_responsiveness",
            label=DIMENSION_LABELS["pr_responsiveness"],
            score=score,
            base_weight=DIMENSION_WEIGHTS["pr_responsiveness"],
            effective_weight=None,
            status=status,
            sample_size=summary["sample_size"],
            measurement_window_days=window_days,
            explanation=explanation,
            unavailable_reason=None,
            signals=signals,
        ),
        summary,
    )


def compute_health_score(
    bundle: GitHubRepositoryBundle,
    *,
    now: datetime | None = None,
    window_days: int = 90,
) -> HealthScoreResult:
    """Compute overall heuristic repository health score and all sub-metrics."""
    analyzed_at = now or bundle.fetched_at or datetime.now(UTC)
    warnings = list(bundle.warnings)

    m_dim, commit_meta = _score_maintenance(bundle, now=analyzed_at, window_days=window_days)
    c_dim, contributor_metrics = _score_contributor_diversity(bundle, window_days=window_days)
    i_dim, issue_summary = _score_issue_management(bundle, now=analyzed_at, window_days=window_days)
    p_dim, pr_summary = _score_pr_responsiveness(bundle, now=analyzed_at, window_days=window_days)

    dimensions = [m_dim, c_dim, i_dim, p_dim]
    available_dims = [dim for dim in dimensions if dim.score is not None]
    available_weight = sum(dim.base_weight for dim in available_dims)

    overall_score: float | None = None
    if available_dims and available_weight > 0:
        weighted_total = 0.0
        for dim in dimensions:
            if dim.score is not None:
                eff = dim.base_weight / available_weight
                dim.effective_weight = eff
                weighted_total += eff * dim.score
            else:
                dim.effective_weight = None
        overall_score = round(weighted_total, 1)
    else:
        for dim in dimensions:
            dim.effective_weight = None

    # Data completeness accounts for both dimension availability and partial signals
    completeness_points = 0.0
    for dim in dimensions:
        if dim.score is None:
            continue
        if dim.signals:
            sig_avail_weight = sum(s.weight for s in dim.signals if s.score is not None)
            sig_total_weight = sum(s.weight for s in dim.signals)
            sig_fraction = (sig_avail_weight / sig_total_weight) if sig_total_weight > 0 else 1.0
        else:
            sig_fraction = 1.0
        completeness_points += dim.base_weight * sig_fraction
    data_completeness_pct = int(round(_clamp(completeness_points * 100.0)))

    unavailable_labels = [dim.label for dim in dimensions if dim.score is None]
    if unavailable_labels:
        warnings.append(
            f"Weights were renormalized because these dimension(s) were unavailable: "
            f"{', '.join(unavailable_labels)}."
        )

    activity_metrics = ActivityMetrics(
        commit_activity_available=bool(commit_meta["commit_activity_available"]),
        commit_activity_note=commit_meta["commit_activity_note"],
        total_commits_12w=commit_meta["total_commits_12w"],
        active_weeks_12w=commit_meta["active_weeks_12w"],
        total_commits_52w=commit_meta["total_commits_52w"],
        weekly_commits=commit_meta["weekly_commits"],
        issue_summary=issue_summary,
        pr_summary=pr_summary,
    )

    return HealthScoreResult(
        methodology_version=METHODOLOGY_VERSION,
        analysis_window_days=window_days,
        analyzed_at=analyzed_at,
        overall_score=overall_score,
        data_completeness_pct=data_completeness_pct,
        available_dimensions=len(available_dims),
        total_dimensions=len(dimensions),
        dimensions=dimensions,
        contributor_metrics=contributor_metrics,
        activity_metrics=activity_metrics,
        warnings=warnings,
    )
