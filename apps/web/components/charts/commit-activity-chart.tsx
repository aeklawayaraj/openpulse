"use client";

import type { WeeklyCommitPoint } from "@openpulse/shared-types";
import * as React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

type CommitRange = "12w" | "52w";

interface CommitActivityChartProps {
  data: WeeklyCommitPoint[];
}

export function CommitActivityChart({ data }: CommitActivityChartProps) {
  const [range, setRange] = React.useState<CommitRange>(data.length > 12 ? "52w" : "12w");

  const visiblePoints = React.useMemo(() => {
    if (range === "12w") return data.slice(-12);
    return data;
  }, [data, range]);

  const activeWindowStart = React.useMemo(() => {
    const startIdx = Math.max(0, visiblePoints.length - 12);
    return startIdx;
  }, [visiblePoints.length]);

  const stats = React.useMemo(() => {
    if (visiblePoints.length === 0) return { total: 0, average: 0, peak: 0 };
    const total = visiblePoints.reduce((sum, pt) => sum + pt.total, 0);
    const peak = visiblePoints.reduce((max, pt) => Math.max(max, pt.total), 0);
    return { total, average: total / visiblePoints.length, peak };
  }, [visiblePoints]);

  if (!data.length) {
    return (
      <div className="flex h-56 items-center justify-center rounded-md border border-dashed border-line-strong bg-surface-subtle text-xs text-ink-muted">
        No weekly commit data available from GitHub.
      </div>
    );
  }

  const chartData = visiblePoints.map((point, index) => ({
    week: point.week_start.slice(5), // MM-DD
    fullDate: point.week_start,
    commits: point.total,
    inScoringWindow: index >= activeWindowStart,
  }));

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-x-5 gap-y-1 text-[11px] text-ink-muted tabular-nums">
          <span>
            Total: <span className="font-mono font-medium text-ink">{stats.total}</span> commits
          </span>
          <span>
            Avg: <span className="font-mono font-medium text-ink">{stats.average.toFixed(1)}</span>/wk
          </span>
          <span>
            Peak: <span className="font-mono font-medium text-ink">{stats.peak}</span>/wk
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-sm bg-pulse" aria-hidden="true" />
            12w scoring window
          </span>
          {range === "52w" && data.length > 12 ? (
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-sm bg-emerald-900" aria-hidden="true" />
              Prior weeks
            </span>
          ) : null}
        </div>

        {data.length > 12 ? (
          <div
            role="group"
            aria-label="Commit chart range"
            className="inline-flex rounded-md border border-line bg-surface-subtle p-0.5 text-[11px]"
          >
            {(["12w", "52w"] as const).map((option) => (
              <button
                key={option}
                type="button"
                aria-pressed={range === option}
                onClick={() => setRange(option)}
                className={`rounded px-2.5 py-1 font-mono transition-colors ${
                  range === option
                    ? "bg-surface-elevated text-ink shadow-sm"
                    : "text-ink-muted hover:text-ink-secondary"
                }`}
              >
                {option}
              </button>
            ))}
          </div>
        ) : null}
      </div>

      <div className="h-64 w-full" role="img" aria-label={`Weekly commit activity chart (${range})`}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
            <CartesianGrid stroke="#1b2538" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="week"
              tick={{ fill: "#8496ad", fontSize: 10 }}
              tickLine={false}
              axisLine={{ stroke: "#293852" }}
              minTickGap={24}
            />
            <YAxis
              allowDecimals={false}
              tick={{ fill: "#8496ad", fontSize: 10 }}
              tickLine={false}
              axisLine={false}
            />
            {stats.average > 0 ? (
              <ReferenceLine
                y={stats.average}
                stroke="#8496ad"
                strokeDasharray="4 4"
                strokeOpacity={0.55}
              />
            ) : null}
            <Tooltip
              cursor={{ fill: "rgba(34, 197, 94, 0.08)" }}
              contentStyle={{
                backgroundColor: "#0b111d",
                border: "1px solid #293852",
                borderRadius: "6px",
                fontSize: "12px",
                color: "#e8eef8",
                boxShadow: "0 8px 24px rgba(0,0,0,0.45)",
              }}
              labelStyle={{ color: "#9fb0c7", marginBottom: "2px", fontSize: "11px" }}
              labelFormatter={(_label, payload) => {
                const first = payload?.[0]?.payload as {
                  fullDate?: string;
                  inScoringWindow?: boolean;
                } | undefined;
                if (!first?.fullDate) return "";
                return `Week of ${first.fullDate}${first.inScoringWindow ? " · scoring window" : ""}`;
              }}
            />
            <Bar dataKey="commits" name="Commits" radius={[2, 2, 0, 0]} maxBarSize={24}>
              {chartData.map((entry) => (
                <Cell
                  key={entry.fullDate}
                  fill={entry.inScoringWindow ? "#22c55e" : "#14532d"}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
