# Release Guidelines

OpenPulse uses [Semantic Versioning](https://semver.org/) for application releases (`vMAJOR.MINOR.PATCH`) and tracks scoring methodology separately via `METHODOLOGY_VERSION` in `apps/api/app/metrics/constants.py`.

## Versioning Rules

- **Application version** (`apps/api/pyproject.toml`, `apps/api/app/__init__.py`, `package.json`, `apps/web/package.json`, `packages/shared-types/package.json`):
  - `MAJOR`: breaking API contract or incompatible schema changes.
  - `MINOR`: new features, endpoints, or UI capabilities remaining backward-compatible.
  - `PATCH`: bug fixes, security hardening, accessibility improvements, and doc updates.
- **Methodology version** (`METHODOLOGY_VERSION` in `apps/api/app/metrics/constants.py`, also shown as the `v1.0.0` badge in `apps/web/components/layout/app-header.tsx`):
  - Bump whenever weights, piecewise-linear control points, minimum sample thresholds, or missing-data rules change, so historical `health_reports` remain distinguishable and comparable.

## Pre-Release Checklist (`v0.1.0` Public Launch)

Before creating a public release tag, maintainers should confirm these checks:

1. Confirm repository links point to `aeklawayaraj/openpulse` (for forks, update `.github/ISSUE_TEMPLATE/config.yml`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, and `apps/api/app/integrations/github/client.py`).
2. Confirm GitHub Private Vulnerability Reporting is enabled on the repository.
3. Confirm `LICENSE` contains the verbatim official Apache License 2.0 text.
4. Confirm version numbers match across `pyproject.toml`, `app/__init__.py`, `package.json`, `apps/web/package.json`, `packages/shared-types/package.json`, and `CHANGELOG.md`.
5. Confirm no `.env`, local `.db`, token, or unredacted log files are staged in git (`git status`).
6. Run all local verification checks (or confirm `.github/workflows/ci.yml` is green on `main`):
   - Backend: `ruff check app tests`, `mypy app`, `pytest -q`
   - Frontend: `npm run typecheck`, `npm run lint`, `npm run test:web`, `npm run build`
   - Docker: `docker compose up --build` smoke test + PostgreSQL migrations (`upgrade head` -> `downgrade base` -> `upgrade head`)
   - E2E: `npm run test:e2e` with Playwright Chromium installed
7. Seed initial beginner-friendly issues on GitHub using [docs/good-first-issues.md](good-first-issues.md).

## Cutting a Release

1. Update `CHANGELOG.md` with the release version, date, and user-facing summary.
2. Commit release preparation to `main` via pull request and wait for CI to pass.
3. Tag the release commit (do **not** force-move published tags):
   ```bash
   git tag -a v0.1.0 -m "OpenPulse v0.1.0"
   git push origin v0.1.0
   ```
4. `.github/workflows/release.yml` automatically runs backend checks, PostgreSQL migration cycle, frontend checks, production build, and Docker image builds for the tag.
5. Once `release.yml` is green, draft a GitHub Release on the tag pasting the matching `CHANGELOG.md` section, known limitations, and upgrade/migration notes.
6. Verify the release page and note any Alembic migration commands operators must run (Docker Compose runs `alembic upgrade head` automatically on startup).
