# Curated Beginner-Friendly Issue Drafts

These drafts are grounded in actual missing or improvable functionality in OpenPulse `v0.1.0`. Maintainers can file them directly on GitHub once the public repository is live (nothing has been published remotely).

---

## 1. Export a repository report as JSON and CSV

- **Suggested labels**: `good first issue`, `enhancement`, `frontend`
- **Difficulty**: Beginner
- **Area**: `apps/web/components/repo/`

**Context**: Maintainers may want to attach a reproducible snapshot to an issue, roadmap doc, or quarterly review without taking screenshots. All required data is already loaded in `RepoDetailClient`.

**Scope**:
- Add an "Export JSON" button (and optional "Export CSV" for dimension scores and recommendations) to the repository header bar in `apps/web/components/repo/repo-detail-client.tsx`.
- Include `methodology_version`, `analyzed_at`, `data_completeness_pct`, and the heuristic disclaimer inside exported JSON.
- No backend changes required.

**Acceptance criteria**:
- Clicking Export triggers a browser download named `openpulse-<owner>-<name>-<report_id>.json`.
- Exported data matches the displayed snapshot exactly (no fabricated fields).
- Add a Vitest unit test verifying the generated JSON structure and filename sanitization.

---

## 2. Add keyboard navigation & filter tests for repository tabs and recommendations

- **Suggested labels**: `good first issue`, `testing`, `accessibility`
- **Difficulty**: Beginner
- **Area**: `apps/web/__tests__/`

**Context**: `RepoDetailClient` uses Radix Tabs and `RecommendationsPanel` provides severity filter chips (`All`, `High`, `Medium`, `Low`, `Info`), but Vitest currently tests only initial rendering and link sanitization.

**Scope**:
- Add tests in `apps/web/__tests__/dashboard.test.tsx` (or a new `repo-detail.test.tsx`) verifying:
  - Switching tabs via click and keyboard arrow keys updates visible panels.
  - Clicking severity filter chips filters displayed recommendations accurately and updates `aria-pressed`.
  - Torn-snapshot retry re-fetches once when `contributors.report_id` mismatches `overview.latest_report.report_id`.

**Acceptance criteria**:
- Tests run cleanly via `npm run test:web` without live API calls.
- Zero ESLint or TypeScript warnings.

---

## 3. Add a `12w` vs `52w` unit test and empty-state coverage for `CommitActivityChart`

- **Suggested labels**: `good first issue`, `testing`, `frontend`
- **Difficulty**: Beginner
- **Area**: `apps/web/components/charts/commit-activity-chart.tsx`

**Context**: `CommitActivityChart` now supports toggling between `12w` and `52w` views, computes total/average/peak stats, and highlights the 12-week scoring window.

**Scope**:
- Add Vitest coverage confirming:
  - Empty `weekly_commits` renders the unavailable state without crashing.
  - Series with `<= 12` weeks hides the `12w`/`52w` toggle.
  - Series with `> 12` weeks toggles between `12w` and `52w` and updates total/average/peak stats accurately.

---

## 4. Document and validate `OPENPULSE` env var mismatch checks (`APP_ENV` typos)

- **Suggested labels**: `good first issue`, `backend`, `enhancement`
- **Difficulty**: Beginner
- **Area**: `apps/api/app/core/config.py`, `apps/api/tests/`

**Context**: `Settings.app_env` accepts any string, so a typo like `APP_ENV=prod` instead of `APP_ENV=production` could accidentally bypass production CORS validation and leave `/docs` and `/openapi.json` enabled!

**Scope**:
- Restrict `app_env` to `Literal["development", "test", "production"]` (case-normalized) via Pydantic validator.
- Update `.env.example` and `docs/development.md` if needed.
- Add unit tests confirming `APP_ENV=prod` raises a clear validation error and `APP_ENV=PRODUCTION` normalizes cleanly.

---

## 5. Add a recommendation rule for disabled issues (`has_issues == false`)

- **Suggested labels**: `good first issue`, `methodology`, `backend`
- **Difficulty**: Beginner
- **Area**: `apps/api/app/metrics/recommendations.py`, `apps/api/tests/test_recommendations.py`

**Context**: When a repository disables GitHub Issues, `issue_management` is marked `unavailable` and `partial_data_notice` fires, but there is no concise `info`-level note pointing out that GitHub Issues are turned off (e.g., tracker hosted externally on Jira/Bugzilla/Discourse).

**Scope**:
- Emit an `info` rule `issues_disabled` when `repo.has_issues is False`, with evidence `{"has_issues": False}` and a neutral suggested action.
- Update `docs/health-scoring.md` and `CHANGELOG.md` (no `METHODOLOGY_VERSION` bump needed since scores do not change, or clarify policy in PR).
- Add unit test in `apps/api/tests/test_recommendations.py`.

---

## 6. Display `topic` tags on the repository overview page

- **Suggested labels**: `good first issue`, `frontend`, `ui`
- **Difficulty**: Beginner
- **Area**: `apps/web/components/repo/repo-detail-client.tsx`

**Context**: The backend already fetches, persists, and returns `repository.topics` (up to 20 topics), but the frontend overview page does not display them.

**Scope**:
- Render up to 8 real `repo.topics` tags cleanly beneath the repository description when `repo.topics.length > 0` (hide completely when empty).
- Ensure graceful wrapping on mobile viewports and readable contrast.
- Add a unit test verifying topics appear when present and stay hidden when empty.

---

## 7. Add a copy-to-clipboard button for repository report links and API URLs

- **Suggested labels**: `good first issue`, `frontend`, `ux`
- **Difficulty**: Beginner
- **Area**: `apps/web/components/repo/repo-detail-client.tsx`

**Context**: Maintainers sharing a report URL with co-maintainers currently copy it manually from the address bar.

**Scope**:
- Add an accessible "Copy link" button beside the `GitHub` and `Re-analyze` buttons with `aria-live="polite"` confirmation ("Copied") and graceful fallback if `navigator.clipboard` is unavailable.
- Add a Vitest test mocking `navigator.clipboard.writeText`.

---

## 8. Offload synchronous DB calls from `async def analyze_repository`

- **Suggested labels**: `help wanted`, `backend`, `performance`
- **Difficulty**: Intermediate (great second contribution)
- **Area**: `apps/api/app/services/analysis_service.py`, `apps/api/app/db/session.py`

**Context**: Currently `POST /api/v1/repositories/analyze` is `async def` and calls synchronous SQLAlchemy `Session` operations on the event loop thread around `await github_client.fetch_repository_bundle(...)`.

**Scope**:
- Either introduce scoped session execution inside `starlette.concurrency.run_in_threadpool` (never sharing one SQLAlchemy `Session` across concurrent threads) or evaluate migrating persistence calls to `AsyncSession` (`psycopg` async driver).
- Preserve all 66 existing backend tests and idempotency guarantees.
- Document trade-offs in the PR description.
