"use client";

import type { ContributorItem } from "@openpulse/shared-types";
import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface ContributorDistributionChartProps {
  contributors: ContributorItem[];
}

export function ContributorDistributionChart({
  contributors,
}: ContributorDistributionChartProps) {
  const topHumans = contributors.filter((c) => !c.is_bot).slice(0, 10);

  if (!topHumans.length) {
    return (
      <div className="flex h-60 items-center justify-center rounded-md border border-dashed border-line-strong bg-surface-subtle text-xs text-ink-muted">
        No human contributor distribution available.
      </div>
    );
  }

  const chartData = topHumans.map((item) => ({
    login: item.login.length > 16 ? `${item.login.slice(0, 15)}…` : item.login,
    fullLogin: item.login,
    share: item.share_pct,
    contributions: item.contributions,
  }));

  const maxShare = Math.max(...chartData.map((d) => d.share), 10);
  const domainMax = Math.min(100, Math.ceil((maxShare * 1.18) / 10) * 10);

  return (
    <div
      className="h-72 w-full"
      role="img"
      aria-label="Top human contributors share of commits bar chart"
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={chartData}
          layout="vertical"
          margin={{ top: 4, right: 44, left: 12, bottom: 4 }}
        >
          <CartesianGrid stroke="#1b2538" strokeDasharray="3 3" horizontal={false} />
          <XAxis
            type="number"
            domain={[0, domainMax]}
            unit="%"
            tick={{ fill: "#8496ad", fontSize: 10 }}
            tickLine={false}
            axisLine={{ stroke: "#293852" }}
          />
          <YAxis
            type="category"
            dataKey="login"
            width={116}
            tick={{ fill: "#cbd5e1", fontSize: 11 }}
            tickLine={false}
            axisLine={false}
          />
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
            formatter={(value: number, _name, item) => {
              const contribs = (item?.payload as { contributions?: number } | undefined)
                ?.contributions;
              return [`${value.toFixed(1)}% (${contribs ?? 0} commits)`, "Share"];
            }}
            labelFormatter={(_label, payload) => {
              const first = payload?.[0]?.payload as { fullLogin?: string } | undefined;
              return first?.fullLogin ?? "";
            }}
          />
          <Bar dataKey="share" name="Share %" fill="#16a34a" radius={[0, 3, 3, 0]} maxBarSize={18}>
            <LabelList
              dataKey="share"
              position="right"
              formatter={(value: number) => `${value.toFixed(1)}%`}
              style={{ fill: "#9fb0c7", fontSize: 10, fontFamily: "ui-monospace, monospace" }}
            />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
