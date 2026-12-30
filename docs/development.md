# Local Development Guide

This guide walks a new contributor from cloning OpenPulse to running the full application and test suites locally.

## Prerequisites

- **Git**
- **Python 3.12+** (or [`uv`](https://docs.astral.sh/uv/))
- **Node.js 20+** and **npm** (uses npm workspaces with `package-lock.json`)
- **Docker Desktop / Engine** *(recommended for PostgreSQL)* — or a local PostgreSQL 16+ instance, or SQLite for quick isolated testing

## Option A: Full Stack with Docker Compose

```bash
cp .env.example .env
# Optional: add a read-only GITHUB_TOKEN in .env (public repo access only)
docker compose up --build
```

Verify:
- Dashboard: `http://localhost:3000`
- Backend health: `http://localhost:8000/api/v1/health`
- OpenAPI docs: `http://localhost:8000/docs` (disabled when `APP_ENV=production`)

Stop services:
```bash
docker compose down          # preserve Postgres volume
docker compose down -v       # also delete Postgres volume
```

> Note: `docker-compose.yml` binds PostgreSQL to `127.0.0.1:5432` so it is never exposed to your LAN.

## Option B: Run Backend and Frontend Directly

### 1. Backend (`apps/api`)

**macOS / Linux:**
```bash
cd apps/api
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Quick local trial with SQLite (no Postgres required):
export DATABASE_URL="sqlite:///./openpulse_dev.db"
# Or use PostgreSQL:
# export DATABASE_URL="postgresql+psycopg://openpulse:change_me_local_dev@127.0.0.1:5432/openpulse"

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

**Windows PowerShell:**
```powershell
cd apps\api
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# Quick local trial with SQLite (no Postgres required):
$env:DATABASE_URL = "sqlite:///./openpulse_dev.db"
# Or use PostgreSQL:
# $env:DATABASE_URL = "postgresql+psycopg://openpulse:change_me_local_dev@127.0.0.1:5432/openpulse"

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Optional: speed up installs with `uv`:
```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -e ".[dev]"   # Windows: .venv\Scripts\python.exe
```

### 2. Frontend (`apps/web`)

Open a second terminal at the **repository root**:

```bash
npm ci
```

**macOS / Linux:**
```bash
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev:web
```

**Windows PowerShell:**
```powershell
$env:NEXT_PUBLIC_API_BASE_URL = "http://localhost:8000"
npm run dev:web
```

Visit `http://localhost:3000`.

## Running Tests & Quality Checks

### Backend (`apps/api`)

```bash
ruff check app tests     # Linting & import ordering
mypy app                 # Static type checking
pytest -q                # Unit, migration, mocked GitHub, and API tests (66 tests)
```

Verify migrations explicitly:
```bash
alembic upgrade head
alembic downgrade base
alembic upgrade head
```

### Frontend (repository root)

```bash
npm run typecheck        # tsc --noEmit on shared-types and web
npm run lint             # ESLint (--max-warnings 0)
npm run test:web         # Vitest + React Testing Library (8 tests)
npm run build            # Production Next.js standalone build
```

### End-to-End (Playwright)

Download Playwright's expected Chromium browser once, then run:
```bash
cd apps/web
npx playwright install chromium
cd ../..
npm run test:e2e
```

Playwright intercepts API routes cleanly so tests do not require live GitHub access or a running backend.

## Troubleshooting

- **GitHub HTTP 403 / 429 rate limits**: Unauthenticated GitHub access allows 60 requests/hour per IP (each analysis makes ~6–13 calls depending on pagination and review lookups). Set `GITHUB_TOKEN` in your backend `.env` (or lower `GITHUB_MAX_PR_REVIEW_LOOKUPS=0`) to stay comfortably within quota.
- **GitHub HTTP 202 on `/stats/commit_activity`**: GitHub computes commit statistics asynchronously for large or cold repositories. OpenPulse marks commit volume/consistency `unavailable`, renormalizes Maintenance Activity to push recency, and reports partial completeness. Wait a few seconds and click **Re-analyze**.
- **Database migrations error on PostgreSQL**: Confirm `DATABASE_URL` starts with `postgresql+psycopg://` and Postgres is accepting connections on `127.0.0.1:5432`.
- **`NEXT_PUBLIC_API_BASE_URL` changes in Docker**: Because Next.js bakes `NEXT_PUBLIC_*` variables at build time, rebuild the web image with `docker compose build web` whenever changing the API base URL.
- **Windows PowerShell script errors**: Use `;` instead of `&&` when chaining commands in Windows PowerShell 5.1.
- **`next start` warning about `output: standalone`**: Use `npm run dev:web` for local development. In production/Docker, run `node apps/web/server.js` (handled automatically by `apps/web/Dockerfile`).
