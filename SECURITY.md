# Security Policy

## Reporting a Vulnerability

Do **not** open a public GitHub issue for suspected security vulnerabilities.

Instead, report vulnerabilities privately through GitHub Private Vulnerability Reporting:

- Private Security Advisory: https://github.com/aeklawayaraj/openpulse/security/advisories/new

Please include:
- Affected component (`apps/api`, `apps/web`, Docker configuration, CI workflow, etc.)
- Reproduction steps or minimal proof of concept
- Potential impact and any suggested remediation

Maintainers aim to acknowledge valid reports promptly and coordinate disclosure once a fix is available.

## Security Controls Built Into OpenPulse

- **SSRF Protection**: User-supplied repository URLs are parsed strictly by `apps/api/app/core/url_validator.py`. Outbound HTTP requests are pinned to `https://api.github.com` in `apps/api/app/integrations/github/client.py`, rejecting non-HTTPS schemes, custom ports, userinfo, and external hosts. Redirects are disabled except for validated same-host repository-ID redirects (`api.github.com/repositories/<id>`), and pagination `Link` headers are validated against the same host rule.
- **Credential Hygiene**: `GITHUB_TOKEN` is loaded exclusively in the backend via Pydantic Settings (`SecretStr`), never stored in the database, never exposed to frontend code, and redacted from structured JSON logs alongside `Authorization` headers, token-shaped strings, and database URI credentials (`://user:pass@host`).
- **Input & Query Safety**: All database access uses parameterized SQLAlchemy 2 ORM queries. Route parameters and request bodies are validated strictly; malformed frontend route encoding returns 404 instead of crashing.
- **CORS & Production Hardening**: Allowed origins come from `CORS_ORIGINS`; wildcard `*` and `null` are rejected at configuration startup when `APP_ENV=production`. `/docs` and `/openapi.json` are disabled in production.
- **Security Headers**: Both the backend API and Next.js frontend emit `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: strict-origin-when-cross-origin`; API responses also set `Cache-Control: no-store`. External repository links on the frontend are restricted to `https://github.com/`.
- **Minimal Personal Data**: Contributor snapshots persist only public GitHub login, contribution count, bot flag, rank, share percentage, and HTTPS avatar URL.
- **Local Database Exposure**: `docker-compose.yml` binds PostgreSQL to `127.0.0.1:5432` rather than all network interfaces.

## Operational Recommendations for Public Hosting

- Place `POST /api/v1/repositories/analyze` behind reverse-proxy rate limiting to prevent callers from exhausting shared GitHub API quota.
- Set a strong unique `POSTGRES_PASSWORD`, explicit HTTPS `CORS_ORIGINS`, and TLS termination at your reverse proxy.
- Use a fine-grained read-only `GITHUB_TOKEN` scoped only to public repository access if raising rate limits.

## Supported Versions

Only the latest tagged release on `main` receives security fixes.
