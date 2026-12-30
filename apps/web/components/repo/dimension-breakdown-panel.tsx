import type { DimensionBreakdown, DimensionKey, DimensionStatus } from "@openpulse/shared-types";

import { Panel, PanelBody, PanelHeading, PanelSubtitle, PanelTitle } from "@/components/ui/panel";
import { StatusTag, type TagKind } from "@/components/ui/status-tag";
import { formatScoreDecimal, formatWeight, scoreTone } from "@/lib/format";

const DIMENSION_CODE: Record<DimensionKey, string> = {
  maintenance: "M",
  contributor_diversity: "C",
  issue_management: "I",
  pr_responsiveness: "P",
};

function statusTag(status: DimensionStatus): { kind: TagKind; label: string } {
  if (status === "available") return { kind: "pulse", label: "Available" };
  if (status === "partial") return { kind: "warn", label: "Partial data" };
  return { kind: "neutral", label: "Unavailable" };
}

function barColorClass(score: number | null): string {
  const tone = scoreTone(score);
  if (tone === "good") return "bg-pulse";
  if (tone === "warn") return "bg-amber-400";
  if (tone === "bad") return "bg-rose-400";
  return "bg-line-strong";
}

interface DimensionBreakdownPanelProps {
  dimensions: DimensionBreakdown[];
}

export function DimensionBreakdownPanel({ dimensions }: DimensionBreakdownPanelProps) {
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {dimensions.map((dim) => {
        const badge = statusTag(dim.status);
        const renormalized =
          dim.effective_weight !== null &&
          Math.abs(dim.effective_weight - dim.base_weight) > 0.005;

        return (
          <Panel key={dim.key} className="flex flex-col">
            <PanelHeading>
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="inline-flex h-5 w-5 items-center justify-center rounded border border-line bg-surface-subtle font-mono text-[10px] font-semibold text-ink-secondary">
                    {DIMENSION_CODE[dim.key]}
                  </span>
                  <PanelTitle>{dim.label}</PanelTitle>
                  <StatusTag kind={badge.kind}>{badge.label}</StatusTag>
                </div>
                <PanelSubtitle>
                  Base {formatWeight(dim.base_weight)} · Effective{" "}
                  <span className={`font-mono ${renormalized ? "text-amber-300" : "text-ink-secondary"}`}>
                    {formatWeight(dim.effective_weight)}
                  </span>
                  {dim.sample_size !== null ? (
                    <span className="font-mono text-ink-muted"> · n={dim.sample_size}</span>
                  ) : null}
                </PanelSubtitle>
              </div>
              <div className="text-right tabular-nums">
                <span className="text-2xl font-semibold leading-none tracking-tight text-ink">
                  {dim.score !== null ? formatScoreDecimal(dim.score) : "N/A"}
                </span>
                <span className="ml-0.5 font-mono text-[10px] text-ink-muted">/100</span>
              </div>
            </PanelHeading>
            <PanelBody className="flex flex-1 flex-col gap-4">
              <div
                className="h-1.5 w-full overflow-hidden rounded-full bg-surface-elevated"
                role="progressbar"
                aria-label={`${dim.label} score`}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={
                  dim.score !== null ? Math.round(Math.max(0, Math.min(100, dim.score))) : undefined
                }
                aria-valuetext={
                  dim.score !== null ? `${formatScoreDecimal(dim.score)} out of 100` : "Unavailable"
                }
              >
                <div
                  className={`h-full rounded-full transition-all ${barColorClass(dim.score)}`}
                  style={{
                    width:
                      dim.score !== null ? `${Math.max(0, Math.min(100, dim.score))}%` : "0%",
                  }}
                />
              </div>

              <p className="text-xs leading-relaxed text-ink-secondary">{dim.explanation}</p>

              {dim.unavailable_reason ? (
                <div className="rounded-md border border-dashed border-line-strong bg-surface-subtle p-3 text-xs leading-relaxed text-ink-muted">
                  {dim.unavailable_reason}
                </div>
              ) : null}

              {dim.signals.length > 0 ? (
                <div className="mt-auto overflow-hidden rounded-md border border-line/80 bg-surface-subtle/60">
                  <div className="divide-y divide-line/60">
                    {dim.signals.map((sig) => (
                      <div key={sig.key} className="px-3 py-2.5 text-xs">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-medium text-ink">{sig.label}</span>
                          <div className="flex items-center gap-3 tabular-nums font-mono text-[11px]">
                            <span className="text-ink-muted">
                              {sig.raw_value !== null
                                ? `${sig.raw_value}${sig.unit ? ` ${sig.unit}` : ""}`
                                : "N/A"}
                            </span>
                            <span className="min-w-[34px] text-right font-semibold text-ink">
                              {sig.score !== null ? formatScoreDecimal(sig.score) : "N/A"}
                            </span>
                          </div>
                        </div>
                        <p className="mt-1 text-[11px] leading-relaxed text-ink-muted">
                          {sig.explanation}
                          {sig.effective_weight !== null
                            ? ` (weight ${formatWeight(sig.effective_weight)})`
                            : ""}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              ) : null}
            </PanelBody>
          </Panel>
        );
      })}
    </div>
  );
}
