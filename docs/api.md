# OpenPulse API Reference (`v1`)

Base path: `/api/v1`

## Error Envelope

All error responses (`4xx`, `5xx`) use a consistent envelope:

```json
{
  "error": {
    "code": "invalid_repository_url",
    "message": "Query strings are not supported. Use https://github.com/owner/repo.",
    "details": null
  }
}
```

Common status codes:
- `404` (`repository_not_found`): Public repository not found on GitHub or not yet analyzed.
- `422` (`invalid_repository_url` / `validation_error`): Rejected URL format or invalid request body/params.
- `429` (`github_rate_limited`): GitHub primary or secondary rate limit reached (`Retry-After` header included when known).
- `502` (`github_upstream_error`): GitHub outage, unexpected redirect, or network failure.
- `503` (`database_unavailable`): Persistence layer unavailable.
- `504` (`github_timeout`): Request to `api.github.com` timed out.

## Endpoints

### `GET /api/v1/health`
Returns service readiness, methodology version, database connectivity status, and whether `GITHUB_TOKEN` is configured (boolean only—never exposes secrets).

### `GET /api/v1/repositories?limit=20`
Lists previously analyzed repositories sorted by `last_analyzed_at` descending. `limit` ranges from `1` to `100`.

### `POST /api/v1/repositories/analyze`
Validates a canonical public GitHub repository URL, fetches telemetry from `https://api.github.com` (unless a cached report exists inside `ANALYSIS_CACHE_TTL_SECONDS` and `force_refresh` is `false`), computes heuristic health metrics and deterministic recommendations, persists the snapshot, and returns the combined payload.

Request body:
```json
{
  "url": "https://github.com/fastapi/fastapi",
  "force_refresh": false
}
```

### `GET /api/v1/repositories/{owner}/{name}`
Returns persisted repository metadata and the latest health report summary.

### `GET /api/v1/repositories/{owner}/{name}/health`
Returns the latest overall heuristic score, `data_completeness_pct`, disclaimer, four dimension breakdowns with per-signal weights/explanations/sample sizes, warnings, and historical report points.

### `GET /api/v1/repositories/{owner}/{name}/contributors`
Returns sampled contributor totals, human/bot counts, `top_contributor_share_pct`, `bus_factor_50`, `effective_contributors`, `hhi_index`, truncation indicator, and minimal contributor rows.

### `GET /api/v1/repositories/{owner}/{name}/activity`
Returns 52-week commit activity series (plus 12-week summary), issue management sample summary, and pull request responsiveness sample summary.

### `GET /api/v1/repositories/{owner}/{name}/recommendations`
Returns deterministic rule findings sorted by severity (`critical`, `high`, `medium`, `low`, `info`), each with `rule_id`, `dimension`, `summary`, `evidence`, and `suggested_action`.
