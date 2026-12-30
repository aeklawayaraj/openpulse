# Changelog

All notable changes to OpenPulse are documented in this file.
This project aims to follow [Semantic Versioning](https://semver.org/) and the [Keep a Changelog](https://keepachangelog.com/) format.

## [0.1.0] - 2026-12-31

First public release candidate (`METHODOLOGY_VERSION = 1.0.0`).

### Added
- Monorepo layout with `apps/api` (FastAPI, Pydantic v2, HTTPX, SQLAlchemy 2, Alembic), `apps/web` (Next.js 15 App Router, React 19, Tailwind CSS, Recharts, Radix Tabs), `packages/shared-types`, and `docs/`.
- Strict GitHub repository URL validator rejecting non-HTTPS schemes, non-`github.com` hosts, custom ports, userinfo, query strings, fragments, percent encoding, backslashes, control characters, `.git` suffixes, and extra path segments.
- SSRF-hardened async GitHub REST client pinned to `https://api.github.com` with same-host repository-ID redirect validation, RFC 8288 `Link` header validation, RFC 9110 `Retry-After` (delta-seconds and HTTP-date), bounded retries/backoff, timeouts, pagination caps, PR-crowding warnings on `/issues`, safe JSON decoding, and closed/merged PR prioritization for review-latency sampling.
- Deterministic heuristic health scoring engine (`METHODOLOGY_VERSION = 1.0.0`): Maintenance Activity (30%), Contributor Diversity (25%), Issue Management (25%), and PR Responsiveness (20%), with missing-data exclusion, weight renormalization, exact integer 50% bus factor, bot exclusion (`share_pct = 0.0` for bots, bot reviews excluded from first-review latency), and explicit data completeness percentages.
- Deterministic, evidence-backed recommendation engine covering archival status, maintenance cadence, contributor concentration, issue backlog/resolution, PR turnaround/review latency, stale open PRs, missing governance files, and partial-data notices.
- Alembic migrations `0001_initial_schema` and `0002_unique_github_id` creating `repositories` (with unique nullable `github_id` to preserve history across repository renames), `health_reports`, `activity_snapshots`, `contributor_snapshots`, and `recommendations` with unique constraints, indexes, and idempotency keys.
- Dark-first developer-infrastructure frontend with fleet summary strip (derived only from real persisted snapshots), tracked repository filter/sort table, radial score gauge + 4-dimension summary matrix, community documentation checklist strip, historical snapshot area chart (`>= 2` snapshots), `12w`/`52w` commit chart with average line, contributor distribution chart with percentage labels, proportional issue/PR composition bars, severity-filtered recommendations, shimmer skeletons, and `/methodology` page.
- Accessibility controls: WCAG AA muted text contrast (`#8496ad`), skip-to-content link, `aria-current="page"`, accessible `progressbar` semantics, `sr-only` table captions, `<th scope="col">`, and keyboard-focusable scroll regions.
- Structured JSON logging with recursive secret redaction (`Authorization`, `GITHUB_TOKEN`, token-shaped strings, and DB URI credentials).
- Production hardening: `/docs` and `/openapi.json` disabled when `APP_ENV=production`, immediate production CORS validation (rejecting `*` and `null`), API security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store`), frontend `html_url` scheme/host check, safe route segment decoding, PostgreSQL bound to `127.0.0.1:5432` in Compose, and `npm ci` in Docker/CI.
- Automated verification: 66 backend `pytest` tests, `ruff`, `mypy`, 8 frontend `vitest` tests, `eslint`, `tsc`, Playwright E2E spec, Dockerfiles, `docker-compose.yml`, GitHub Actions CI (`ci.yml`) and release verification (`release.yml`), Dependabot config, issue/PR templates, and contributor/release documentation.

### Known Limitations
- Synchronous SQLAlchemy session calls run inside `async def analyze_repository` (tracked in [docs/good-first-issues.md](docs/good-first-issues.md)).
- No built-in per-IP rate limiting on `POST /api/v1/repositories/analyze`; deploy behind reverse-proxy rate limiting for public hosting.
- Contributor diversity uses all-time sampled commit counts rather than a 90-day sliding window.
