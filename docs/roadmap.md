# OpenPulse Roadmap

This roadmap reflects OpenPulse's honest current state and prioritized ideas. Dates and delivery order depend on maintainer and contributor availability.

## Shipped in `v0.1.0`

- Strict canonical URL validation and SSRF-hardened `https://api.github.com` REST client (redirects, RFC 8288 `Link` checks, RFC 9110 `Retry-After`, bounded retries/backoff, pagination caps, PR-crowding warnings).
- Versioned four-dimension heuristic scoring (`METHODOLOGY_VERSION = 1.0.0`) with renormalization, completeness reporting, bot exclusion, and exact integer 50% bus factor.
- Deterministic evidence-backed recommendations engine (no LLM dependency).
- SQLAlchemy 2 + Alembic persistence (`0001_initial_schema`, `0002_unique_github_id`) with rename-preserving `github_id` lookup and idempotency keys.
- Dark developer-infrastructure Next.js App Router dashboard with fleet summary strip (real snapshots only), filter/sort table, radial score gauge, 4-dimension quick-glance matrix, community-file checklist, historical snapshot trend chart (`>= 2` snapshots), `12w`/`52w` commit activity chart, contributor distribution chart, proportional issue/PR bars, severity-filtered recommendations, shimmer skeletons, and `/methodology` page.
- Automated backend/frontend verification suites, Dockerfiles, Docker Compose, GitHub Actions CI & release verification, issue/PR templates, and community docs.

## Near-Term (Next Minor Releases)

- **Report export (JSON / CSV)**: Reproducible snapshot downloads including methodology version, timestamp, completeness, and disclaimer.
- **Side-by-side repository comparison**: Compare two or more analyzed repositories on normalized dimensions and completeness side by side.
- **Non-blocking DB path for `/analyze`**: Decouple synchronous DB calls from the `async def` analysis route (see [good-first-issues.md](good-first-issues.md)).
- **`APP_ENV` strict validation & production hosting guide**: Reject typoed environment names and add reverse-proxy rate-limiting examples (Caddy / Nginx).
- **Automated Playwright E2E in CI**: Run mocked critical browser flows on PRs once browser caching is configured.
- **Full `recharts@3` and `eslint@10` upgrades**: Track upstream deprecations cleanly.

## Longer-Term Exploration

- **Time-windowed contributor activity**: Measure active contributors in the last 90 days alongside all-time commit concentration.
- **Release cadence & security hygiene signals**: Optional integration with GitHub Releases or OpenSSF Scorecard with explicit attribution and missing-data rules.
- **Scheduled background refresh (optional worker)**: Introduce a bounded worker queue only when scheduled re-analysis across many tracked repositories is warranted.
- **Organization portfolio views**: Aggregate views for OSS foundations and multi-repo maintainer teams.
- **GitHub Enterprise Server allowlist**: Optional self-hosted host allowlist configured strictly by administrators (never arbitrary user-supplied hosts).
