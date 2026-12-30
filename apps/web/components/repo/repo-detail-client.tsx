"use client";

import type {
  ActivityResponse,
  ContributorsResponse,
  HealthReportResponse,
  RecommendationsResponse,
  RepositoryMetadata,
} from "@openpulse/shared-types";
import * as Tabs from "@radix-ui/react-tabs";
import {
  AlertCircle,
  ArrowLeft,
  Check,
  CircleDot,
  ExternalLink,
  GitFork,
  Minus,
  RefreshCw,
  Scale,
  Star,
} from "lucide-react";
import Link from "next/link";
import * as React from "react";

import { HealthHistoryChart } from "@/components/charts/health-history-chart";
import { ActivityPanel } from "@/components/repo/activity-panel";
import { ContributorsPanel } from "@/components/repo/contributors-panel";
import { DimensionBreakdownPanel } from "@/components/repo/dimension-breakdown-panel";
import { HealthScoreCard } from "@/components/repo/health-score-card";
import { RecommendationsPanel } from "@/components/repo/recommendations-panel";
import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { PlaceholderBlock } from "@/components/ui/placeholder";
import { StatusTag } from "@/components/ui/status-tag";
import {
  analyzeRepository,
  ApiClientError,
  getRepositoryActivity,
  getRepositoryContributors,
  getRepositoryOverview,
  getRepositoryRecommendations,
} from "@/lib/api";
import { formatCompactNumber, formatRelativeDate } from "@/lib/format";

interface RepoDetailClientProps {
  owner: string;
  name: string;
}

interface LoadedBundle {
  repository: RepositoryMetadata;
  health: HealthReportResponse;
  contributors: ContributorsResponse;
  activity: ActivityResponse;
  recommendations: RecommendationsResponse;
}

function RepoSkeleton() {
  return (
    <div className="space-y-6" aria-busy="true" aria-label="Loading repository report">
      <div className="space-y-2">
        <PlaceholderBlock className="h-5 w-32" />
        <PlaceholderBlock className="h-8 w-72" />
        <PlaceholderBlock className="h-4 w-96 max-w-full" />
      </div>
      <PlaceholderBlock className="h-44 w-full rounded-lg" />
      <div className="grid gap-4 md:grid-cols-2">
        <PlaceholderBlock className="h-56 w-full rounded-lg" />
        <PlaceholderBlock className="h-56 w-full rounded-lg" />
        <PlaceholderBlock className="h-56 w-full rounded-lg" />
        <PlaceholderBlock className="h-56 w-full rounded-lg" />
      </div>
    </div>
  );
}

const TAB_TRIGGER_CLASS =
  "rounded-md px-3.5 py-2 text-xs font-medium text-ink-secondary transition-colors hover:text-ink data-[state=active]:bg-surface-elevated data-[state=active]:text-ink data-[state=active]:border data-[state=active]:border-line-strong border border-transparent";

function safeGitHubHref(rawUrl: string, owner: string, name: string): string {
  try {
    const parsed = new URL(rawUrl);
    if (parsed.protocol === "https:" && parsed.hostname.toLowerCase() === "github.com") {
      return parsed.toString();
    }
  } catch {
    // Fall back to canonical GitHub URL constructed from route identifiers.
  }
  return `https://github.com/${encodeURIComponent(owner)}/${encodeURIComponent(name)}`;
}

export function RepoDetailClient({ owner, name }: RepoDetailClientProps) {
  const [data, setData] = React.useState<LoadedBundle | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [refreshing, setRefreshing] = React.useState(false);
  const [error, setError] = React.useState<{ message: string; status: number } | null>(null);
  const [refreshNotice, setRefreshNotice] = React.useState<{
    kind: "success" | "error";
    message: string;
  } | null>(null);
  const requestSeqRef = React.useRef(0);

  const loadRepo = React.useCallback(async () => {
    const requestId = ++requestSeqRef.current;
    setLoading(true);
    setError(null);
    setRefreshNotice(null);
    try {
      const fetchBundle = () =>
        Promise.all([
          getRepositoryOverview(owner, name),
          getRepositoryContributors(owner, name),
          getRepositoryActivity(owner, name),
          getRepositoryRecommendations(owner, name),
        ]);

      let [overview, contributors, activity, recommendations] = await fetchBundle();
      if (requestId !== requestSeqRef.current) return;

      // Guard against torn snapshots if a concurrent re-analysis landed mid-fetch.
      const expectedReportId = overview.latest_report?.report_id;
      if (
        expectedReportId !== undefined &&
        (contributors.report_id !== expectedReportId ||
          activity.report_id !== expectedReportId ||
          recommendations.report_id !== expectedReportId)
      ) {
        [overview, contributors, activity, recommendations] = await fetchBundle();
        if (requestId !== requestSeqRef.current) return;
      }

      if (!overview.latest_report) {
        setError({
          message: `No health report has been generated for ${owner}/${name} yet.`,
          status: 404,
        });
        setData(null);
        return;
      }
      setData({
        repository: overview.repository,
        health: overview.latest_report,
        contributors,
        activity,
        recommendations,
      });
    } catch (err) {
      if (requestId !== requestSeqRef.current) return;
      if (err instanceof ApiClientError) {
        setError({ message: err.message, status: err.status });
      } else {
        setError({ message: "Unable to load repository report.", status: 0 });
      }
      setData(null);
    } finally {
      if (requestId === requestSeqRef.current) {
        setLoading(false);
      }
    }
  }, [owner, name]);

  React.useEffect(() => {
    const seqRef = requestSeqRef;
    void loadRepo();
    return () => {
      seqRef.current += 1;
    };
  }, [loadRepo]);

  async function handleRunAnalysis(forceRefresh: boolean) {
    const requestId = ++requestSeqRef.current;
    setRefreshing(true);
    setRefreshNotice(null);
    setError(null);
    try {
      const result = await analyzeRepository(`https://github.com/${owner}/${name}`, forceRefresh);
      if (requestId !== requestSeqRef.current) return;
      setData({
        repository: result.repository,
        health: result.health,
        contributors: result.contributors,
        activity: result.activity,
        recommendations: result.recommendations,
      });
      setRefreshNotice({
        kind: "success",
        message: result.health.cached
          ? "Returned recent cached snapshot from the idempotency window."
          : "Fresh snapshot fetched from GitHub REST API and persisted.",
      });
    } catch (err) {
      if (requestId !== requestSeqRef.current) return;
      const msg =
        err instanceof ApiClientError
          ? err.message
          : "Failed to refresh repository data from GitHub.";
      if (data) {
        setRefreshNotice({ kind: "error", message: `Refresh failed: ${msg}` });
      } else {
        setError({
          message: msg,
          status: err instanceof ApiClientError ? err.status : 0,
        });
      }
    } finally {
      if (requestId === requestSeqRef.current) {
        setRefreshing(false);
      }
    }
  }

  if (loading) {
    return <RepoSkeleton />;
  }

  if (error || !data) {
    return (
      <div className="space-y-4">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs text-ink-secondary hover:text-ink"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to dashboard
        </Link>
        <Notice kind="error" role="alert">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <div className="space-y-3">
            <p className="font-medium text-rose-100">
              {error?.message ?? "Repository report not available."}
            </p>
            <div className="flex flex-wrap gap-2">
              {error?.status === 404 ? (
                <Button
                  size="sm"
                  onClick={() => void handleRunAnalysis(false)}
                  disabled={refreshing}
                >
                  <RefreshCw
                    className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
                    aria-hidden="true"
                  />
                  Analyze {owner}/{name} now
                </Button>
              ) : null}
              <Button tone="outline" size="sm" onClick={() => void loadRepo()}>
                Retry
              </Button>
            </div>
          </div>
        </Notice>
      </div>
    );
  }

  const { repository: repo, health, contributors, activity, recommendations } = data;

  return (
    <div className="space-y-6">
      {/* Header & metadata strip */}
      <div className="flex flex-col gap-4 border-b border-line pb-5 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-2">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-xs text-ink-muted hover:text-ink"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            All repositories
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-mono text-xl font-semibold tracking-tight text-ink sm:text-2xl">
              {repo.full_name}
            </h1>
            {repo.primary_language ? <StatusTag kind="neutral">{repo.primary_language}</StatusTag> : null}
            {repo.is_archived ? <StatusTag kind="warn">Archived</StatusTag> : null}
            {repo.is_fork ? <StatusTag kind="info">Fork</StatusTag> : null}
          </div>
          {repo.description ? (
            <p className="max-w-2xl text-sm leading-relaxed text-ink-secondary">
              {repo.description}
            </p>
          ) : null}
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 pt-1 text-xs text-ink-secondary tabular-nums">
            <span className="inline-flex items-center gap-1.5">
              <Star className="h-3.5 w-3.5 text-ink-muted" aria-hidden="true" />
              {formatCompactNumber(repo.stars_count)} stars
            </span>
            <span className="inline-flex items-center gap-1.5">
              <GitFork className="h-3.5 w-3.5 text-ink-muted" aria-hidden="true" />
              {formatCompactNumber(repo.forks_count)} forks
            </span>
            <span className="inline-flex items-center gap-1.5">
              <CircleDot className="h-3.5 w-3.5 text-ink-muted" aria-hidden="true" />
              {formatCompactNumber(repo.open_issues_count)} open issues/PRs
            </span>
            {repo.license_spdx ? (
              <span className="inline-flex items-center gap-1.5">
                <Scale className="h-3.5 w-3.5 text-ink-muted" aria-hidden="true" />
                {repo.license_spdx}
              </span>
            ) : null}
            <span className="text-ink-muted">
              Last push {formatRelativeDate(repo.pushed_at_gh)}
            </span>
          </div>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          <a
            href={safeGitHubHref(repo.html_url, repo.owner, repo.name)}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-9 items-center gap-1.5 rounded-md border border-line-strong bg-surface-elevated px-3 text-xs font-medium text-ink transition-colors hover:border-pulse/40 hover:text-pulse"
          >
            GitHub
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </a>
          <Button
            tone="secondary"
            size="sm"
            className="h-9"
            disabled={refreshing}
            onClick={() => void handleRunAnalysis(true)}
          >
            <RefreshCw
              className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
              aria-hidden="true"
            />
            {refreshing ? "Refreshing..." : "Re-analyze"}
          </Button>
        </div>
      </div>

      {refreshNotice ? (
        <Notice
          kind={refreshNotice.kind}
          role={refreshNotice.kind === "error" ? "alert" : "status"}
          className="py-2.5 text-xs"
        >
          <span>{refreshNotice.message}</span>
        </Notice>
      ) : null}

      {/* Overall score card */}
      <HealthScoreCard health={health} />

      {/* Real community profile checklist (only rendered when GitHub returned concrete booleans) */}
      {(repo.has_readme !== null ||
        repo.has_contributing !== null ||
        repo.has_code_of_conduct !== null ||
        repo.has_issue_template !== null ||
        repo.has_pr_template !== null) ? (
        <div
          aria-label="Community documentation checks"
          className="flex flex-wrap items-center gap-2 rounded-lg border border-line bg-surface px-4 py-2.5 text-[11px]"
        >
          <span className="mr-1 font-medium text-ink-muted">Community files:</span>
          {[
            { label: "README", present: repo.has_readme },
            { label: "CONTRIBUTING", present: repo.has_contributing },
            { label: "CODE_OF_CONDUCT", present: repo.has_code_of_conduct },
            { label: "Issue template", present: repo.has_issue_template },
            { label: "PR template", present: repo.has_pr_template },
          ]
            .filter((item) => item.present !== null)
            .map((item) => (
              <span
                key={item.label}
                className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 font-mono text-[10px] ${
                  item.present
                    ? "border-pulse-border bg-pulse-muted text-emerald-300"
                    : "border-line bg-surface-subtle text-ink-muted"
                }`}
              >
                {item.present ? (
                  <Check className="h-3 w-3" aria-hidden="true" />
                ) : (
                  <Minus className="h-3 w-3" aria-hidden="true" />
                )}
                {item.label}
                <span className="sr-only">{item.present ? " present" : " missing"}</span>
              </span>
            ))}
          {repo.community_health_pct !== null ? (
            <span className="ml-auto font-mono text-ink-secondary tabular-nums">
              GitHub profile: {repo.community_health_pct}%
            </span>
          ) : null}
        </div>
      ) : null}

      {/* Accessible tabbed breakdown */}
      <Tabs.Root defaultValue="overview" className="space-y-4">
        <Tabs.List
          aria-label="Repository analytics sections"
          className="flex flex-wrap gap-1 rounded-lg border border-line bg-surface p-1"
        >
          <Tabs.Trigger value="overview" className={TAB_TRIGGER_CLASS}>
            Dimension Breakdown
          </Tabs.Trigger>
          <Tabs.Trigger value="contributors" className={TAB_TRIGGER_CLASS}>
            Contributors ({contributors.human_contributors})
          </Tabs.Trigger>
          <Tabs.Trigger value="activity" className={TAB_TRIGGER_CLASS}>
            Commits, Issues &amp; PRs
          </Tabs.Trigger>
          <Tabs.Trigger value="recommendations" className={TAB_TRIGGER_CLASS}>
            Recommendations ({recommendations.recommendations.length})
          </Tabs.Trigger>
        </Tabs.List>

        <Tabs.Content value="overview" className="space-y-4 outline-none">
          <DimensionBreakdownPanel dimensions={health.dimensions} />
          <HealthHistoryChart history={health.history} />
        </Tabs.Content>

        <Tabs.Content value="contributors" className="outline-none">
          <ContributorsPanel data={contributors} />
        </Tabs.Content>

        <Tabs.Content value="activity" className="outline-none">
          <ActivityPanel activity={activity} />
        </Tabs.Content>

        <Tabs.Content value="recommendations" className="outline-none">
          <RecommendationsPanel data={recommendations} />
        </Tabs.Content>
      </Tabs.Root>
    </div>
  );
}
