"use client";

import type { RepositorySummaryItem } from "@openpulse/shared-types";
import {
  AlertCircle,
  ArrowUpRight,
  FolderGit2,
  GitFork,
  RefreshCw,
  Search,
  Star,
} from "lucide-react";
import Link from "next/link";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { Panel, PanelBody, PanelHeading, PanelSubtitle, PanelTitle } from "@/components/ui/panel";
import { PlaceholderBlock } from "@/components/ui/placeholder";
import { StatusTag, type TagKind } from "@/components/ui/status-tag";
import { formatCompactNumber, formatRelativeDate, formatScore, scoreTone } from "@/lib/format";

type SortMode = "recent" | "score_desc" | "score_asc" | "stars_desc";

function scoreTagKind(score: number | null): TagKind {
  const tone = scoreTone(score);
  if (tone === "good") return "pulse";
  if (tone === "warn") return "warn";
  if (tone === "bad") return "bad";
  return "neutral";
}

function scoreBarFill(score: number | null): string {
  const tone = scoreTone(score);
  if (tone === "good") return "bg-pulse";
  if (tone === "warn") return "bg-amber-400";
  if (tone === "bad") return "bg-rose-400";
  return "bg-line-strong";
}

interface RecentReposPanelProps {
  items: RepositorySummaryItem[];
  loading: boolean;
  error: string | null;
  onRetry: () => void;
}

export function RecentReposPanel({
  items,
  loading,
  error,
  onRetry,
}: RecentReposPanelProps) {
  const [query, setQuery] = React.useState("");
  const [sortMode, setSortMode] = React.useState<SortMode>("recent");

  const visibleItems = React.useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = q
      ? items.filter(
          (repo) =>
            repo.full_name.toLowerCase().includes(q) ||
            (repo.primary_language?.toLowerCase().includes(q) ?? false) ||
            (repo.description?.toLowerCase().includes(q) ?? false),
        )
      : items;

    const sorted = [...filtered];
    if (sortMode === "score_desc") {
      sorted.sort((a, b) => (b.overall_score ?? -1) - (a.overall_score ?? -1));
    } else if (sortMode === "score_asc") {
      sorted.sort((a, b) => (a.overall_score ?? 999) - (b.overall_score ?? 999));
    } else if (sortMode === "stars_desc") {
      sorted.sort((a, b) => b.stars_count - a.stars_count);
    } else {
      sorted.sort(
        (a, b) =>
          new Date(b.last_analyzed_at).getTime() - new Date(a.last_analyzed_at).getTime(),
      );
    }
    return sorted;
  }, [items, query, sortMode]);

  return (
    <Panel>
      <PanelHeading className="items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <PanelTitle>Tracked Repositories</PanelTitle>
            {items.length > 0 ? (
              <span className="rounded border border-line bg-surface-subtle px-1.5 py-0.5 font-mono text-[10px] tabular-nums text-ink-muted">
                {visibleItems.length}/{items.length}
              </span>
            ) : null}
          </div>
          <PanelSubtitle>
            Persisted snapshots fetched from the official GitHub REST API.
          </PanelSubtitle>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {items.length >= 2 ? (
            <>
              <div className="relative">
                <Search
                  className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted"
                  aria-hidden="true"
                />
                <input
                  type="search"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder="Filter repositories..."
                  aria-label="Filter analyzed repositories"
                  className="h-8 w-44 rounded-md border border-line bg-canvas/80 pl-8 pr-2.5 text-xs text-ink placeholder:text-ink-muted focus:border-pulse/60 sm:w-52"
                />
              </div>
              <label htmlFor="repo-sort-select" className="sr-only">
                Sort repositories
              </label>
              <select
                id="repo-sort-select"
                value={sortMode}
                onChange={(event) => setSortMode(event.target.value as SortMode)}
                className="h-8 rounded-md border border-line bg-canvas/80 px-2.5 text-xs text-ink-secondary focus:border-pulse/60"
              >
                <option value="recent">Recent first</option>
                <option value="score_desc">Score: high to low</option>
                <option value="score_asc">Score: low to high</option>
                <option value="stars_desc">Most stars</option>
              </select>
            </>
          ) : null}
          <Button tone="secondary" size="sm" onClick={onRetry} disabled={loading}>
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} aria-hidden="true" />
            Refresh
          </Button>
        </div>
      </PanelHeading>

      <PanelBody className="p-0">
        {loading ? (
          <div className="divide-y divide-line/50" aria-busy="true" aria-label="Loading repositories">
            {[0, 1, 2, 3].map((row) => (
              <div key={row} className="grid grid-cols-12 items-center gap-4 px-5 py-3.5">
                <div className="col-span-5 space-y-1.5 sm:col-span-4">
                  <PlaceholderBlock className="h-3.5 w-40" />
                  <PlaceholderBlock className="h-2.5 w-56 max-w-full" />
                </div>
                <PlaceholderBlock className="col-span-3 h-5 w-20 sm:col-span-2" />
                <PlaceholderBlock className="col-span-2 hidden h-3 w-16 sm:block" />
                <PlaceholderBlock className="col-span-2 hidden h-3 w-16 md:block" />
                <PlaceholderBlock className="col-span-4 ml-auto h-3 w-12 sm:col-span-2" />
              </div>
            ))}
          </div>
        ) : error ? (
          <div className="p-5">
            <Notice kind="error" role="alert">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <div className="flex flex-1 flex-wrap items-center justify-between gap-3">
                <span>{error}</span>
                <Button tone="outline" size="sm" onClick={onRetry}>
                  Retry
                </Button>
              </div>
            </Notice>
          </div>
        ) : items.length === 0 ? (
          <div className="flex flex-col items-center justify-center px-6 py-14 text-center">
            <span className="mb-3.5 flex h-11 w-11 items-center justify-center rounded-lg border border-line bg-surface-subtle text-ink-muted">
              <FolderGit2 className="h-5 w-5" aria-hidden="true" />
            </span>
            <p className="text-sm font-medium text-ink">No repositories analyzed yet</p>
            <p className="mt-1.5 max-w-md text-xs leading-relaxed text-ink-muted">
              Submit any public GitHub repository URL above to fetch live metadata, compute
              explainable heuristic health metrics, and store a snapshot for future review.
            </p>
          </div>
        ) : visibleItems.length === 0 ? (
          <div className="flex flex-col items-center justify-center px-6 py-10 text-center">
            <p className="text-xs font-medium text-ink-secondary">
              No analyzed repositories match &ldquo;{query.trim()}&rdquo;.
            </p>
            <button
              type="button"
              onClick={() => setQuery("")}
              className="mt-2 text-xs font-medium text-pulse hover:underline"
            >
              Clear filter
            </button>
          </div>
        ) : (
          <div
            className="overflow-x-auto"
            role="region"
            aria-label="Previously analyzed repositories table"
            tabIndex={0}
          >
            <table className="w-full border-collapse text-left text-xs">
              <caption className="sr-only">Previously analyzed GitHub repositories</caption>
              <thead>
                <tr className="border-b border-line bg-surface-subtle/80 text-[10px] font-medium uppercase tracking-wider text-ink-muted">
                  <th scope="col" className="px-5 py-2.5">Repository</th>
                  <th scope="col" className="px-4 py-2.5">Health Score</th>
                  <th scope="col" className="px-4 py-2.5">Completeness</th>
                  <th scope="col" className="hidden px-4 py-2.5 md:table-cell">Language</th>
                  <th scope="col" className="hidden px-4 py-2.5 sm:table-cell">Stars / Forks</th>
                  <th scope="col" className="hidden px-4 py-2.5 lg:table-cell">Analyzed</th>
                  <th scope="col" className="px-5 py-2.5 text-right">Report</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line/60">
                {visibleItems.map((repo) => (
                  <tr
                    key={repo.full_name}
                    className="group transition-colors hover:bg-surface-elevated/60"
                  >
                    <td className="px-5 py-3.5">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link
                          href={`/repos/${encodeURIComponent(repo.owner)}/${encodeURIComponent(repo.name)}`}
                          className="font-mono text-xs font-medium text-ink transition-colors group-hover:text-pulse"
                        >
                          {repo.full_name}
                        </Link>
                        {repo.is_archived ? (
                          <StatusTag kind="warn">Archived</StatusTag>
                        ) : null}
                      </div>
                      {repo.description ? (
                        <p className="mt-0.5 line-clamp-1 max-w-sm text-[11px] text-ink-muted">
                          {repo.description}
                        </p>
                      ) : null}
                    </td>
                    <td className="px-4 py-3.5 tabular-nums">
                      <div className="flex items-center gap-2.5">
                        <StatusTag kind={scoreTagKind(repo.overall_score)}>
                          {repo.overall_score !== null ? `${formatScore(repo.overall_score)} / 100` : "N/A"}
                        </StatusTag>
                        <div className="hidden h-1 w-14 overflow-hidden rounded-full bg-surface-elevated xl:block" aria-hidden="true">
                          <div
                            className={`h-full rounded-full ${scoreBarFill(repo.overall_score)}`}
                            style={{
                              width:
                                repo.overall_score !== null
                                  ? `${Math.max(0, Math.min(100, repo.overall_score))}%`
                                  : "0%",
                            }}
                          />
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3.5 tabular-nums text-ink-secondary">
                      <span>{repo.data_completeness_pct}%</span>
                      <span className="ml-1.5 text-[11px] text-ink-muted">
                        ({repo.available_dimensions}/{repo.total_dimensions})
                      </span>
                    </td>
                    <td className="hidden px-4 py-3.5 text-ink-secondary md:table-cell">
                      {repo.primary_language ? (
                        <span className="rounded border border-line bg-surface-subtle px-1.5 py-0.5 font-mono text-[10px] text-ink-secondary">
                          {repo.primary_language}
                        </span>
                      ) : (
                        <span className="text-ink-muted">—</span>
                      )}
                    </td>
                    <td className="hidden px-4 py-3.5 tabular-nums text-ink-secondary sm:table-cell">
                      <span className="inline-flex items-center gap-1">
                        <Star className="h-3 w-3 text-ink-muted" aria-hidden="true" />
                        {formatCompactNumber(repo.stars_count)}
                      </span>
                      <span className="mx-1.5 text-line-strong">/</span>
                      <span className="inline-flex items-center gap-1">
                        <GitFork className="h-3 w-3 text-ink-muted" aria-hidden="true" />
                        {formatCompactNumber(repo.forks_count)}
                      </span>
                    </td>
                    <td className="hidden px-4 py-3.5 text-ink-muted lg:table-cell">
                      {formatRelativeDate(repo.last_analyzed_at)}
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <Link
                        href={`/repos/${encodeURIComponent(repo.owner)}/${encodeURIComponent(repo.name)}`}
                        className="inline-flex items-center gap-1 font-medium text-pulse transition-colors hover:text-emerald-300"
                      >
                        Open
                        <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </PanelBody>
    </Panel>
  );
}
