import type { ActivityResponse } from "@openpulse/shared-types";

import { CommitActivityChart } from "@/components/charts/commit-activity-chart";
import { Panel, PanelBody, PanelHeading, PanelSubtitle, PanelTitle } from "@/components/ui/panel";
import { StatusTag } from "@/components/ui/status-tag";
import { formatDays, formatHoursAsDuration, formatPercent } from "@/lib/format";

interface MetricTileProps {
  label: string;
  value: string;
  hint?: string;
}

function MetricTile({ label, value, hint }: MetricTileProps) {
  return (
    <div className="rounded-md border border-line/80 bg-surface-subtle p-3.5">
      <p className="text-[11px] text-ink-muted">{label}</p>
      <p className="mt-1 tabular-nums text-lg font-semibold tracking-tight text-ink">{value}</p>
      {hint ? <p className="mt-0.5 text-[10px] text-ink-muted">{hint}</p> : null}
    </div>
  );
}

interface CompositionSegment {
  label: string;
  count: number;
  colorClass: string;
  dotClass: string;
}

function CompositionBar({ segments, ariaLabel }: { segments: CompositionSegment[]; ariaLabel: string }) {
  const total = segments.reduce((sum, seg) => sum + seg.count, 0);
  if (total <= 0) return null;

  return (
    <div className="space-y-2">
      <div
        className="flex h-2 w-full overflow-hidden rounded-full bg-surface-elevated"
        role="img"
        aria-label={ariaLabel}
      >
        {segments
          .filter((seg) => seg.count > 0)
          .map((seg) => (
            <div
              key={seg.label}
              className={seg.colorClass}
              style={{ width: `${(seg.count / total) * 100}%` }}
              title={`${seg.label}: ${seg.count} (${((seg.count / total) * 100).toFixed(1)}%)`}
            />
          ))}
      </div>
      <div className="flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-ink-muted tabular-nums">
        {segments.map((seg) => (
          <span key={seg.label} className="inline-flex items-center gap-1.5">
            <span className={`h-2 w-2 rounded-sm ${seg.dotClass}`} aria-hidden="true" />
            {seg.label}: <span className="font-mono text-ink-secondary">{seg.count}</span>
          </span>
        ))}
      </div>
    </div>
  );
}

interface ActivityPanelProps {
  activity: ActivityResponse;
}

export function ActivityPanel({ activity }: ActivityPanelProps) {
  const { issues, pull_requests: prs } = activity;
  const closedUnmergedPrs = Math.max(0, prs.closed_count - prs.merged_count);
  const readyOpenPrs = Math.max(0, prs.open_count - prs.draft_open_count);

  return (
    <div className="space-y-5">
      {/* Commit activity */}
      <Panel>
        <PanelHeading>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <PanelTitle>Commit Activity</PanelTitle>
              <StatusTag kind={activity.commit_activity_available ? "pulse" : "warn"}>
                {activity.commit_activity_available ? "52-week series" : "Unavailable"}
              </StatusTag>
            </div>
            <PanelSubtitle>
              {activity.commit_activity_available
                ? `${activity.total_commits_12w ?? 0} commits in last 12 weeks across ${activity.active_weeks_12w ?? 0}/12 active weeks (${activity.total_commits_52w ?? 0} total over 52 weeks).`
                : activity.commit_activity_note ?? "GitHub commit statistics were not available."}
            </PanelSubtitle>
          </div>
        </PanelHeading>
        <PanelBody>
          <CommitActivityChart data={activity.weekly_commits} />
        </PanelBody>
      </Panel>

      {/* Issues & PRs */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel>
          <PanelHeading>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <PanelTitle>Issue Management Sample</PanelTitle>
                <StatusTag kind={issues.issues_enabled ? "neutral" : "warn"}>
                  {issues.issues_enabled ? `n=${issues.sample_size}` : "Disabled"}
                </StatusTag>
              </div>
              <PanelSubtitle>
                Most recently updated non-PR issues fetched from GitHub.
                {issues.truncated ? " (Sample capped)" : ""}
              </PanelSubtitle>
            </div>
          </PanelHeading>
          <PanelBody className="space-y-4">
            {!issues.issues_enabled || issues.sample_size === 0 ? (
              <div className="rounded-md border border-dashed border-line-strong bg-surface-subtle p-4 text-xs text-ink-muted">
                {issues.note ?? "No issues found in sample."}
              </div>
            ) : (
              <>
                <CompositionBar
                  ariaLabel={`Issue distribution: ${issues.closed_count} closed, ${issues.open_count} open`}
                  segments={[
                    {
                      label: "Closed",
                      count: issues.closed_count,
                      colorClass: "bg-pulse",
                      dotClass: "bg-pulse",
                    },
                    {
                      label: "Open",
                      count: issues.open_count,
                      colorClass: "bg-amber-400/90",
                      dotClass: "bg-amber-400",
                    },
                  ]}
                />
                <div className="grid grid-cols-2 gap-3">
                  <MetricTile
                    label="Open / Closed"
                    value={`${issues.open_count} / ${issues.closed_count}`}
                  />
                  <MetricTile
                    label="Closure Ratio"
                    value={formatPercent(issues.closure_ratio_pct)}
                  />
                  <MetricTile
                    label="Median Close Time"
                    value={formatDays(issues.median_close_days)}
                    hint="Requires >=2 closed issues"
                  />
                  <MetricTile
                    label="Stale Open (>90d)"
                    value={formatPercent(issues.stale_open_pct)}
                    hint={`${issues.stale_open_count} of ${issues.open_count} open`}
                  />
                </div>
              </>
            )}
          </PanelBody>
        </Panel>

        <Panel>
          <PanelHeading>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <PanelTitle>Pull Request Sample</PanelTitle>
                <StatusTag kind="neutral">n={prs.sample_size}</StatusTag>
              </div>
              <PanelSubtitle>
                Most recently updated pull requests fetched from GitHub.
                {prs.truncated ? " (Sample capped)" : ""}
              </PanelSubtitle>
            </div>
          </PanelHeading>
          <PanelBody className="space-y-4">
            {prs.sample_size === 0 ? (
              <div className="rounded-md border border-dashed border-line-strong bg-surface-subtle p-4 text-xs text-ink-muted">
                {prs.note ?? "No pull requests found in sample."}
              </div>
            ) : (
              <>
                <CompositionBar
                  ariaLabel={`Pull request distribution: ${prs.merged_count} merged, ${closedUnmergedPrs} closed unmerged, ${readyOpenPrs} open, ${prs.draft_open_count} draft`}
                  segments={[
                    {
                      label: "Merged",
                      count: prs.merged_count,
                      colorClass: "bg-pulse",
                      dotClass: "bg-pulse",
                    },
                    {
                      label: "Closed (unmerged)",
                      count: closedUnmergedPrs,
                      colorClass: "bg-rose-400/80",
                      dotClass: "bg-rose-400",
                    },
                    {
                      label: "Open",
                      count: readyOpenPrs,
                      colorClass: "bg-sky-400/85",
                      dotClass: "bg-sky-400",
                    },
                    {
                      label: "Draft",
                      count: prs.draft_open_count,
                      colorClass: "bg-slate-500",
                      dotClass: "bg-slate-500",
                    },
                  ]}
                />
                <div className="grid grid-cols-2 gap-3">
                  <MetricTile
                    label="Merge Ratio (Closed)"
                    value={formatPercent(prs.merge_ratio_pct)}
                  />
                  <MetricTile
                    label="Median Turnaround"
                    value={formatHoursAsDuration(prs.median_close_hours)}
                    hint="Created to merge/close"
                  />
                  <MetricTile
                    label="Median First Review"
                    value={formatHoursAsDuration(prs.median_first_review_hours)}
                    hint={
                      prs.first_review_sample_size > 0
                        ? `n=${prs.first_review_sample_size} human-reviewed PRs`
                        : "No human reviews sampled"
                    }
                  />
                  <MetricTile
                    label="Stale Open (>30d)"
                    value={formatPercent(prs.stale_open_pct)}
                    hint={`${prs.stale_open_count} of ${prs.open_count} open`}
                  />
                </div>
              </>
            )}
          </PanelBody>
        </Panel>
      </div>
    </div>
  );
}
