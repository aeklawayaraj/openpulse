## Summary

<!-- Explain what this change does and why. Link related issues (e.g., Fixes #12). -->

## Type of Change

- [ ] Bug fix
- [ ] Feature / enhancement
- [ ] Scoring methodology or recommendation rule change (`METHODOLOGY_VERSION` updated)
- [ ] Database migration (`apps/api/alembic/versions/`)
- [ ] Security / hardening
- [ ] Documentation / developer experience
- [ ] Refactor (no behavior change)

## Verification

- [ ] Backend: `ruff check app tests`, `mypy app`, `pytest -q` (if `apps/api` touched)
- [ ] Migrations: verified `alembic upgrade head` and `alembic downgrade` (if schema touched)
- [ ] Frontend: `npm run typecheck`, `npm run lint`, `npm run test:web`, `npm run build` (if `apps/web` or `packages/shared-types` touched)
- [ ] No live GitHub API dependency in automated tests

## Safety & Quality Checklist

- [ ] No secrets, tokens, `.env` files, or personal contributor data introduced
- [ ] No fake metrics or hardcoded sample GitHub payloads in production paths
- [ ] Layer boundaries respected (thin route handlers, pure metrics engine, outbound calls pinned to `https://api.github.com`)
- [ ] UI states remain accessible (labels, focus rings, contrast, loading/empty/partial/error states)
- [ ] Documentation updated (`README.md`, `docs/`, `CHANGELOG.md` as applicable)

## Screenshots / Sample Output (if applicable)

<!-- Attach before/after screenshots for UI changes or sample API JSON for endpoint changes. -->
