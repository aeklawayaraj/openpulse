"""Versioned methodology constants for OpenPulse health scoring."""

from __future__ import annotations

METHODOLOGY_VERSION = "1.0.0"

SCORE_DISCLAIMER = (
    "OpenPulse health scores are heuristic indicators derived from sampled public GitHub "
    "REST API data. They are not objective scientific measurements or authoritative "
    "assessments of code quality, security, or maintainer effort."
)

# Top-level dimension weights: H = 0.30M + 0.25C + 0.25I + 0.20P
DIMENSION_WEIGHTS: dict[str, float] = {
    "maintenance": 0.30,
    "contributor_diversity": 0.25,
    "issue_management": 0.25,
    "pr_responsiveness": 0.20,
}

DIMENSION_LABELS: dict[str, str] = {
    "maintenance": "Maintenance Activity",
    "contributor_diversity": "Contributor Diversity",
    "issue_management": "Issue Management",
    "pr_responsiveness": "PR Responsiveness",
}

# Measurement windows & minimum sample thresholds
COMMIT_ACTIVITY_WEEKS = 12
ISSUE_STALE_DAYS = 90
PR_STALE_DAYS = 30
MIN_ISSUE_SAMPLE = 3
MIN_PR_SAMPLE = 3
MIN_CLOSED_FOR_MEDIAN = 2
MIN_REVIEWS_FOR_MEDIAN = 2
