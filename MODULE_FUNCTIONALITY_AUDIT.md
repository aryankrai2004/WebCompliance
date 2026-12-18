# Module Functionality Audit (Initial vs. Remediated Verification)

Updated after complete remediation and Playwright end-to-end verification on **2026-12-18**.

| Module | Frontend | Backend | Database | Integration | Initial Status | Final Verified Status |
|---|---|---|---|---|---|---|
| **Workspace Loader (`AppStateContext`)** | Implemented | Implemented | Available | Fixed (`Promise.allSettled`) | **BROKEN** | **WORKING** |
| **Dashboard (`DashboardPage`)** | Upgraded (metrics, filters, alerts, charts) | Upgraded (`dashboard_service.py`) | Available | Verified E2E | **BROKEN** | **WORKING** |
| **Security Alerts (`AlertsPage` & `alert_service`)** | Implemented | Implemented | `security_alerts` table | Verified E2E | **NOT IMPLEMENTED** | **WORKING** |
| **Notification System (`TopNavbar` & `notification_service`)** | Implemented | Implemented | `notifications` table | Verified E2E | **BROKEN** | **WORKING** |
| **Manual Governance (`/api/v1/evidence/manual`)** | Implemented (46 controls synced) | Route order fixed in `router.py` | Available | Verified E2E (`46` options) | **BROKEN** | **WORKING** |
| **Scan History & Persistence (`ScanHistoryPage`)** | Upgraded (project/date filters, check breakdown) | Persisted check/severity counts | `scans` migrated (`c3a7d1e9b402`) | Verified across backend restart | **PARTIALLY WORKING** | **WORKING** |
| **Projects & Scope (`ProjectsPage`)** | Upgraded (Create, Edit, Delete, Launch) | Implemented | Available | Verified E2E + API | **PARTIALLY WORKING** | **WORKING** |
| **Scanning Engine & Background Worker** | Implemented | Verified | Available | Verified E2E + Pytest | **WORKING** | **WORKING** |
| **HIPAA & GDPR Compliance Views** | Fixed `IllustrativeNotice` gating | Verified | Available | Verified Pytest + Vitest | **PARTIALLY WORKING** | **WORKING** |
| **Findings & Evidence** | Implemented | Fixed route ordering | Available | Verified Pytest | **PARTIALLY WORKING** | **WORKING** |
| **Reports & Exports (`PDF`/`XLSX`/`JSON`/`CSV`)** | Fixed `useEffect` scan selector | Verified + notification emit | Available | Verified E2E (`200 OK` x 4 formats) | **PARTIALLY WORKING** | **WORKING** |
| **Schedules & Retest Comparison** | Fixed async selector initialization | Verified + notification emit | Available | Verified Pytest + E2E retest | **PARTIALLY WORKING** | **WORKING** |
| **Settings & Local Auth (`JWT` + `Argon2`)** | Fixed SQLite save banner & auditor fallback | JWT revocation + security headers | `revoked_tokens` table | Verified Pytest | **PARTIALLY WORKING** | **WORKING** |
| **Docker & Multi-Container Deployment** | `Dockerfile.frontend` + Nginx | `Dockerfile.backend` + `worker/` | Compose volume | Compose YAML valid; daemon stopped on host | **NOT TESTED** | **BLOCKED (Host Docker Daemon Off)** |
