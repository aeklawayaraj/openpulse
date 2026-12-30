import { expect, test } from "@playwright/test";

test("dashboard validates URL input and renders mocked repository flow end to end", async ({
  page,
}) => {
  await page.route("**/api/v1/health", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        status: "healthy",
        app: "OpenPulse API",
        version: "0.1.0",
        methodology_version: "1.0.0",
        database: "connected",
        github_auth_configured: false,
        timestamp: "2026-06-15T12:00:00Z",
      }),
    }),
  );

  await page.route("**/api/v1/repositories?*", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ items: [], total: 0 }),
    }),
  );

  const bundle = {
    repository: {
      owner: "acme",
      name: "demo-lib",
      full_name: "acme/demo-lib",
      html_url: "https://github.com/acme/demo-lib",
      description: "Playwright end-to-end test fixture repository",
      primary_language: "TypeScript",
      topics: ["testing"],
      license_spdx: "Apache-2.0",
      default_branch: "main",
      stars_count: 512,
      forks_count: 42,
      watchers_count: 20,
      open_issues_count: 6,
      size_kb: 320,
      is_archived: false,
      is_fork: false,
      has_issues: true,
      created_at_gh: "2024-01-01T00:00:00Z",
      pushed_at_gh: "2026-06-14T00:00:00Z",
      updated_at_gh: "2026-06-14T00:00:00Z",
      community_health_pct: 90,
      has_readme: true,
      has_contributing: true,
      has_code_of_conduct: false,
      has_issue_template: true,
      has_pr_template: true,
      last_analyzed_at: "2026-06-15T12:00:00Z",
    },
    health: {
      repository: "acme/demo-lib",
      report_id: 7,
      methodology_version: "1.0.0",
      analysis_window_days: 90,
      analyzed_at: "2026-06-15T12:00:00Z",
      cached: false,
      overall_score: 79.2,
      data_completeness_pct: 100,
      available_dimensions: 4,
      total_dimensions: 4,
      disclaimer: "Heuristic indicator only.",
      dimensions: [
        {
          key: "maintenance",
          label: "Maintenance Activity",
          score: 88,
          base_weight: 0.3,
          effective_weight: 0.3,
          status: "available",
          sample_size: 12,
          measurement_window_days: 90,
          explanation: "Consistent commits.",
          unavailable_reason: null,
          signals: [],
        },
      ],
      warnings: [],
      github_api_calls: 6,
      rate_limit_remaining: 54,
      history: [],
    },
    contributors: {
      repository: "acme/demo-lib",
      report_id: 7,
      analyzed_at: "2026-06-15T12:00:00Z",
      total_fetched: 2,
      human_contributors: 2,
      bot_contributors: 0,
      truncated: false,
      total_human_contributions: 100,
      top_contributor_share_pct: 55,
      bus_factor_50: 1,
      effective_contributors: 1.98,
      hhi_index: 0.505,
      contributors: [
        { login: "alice", contributions: 55, is_bot: false, rank: 1, share_pct: 55, avatar_url: null },
        { login: "bob", contributions: 45, is_bot: false, rank: 2, share_pct: 45, avatar_url: null },
      ],
      note: null,
    },
    activity: {
      repository: "acme/demo-lib",
      report_id: 7,
      analyzed_at: "2026-06-15T12:00:00Z",
      analysis_window_days: 90,
      commit_activity_available: true,
      commit_activity_note: null,
      total_commits_12w: 36,
      active_weeks_12w: 11,
      total_commits_52w: 120,
      weekly_commits: [{ week_start: "2026-06-01", total: 5 }],
      issues: {
        sample_size: 10,
        open_count: 3,
        closed_count: 7,
        closure_ratio_pct: 70,
        median_close_days: 4.5,
        stale_open_count: 0,
        stale_open_pct: 0,
        truncated: false,
        issues_enabled: true,
        note: null,
      },
      pull_requests: {
        sample_size: 8,
        open_count: 1,
        closed_count: 7,
        merged_count: 6,
        draft_open_count: 0,
        merge_ratio_pct: 85.7,
        median_close_hours: 18.0,
        median_first_review_hours: 6.0,
        first_review_sample_size: 4,
        stale_open_count: 0,
        stale_open_pct: 0,
        truncated: false,
        note: null,
      },
    },
    recommendations: {
      repository: "acme/demo-lib",
      report_id: 7,
      analyzed_at: "2026-06-15T12:00:00Z",
      methodology_version: "1.0.0",
      recommendations: [
        {
          rule_id: "missing_code_of_conduct",
          severity: "low",
          dimension: "governance",
          title: "Missing Code of Conduct",
          summary: "GitHub community profile did not detect CODE_OF_CONDUCT.md.",
          evidence: { has_code_of_conduct: false },
          suggested_action: "Add CODE_OF_CONDUCT.md with a private reporting contact.",
        },
      ],
    },
  };

  await page.route("**/api/v1/repositories/analyze", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(bundle),
    }),
  );
  await page.route("**/api/v1/repositories/acme/demo-lib", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ repository: bundle.repository, latest_report: bundle.health }),
    }),
  );
  await page.route("**/api/v1/repositories/acme/demo-lib/contributors", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(bundle.contributors),
    }),
  );
  await page.route("**/api/v1/repositories/acme/demo-lib/activity", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(bundle.activity),
    }),
  );
  await page.route("**/api/v1/repositories/acme/demo-lib/recommendations", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify(bundle.recommendations),
    }),
  );

  await page.goto("/");
  await expect(page.getByText(/Repository health analytics for open-source maintainers/i)).toBeVisible();

  await page.getByLabel(/Public GitHub repository URL/i).fill("https://github.com/acme/demo-lib");
  await page.getByRole("button", { name: /Analyze Repo/i }).click();

  await expect(page).toHaveURL(/\/repos\/acme\/demo-lib/);
  await expect(page.getByRole("heading", { name: "acme/demo-lib" })).toBeVisible();
  await expect(page.getByText("100%")).toBeVisible();

  await page.getByRole("tab", { name: /Recommendations/i }).click();
  await expect(page.getByText("Missing Code of Conduct")).toBeVisible();
});
