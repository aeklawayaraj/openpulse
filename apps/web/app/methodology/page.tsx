import type { Metadata } from "next";
import Link from "next/link";

import { Notice } from "@/components/ui/notice";
import { Panel, PanelBody, PanelHeading, PanelSubtitle, PanelTitle } from "@/components/ui/panel";

export const metadata: Metadata = {
  title: "Methodology",
  description: "OpenPulse heuristic scoring methodology v1.0.0 and missing-data rules.",
};

const DIMENSION_SPECS = [
  {
    name: "Maintenance Activity (M)",
    weight: "30%",
    signals: [
      "Push recency (35%): days since last repository push (<=7d = 100, 30d = 80, 90d = 50, 180d = 20, >730d = 0).",
      "Commit volume (35%): total commits over last 12 weeks (>=60 = 100, 24 = 75, 12 = 55, 4 = 30, 0 = 0).",
      "Weekly consistency (30%): share of the last 12 weeks containing at least one commit.",
    ],
  },
  {
    name: "Contributor Diversity (C)",
    weight: "25%",
    signals: [
      "Top contributor share (40%): all-time commits by the most active human contributor divided by sampled human commits (<=25% = 100, 50% = 70, 75% = 35, 100% = 5).",
      "Effective contributors (35%): inverse Herfindahl-Hirschman Index (1 / HHI), measuring effective equally active human contributors (>=15 = 100, 8 = 80, 4 = 55, 1 = 10).",
      "Bus factor 50% (25%): minimum count of top human contributors accounting for at least 50% of sampled commits (1 = 15, 2 = 45, 3 = 70, 4 = 85, >=5 = 100).",
    ],
  },
  {
    name: "Issue Management (I)",
    weight: "25%",
    signals: [
      "Closure ratio (40%): closed non-PR issues divided by sampled issues (requires >=3 issues).",
      "Median resolution speed (35%): median days from creation to close across >=2 closed issues.",
      "Stale open issues (25%): share of sampled open issues untouched for more than 90 days.",
    ],
  },
  {
    name: "PR Responsiveness (P)",
    weight: "20%",
    signals: [
      "Turnaround speed (45%): median hours from PR creation to merge/close across >=2 closed PRs.",
      "First-review latency (30%): median hours to earliest human non-author review prioritizing merged/closed non-draft PRs (omitted if <2 reviewed PRs).",
      "Stale open PRs (25%): share of sampled open PRs untouched for more than 30 days.",
    ],
  },
];

export default function MethodologyPage() {
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <p className="font-mono text-xs text-pulse">Methodology v1.0.0</p>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">
          Health Scoring Methodology
        </h1>
        <p className="max-w-3xl text-sm leading-relaxed text-ink-secondary">
          OpenPulse combines four deterministic dimensions into a single heuristic indicator:
        </p>
        <div className="inline-block rounded-md border border-line-strong bg-surface px-4 py-2 font-mono text-sm text-ink">
          H = 0.30M + 0.25C + 0.25I + 0.20P
        </div>
      </div>

      <Notice kind="warn" role="note">
        <p className="text-xs leading-relaxed">
          <strong>Important disclaimer:</strong> OpenPulse scores are heuristic indicators computed
          from bounded samples of the public GitHub REST API. They are not objective scientific
          measurements and cannot evaluate code correctness, security posture, architecture quality,
          or the value of stable, mature software that requires infrequent updates.
        </p>
      </Notice>

      <div className="grid gap-4 md:grid-cols-2">
        {DIMENSION_SPECS.map((dim) => (
          <Panel key={dim.name}>
            <PanelHeading>
              <PanelTitle>{dim.name}</PanelTitle>
              <span className="font-mono text-xs text-pulse">Weight {dim.weight}</span>
            </PanelHeading>
            <PanelBody>
              <ul className="list-inside list-disc space-y-2 text-xs leading-relaxed text-ink-secondary">
                {dim.signals.map((sig) => (
                  <li key={sig}>{sig}</li>
                ))}
              </ul>
            </PanelBody>
          </Panel>
        ))}
      </div>

      <Panel>
        <PanelHeading>
          <div>
            <PanelTitle>Missing Data &amp; Renormalization Rules</PanelTitle>
            <PanelSubtitle>Insufficient telemetry is never treated as zero.</PanelSubtitle>
          </div>
        </PanelHeading>
        <PanelBody className="space-y-2.5 text-xs leading-relaxed text-ink-secondary">
          <p>
            If a dimension lacks enough data (for example, issues are disabled, a repository is
            empty, GitHub returns HTTP 202 while computing commit statistics, or fewer than 3
            issues/PRs exist in the sample), that dimension is marked{" "}
            <code className="rounded bg-surface-elevated px-1 py-0.5 font-mono text-ink">
              unavailable
            </code>
            .
          </p>
          <p>
            Effective weights are renormalized across the remaining available dimensions so they
            continue summing to 100%, and the exact effective weights, sample sizes, and data
            completeness percentage are displayed alongside the score.
          </p>
          <p>
            Bot accounts (accounts with type <code>Bot</code> or logins ending in{" "}
            <code>[bot]</code>) are excluded from human contributor concentration scoring.
          </p>
          <p className="pt-2">
            <Link href="/" className="font-medium text-pulse hover:underline">
              Return to the repository analyzer
            </Link>
          </p>
        </PanelBody>
      </Panel>
    </div>
  );
}
