import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DashboardClient } from "@/components/dashboard/dashboard-client";
import { RepoDetailClient } from "@/components/repo/repo-detail-client";

const pushMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

const sampleRepoMeta = {
  owner: "acme",
  name: "pulse-core",
  full_name: "acme/pulse-core",
  html_url: "https://github.com/acme/pulse-core",
  description: "Telemetry core",
  primary_language: "Python",
  topics: ["python"],
  license_spdx: "Apache-2.0",
  default_branch: "main",
  stars_count: 1500,
  forks_count: 120,
  watchers_count: 45,
  open_issues_count: 12,
  size_kb: 400,
  is_archived: false,
  is_fork: false,
  has_issues: true,
  created_at_gh: "2024-01-01T00:00:00Z",
  pushed_at_gh: "2026-06-14T00:00:00Z",
  updated_at_gh: "2026-06-14T00:00:00Z",
  community_health_pct: 100,
  has_readme: true,
  has_contributing: true,
  has_code_of_conduct: true,
  has_issue_template: true,
  has_pr_template: true,
  last_analyzed_at: "2026-06-15T12:00:00Z",
};

const sampleHealth = {
  repository: "acme/pulse-core",
  report_id: 1,
  methodology_version: "1.0.0",
  analysis_window_days: 90,
  analyzed_at: "2026-06-15T12:00:00Z",
  cached: false,
  overall_score: 84.5,
  data_completeness_pct: 80,
  available_dimensions: 3,
  total_dimensions: 4,
  disclaimer: "Heuristic indicator only.",
  dimensions: [
    {
      key: "maintenance",
      label: "Maintenance Activity",
      score: 90,
      base_weight: 0.3,
      effective_weight: 0.375,
      status: "available",
      sample_size: 12,
      measurement_window_days: 90,
      explanation: "Active commits.",
      unavailable_reason: null,
      signals: [],
    },
    {
      key: "pr_responsiveness",
      label: "PR Responsiveness",
      score: null,
      base_weight: 0.2,
      effective_weight: null,
      status: "unavailable",
      sample_size: 1,
      measurement_window_days: 90,
      explanation: "Insufficient PR history.",
      unavailable_reason: "Need at least 3 PRs.",
      signals: [],
    },
  ],
  warnings: ["Weights were renormalized."],
  github_api_calls: 6,
  rate_limit_remaining: 54,
  history: [],
};

describe("DashboardClient states", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    pushMock.mockReset();
  });

  it("renders empty state when backend returns no analyzed repositories", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: string) => {
        if (input.includes("/api/v1/health")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                status: "healthy",
                app: "OpenPulse API",
                version: "0.1.0",
                methodology_version: "1.0.0",
                database: "connected",
                github_auth_configured: false,
                timestamp: "2026-06-15T12:00:00Z",
              }),
              { status: 200 },
            ),
          );
        }
        return Promise.resolve(
          new Response(JSON.stringify({ items: [], total: 0 }), { status: 200 }),
        );
      }),
    );

    render(<DashboardClient />);
    expect(await screen.findByText(/No repositories analyzed yet/i)).toBeInTheDocument();
    expect(screen.getByText(/API: healthy/i)).toBeInTheDocument();
  });

  it("validates malformed URL client-side and shows actionable error", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve(
          new Response(JSON.stringify({ items: [], total: 0 }), { status: 200 }),
        ),
      ),
    );
    const user = userEvent.setup();
    render(<DashboardClient />);

    const input = screen.getByLabelText(/Public GitHub repository URL/i);
    await user.type(input, "https://gitlab.com/acme/repo");
    await user.click(screen.getByRole("button", { name: /Analyze Repo/i }));

    expect(
      await screen.findByText(/Only github\.com repository URLs are accepted/i),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Retry$/i })).not.toBeInTheDocument();
    expect(pushMock).not.toHaveBeenCalled();
  });

  it("shows API error state with retry button when listing fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: string) => {
        if (input.includes("/api/v1/repositories")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({ error: { code: "database_unavailable", message: "DB offline." } }),
              { status: 503 },
            ),
          );
        }
        return Promise.reject(new Error("down"));
      }),
    );

    render(<DashboardClient />);
    expect(await screen.findByText(/DB offline\./i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Retry/i })).toBeInTheDocument();
  });

  it("submits valid repository URL and navigates to report page", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: string) => {
        if (input.includes("/api/v1/repositories/analyze")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                repository: sampleRepoMeta,
                health: sampleHealth,
                contributors: {
                  repository: "acme/pulse-core",
                  report_id: 1,
                  analyzed_at: "2026-06-15T12:00:00Z",
                  total_fetched: 0,
                  human_contributors: 0,
                  bot_contributors: 0,
                  truncated: false,
                  total_human_contributions: 0,
                  top_contributor_share_pct: null,
                  bus_factor_50: null,
                  effective_contributors: null,
                  hhi_index: null,
                  contributors: [],
                  note: null,
                },
                activity: {
                  repository: "acme/pulse-core",
                  report_id: 1,
                  analyzed_at: "2026-06-15T12:00:00Z",
                  analysis_window_days: 90,
                  commit_activity_available: false,
                  commit_activity_note: null,
                  total_commits_12w: null,
                  active_weeks_12w: null,
                  total_commits_52w: null,
                  weekly_commits: [],
                  issues: {
                    sample_size: 0,
                    open_count: 0,
                    closed_count: 0,
                    closure_ratio_pct: null,
                    median_close_days: null,
                    stale_open_count: 0,
                    stale_open_pct: null,
                    truncated: false,
                    issues_enabled: true,
                    note: null,
                  },
                  pull_requests: {
                    sample_size: 0,
                    open_count: 0,
                    closed_count: 0,
                    merged_count: 0,
                    draft_open_count: 0,
                    merge_ratio_pct: null,
                    median_close_hours: null,
                    median_first_review_hours: null,
                    first_review_sample_size: 0,
                    stale_open_count: 0,
                    stale_open_pct: null,
                    truncated: false,
                    note: null,
                  },
                },
                recommendations: {
                  repository: "acme/pulse-core",
                  report_id: 1,
                  analyzed_at: "2026-06-15T12:00:00Z",
                  methodology_version: "1.0.0",
                  recommendations: [],
                },
              }),
              { status: 200 },
            ),
          );
        }
        return Promise.resolve(
          new Response(JSON.stringify({ items: [], total: 0 }), { status: 200 }),
        );
      }),
    );

    const user = userEvent.setup();
    render(<DashboardClient />);

    const input = screen.getByLabelText(/Public GitHub repository URL/i);
    await user.type(input, "https://github.com/acme/pulse-core");
    await user.click(screen.getByRole("button", { name: /Analyze Repo/i }));

    await waitFor(() => {
      expect(pushMock).toHaveBeenCalledWith("/repos/acme/pulse-core");
    });
  });
});

describe("RepoDetailClient states", () => {
  it("displays repository metadata, score, completeness, and unavailable dimensions honestly", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: string) => {
        if (input.endsWith("/contributors")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                repository: "acme/pulse-core",
                report_id: 1,
                analyzed_at: "2026-06-15T12:00:00Z",
                total_fetched: 2,
                human_contributors: 2,
                bot_contributors: 0,
                truncated: false,
                total_human_contributions: 100,
                top_contributor_share_pct: 60,
                bus_factor_50: 1,
                effective_contributors: 1.9,
                hhi_index: 0.52,
                contributors: [
                  { login: "alice", contributions: 60, is_bot: false, rank: 1, share_pct: 60, avatar_url: null },
                  { login: "bob", contributions: 40, is_bot: false, rank: 2, share_pct: 40, avatar_url: null },
                ],
                note: null,
              }),
              { status: 200 },
            ),
          );
        }
        if (input.endsWith("/activity")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                repository: "acme/pulse-core",
                report_id: 1,
                analyzed_at: "2026-06-15T12:00:00Z",
                analysis_window_days: 90,
                commit_activity_available: false,
                commit_activity_note: "HTTP 202 pending",
                total_commits_12w: null,
                active_weeks_12w: null,
                total_commits_52w: null,
                weekly_commits: [],
                issues: {
                  sample_size: 0,
                  open_count: 0,
                  closed_count: 0,
                  closure_ratio_pct: null,
                  median_close_days: null,
                  stale_open_count: 0,
                  stale_open_pct: null,
                  truncated: false,
                  issues_enabled: true,
                  note: "No issues.",
                },
                pull_requests: {
                  sample_size: 0,
                  open_count: 0,
                  closed_count: 0,
                  merged_count: 0,
                  draft_open_count: 0,
                  merge_ratio_pct: null,
                  median_close_hours: null,
                  median_first_review_hours: null,
                  first_review_sample_size: 0,
                  stale_open_count: 0,
                  stale_open_pct: null,
                  truncated: false,
                  note: "No PRs.",
                },
              }),
              { status: 200 },
            ),
          );
        }
        if (input.endsWith("/recommendations")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                repository: "acme/pulse-core",
                report_id: 1,
                analyzed_at: "2026-06-15T12:00:00Z",
                methodology_version: "1.0.0",
                recommendations: [],
              }),
              { status: 200 },
            ),
          );
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({ repository: sampleRepoMeta, latest_report: sampleHealth }),
            { status: 200 },
          ),
        );
      }),
    );

    render(<RepoDetailClient owner="acme" name="pulse-core" />);
    expect(await screen.findByText("acme/pulse-core")).toBeInTheDocument();
    expect(screen.getByText("80%")).toBeInTheDocument();
    expect(screen.getAllByText("N/A").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(/Need at least 3 PRs\./i)).toBeInTheDocument();
    expect(
      screen.getByRole("progressbar", { name: /Maintenance Activity score/i }),
    ).toHaveAttribute("aria-valuenow", "90");
  });

  it("sanitizes unsafe external html_url values to canonical GitHub URL", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn((input: string) => {
        if (input.endsWith("/contributors")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                repository: "acme/pulse-core",
                report_id: 1,
                analyzed_at: "2026-06-15T12:00:00Z",
                total_fetched: 0,
                human_contributors: 0,
                bot_contributors: 0,
                truncated: false,
                total_human_contributions: 0,
                top_contributor_share_pct: null,
                bus_factor_50: null,
                effective_contributors: null,
                hhi_index: null,
                contributors: [],
                note: null,
              }),
              { status: 200 },
            ),
          );
        }
        if (input.endsWith("/activity")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                repository: "acme/pulse-core",
                report_id: 1,
                analyzed_at: "2026-06-15T12:00:00Z",
                analysis_window_days: 90,
                commit_activity_available: false,
                commit_activity_note: null,
                total_commits_12w: null,
                active_weeks_12w: null,
                total_commits_52w: null,
                weekly_commits: [],
                issues: {
                  sample_size: 0,
                  open_count: 0,
                  closed_count: 0,
                  closure_ratio_pct: null,
                  median_close_days: null,
                  stale_open_count: 0,
                  stale_open_pct: null,
                  truncated: false,
                  issues_enabled: true,
                  note: null,
                },
                pull_requests: {
                  sample_size: 0,
                  open_count: 0,
                  closed_count: 0,
                  merged_count: 0,
                  draft_open_count: 0,
                  merge_ratio_pct: null,
                  median_close_hours: null,
                  median_first_review_hours: null,
                  first_review_sample_size: 0,
                  stale_open_count: 0,
                  stale_open_pct: null,
                  truncated: false,
                  note: null,
                },
              }),
              { status: 200 },
            ),
          );
        }
        if (input.endsWith("/recommendations")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                repository: "acme/pulse-core",
                report_id: 1,
                analyzed_at: "2026-06-15T12:00:00Z",
                methodology_version: "1.0.0",
                recommendations: [],
              }),
              { status: 200 },
            ),
          );
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({
              repository: { ...sampleRepoMeta, html_url: "javascript:alert(1)" },
              latest_report: sampleHealth,
            }),
            { status: 200 },
          ),
        );
      }),
    );

    render(<RepoDetailClient owner="acme" name="pulse-core" />);
    const ghLink = await screen.findByRole("link", { name: /^GitHub$/i });
    expect(ghLink).toHaveAttribute("href", "https://github.com/acme/pulse-core");
  });
});
