import type { ContributorsResponse } from "@openpulse/shared-types";

import { ContributorDistributionChart } from "@/components/charts/contributor-distribution-chart";
import { Panel, PanelBody, PanelHeading, PanelSubtitle, PanelTitle } from "@/components/ui/panel";
import { StatusTag } from "@/components/ui/status-tag";
import { formatCompactNumber, formatPercent } from "@/lib/format";

interface ContributorsPanelProps {
  data: ContributorsResponse;
}

export function ContributorsPanel({ data }: ContributorsPanelProps) {
  return (
    <div className="space-y-5">
      {/* Concentration metrics strip */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-lg border border-line bg-surface p-4">
          <p className="text-[11px] text-ink-muted">Human Contributors (Sampled)</p>
          <p className="mt-1 tabular-nums text-2xl font-semibold text-ink">
            {data.human_contributors}
            {data.truncated ? "+" : ""}
          </p>
          <p className="mt-0.5 text-[11px] text-ink-muted">
            {data.bot_contributors} bot account(s) excluded
          </p>
        </div>
        <div className="rounded-lg border border-line bg-surface p-4">
          <p className="text-[11px] text-ink-muted">Top Contributor Share</p>
          <p className="mt-1 tabular-nums text-2xl font-semibold text-ink">
            {formatPercent(data.top_contributor_share_pct)}
          </p>
          <p className="mt-0.5 text-[11px] text-ink-muted">
            of {formatCompactNumber(data.total_human_contributions)} human commits
          </p>
        </div>
        <div className="rounded-lg border border-line bg-surface p-4">
          <p className="text-[11px] text-ink-muted">Bus Factor (50%)</p>
          <p className="mt-1 tabular-nums text-2xl font-semibold text-ink">
            {data.bus_factor_50 !== null ? data.bus_factor_50 : "N/A"}
          </p>
          <p className="mt-0.5 text-[11px] text-ink-muted">
            contributors covering &gt;=50% of commits
          </p>
        </div>
        <div className="rounded-lg border border-line bg-surface p-4">
          <p className="text-[11px] text-ink-muted">Effective Contributors (1/HHI)</p>
          <p className="mt-1 tabular-nums text-2xl font-semibold text-ink">
            {data.effective_contributors !== null ? data.effective_contributors.toFixed(1) : "N/A"}
          </p>
          <p className="mt-0.5 text-[11px] text-ink-muted">
            {data.hhi_index !== null ? `HHI ${data.hhi_index.toFixed(3)}` : "Concentration index"}
          </p>
        </div>
      </div>

      {/* Distribution chart */}
      <Panel>
        <PanelHeading>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <PanelTitle>Contribution Distribution (Top 10 Human Accounts)</PanelTitle>
              {data.truncated ? <StatusTag kind="warn">Capped sample</StatusTag> : null}
            </div>
            <PanelSubtitle>
              {data.note ?? "Percentage share of commits across sampled human contributors."}
            </PanelSubtitle>
          </div>
        </PanelHeading>
        <PanelBody>
          <ContributorDistributionChart contributors={data.contributors} />
        </PanelBody>
      </Panel>

      {/* Contributor table */}
      <Panel>
        <PanelHeading>
          <div>
            <PanelTitle>Sampled Contributors</PanelTitle>
            <PanelSubtitle>
              Minimal public login and commit counts only; personal contact details are not stored.
            </PanelSubtitle>
          </div>
        </PanelHeading>
        <PanelBody className="p-0">
          {data.contributors.length === 0 ? (
            <div className="p-6 text-center text-xs text-ink-muted">
              No contributors available for this repository snapshot.
            </div>
          ) : (
            <div
              className="max-h-96 overflow-auto"
              role="region"
              aria-label="Sampled contributors table"
              tabIndex={0}
            >
              <table className="w-full border-collapse text-left text-xs">
                <caption className="sr-only">Sampled contributors and commit shares</caption>
                <thead className="sticky top-0 bg-surface-subtle">
                  <tr className="border-b border-line text-[11px] uppercase tracking-wider text-ink-muted">
                    <th scope="col" className="px-5 py-2.5 font-medium">Rank</th>
                    <th scope="col" className="px-4 py-2.5 font-medium">Account</th>
                    <th scope="col" className="px-4 py-2.5 font-medium">Type</th>
                    <th scope="col" className="px-4 py-2.5 text-right font-medium">Commits</th>
                    <th scope="col" className="px-5 py-2.5 text-right font-medium">Share</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line/60">
                  {data.contributors.map((item) => (
                    <tr key={item.login} className="hover:bg-surface-elevated/50">
                      <td className="px-5 py-2.5 tabular-nums text-ink-muted">#{item.rank}</td>
                      <td className="px-4 py-2.5 font-mono text-ink">{item.login}</td>
                      <td className="px-4 py-2.5">
                        <StatusTag kind={item.is_bot ? "info" : "neutral"}>
                          {item.is_bot ? "Bot" : "Human"}
                        </StatusTag>
                      </td>
                      <td className="px-4 py-2.5 text-right tabular-nums text-ink-secondary">
                        {formatCompactNumber(item.contributions)}
                      </td>
                      <td className="px-5 py-2.5 text-right tabular-nums text-ink-secondary">
                        {item.is_bot ? "excl." : formatPercent(item.share_pct)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </PanelBody>
      </Panel>
    </div>
  );
}
