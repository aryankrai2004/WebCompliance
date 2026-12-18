# Testing Guide — WebCompliance Scanner

## 1. Backend Verification Suite

Run static lint checks (`Ruff`) and automated backend tests (`Pytest`) from `C:\HIPAA\backend`:

```powershell
Set-Location C:\HIPAA\backend
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\pytest.exe -v
```

### Covered Test Modules (`backend/tests/`)

- `unit/test_scope_and_privacy.py` — Domain allowlisting, SSRF/private-IP/loopback blocking, egress guard, secret/PII redaction.
- `unit/test_security_and_tls.py` — Security analyzer (weak CSP, CORS reflection, `Permissions-Policy`, 404 stack trace leakage, exposed secrets, CSRF) and TLS inspection.
- `hipaa/test_hipaa_engine.py` — 30-control HIPAA registry metadata (`Required`/`Addressable`), automated pass/fail evaluation, manual safeguard status (`MANUAL_REVIEW` never counted as `PASS`).
- `gdpr/test_gdpr_engine.py` — 16-control GDPR registry evaluation, consent state machine findings, international transfer notice checks.
- `privacy/test_api_and_security.py` — FastAPI endpoint contracts (`/api/v1/projects`, `/api/v1/applicability`, `/api/v1/scans`, `/api/v1/dashboard`, `/api/v1/settings`).
- `privacy/test_governance_and_evidence.py` — Manual evidence creation, attachment upload with path-traversal rejection, reviewer approval, finding comments & audit history, DSAR workflows.
- `integration/test_migrations.py` — Alembic `upgrade head` against fresh SQLite database + schema verification.
- `integration/test_scan_pipeline_and_reports.py` — End-to-end scan pipeline against local ASGI test fixtures + PDF, Excel (`.xlsx`), JSON, and CSV report generation.
- `integration/test_synthetic_auth_and_retest.py` — Volatile synthetic login, session cookie flags, logout invalidation, cross-account IDOR detection, DSAR export check, retest & comparison diffing.

## 2. Frontend Verification Suite

Run Vitest component/workflow tests, strict TypeScript typechecking, and production bundle verification from `C:\HIPAA\frontend`:

```powershell
Set-Location C:\HIPAA\frontend
npm run test
npm run typecheck
npm run build
```

All `6` tests in `src/__tests__/platform.test.tsx` verify `PrivacyStatusIndicator`, `StatusBadge`, `FrameworkSummaryPanel`, non-heuristic `DashboardPage` control counts, `NewScanPage` authorization validation, and `ReportPreview` export controls.
