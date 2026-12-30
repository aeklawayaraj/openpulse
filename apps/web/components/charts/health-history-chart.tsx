"use client";

import type { HealthHistoryPoint } from "@openpulse/shared-types";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { Panel, PanelBody, PanelHeading, PanelSubtitle, PanelTitle } from "@/components/ui/panel";

interface HealthHistoryChartProps {
  history: HealthHistoryPoint[];
}

/**
 * Renders only when at least two real persisted snapshots exist.
 */
export function HealthHistoryChart({ history }: HealthHistoryChartProps) {
  const points = history.filter((pt) => pt.overall_score !== null);
  if (points.length < 2) {
    return null;
  }

  const chartData = points.map((pt, index) => ({
    label: `#${pt.report_id}`,
    order: index + 1,
    date: new Date(pt.analyzed_at).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
    }),
    fullTimestamp: new Date(pt.analyzed_at).toLocaleString("en-US", {
      year: "numeric",
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }),
    score: pt.overall_score as number,
    completeness: pt.data_completeness_pct,
    version: pt.methodology_version,
  }));

  return (
    <Panel>
      <PanelHeading>
        <div>
          <PanelTitle>Snapshot History Trend</PanelTitle>
          <PanelSubtitle>
            Persisted heuristic scores across {chartData.length} real analyses of this repository.
          </PanelSubtitle>
        </div>
      </PanelHeading>
      <PanelBody>
        <div className="h-44 w-full" role="img" aria-label="Historical health score trend chart">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
              <defs>
                <linearGradient id="openpulseScoreFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#22c55e" stopOpacity={0.22} />
                  <stop offset="95%" stopColor="#22c55e" stopOpacity={0.01} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#1b2538" strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="date"
                tick={{ fill: "#8496ad", fontSize: 10 }}
                tickLine={false}
                axisLine={{ stroke: "#293852" }}
              />
              <YAxis
                domain={[0, 100]}
                tick={{ fill: "#8496ad", fontSize: 10 }}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip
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
                    fullTimestamp?: string;
                    label?: string;
                  } | undefined;
                  return first ? `${first.fullTimestamp ?? ""} (${first.label ?? ""})` : "";
                }}
                formatter={(value, _name, item) => {
                  const numeric = Number(value);
                  const display = Number.isFinite(numeric) ? numeric.toFixed(1) : String(value);
                  const extra = item?.payload as { completeness?: number; version?: string } | undefined;
                  return [
                    `${display} / 100 (${extra?.completeness ?? 0}% complete, v${extra?.version ?? "?"})`,
                    "Score",
                  ];
                }}
              />
              <Area
                type="monotone"
                dataKey="score"
                name="Score"
                stroke="#22c55e"
                strokeWidth={2}
                fill="url(#openpulseScoreFill)"
                dot={{ r: 3, fill: "#0b111d", stroke: "#22c55e", strokeWidth: 2 }}
                activeDot={{ r: 4, fill: "#22c55e" }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </PanelBody>
    </Panel>
  );
}
