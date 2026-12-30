# Health Scoring Methodology (`v1.0.0`)

> **Disclaimer:** OpenPulse health scores are heuristic indicators calculated from bounded samples of public GitHub REST API data. They are **not** objective scientific measurements or authoritative assessments of code quality, security posture, architecture, or maintainer effort.

## Composite Formula

```text
H = 0.30 * M + 0.25 * C + 0.25 * I + 0.20 * P
```

Each dimension produces a deterministic score from `0` to `100` using piecewise-linear interpolation between documented control points.

| Dimension | Key | Base Weight |
|---|---|---:|
| Maintenance Activity | `maintenance` | 30% |
| Contributor Diversity | `contributor_diversity` | 25% |
| Issue Management | `issue_management` | 25% |
| PR Responsiveness | `pr_responsiveness` | 20% |

## Missing-Data & Renormalization Rules

- Insufficient or missing data is **never treated as zero**.
- If a dimension cannot be reliably calculated, its status is marked `unavailable`, its score is `null`, and its weight is redistributed proportionally across the remaining available dimensions:
  ```text
  effective_weight_i = base_weight_i / sum(base_weight_j for available j)
  ```
- Within each dimension, if an optional signal (such as commit stats HTTP 202 or PR first-review timestamps) is unavailable, the dimension is marked `partial` (when remaining signals suffice) and signal weights are renormalized across available signals.
- `data_completeness_pct` reports the weighted fraction of signals actually available (0–100%).
- If zero dimensions are available (e.g., an empty repository with no push history, contributors, issues, or PRs), `overall_score` is `null`.

## Dimension Definitions

### 1. Maintenance Activity (`M`, weight 0.30)

Window: 90 days / 12 most recent weeks from `/stats/commit_activity`.

| Signal | Signal Weight | Control Points `(raw -> score)` |
|---|---:|---|
| Push recency (days since `pushed_at`) | 35% | `0..7d -> 100`, `30d -> 80`, `90d -> 50`, `180d -> 20`, `365d -> 5`, `>=730d -> 0` |
| Commit volume (12-week total) | 35% | `0 -> 0`, `1 -> 10`, `4 -> 30`, `12 -> 55`, `24 -> 75`, `>=60 -> 100` |
| Weekly consistency (active weeks / 12) | 30% | Linear `(active_weeks / week_count) * 100` |

Archived repositories are scored honestly from actual historical timestamps/commits and flagged with a `high`-severity `repo_archived` recommendation.

### 2. Contributor Diversity (`C`, weight 0.25)

Scope: **all-time** commit counts from GitHub's `/contributors` endpoint (bounded by `GITHUB_MAX_CONTRIBUTOR_PAGES`). Bot accounts (`type == "Bot"`, logins ending in `[bot]`, or known dependency bots) are excluded from diversity scoring (`share_pct: 0.0`) and reported separately in `bot_contributors`.

| Signal | Signal Weight | Control Points `(raw -> score)` |
|---|---:|---|
| Top contributor share (`max / total`) | 40% | `<=0.25 -> 100`, `0.50 -> 70`, `0.75 -> 35`, `0.90 -> 15`, `1.0 -> 5` |
| Effective contributors (`1 / HHI`) | 35% | `1 -> 10`, `2 -> 25`, `4 -> 55`, `8 -> 80`, `>=15 -> 100` |
| Bus factor (50% commit share threshold) | 25% | `1 -> 15`, `2 -> 45`, `3 -> 70`, `4 -> 85`, `>=5 -> 100` |

When contributor pagination hits `GITHUB_MAX_CONTRIBUTOR_PAGES`, the dimension status is marked `partial` and `truncated: true`.

### 3. Issue Management (`I`, weight 0.25)

Scope: most recently updated items from `/issues?state=all&sort=updated` (not strictly bounded to 90 days on low-activity repos). Pull requests returned by GitHub's `/issues` endpoint are filtered out using `"pull_request" not in item`; if PRs consume most of the capped sample, a warning is emitted.

- Unavailable if `has_issues == false` or fewer than **3** non-PR issues are present.
- `median_close_days` requires at least **2** closed issues.

| Signal | Signal Weight | Control Points `(raw -> score)` |
|---|---:|---|
| Closure ratio (`closed / total`) | 40% | `0 -> 0`, `0.20 -> 30`, `0.40 -> 55`, `0.60 -> 80`, `>=0.80 -> 100` |
| Median close time (days) | 35% | `<=3d -> 100`, `14d -> 80`, `30d -> 60`, `90d -> 30`, `180d -> 10`, `>=365d -> 5` |
| Stale open issues (`updated_at > 90d`) | 25% | `0% -> 100`, `20% -> 85`, `50% -> 50`, `80% -> 20`, `100% -> 0` |

### 4. PR Responsiveness (`P`, weight 0.20)

- Unavailable if fewer than **3** pull requests are present.
- `median_close_hours` requires at least **2** closed/merged PRs.
- `median_first_review_hours` prioritizes closed/merged non-draft PRs (up to `GITHUB_MAX_PR_REVIEW_LOOKUPS`), excludes both author and bot reviews, and requires at least **2** human non-author reviews; otherwise omitted and weights renormalized.

| Signal | Signal Weight | Control Points `(raw -> score)` |
|---|---:|---|
| Median merge/close time (hours) | 45% | `<=12h -> 100`, `48h -> 85`, `168h -> 65`, `720h -> 35`, `2160h -> 15`, `>=4320h -> 5` |
| Median first non-author review (hours) | 30% | `<=8h -> 100`, `24h -> 88`, `72h -> 65`, `168h -> 40`, `>=720h -> 15` |
| Stale open PRs (`updated_at > 30d`) | 25% | `0% -> 100`, `20% -> 85`, `50% -> 50`, `100% -> 0` |

## Versioning

Every change to weights, thresholds, or formulas must increment `METHODOLOGY_VERSION` in `apps/api/app/metrics/constants.py` so historical reports remain comparable.
