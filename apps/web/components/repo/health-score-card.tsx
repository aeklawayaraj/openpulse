import type { HealthReportResponse } from "@openpulse/shared-types";
import { Info } from "lucide-react";

import { Notice } from "@/components/ui/notice";
import { Panel, PanelBody } from "@/components/ui/panel";
import { StatusTag, type TagKind } from "@/components/ui/status-tag";
import {
  formatScore,
  formatScoreDecimal,
  formatTimestamp,
  formatWeight,
  scoreLabel,
  scoreTone,
} from "@/lib/format";

function ringStrokeColor(score: number | null): string {
  const tone = scoreTone(score);
  if (tone === "good") return "#22c55e";
  if (tone === "warn") return "#f59e0b";
  if (tone === "bad") return "#f43f5e";
  return "#475569";
}

function tagKindForScore(score: number | null): TagKind {
  const tone = scoreTone(score);
  if (tone === "good") return "pulse";
  if (tone === "warn") return "warn";
  if (tone === "bad") return "bad";
  return "neutral";
}

function miniBarClass(score: number | null): string {
  const tone = scoreTone(score);
  if (tone === "good") return "bg-pulse";
  if (tone === "warn") return "bg-amber-400";
  if (tone === "bad") return "bg-rose-400";
  return "bg-line-strong";
}

interface HealthScoreCardProps {
  health: HealthReportResponse;
}

export function HealthScoreCard({ health }: HealthScoreCardProps) {
  const radius = 50;
  const circumference = 2 * Math.PI * radius;
  const pct = health.overall_score !== null ? Math.max(0, Math.min(100, health.overall_score)) : 0;
  const strokeDashoffset = circumference - (pct / 100) * circumference;
  const strokeColor = ringStrokeColor(health.overall_score);

  return (
    <Panel className="overflow-hidden">
      <PanelBody className="flex flex-col gap-6 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-col items-start gap-6 sm:flex-row sm:items-center">
          {/* Precision radial gauge */}
          <div className="relative flex h-32 w-32 shrink-0 items-center justify-center rounded-full border border-line/70 bg-surface-subtle">
            <svg className="h-32 w-32 -rotate-90" viewBox="0 0 120 120" aria-hidden="true">
              <circle
                cx="60"
                cy="60"
                r={radius}
                fill="none"
                stroke="#1b2538"
                strokeWidth="7"
              />
              <circle
                cx="60"
                cy="60"
                r={radius}
                fill="none"
                stroke="#293852"
                strokeWidth="1"
                strokeDasharray="1.5 6.35"
              />
              <circle
                cx="60"
                cy="60"
                r={radius}
                fill="none"
                stroke={strokeColor}
                strokeWidth="7"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={health.overall_score !== null ? strokeDashoffset : circumference}
              />
            </svg>
            <div className="absolute flex flex-col items-center text-center">
              <span className="sr-only">
                {health.overall_score !== null
                  ? `Heuristic health score ${formatScoreDecimal(health.overall_score)} out of 100`
                  : "Health score unavailable"}
              </span>
              <span
                aria-hidden="true"
                className="tabular-nums text-[32px] font-semibold leading-none tracking-tight text-ink"
              >
                {formatScore(health.overall_score)}
              </span>
              <span
                aria-hidden="true"
                className="mt-1 font-mono text-[10px] uppercase tracking-widest text-ink-muted"
              >
                / 100
              </span>
            </div>
          </div>

          <div className="space-y-2.5">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-base font-semibold tracking-tight text-ink">
                Heuristic Repository Health Score
              </h2>
              <StatusTag kind={tagKindForScore(health.overall_score)}>
                {scoreLabel(health.overall_score)}
              </StatusTag>
              {health.cached ? <StatusTag kind="info">Cached snapshot</StatusTag> : null}
            </div>
            <p className="max-w-xl text-xs leading-relaxed text-ink-secondary">
              {health.disclaimer}
            </p>
            <dl className="flex flex-wrap items-center gap-x-4 gap-y-1.5 pt-1 text-[11px] text-ink-muted">
              <div>
                <dt className="inline">Methodology </dt>
                <dd className="inline font-mono text-ink-secondary">v{health.methodology_version}</dd>
              </div>
              <div>
                <dt className="inline">Analyzed </dt>
                <dd className="inline text-ink-secondary">{formatTimestamp(health.analyzed_at)}</dd>
              </div>
              <div>
                <dt className="inline">API calls </dt>
                <dd className="inline font-mono text-ink-secondary">{health.github_api_calls}</dd>
              </div>
              {health.rate_limit_remaining !== null ? (
                <div>
                  <dt className="inline">Quota left </dt>
                  <dd className="inline font-mono text-ink-secondary">
                    {health.rate_limit_remaining}
                  </dd>
                </div>
              ) : null}
            </dl>
          </div>
        </div>

        {/* Right telemetry well: completeness + compact real dimension matrix */}
        <div className="w-full shrink-0 space-y-3 rounded-lg border border-line bg-surface-subtle p-4 lg:w-72">
          <div>
            <div className="mb-1.5 flex items-center justify-between text-xs">
              <span className="font-medium text-ink-secondary">Data Completeness</span>
              <span className="tabular-nums font-mono font-semibold text-ink">
                {health.data_completeness_pct}%
              </span>
            </div>
            <div
              className="h-1.5 w-full overflow-hidden rounded-full bg-surface-elevated"
              role="progressbar"
              aria-valuenow={health.data_completeness_pct}
              aria-valuemin={0}
              aria-valuemax={100}
              aria-label="Data completeness percentage"
            >
              <div
                className="h-full rounded-full bg-pulse transition-all"
                style={{ width: `${Math.max(0, Math.min(100, health.data_completeness_pct))}%` }}
              />
            </div>
            <p className="mt-1.5 text-[11px] text-ink-muted">
              {health.available_dimensions}/{health.total_dimensions} dimensions scored; unavailable
              dimensions are renormalized.
            </p>
          </div>

          {health.dimensions.length > 0 ? (
            <div className="space-y-1.5 border-t border-line/70 pt-2.5">
              {health.dimensions.map((dim) => (
                <div key={dim.key} className="grid grid-cols-[1fr_56px_38px] items-center gap-2 text-[11px]">
                  <span className="truncate text-ink-secondary">
                    {dim.label}
                    <span className="ml-1 font-mono text-[10px] text-ink-muted">
                      ({formatWeight(dim.effective_weight ?? dim.base_weight)})
                    </span>
                  </span>
                  <div className="h-1 overflow-hidden rounded-full bg-surface-elevated" aria-hidden="true">
                    <div
                      className={`h-full rounded-full ${miniBarClass(dim.score)}`}
                      style={{
                        width:
                          dim.score !== null
                            ? `${Math.max(0, Math.min(100, dim.score))}%`
                            : "0%",
                      }}
                    />
                  </div>
                  <span className="text-right font-mono tabular-nums text-ink">
                    {dim.score !== null ? formatScore(dim.score) : "N/A"}
                  </span>
                </div>
              ))}
            </div>
          ) : null}
        </div>
      </PanelBody>

      {health.warnings.length > 0 ? (
        <div className="border-t border-line/80 bg-surface-subtle/40 px-5 py-3">
          <Notice kind="info" role="status" className="py-2 text-xs">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <ul className="list-inside list-disc space-y-0.5">
              {health.warnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          </Notice>
        </div>
      ) : null}
    </Panel>
  );
}
