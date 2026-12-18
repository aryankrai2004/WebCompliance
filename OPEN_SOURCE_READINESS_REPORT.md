# Open-Source Readiness Report — WebCompliance Scanner

**Assessment Date:** 2026-12-18  
**Repository Root:** `C:/HIPAA`  
**Selected License:** Apache License 2.0 (`WebCompliance Scanner Contributors`)

---

## A. Initial Assessment

Prior to remediation, the codebase had working backend compliance logic and a functional React frontend, but was **NOT READY FOR PUBLIC RELEASE** due to the following findings:

### High-Priority Findings
1. **Unvalidated Production JWT Secret Placeholder:** `Settings` in `backend/app/core/config.py` accepted known placeholder secrets (`local-dev-jwt-secret-change-for-production`, `replace-with-local-random-secret`) even when `APP_ENV=production`.
2. **Non-Revocable JWT Logout:** `POST /api/v1/auth/logout` logged an audit entry without invalidating the issued Bearer JWT prior to expiration.
3. **Playwright Route Handler Skipped DNS Resolution:** `playwright_inspector.py` passed `resolve_dns=False` when routing third-party and page network requests in Chromium, allowing potential DNS-rebinding/private-IP egress inside headless browser contexts.
4. **Unbounded HTTP Response Memory Buffering:** `http_analyzer.py` buffered full `httpx` responses before truncating to 250 KB, exposing the scanner to large-body memory exhaustion.
5. **Missing Docker, Standalone Worker & Proxy Setup:** No `Dockerfile`, `docker-compose.yml`, `.dockerignore`, `worker/`, or Nginx configuration existed, and `PROJECT_ROOT` detection assumed deep host nesting (`parents[3]`).
6. **Outdated Scaffold README & Placeholder LICENSE:** `README.md` stated the project was only scaffolded placeholders, `LICENSE` was a stub placeholder, and community/CI files were absent.

### Medium- & Low-Priority Findings
- Missing HTTP defensive response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store` on `/api/`).
- No pinned Python lockfile (`requirements-lock.txt`) for reproducible Docker/CI installs.
- Hardcoded sample person name (`Elena Rostova`) in default workspace settings and test fixture.
- Same-origin `/` relative path support missing in `frontend/src/services/apiClient.ts` for Nginx reverse-proxy deployments.

---

## B. Changes Implemented

### Files Created
- **Licensing & Community:** `LICENSE` (Apache-2.0), `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`
- **GitHub Templates & CI/CD:** `.github/workflows/ci.yml`, `.github/ISSUE_TEMPLATE/{bug_report.yml,feature_request.yml,config.yml}`, `.github/PULL_REQUEST_TEMPLATE.md`
- **Docker, Worker & Proxy:** `.dockerignore`, `docker-compose.yml`, `deployment/docker/Dockerfile.backend`, `deployment/docker/Dockerfile.frontend`, `deployment/docker/backend-entrypoint.sh`, `deployment/nginx/default.conf`, `worker/run_worker.py`
- **Dependencies & Migrations:** `backend/requirements-lock.txt`, `backend/app/database/migrations/versions/9f41a2d8e301_add_revoked_tokens_table.py`
- **Scripts & Documentation:** `scripts/setup/setup_local.sh`, `scripts/development/start_local.sh`, `scripts/maintenance/seed_demo_data.py`, `docs/{installation.md,configuration.md,api-documentation.md,scanner-usage.md,compliance-limitations.md,troubleshooting.md,development-guide.md,release-checklist.md,dependency-and-license-audit.md}`

### Key Security, Quality & Architecture Remediations
- **Security Hardening:**
  - Enforced `>=32`-char non-placeholder `JWT_SECRET_KEY` when `APP_ENV=production` (`backend/app/core/config.py`).
  - Added `jti` claims, SQLite `revoked_tokens` table, revocation enforcement in `get_optional_current_user`, and actual revocation on `POST /api/v1/auth/logout`.
  - Added API security headers middleware and `ENABLE_OPENAPI_DOCS` toggle in `backend/app/main.py`.
  - Switched `fetch_with_scope` (`backend/app/scanner/http/http_analyzer.py`) to `client.stream()` enforcing `max_http_response_bytes` (`2,000,000` default) and `Content-Length` pre-checks.
  - Enabled DNS-cached SSRF validation (`resolve_dns=not allow_private_ips`) inside Playwright route interceptors (`backend/app/scanner/browser/playwright_inspector.py`, `backend/app/scanner/scope_validator.py`).
- **Docker & Worker Decoupling:**
  - Added resilient `APP_PROJECT_ROOT` detection, `WORKER_MODE` (`embedded` vs `external`), and `SCHEDULER_ENABLED` flags so `worker/run_worker.py` processes SQLite `QUEUED` jobs and APScheduler tasks cleanly in containers.
  - Updated `frontend/src/services/apiClient.ts` to support `VITE_API_BASE_URL=/` behind Nginx without double slashes.
- **Compliance & Content Hygiene:**
  - Verified non-certification disclaimers, Required/Addressable metadata, zero `TODO`/`FIXME` comments, and generic default auditor labels (`Compliance Auditor`).

---

## C. Verification Results

| Check Name | Command Executed | Actual Result | Status |
|---|---|---|---|
| Backend Linting | `.\.venv\Scripts\ruff.exe check app tests ../worker ../scripts/maintenance/seed_demo_data.py` | `All checks passed!` (exit 0) | **PASS** |
| Database Migrations | `.\.venv\Scripts\alembic.exe upgrade head` | Upgraded cleanly to `9f41a2d8e301` (exit 0) | **PASS** |
| Backend Test Suite | `.\.venv\Scripts\pytest.exe -v` | `26 passed, 3 warnings in 6.94s` | **PASS** |
| Frontend Unit Tests | `npm run test` (`vitest run`) | `1 passed (6 tests)` in `4.59s` | **PASS** |
| Frontend TypeScript | `npm run typecheck` (`tsc --noEmit`) | 0 errors (exit 0) | **PASS** |
| Frontend Production Build | `npm run build` (`tsc -b && vite build`) | Built `dist/` in `3.41s` (exit 0) | **PASS** |
| Frontend Dependency Audit | `npm audit --json` | `0` vulnerabilities across `264` dependencies | **PASS** |
| Dependency License Check | Python `importlib.metadata` + `node_modules` scan | 59 Python & 211 npm dirs; zero GPL/AGPL conflicts | **PASS** |
| Docker Compose Syntax | `docker compose config -q` | Exited `0` (`COMPOSE_CONFIG=0`) | **PASS** |
| Docker Image Builds & Live Stack | `docker ps` / `docker compose up --build` | Docker Desktop Linux engine pipe unavailable on host (`//./pipe/dockerDesktopLinuxEngine` not found) | **BLOCKED** |
| Offline Python CVE Audit (`pip-audit`) | Checked local environment | Not installed offline; configured to run automatically in GitHub Actions `.github/workflows/ci.yml` | **NOT RUN** |

---

## D. Remaining Issues

1. **Live Docker Image Build & Multi-Container Verification (`BLOCKED`):** `docker` CLI v29.5.3 and Compose v5.1.4 validated `docker-compose.yml`, but the Docker Desktop daemon was not running on this Windows host. A maintainer must start Docker Desktop / Linux Engine and run `docker compose up --build` before tagging the release.
2. **Offline Python Package Vulnerability Scan (`NOT RUN`):** `pip-audit` requires online PyPI/OSV advisory database access (or CI execution); configured in `.github/workflows/ci.yml`.
3. **Screenshots:** UI preview screenshots in `README.md` are marked as placeholders until captured from a live run and committed under `docs/assets/`.

---

## E. Release Decision

**Decision:** **READY WITH LIMITATIONS**

All code quality, security hardening, secret hygiene, license compatibility (Apache-2.0), backend (`26/26` pytest + Ruff), frontend (`6/6` Vitest + `tsc` + Vite build + `0` npm audit vulns), documentation, and CI pipeline checks passed. Public release can proceed once a maintainer verifies a live `docker compose up --build` run in an environment with an active Docker daemon.
