/**
 * Shared TypeScript contracts mirroring apps/api Pydantic v2 schemas.
 * All scores are heuristic indicators (0-100), not objective scientific measurements.
 */

export type DimensionKey =
  | "maintenance"
  | "contributor_diversity"
  | "issue_management"
  | "pr_responsiveness";

export type DimensionStatus = "available" | "partial" | "unavailable";

export type RecommendationSeverity =
  | "critical"
  | "high"
  | "medium"
  | "low"
  | "info";

export interface ApiErrorDetail {
  code: string;
  message: string;
  details?: Record<string, unknown> | null;
}

export interface ApiErrorResponse {
  error: ApiErrorDetail;
}

export interface SystemHealthResponse {
  status: "healthy" | "degraded";
  app: string;
  version: string;
  methodology_version: string;
  database: "connected" | "unavailable";
  github_auth_configured: boolean;
  timestamp: string;
}

export interface AnalyzeRepositoryRequest {
  url: string;
  force_refresh?: boolean;
}

export interface RepositoryMetadata {
  owner: string;
  name: string;
  full_name: string;
  html_url: string;
  description: string | null;
  primary_language: string | null;
  topics: string[];
  license_spdx: string | null;
  default_branch: string | null;
  stars_count: number;
  forks_count: number;
  watchers_count: number;
  open_issues_count: number;
  size_kb: number;
  is_archived: boolean;
  is_fork: boolean;
  has_issues: boolean;
  created_at_gh: string | null;
  pushed_at_gh: string | null;
  updated_at_gh: string | null;
  community_health_pct: number | null;
  has_readme: boolean | null;
  has_contributing: boolean | null;
  has_code_of_conduct: boolean | null;
  has_issue_template: boolean | null;
  has_pr_template: boolean | null;
  last_analyzed_at: string | null;
}

export interface SignalScore {
  key: string;
  label: string;
  score: number | null;
  weight: number;
  effective_weight: number | null;
  raw_value: number | string | null;
  unit: string | null;
  sample_size: number | null;
  status: DimensionStatus;
  explanation: string;
}

export interface DimensionBreakdown {
  key: DimensionKey;
  label: string;
  score: number | null;
  base_weight: number;
  effective_weight: number | null;
  status: DimensionStatus;
  sample_size: number | null;
  measurement_window_days: number;
  explanation: string;
  unavailable_reason: string | null;
  signals: SignalScore[];
}

export interface HealthHistoryPoint {
  report_id: number;
  analyzed_at: string;
  overall_score: number | null;
  data_completeness_pct: number;
  methodology_version: string;
}

export interface HealthReportResponse {
  repository: string;
  report_id: number;
  methodology_version: string;
  analysis_window_days: number;
  analyzed_at: string;
  cached: boolean;
  overall_score: number | null;
  data_completeness_pct: number;
  available_dimensions: number;
  total_dimensions: number;
  disclaimer: string;
  dimensions: DimensionBreakdown[];
  warnings: string[];
  github_api_calls: number;
  rate_limit_remaining: number | null;
  history: HealthHistoryPoint[];
}

export interface ContributorItem {
  login: string;
  contributions: number;
  is_bot: boolean;
  rank: number;
  share_pct: number;
  avatar_url: string | null;
}

export interface ContributorsResponse {
  repository: string;
  report_id: number;
  analyzed_at: string;
  total_fetched: number;
  human_contributors: number;
  bot_contributors: number;
  truncated: boolean;
  total_human_contributions: number;
  top_contributor_share_pct: number | null;
  bus_factor_50: number | null;
  effective_contributors: number | null;
  hhi_index: number | null;
  contributors: ContributorItem[];
  note: string | null;
}

export interface WeeklyCommitPoint {
  week_start: string;
  total: number;
}

export interface IssueSummary {
  sample_size: number;
  open_count: number;
  closed_count: number;
  closure_ratio_pct: number | null;
  median_close_days: number | null;
  stale_open_count: number;
  stale_open_pct: number | null;
  truncated: boolean;
  issues_enabled: boolean;
  note: string | null;
}

export interface PullRequestSummary {
  sample_size: number;
  open_count: number;
  closed_count: number;
  merged_count: number;
  draft_open_count: number;
  merge_ratio_pct: number | null;
  median_close_hours: number | null;
  median_first_review_hours: number | null;
  first_review_sample_size: number;
  stale_open_count: number;
  stale_open_pct: number | null;
  truncated: boolean;
  note: string | null;
}

export interface ActivityResponse {
  repository: string;
  report_id: number;
  analyzed_at: string;
  analysis_window_days: number;
  commit_activity_available: boolean;
  commit_activity_note: string | null;
  total_commits_12w: number | null;
  active_weeks_12w: number | null;
  total_commits_52w: number | null;
  weekly_commits: WeeklyCommitPoint[];
  issues: IssueSummary;
  pull_requests: PullRequestSummary;
}

export interface RecommendationItem {
  rule_id: string;
  severity: RecommendationSeverity;
  dimension: DimensionKey | "governance" | "data_quality";
  title: string;
  summary: string;
  evidence: Record<string, unknown>;
  suggested_action: string;
}

export interface RecommendationsResponse {
  repository: string;
  report_id: number;
  analyzed_at: string;
  methodology_version: string;
  recommendations: RecommendationItem[];
}

export interface RepositorySummaryItem {
  owner: string;
  name: string;
  full_name: string;
  html_url: string;
  description: string | null;
  primary_language: string | null;
  stars_count: number;
  forks_count: number;
  open_issues_count: number;
  is_archived: boolean;
  overall_score: number | null;
  data_completeness_pct: number;
  available_dimensions: number;
  total_dimensions: number;
  methodology_version: string;
  last_analyzed_at: string;
}

export interface RepositoryListResponse {
  items: RepositorySummaryItem[];
  total: number;
}

export interface RepositoryOverviewResponse {
  repository: RepositoryMetadata;
  latest_report: HealthReportResponse | null;
}

export interface AnalyzeRepositoryResponse {
  repository: RepositoryMetadata;
  health: HealthReportResponse;
  contributors: ContributorsResponse;
  activity: ActivityResponse;
  recommendations: RecommendationsResponse;
}
