# Test Execution Report — WebCompliance Scanner

## 1. Backend Automated Tests & Linter

- **Ruff Linter (`ruff check app tests ../worker ../scripts/maintenance/run_e2e_playwright.py ../scripts/maintenance/seed_demo_data.py`):** **PASS** (`All checks passed!`).
- **Alembic Schema Migrations (`alembic upgrade head`):** **PASS** (`c3a7d1e9b402`, verified both incremental and fresh empty SQLite DB creation).
- **Backend Pytest Suite (`pytest -v`):** **PASS** — **`28 passed, 3 warnings in 20.97s`**:
  - Scope/SSRF/redaction/streaming limits (`test_scope_and_privacy.py`: 9 passed)
  - TLS & security analyzer & applicability (`test_security_and_tls.py`: 3 passed)
  - HIPAA & GDPR engines (`test_hipaa_engine.py`: 1 passed, `test_gdpr_engine.py`: 2 passed)
  - Auth, JWT revocation, security headers, project CRUD, settings (`test_api_and_security.py`: 6 passed)
  - Manual evidence, DSAR, schedules (`test_governance_and_evidence.py`: 1 passed)
  - Migrations, scan pipeline + PDF/XLSX/JSON/CSV exports, synthetic auth/retest (`test_migrations.py`, `test_scan_pipeline_and_reports.py`, `test_synthetic_auth_and_retest.py`: 4 passed)
  - `/evidence/manual` non-shadowing, alerts/notifications lifecycle, scan history counts & dashboard (`test_alerts_notifications_history.py`: 2 passed)

## 2. Frontend Automated Tests & Production Build

- **Vitest (`npm run test`):** **PASS** — **`8 passed` (`platform.test.tsx`)** covering `PrivacyStatusIndicator`, `StatusBadge`, `FrameworkSummaryPanel`, `DashboardPage`, `NewScanPage`, `ReportPreview`, `AlertsPage`, and `TopNavbar` notification controls.
- **TypeScript (`npm run typecheck`):** **PASS** (`tsc --noEmit` exited `0`).
- **Vite Production Build (`npm run build`):** **PASS** (`dist/` bundle generated in `3.43s`).

## 3. Live Playwright End-to-End Scenarios (`scripts/maintenance/run_e2e_playwright.py`)

Executed against real local fixture target (`http://127.0.0.1:19001`), live FastAPI backend (`127.0.0.1:8000`), isolated SQLite DB, built Vite frontend (`http://127.0.0.1:5173`), and headless Chromium:

1. **Empty Dashboard Load:** **PASS** — `System: Local API OK`, zero load errors.
2. **Scenario 1 (Project Creation):** **PASS** — Created `E2E Clinic Portal` targeting `http://127.0.0.1:19001` and verified listing.
3. **Scenario 2 (Live Scan Execution):** **PASS** — Configured scan, confirmed authorization, executed worker job, observed `Assessment Complete`.
4. **Scenario 3 (Dashboard Real Metrics):** **PASS** — Verified `1 / 1` Projects & Scans, findings breakdown, and `Recent Security Alerts`.
5. **Scenario 4 (Alerts Lifecycle & Reload Persistence):** **PASS** — Verified automatic alert generation, resolved via UI, verified `RESOLVED` persisted after `page.reload()`.
6. **Scenario 5 (Notifications & Reload Persistence):** **PASS** — Opened bell popover, verified unread persistent notifications, marked all read, verified `0 unread` persisted after `page.reload()`.
7. **Scenario 7 (Reports & Downloads):** **PASS** — Generated combined report and verified `200 OK` non-empty downloads for PDF, XLSX, JSON, and CSV.
8. **Scenario 6 (Retest & Backend Restart Persistence):** **PASS** — Triggered retest scan, terminated & restarted `uvicorn` server process completely, reloaded `/history`, and verified `>= 2` persisted historical scan rows plus `46` populated controls in Manual Governance.

## 4. Infrastructure / Docker Validation

- **`docker compose config -q`:** **PASS** (exited `0`).
- **`docker compose up --build`:** **BLOCKED** — Docker Desktop Linux engine pipe (`//./pipe/dockerDesktopLinuxEngine`) was unavailable on this Windows host.
