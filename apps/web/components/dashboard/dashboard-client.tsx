"use client";

import type { RepositorySummaryItem, SystemHealthResponse } from "@openpulse/shared-types";
import { Gauge, GitBranch, ShieldCheck, Users } from "lucide-react";
import * as React from "react";

import { RepoAnalyzeForm } from "@/components/analyzer/repo-analyze-form";
import { RecentReposPanel } from "@/components/dashboard/recent-repos-panel";
import { StatusTag } from "@/components/ui/status-tag";
import { ApiClientError, getSystemHealth, listRepositories } from "@/lib/api";

const PILLARS = [
  {
    icon: GitBranch,
    code: "M",
    label: "Maintenance Activity",
    weight: "30%",
    detail: "Push recency, 12-week commit volume, and weekly consistency.",
  },
  {
    icon: Users,
    code: "C",
    label: "Contributor Diversity",
    weight: "25%",
    detail: "Top-contributor share, effective count (1/HHI), and 50% bus factor.",
  },
  {
    icon: ShieldCheck,
    code: "I",
    label: "Issue Management",
    weight: "25%",
    detail: "Closure ratio, median close time, and stale open issue backlog.",
  },
  {
    icon: Gauge,
    code: "P",
    label: "PR Responsiveness",
    weight: "20%",
    detail: "Turnaround speed, human first-review latency, and stale open PRs.",
  },
];

export function DashboardClient() {
  const [repos, setRepos] = React.useState<RepositorySummaryItem[]>([]);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  const [systemHealth, setSystemHealth] = React.useState<SystemHealthResponse | null>(null);

  const loadDashboard = React.useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [repoList, health] = await Promise.all([
        listRepositories(25),
        getSystemHealth().catch(() => null),
      ]);
      setRepos(repoList.items);
      setSystemHealth(health);
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError("Failed to load analyzed repositories.");
      }
    } finally {
      setLoading(false);
    }
  }, []);

  React.useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  // Derived strictly from real persisted API snapshots — never fabricated.
  const fleetSummary = React.useMemo(() => {
    if (repos.length === 0) return null;
    const scored = repos.filter((r) => r.overall_score !== null);
    const meanScore =
      scored.length > 0
        ? scored.reduce((sum, r) => sum + (r.overall_score ?? 0), 0) / scored.length
        : null;
    const meanCompleteness =
      repos.reduce((sum, r) => sum + r.data_completeness_pct, 0) / repos.length;
    const archivedCount = repos.filter((r) => r.is_archived).length;
    return {
      total: repos.length,
      scoredCount: scored.length,
      meanScore,
      meanCompleteness: Math.round(meanCompleteness),
      archivedCount,
    };
  }, [repos]);

  return (
    <div className="space-y-6">
      {/* Command analyzer hero */}
      <section className="bg-infra-grid overflow-hidden rounded-xl border border-line bg-surface shadow-panel">
        <div className="border-b border-line/70 px-6 py-4 sm:px-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <StatusTag kind="pulse">
                <span className="h-1.5 w-1.5 rounded-full bg-pulse" aria-hidden="true" />
                Heuristic Telemetry Engine
              </StatusTag>
              {systemHealth ? (
                <StatusTag kind={systemHealth.status === "healthy" ? "neutral" : "warn"}>
                  API: {systemHealth.status}
                  {systemHealth.github_auth_configured ? " · GitHub token active" : " · Public quota"}
                </StatusTag>
              ) : null}
            </div>
            <code className="hidden rounded border border-line bg-canvas/70 px-2 py-0.5 font-mono text-[11px] text-ink-muted md:inline">
              H = 0.30M + 0.25C + 0.25I + 0.20P
            </code>
          </div>
        </div>

        <div className="space-y-6 px-6 py-6 sm:px-8 sm:py-7">
          <div className="max-w-2xl space-y-2">
            <h1 className="text-2xl font-semibold tracking-[-0.025em] text-ink sm:text-[28px] sm:leading-tight">
              Repository health analytics for open-source maintainers
            </h1>
            <p className="text-sm leading-relaxed text-ink-secondary">
              Measure maintenance cadence, contributor concentration, issue backlog, pull request
              turnaround, and evidence-backed improvements from live GitHub REST API data.
            </p>
          </div>

          <RepoAnalyzeForm onSuccess={() => void loadDashboard()} />
        </div>
      </section>

      {/* Real fleet summary strip when snapshots exist; otherwise scoring architecture overview */}
      {fleetSummary ? (
        <section
          aria-label="Tracked repository summary"
          className="grid gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2 lg:grid-cols-4"
        >
          <div className="bg-surface px-5 py-4">
            <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">
              Analyzed Repositories
            </p>
            <p className="mt-1.5 tabular-nums text-2xl font-semibold tracking-tight text-ink">
              {fleetSummary.total}
            </p>
            <p className="mt-0.5 text-[11px] text-ink-muted">persisted local snapshots</p>
          </div>
          <div className="bg-surface px-5 py-4">
            <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">
              Mean Heuristic Score
            </p>
            <p className="mt-1.5 tabular-nums text-2xl font-semibold tracking-tight text-ink">
              {fleetSummary.meanScore !== null ? fleetSummary.meanScore.toFixed(1) : "N/A"}
              {fleetSummary.meanScore !== null ? (
                <span className="ml-1 text-xs font-normal text-ink-muted">/ 100</span>
              ) : null}
            </p>
            <p className="mt-0.5 text-[11px] text-ink-muted">
              across {fleetSummary.scoredCount} scored repo(s)
            </p>
          </div>
          <div className="bg-surface px-5 py-4">
            <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">
              Avg Data Completeness
            </p>
            <p className="mt-1.5 tabular-nums text-2xl font-semibold tracking-tight text-ink">
              {fleetSummary.meanCompleteness}%
            </p>
            <p className="mt-0.5 text-[11px] text-ink-muted">weighted signal coverage</p>
          </div>
          <div className="bg-surface px-5 py-4">
            <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">
              Archived Repositories
            </p>
            <p className="mt-1.5 tabular-nums text-2xl font-semibold tracking-tight text-ink">
              {fleetSummary.archivedCount}
            </p>
            <p className="mt-0.5 text-[11px] text-ink-muted">read-only on GitHub</p>
          </div>
        </section>
      ) : (
        <section
          aria-label="Health scoring dimensions"
          className="grid gap-px overflow-hidden rounded-lg border border-line bg-line sm:grid-cols-2 lg:grid-cols-4"
        >
          {PILLARS.map(({ icon: Icon, code, label, weight, detail }) => (
            <div key={label} className="bg-surface px-5 py-4">
              <div className="mb-2.5 flex items-center justify-between">
                <span className="inline-flex items-center gap-2">
                  <Icon className="h-3.5 w-3.5 text-pulse" aria-hidden="true" />
                  <span className="font-mono text-[11px] font-semibold text-ink-secondary">
                    {code}
                  </span>
                </span>
                <span className="rounded border border-line bg-surface-subtle px-1.5 py-0.5 font-mono text-[10px] font-medium text-ink-secondary">
                  {weight}
                </span>
              </div>
              <h2 className="text-xs font-semibold text-ink">{label}</h2>
              <p className="mt-1 text-[11px] leading-relaxed text-ink-muted">{detail}</p>
            </div>
          ))}
        </section>
      )}

      {/* Persisted repositories table */}
      <RecentReposPanel
        items={repos}
        loading={loading}
        error={error}
        onRetry={() => void loadDashboard()}
      />
    </div>
  );
}
