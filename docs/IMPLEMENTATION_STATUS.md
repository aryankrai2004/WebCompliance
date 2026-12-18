# Implementation Status — WebCompliance Scanner

This document records the verified implementation state of **WebCompliance Scanner** (HIPAA & GDPR Website Compliance Assessment Platform) in `C:\HIPAA`.

## 1. Platform Capabilities Summary

| Capability Area | Implementation Status | Source Modules |
|---|---|---|
| Local Auth & RBAC (`JWT` + `Argon2`/`bcrypt`) | Implemented | `backend/app/api/routes/auth.py`, `backend/app/core/security.py`, `frontend/src/pages/Auth/AuthPage.tsx` |
| Authorized Project & Scope CRUD | Implemented | `backend/app/api/routes/projects.py`, `backend/app/services/project_service.py`, `frontend/src/pages/Projects/ProjectsPage.tsx` |
| Regulatory Applicability Assessment | Implemented | `backend/app/compliance/applicability.py`, `backend/app/api/routes/applicability.py`, `frontend/src/pages/Applicability/ApplicabilityPage.tsx` |
| Bounded Crawler, HTTPX & TLS Inspection | Implemented | `backend/app/scanner/http/http_analyzer.py`, `backend/app/scanner/http/tls_inspector.py`, `backend/app/scanner/crawler/html_parser.py` |
| Technical Security & Canary Probing | Implemented | `backend/app/scanner/http/security_analyzer.py`, `backend/app/scanner/integrations/zap_client.py`, `frontend/src/pages/Security/SecurityAssessmentPage.tsx` |
| OpenAPI 3.x / Swagger JSON/YAML Inspection | Implemented | `backend/app/scanner/discovery/openapi_inspector.py` |
| Playwright 10-Step Consent State Machine | Implemented | `backend/app/scanner/browser/playwright_inspector.py`, `frontend/src/pages/GDPR/GdprAssessmentPage.tsx` |
| Volatile Synthetic Auth & Isolation Runner | Implemented | `backend/app/scanner/browser/synthetic_auth_runner.py` |
| Granular HIPAA Control Registry (`30` checks) | Implemented | `backend/app/compliance/hipaa/controls.py`, `backend/app/compliance/engine.py` |
| Granular GDPR Control Registry (`16` checks) | Implemented | `backend/app/compliance/gdpr/controls.py`, `backend/app/compliance/engine.py` |
| Manual Governance, File Upload & Reviewer Approval | Implemented | `backend/app/services/governance_service.py`, `backend/app/api/routes/governance.py`, `frontend/src/pages/Governance/GovernancePage.tsx` |
| DSAR Workflow & Retention Exception Tracking | Implemented | `backend/app/database/models.py` (`DsarTestRecord`), `backend/app/api/routes/governance.py`, `frontend/src/pages/Governance/GovernancePage.tsx` |
| Background Worker Queue, Pause/Resume & Scheduler | Implemented | `backend/app/jobs/queue.py`, `backend/app/jobs/worker.py`, `backend/app/jobs/scheduler.py` |
| Real Dashboard Metrics & Accurate Coverage Math | Implemented | `backend/app/services/dashboard_service.py`, `frontend/src/pages/Dashboard/DashboardPage.tsx` |
| Report Export (`PDF`, `XLSX`, `JSON`, `CSV`) | Implemented | `backend/app/reports/generators/pdf_generator.py`, `excel_generator.py`, `frontend/src/components/reports/ReportPreview.tsx` |
| Retests, Diff Comparison & Finding Audit History | Implemented | `backend/app/services/scan_service.py`, `frontend/src/pages/Schedules/SchedulesAndRetestsPage.tsx`, `frontend/src/components/findings/FindingDetailsDrawer.tsx` |

## 2. Quantitative Control Breakdown

- **HIPAA Registry Controls (`30` total):**
  - Automated (`AUTOMATED`): **8** (`HIPAA-CHK-001`–`004`, `HIPAA-CHK-006`, `HIPAA-CHK-007`, `HIPAA-CHK-011`, `HIPAA-CHK-012`).
  - Semi-automated (`SEMI_AUTOMATED`): **3** (`HIPAA-CHK-005`, `HIPAA-CHK-008`, `HIPAA-CHK-024`).
  - Manual organizational (`MANUAL`): **19** (`HIPAA-CHK-009`, `010`, `013`–`023`, `025`–`030`).
- **GDPR Registry Controls (`16` total):**
  - Automated (`AUTOMATED`): **3** (`GDPR-CHK-001`, `GDPR-CHK-003`, `GDPR-CHK-008`).
  - Semi-automated (`SEMI_AUTOMATED`): **5** (`GDPR-CHK-002`, `GDPR-CHK-004`, `GDPR-CHK-005`, `GDPR-CHK-006`, `GDPR-CHK-007`).
  - Manual governance/rights (`MANUAL`): **8** (`GDPR-CHK-009`–`GDPR-CHK-016`).
- **Coverage Rule:** `MANUAL_REVIEW`, `NOT_TESTED`, `NEEDS_REVIEW`, and `ERROR` are never counted as `PASS`. Both `automatedCoveragePercent` and `manualCoveragePercent` are computed explicitly from `AssessmentResult` and `ManualEvidence` rows.
