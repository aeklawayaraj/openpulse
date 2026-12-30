# OpenPulse

**Transparent, heuristic repository health analytics for open-source maintainers.**

OpenPulse helps maintainers, contributors, and evaluators inspect maintenance cadence, contributor concentration, issue backlog hygiene, pull request responsiveness, and community documentation using live data from the official GitHub REST API—without black-box scores, LLM guesswork, or fabricated metrics.

> **Important Disclaimer:** OpenPulse health scores are heuristic indicators derived from bounded samples of public GitHub REST API data. They are **not** objective scientific measurements or authoritative assessments of code quality, security posture, architecture, or maintainer effort. Stable, mature libraries with infrequent releases can score lower on activity metrics while remaining healthy software.

## Project Vision

Open-source maintenance is complex, mostly invisible, and poorly summarized by raw star counts. OpenPulse aims to provide a calm, self-hostable, reproducible tool built on three principles:

1. **Explainable over opaque**: Every dimension score maps to documented piecewise-linear control points, sample sizes, and exact weights.
2. **Honest about missing data**: Insufficient telemetry is marked `unavailable` and weights are renormalized—never silently treated as `0`.
3. **Respectful of maintainers & privacy**: No personal contact details (emails, real names, bios) are stored, bots are excluded from diversity and review-latency metrics, and recommendations link directly to measured evidence.

## Status

OpenPulse is preparing its initial **`v0.1.0`** public release (methodology version `1.0.0`). See [CHANGELOG.md](CHANGELOG.md) and [docs/roadmap.md](docs/roadmap.md) for current scope and upcoming work.

## Key Capabilities

- **Strict URL validation & SSRF protection**: Accepts only canonical `https://github.com/owner/repo` (with optional trailing slash). Outbound HTTP calls are pinned strictly to `https://api.github.com` with redirect validation, RFC 8288 `Link` host checks, timeouts, bounded retries, and rate-limit awareness (`403`/`429` + HTTP-date `Retry-After`).
- **Four-dimension heuristic scoring (`v1.0.0`)**:
  - `H = 0.30M + 0.25C + 0.25I + 0.20P`
  - Maintenance Activity (`M`, 30%), Contributor Diversity (`C`, 25%), Issue Management (`I`, 25%), PR Responsiveness (`P`, 20%).
- **Deterministic recommendations**: Rule-based findings with concrete measured evidence and suggested actions (no LLM dependency).
- **Persistent snapshots**: SQLAlchemy 2 + Alembic migrations (`0001_initial_schema`, `0002_unique_github_id`) preserve history across repository renames and avoid duplicate API calls via idempotency keys.
- **Developer-infrastructure dashboard**: Dark-first Next.js App Router + Tailwind CSS + Recharts interface featuring a fleet summary strip (derived only from persisted snapshots), table filtering/sorting, segmented radial score gauge, historical snapshot trend chart (`>= 2` snapshots), `12w`/`52w` commit chart, contributor distribution chart, proportional issue/PR bars, community-file checks, severity-filtered recommendations, shimmer skeletons, and accessible keyboard navigation.

## Repository Layout

```text
openpulse/
├── apps/
│   ├── api/                  # FastAPI backend, GitHub client, metrics, Alembic, pytest
│   └── web/                  # Next.js App Router frontend, Recharts, Vitest, Playwright
├── packages/
│   └── shared-types/         # Shared TypeScript API contract types
├── docs/
│   ├── architecture.md       # System design and layer boundaries
│   ├── development.md        # Step-by-step local setup and troubleshooting
│   ├── health-scoring.md     # Exact formulas, sampling windows, and missing-data rules
│   ├── api.md                # REST API contract and error envelopes
│   ├── releasing.md          # Maintainer release checklist and versioning policy
│   ├── good-first-issues.md  # Curated beginner-friendly issue drafts
│   └── roadmap.md            # Transparent post-v0.1.0 roadmap
├── .github/
│   ├── ISSUE_TEMPLATE/       # Bug, feature, and methodology YAML forms
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── dependabot.yml
│   └── workflows/            # CI (ci.yml) and tag verification (release.yml)
├── docker-compose.yml        # PostgreSQL (127.0.0.1:5432) + API + Web
└── .env.example              # Environment variable placeholders
```

## Quick Start (Docker Compose)

```bash
cp .env.example .env
# Optional: set GITHUB_TOKEN (read-only public access) to raise GitHub quota from 60 to 5,000 req/hr.
docker compose up --build
```

- Dashboard: `http://localhost:3000`
- Backend health check: `http://localhost:8000/api/v1/health`
- Interactive OpenAPI docs (non-production only): `http://localhost:8000/docs`

## Local Development (Without Docker)

See [docs/development.md](docs/development.md) for full Windows PowerShell, macOS/Linux, SQLite-trial, and troubleshooting instructions.

```bash
# 1. Backend (apps/api)
cd apps/api
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# 2. Frontend (repository root, in a second terminal)
npm ci
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev:web
```

## Testing & Verification

```bash
# Backend (from apps/api)
ruff check app tests
mypy app
pytest -q

# Frontend (from repository root)
npm run typecheck
npm run lint
npm run test:web
npm run build

# End-to-end Playwright (requires Chromium download first)
cd apps/web && npx playwright install chromium && cd ../..
npm run test:e2e
```

All automated backend and frontend tests mock GitHub traffic and do **not** require live GitHub access.

## Contributing

Contributions are welcome! Please read:

- [CONTRIBUTING.md](CONTRIBUTING.md) — workflow, code standards, PR checklist
- [docs/good-first-issues.md](docs/good-first-issues.md) — scoped starter tasks ready to pick up
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — community expectations
- [SECURITY.md](SECURITY.md) — private vulnerability reporting

## License

Licensed under the **Apache License, Version 2.0**. See [LICENSE](LICENSE) for the full license text.

## Documentation

- [Architecture](docs/architecture.md)
- [Local Development Guide](docs/development.md)
- [Health Scoring Methodology](docs/health-scoring.md)
- [API Reference](docs/api.md)
- [Release Guidelines](docs/releasing.md)
- [Good First Issues](docs/good-first-issues.md)
- [Roadmap](docs/roadmap.md)
