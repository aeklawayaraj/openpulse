# OpenPulse Architecture

OpenPulse uses a **modular monolith** architecture inside a single monorepo. There are no microservices, message queues, or Redis dependencies in `v0.1.0`; all request handling, GitHub telemetry fetching, normalization, scoring, recommendation generation, and database persistence live cleanly inside `apps/api`.

## Monorepo Layout

- `apps/api`: Python 3.12+ / FastAPI backend with SQLAlchemy 2 and Alembic.
- `apps/web`: TypeScript / Next.js 15 App Router frontend with Tailwind CSS and Recharts.
- `packages/shared-types`: Shared TypeScript contracts mirroring backend Pydantic v2 response schemas.
- `docs`: Architecture, local development, scoring methodology, API specification, releasing, starter issues, and roadmap.

## Backend Layer Boundaries

```text
HTTP Request
   │
   ▼
apps/api/app/api/v1/          (thin route handlers, validation, DI wiring)
   │
   ▼
apps/api/app/services/        (analysis orchestration, idempotency, read queries)
   ├──► core/url_validator.py (strict GitHub URL parsing, SSRF prevention)
   ├──► integrations/github/  (HTTPX client pinned to api.github.com + normalizer)
   ├──► metrics/              (pure deterministic scoring + rule engine)
   └──► models/ + db/         (SQLAlchemy 2 ORM + Alembic migrations)
```

### Design Invariants

1. **Thin route handlers**: Zero scoring formulas, HTTP client calls, or SQL expressions inside `api/v1/`.
2. **Pure metrics layer**: `metrics/scoring.py` and `metrics/recommendations.py` take normalized dataclasses and return deterministic outputs with zero network or database I/O.
3. **SSRF-safe outbound networking**: All external requests go exclusively through `integrations/github/client.py`, which asserts `scheme == "https"`, `host == "api.github.com"`, standard port, no userinfo, and validates both same-host repository-ID redirects and RFC 8288 pagination `Link` headers.
4. **Idempotent & rename-safe persistence**: Repeated analyses within `ANALYSIS_CACHE_TTL_SECONDS` (when `force_refresh=false`) return the cached snapshot without spending GitHub API quota. Concurrent duplicate writes are guarded by `(repository_id, idempotency_key)`. Repository upserts match by unique nullable `github_id` first (`0002_unique_github_id`) so renamed/transferred GitHub repos retain continuous history.
5. **Migration-first persistence**: Production and Docker startup execute `alembic upgrade head`. `Base.metadata.create_all()` is never called in runtime code.
6. **Production hardening**: `/docs` and `/openapi.json` are disabled when `APP_ENV=production`; CORS rejects `*` and `null` at `Settings` initialization; API responses set `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `Cache-Control: no-store`.
7. **Minimal personal data**: Contributor rows store only public login, contribution count, bot classification, rank, share percentage (`0.0` for bots), and HTTPS avatar URL.

## Frontend Architecture

- Next.js 15 App Router serves:
  - `/` — Command analyzer hero, real-data fleet summary strip (shown only when snapshots exist), and filterable/sortable tracked repository table.
  - `/repos/[owner]/[name]` — Safely decoded route (`notFound()` on malformed percent-encoding) displaying the radial health gauge, 4-dimension quick-glance matrix, community documentation checklist, historical snapshot area chart (`>= 2` snapshots), `12w`/`52w` commit activity chart, contributor distribution chart, proportional issue/PR composition bars, and severity-filtered recommendations.
  - `/methodology` — Public scoring methodology and heuristic disclaimer.
- Parallel repository detail requests include a request-sequence cancellation guard and torn-snapshot retry check if `report_id` values diverge across concurrent refreshes.
- Client requests go through `apps/web/lib/api.ts` using typed contracts from `@openpulse/shared-types`, explicit timeouts, and structured `ApiClientError` handling.
- No GitHub credentials or secrets are ever sent to or embedded in frontend bundles.
