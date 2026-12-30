import type {
  ActivityResponse,
  AnalyzeRepositoryResponse,
  ApiErrorResponse,
  ContributorsResponse,
  HealthReportResponse,
  RecommendationsResponse,
  RepositoryListResponse,
  RepositoryOverviewResponse,
  SystemHealthResponse,
} from "@openpulse/shared-types";

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"
).replace(/\/+$/, "");

export class ApiClientError extends Error {
  public readonly status: number;
  public readonly code: string;
  public readonly details?: Record<string, unknown> | null;

  constructor(
    message: string,
    status: number,
    code: string,
    details?: Record<string, unknown> | null,
  ) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  timeoutMs = 25000,
): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      signal: controller.signal,
      headers: {
        Accept: "application/json",
        ...(init.body ? { "Content-Type": "application/json" } : {}),
        ...(init.headers ?? {}),
      },
      cache: "no-store",
    });

    if (!response.ok) {
      let message = `Request failed with status ${response.status}.`;
      let code = "request_failed";
      let details: Record<string, unknown> | null = null;
      try {
        const body = (await response.json()) as Partial<ApiErrorResponse>;
        if (body?.error?.message) {
          message = body.error.message;
          code = body.error.code || code;
          details = body.error.details ?? null;
        }
      } catch {
        // Leave fallback message when body is not JSON.
      }
      throw new ApiClientError(message, response.status, code, details);
    }

    return (await response.json()) as T;
  } catch (error) {
    if (error instanceof ApiClientError) {
      throw error;
    }
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiClientError(
        "The request timed out while waiting for OpenPulse API. Please try again.",
        504,
        "client_timeout",
      );
    }
    throw new ApiClientError(
      "Could not connect to the OpenPulse API server. Ensure the backend is running.",
      0,
      "network_error",
    );
  } finally {
    clearTimeout(timeout);
  }
}

export function getSystemHealth(): Promise<SystemHealthResponse> {
  return requestJson<SystemHealthResponse>("/api/v1/health", {}, 8000);
}

export function listRepositories(limit = 20): Promise<RepositoryListResponse> {
  return requestJson<RepositoryListResponse>(`/api/v1/repositories?limit=${limit}`);
}

export function analyzeRepository(
  url: string,
  forceRefresh = false,
): Promise<AnalyzeRepositoryResponse> {
  return requestJson<AnalyzeRepositoryResponse>(
    "/api/v1/repositories/analyze",
    {
      method: "POST",
      body: JSON.stringify({ url, force_refresh: forceRefresh }),
    },
    45000,
  );
}

function repoPath(owner: string, name: string): string {
  return `/api/v1/repositories/${encodeURIComponent(owner)}/${encodeURIComponent(name)}`;
}

export function getRepositoryOverview(
  owner: string,
  name: string,
): Promise<RepositoryOverviewResponse> {
  return requestJson<RepositoryOverviewResponse>(repoPath(owner, name));
}

export function getRepositoryHealth(
  owner: string,
  name: string,
): Promise<HealthReportResponse> {
  return requestJson<HealthReportResponse>(`${repoPath(owner, name)}/health`);
}

export function getRepositoryContributors(
  owner: string,
  name: string,
): Promise<ContributorsResponse> {
  return requestJson<ContributorsResponse>(`${repoPath(owner, name)}/contributors`);
}

export function getRepositoryActivity(
  owner: string,
  name: string,
): Promise<ActivityResponse> {
  return requestJson<ActivityResponse>(`${repoPath(owner, name)}/activity`);
}

export function getRepositoryRecommendations(
  owner: string,
  name: string,
): Promise<RecommendationsResponse> {
  return requestJson<RecommendationsResponse>(`${repoPath(owner, name)}/recommendations`);
}
