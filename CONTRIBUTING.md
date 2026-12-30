# Contributing to OpenPulse

Thank you for your interest in contributing to OpenPulse. Whether you are fixing a typo in documentation, improving chart accessibility, adding a unit test, or proposing a scoring improvement, your work is welcome.

## First-Time Contributor Checklist

1. Read the project vision and disclaimer in [README.md](README.md).
2. Browse [docs/good-first-issues.md](docs/good-first-issues.md) (or open issues labeled `good first issue` once published).
3. Follow [docs/development.md](docs/development.md) to run both the backend and frontend locally.
4. Keep your pull request focused on a single concern so review stays fast and constructive.

## Contribution Workflow

1. **Fork & branch**: Create a descriptive branch from `main` (e.g., `fix/pr-stale-tooltip`, `docs/docker-troubleshooting`, `feat/csv-export`).
2. **Design within layer boundaries**:
   - `apps/api/app/api/v1/` — thin route handlers only (validation & DI wiring).
   - `apps/api/app/services/` — orchestration, persistence transactions, idempotency.
   - `apps/api/app/integrations/github/` — outbound HTTP pinned to `https://api.github.com` + normalization.
   - `apps/api/app/metrics/` — pure deterministic scoring & rule engine (zero DB or network I/O).
   - `apps/web/` — Next.js App Router UI consuming typed contracts from `packages/shared-types`.
3. **Follow project guardrails**:
   - Never commit `.env` files, API tokens, real credentials, or hardcoded fake GitHub payloads in production paths.
   - Do not fabricate metrics when GitHub data is missing or capped; mark insufficient signals `unavailable`.
   - Avoid storing unnecessary personal data (emails, real names, locations, bios).
4. **Add tests**:
   - Mock GitHub HTTP traffic in backend tests (`httpx.MockTransport` or fixture doubles); tests must never rely on live GitHub availability.
   - Add Vitest/RTL tests for new frontend behaviors and error/empty/accessibility states.
5. **Update methodology version when needed**:
   - Any change to health scoring weights, thresholds, formulas, or sampling semantics **must** increment `METHODOLOGY_VERSION` in `apps/api/app/metrics/constants.py`, update `docs/health-scoring.md`, update `apps/web/app/methodology/page.tsx`, and record the change in `CHANGELOG.md`.
6. **Database migrations**:
   - Never call `Base.metadata.create_all()` in runtime code.
   - Create a new Alembic revision under `apps/api/alembic/versions/` and test both `alembic upgrade head` and `alembic downgrade -1`.
7. **Run verification before opening a PR**:
   ```bash
   # Backend (apps/api)
   ruff check app tests
   mypy app
   pytest -q

   # Frontend (repository root)
   npm run typecheck
   npm run lint
   npm run test:web
   npm run build
   ```
8. **Open a pull request**: Complete `.github/PULL_REQUEST_TEMPLATE.md`, explain the problem and trade-offs, link the related issue, and attach screenshots for UI changes.

## Commit Style

Clear, concise commit messages using conventional prefixes are encouraged (not strictly enforced):
- `feat:` new user-facing feature
- `fix:` bug fix
- `docs:` documentation updates
- `test:` test additions or fixes
- `refactor:` code cleanup without behavior change
- `chore:` tooling, CI, or dependency maintenance

## Code Review Expectations

- Reviews focus on correctness, security, data honesty, accessibility, and maintainability.
- Small, single-purpose PRs are reviewed much faster than large multi-feature diffs.
- Maintainers may ask for additional tests or doc updates before merging.

## Questions & Security

- For bugs, features, or methodology proposals, use the YAML forms under `.github/ISSUE_TEMPLATE/`.
- For security vulnerabilities, do **not** open a public issue—follow [SECURITY.md](SECURITY.md).
