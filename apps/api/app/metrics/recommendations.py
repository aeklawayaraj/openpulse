"""Deterministic, evidence-backed recommendation rule engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.integrations.github.types import NormalizedRepository
from app.metrics.scoring import HealthScoreResult

_SEVERITY_RANK = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
    "info": 4,
}


@dataclass(slots=True)
class RecommendationDraft:
    rule_id: str
    severity: str
    dimension: str
    title: str
    summary: str
    evidence: dict[str, Any]
    suggested_action: str


def generate_recommendations(
    repo: NormalizedRepository,
    result: HealthScoreResult,
) -> list[RecommendationDraft]:
    """Generate actionable deterministic recommendations linked to measured evidence."""
    recs: list[RecommendationDraft] = []
    dims = {dim.key: dim for dim in result.dimensions}
    cm = result.contributor_metrics
    issues = result.activity_metrics.issue_summary
    prs = result.activity_metrics.pr_summary

    # 1) Archived repository
    if repo.is_archived:
        recs.append(
            RecommendationDraft(
                rule_id="repo_archived",
                severity="high",
                dimension="maintenance",
                title="Repository is archived",
                summary=(
                    "This repository is marked read-only on GitHub, so new commits, issues, "
                    "and pull requests are no longer accepted."
                ),
                evidence={
                    "is_archived": True,
                    "pushed_at": repo.pushed_at_gh.isoformat() if repo.pushed_at_gh else None,
                },
                suggested_action=(
                    "Confirm whether an active successor or fork exists and link to it clearly "
                    "in the README for downstream users."
                ),
            )
        )

    # 2) Stale maintenance activity
    maint_dim = dims["maintenance"]
    recency_sig = next((s for s in maint_dim.signals if s.key == "push_recency"), None)
    days_since_push = (
        float(recency_sig.raw_value)
        if recency_sig and isinstance(recency_sig.raw_value, (int, float))
        else None
    )
    commits_12w = result.activity_metrics.total_commits_12w

    if not repo.is_archived and (
        (days_since_push is not None and days_since_push > 180) or commits_12w == 0
    ):
        recs.append(
            RecommendationDraft(
                rule_id="inactive_maintenance",
                severity="high" if (days_since_push or 0) > 180 else "medium",
                dimension="maintenance",
                title="Low recent maintenance activity",
                summary=(
                    "No sustained commit activity was observed over the recent measurement window."
                ),
                evidence={
                    "days_since_last_push": days_since_push,
                    "commits_last_12_weeks": commits_12w,
                },
                suggested_action=(
                    "Publish maintenance status in the README, triage pending PRs/issues, "
                    "or recruit co-maintainers if the project is still intended for production use."
                ),
            )
        )
    elif not repo.is_archived and days_since_push is not None and days_since_push > 90:
        recs.append(
            RecommendationDraft(
                rule_id="slowing_maintenance",
                severity="medium",
                dimension="maintenance",
                title="No pushes in over 90 days",
                summary=(
                    f"The last push occurred {days_since_push:.0f} days ago, which may signal "
                    "slowing maintenance cadence."
                ),
                evidence={
                    "days_since_last_push": days_since_push,
                    "commits_last_12_weeks": commits_12w,
                },
                suggested_action=(
                    "Post a brief status update or roadmap note if the repository is intentionally "
                    "stable and only receives infrequent security or bug fixes."
                ),
            )
        )

    # 3) Contributor diversity / bus factor
    if cm.bus_factor_50 is not None and cm.top_contributor_share_pct is not None:
        if cm.bus_factor_50 == 1 and cm.top_contributor_share_pct >= 65.0:
            recs.append(
                RecommendationDraft(
                    rule_id="low_contributor_diversity",
                    severity="high" if cm.top_contributor_share_pct >= 80.0 else "medium",
                    dimension="contributor_diversity",
                    title="Single-maintainer concentration risk",
                    summary=(
                        f"One human contributor accounts for {cm.top_contributor_share_pct:.1f}% "
                        "of sampled commits (bus factor = 1 at 50% threshold)."
                    ),
                    evidence={
                        "bus_factor_50": cm.bus_factor_50,
                        "top_contributor_share_pct": cm.top_contributor_share_pct,
                        "human_contributors_sampled": cm.human_contributors,
                        "effective_contributors": cm.effective_contributors,
                    },
                    suggested_action=(
                        "Document release/review workflows, tag approachable 'good first issue' "
                        "tasks, and delegate PR review privileges to a second maintainer."
                    ),
                )
            )
        elif cm.bus_factor_50 == 2 and cm.top_contributor_share_pct >= 45.0:
            recs.append(
                RecommendationDraft(
                    rule_id="moderate_contributor_concentration",
                    severity="low",
                    dimension="contributor_diversity",
                    title="Moderate contributor concentration",
                    summary=(
                        "Two contributors account for at least half of sampled commits, "
                        "with limited buffer if a maintainer steps away."
                    ),
                    evidence={
                        "bus_factor_50": cm.bus_factor_50,
                        "top_contributor_share_pct": cm.top_contributor_share_pct,
                        "human_contributors_sampled": cm.human_contributors,
                    },
                    suggested_action=(
                        "Broaden reviewer rotation and document architectural decisions so "
                        "occasional contributors can become regular reviewers."
                    ),
                )
            )

    # 4) Issue backlog & resolution
    closure_pct = issues.get("closure_ratio_pct")
    stale_issue_pct = issues.get("stale_open_pct")
    stale_issue_count = issues.get("stale_open_count")
    median_issue_days = issues.get("median_close_days")

    if issues.get("sample_size", 0) >= 3 and (
        (closure_pct is not None and closure_pct < 45.0)
        or (stale_issue_pct is not None and stale_issue_pct >= 40.0)
    ):
        reasons: list[str] = []
        if closure_pct is not None and closure_pct < 45.0:
            reasons.append(f"closure ratio is {closure_pct:.1f}%")
        if stale_issue_pct is not None and stale_issue_pct >= 40.0:
            reasons.append(
                f"{stale_issue_pct:.1f}% of sampled open issues have been inactive over 90 days"
            )
        recs.append(
            RecommendationDraft(
                rule_id="high_issue_backlog",
                severity="high"
                if (closure_pct is not None and closure_pct < 25.0)
                or (stale_issue_pct is not None and stale_issue_pct >= 65.0)
                else "medium",
                dimension="issue_management",
                title="Growing or stale issue backlog",
                summary=f"Issue backlog risk detected: {' and '.join(reasons)}.",
                evidence={
                    "sample_size": issues.get("sample_size"),
                    "closure_ratio_pct": closure_pct,
                    "stale_open_count": stale_issue_count,
                    "stale_open_pct": stale_issue_pct,
                    "repo_open_issues_count": repo.open_issues_count,
                },
                suggested_action=(
                    "Run a periodic triage session: close duplicate or obsolete reports, "
                    "add status labels (e.g., needs-repro, accepted), and adopt issue forms."
                ),
            )
        )

    if median_issue_days is not None and median_issue_days > 30.0:
        recs.append(
            RecommendationDraft(
                rule_id="slow_issue_resolution",
                severity="medium",
                dimension="issue_management",
                title="Slow median issue resolution",
                summary=(
                    f"Closed issues in the sample took a median of {median_issue_days:.1f} days "
                    "from creation to closure."
                ),
                evidence={
                    "median_close_days": median_issue_days,
                    "closed_count_in_sample": issues.get("closed_count"),
                },
                suggested_action=(
                    "Separate bug reports from long-term feature proposals and set clear "
                    "response expectations in the README or triage guide."
                ),
            )
        )

    # 5) Pull request turnaround & review latency
    median_pr_hours = prs.get("median_close_hours")
    median_review_hours = prs.get("median_first_review_hours")
    stale_pr_pct = prs.get("stale_open_pct")

    if median_pr_hours is not None and median_pr_hours > 168.0:
        recs.append(
            RecommendationDraft(
                rule_id="slow_pr_turnaround",
                severity="high" if median_pr_hours > 336.0 else "medium",
                dimension="pr_responsiveness",
                title="Slow pull request turnaround",
                summary=(
                    f"Median PR merge/close time is {median_pr_hours / 24.0:.1f} days "
                    f"({median_pr_hours:.1f} hours), which can discourage external contributors."
                ),
                evidence={
                    "median_close_hours": median_pr_hours,
                    "closed_prs_in_sample": prs.get("closed_count"),
                    "merged_prs_in_sample": prs.get("merged_count"),
                },
                suggested_action=(
                    "Encourage smaller PR scopes, automate CI checks for fast feedback, "
                    "and assign CODEOWNERS to route reviews promptly."
                ),
            )
        )

    if median_review_hours is not None and median_review_hours > 48.0:
        recs.append(
            RecommendationDraft(
                rule_id="slow_first_review",
                severity="medium",
                dimension="pr_responsiveness",
                title="Delayed first pull request review",
                summary=(
                    f"Sampled PRs waited a median of {median_review_hours:.1f} hours for their "
                    "first non-author review."
                ),
                evidence={
                    "median_first_review_hours": median_review_hours,
                    "first_review_sample_size": prs.get("first_review_sample_size"),
                },
                suggested_action=(
                    "Add a lightweight weekly review rotation or post an initial triage comment "
                    "confirming scope and timeline within 48 hours."
                ),
            )
        )

    if prs.get("open_count", 0) >= 2 and stale_pr_pct is not None and stale_pr_pct >= 30.0:
        recs.append(
            RecommendationDraft(
                rule_id="stale_open_prs",
                severity="medium",
                dimension="pr_responsiveness",
                title="Stale open pull requests",
                summary=(
                    f"{prs.get('stale_open_count')} of {prs.get('open_count')} sampled open PRs "
                    f"({stale_pr_pct:.1f}%) have had no activity in over 30 days."
                ),
                evidence={
                    "stale_open_count": prs.get("stale_open_count"),
                    "open_count": prs.get("open_count"),
                    "stale_open_pct": stale_pr_pct,
                },
                suggested_action=(
                    "Request updates from authors, convert unfinished work to draft PRs, "
                    "or politely close unmaintained PRs with clear guidance for reopening."
                ),
            )
        )

    # 6) Governance & community documentation (only when GitHub returned concrete metadata)
    if repo.has_contributing is False:
        recs.append(
            RecommendationDraft(
                rule_id="missing_contributing_guide",
                severity="medium",
                dimension="governance",
                title="Missing CONTRIBUTING guide",
                summary=(
                    "GitHub's community profile did not detect a CONTRIBUTING.md file."
                ),
                evidence={
                    "has_contributing": False,
                    "community_health_pct": repo.community_health_pct,
                },
                suggested_action=(
                    "Add a CONTRIBUTING.md covering local setup, test commands, branch/PR "
                    "conventions, and review expectations."
                ),
            )
        )

    if repo.license_spdx is None:
        recs.append(
            RecommendationDraft(
                rule_id="missing_license",
                severity="medium",
                dimension="governance",
                title="No recognized open-source license",
                summary=(
                    "No SPDX license was detected in repository metadata, which blocks adoption "
                    "for many organizations."
                ),
                evidence={"license_spdx": None},
                suggested_action=(
                    "Add a standard SPDX LICENSE file (such as Apache-2.0 or MIT) at the "
                    "repository root reflecting the authors' intended terms."
                ),
            )
        )

    if repo.has_code_of_conduct is False:
        recs.append(
            RecommendationDraft(
                rule_id="missing_code_of_conduct",
                severity="low",
                dimension="governance",
                title="Missing Code of Conduct",
                summary=(
                    "GitHub's community profile did not detect a CODE_OF_CONDUCT.md file."
                ),
                evidence={
                    "has_code_of_conduct": False,
                    "community_health_pct": repo.community_health_pct,
                },
                suggested_action=(
                    "Adopt a standard Code of Conduct (e.g., Contributor Covenant) with a "
                    "private reporting contact."
                ),
            )
        )

    if repo.has_issue_template is False or repo.has_pr_template is False:
        missing_templates: list[str] = []
        if repo.has_issue_template is False:
            missing_templates.append("issue template")
        if repo.has_pr_template is False:
            missing_templates.append("pull request template")
        recs.append(
            RecommendationDraft(
                rule_id="missing_templates",
                severity="low",
                dimension="governance",
                title="Missing issue or PR templates",
                summary=(
                    f"Community profile is missing: {', '.join(missing_templates)}."
                ),
                evidence={
                    "has_issue_template": repo.has_issue_template,
                    "has_pr_template": repo.has_pr_template,
                },
                suggested_action=(
                    "Add YAML issue forms and a concise PULL_REQUEST_TEMPLATE.md under .github/ "
                    "to improve report quality and reduce triage back-and-forth."
                ),
            )
        )

    # 7) Data completeness transparency notice
    if result.data_completeness_pct < 100:
        unavailable = [d.key for d in result.dimensions if d.status == "unavailable"]
        partial = [d.key for d in result.dimensions if d.status == "partial"]
        recs.append(
            RecommendationDraft(
                rule_id="partial_data_notice",
                severity="info",
                dimension="data_quality",
                title="Incomplete telemetry in this snapshot",
                summary=(
                    f"Data completeness is {result.data_completeness_pct}%. Unavailable "
                    "dimensions were excluded and weights renormalized rather than scored as 0."
                ),
                evidence={
                    "data_completeness_pct": result.data_completeness_pct,
                    "unavailable_dimensions": unavailable,
                    "partial_dimensions": partial,
                },
                suggested_action=(
                    "Review dimension warnings and re-run analysis after GitHub finishes computing "
                    "statistics (or configure GITHUB_TOKEN to raise API quotas)."
                ),
            )
        )

    recs.sort(key=lambda r: (_SEVERITY_RANK.get(r.severity, 99), r.rule_id))
    return recs
