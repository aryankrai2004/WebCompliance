# Architecture — WebCompliance Scanner

## 1. System Topology

WebCompliance Scanner runs locally with a strict separation between the React 19 UI (`frontend/`), the FastAPI backend (`backend/app/`), SQLite persistence (`local-data/database/`), and local file artifacts (`local-data/evidence/`, `local-data/reports/`).

- **Frontend (`frontend/src/`):** React 19 + TypeScript + Tailwind CSS v3 + Vite + Recharts + Lucide Icons + local `@fontsource` fonts (no external CDN requests). Tokens live solely in memory (`apiClient.ts`)—never in `localStorage` or `sessionStorage`.
- **Backend API (`backend/app/api/routes/`):** FastAPI modular routers under `/api/v1` covering `auth`, `projects`, `applicability`, `scans`, `dashboard`, `hipaa`, `gdpr`, `findings`, `evidence`, `governance`, `reports`, `settings`, and `health`.
- **Persistence & Migrations (`backend/app/database/`):** SQLAlchemy 2.0 ORM on SQLite WAL mode with Alembic migrations (`2aa8c36f3dae_initial_schema.py` -> `82912b56f4ae_comprehensive_platform.py`).

## 2. Scan Execution Pipeline (`backend/app/scanner/orchestrator.py`)

Each authorized scan progresses through bounded stages guarded by `ScopeValidator` and `NetworkEgressPolicy` with cooperative pause/cancel checkpoints:

1. **Stage 1 — Target Validation & TLS (`tls_inspector.py`):** Syntax check, DNS resolution pinning (SSRF / private-IP / loopback blocking unless explicitly enabled in local dev), HTTP-to-HTTPS redirect check, TLS 1.2/1.3 & X.509 cert inspection.
2. **Stage 2 — Website & Browser Discovery (`http_analyzer.py`, `html_parser.py`, `playwright_inspector.py`):** Bounded HTTP crawl (`max_pages`, `max_depth`), HTML parsing (forms, auth pages, privacy/NPP links, cookie banners, external scripts), and local Playwright Consent State Machine (fresh context -> pre-consent capture -> Reject All -> reload persistence -> Accept All -> withdrawal check).
3. **Stage 3 — Security, API & Optional Integrations (`security_analyzer.py`, `openapi_inspector.py`, `zap_client.py`, `synthetic_auth_runner.py`):** CORS reflection, weak CSP, `Permissions-Policy`, 404 stack trace leakage, exposed secret scan, OpenAPI 3.x auth declaration audit, bounded non-destructive canary probes (if opted in), optional local OWASP ZAP connector (`ZAP_ENABLED=false` default), and volatile synthetic auth / IDOR / DSAR checks.
4. **Stage 4 — Compliance Engine & Evidence Storage (`compliance/engine.py`, `privacy/redaction/redactor.py`):** Evaluates all 46 registered controls, writes redacted JSON evidence bundles to `local-data/evidence/`, records `AssessmentResult`, `Finding`, `FindingHistory`, `ConsentTestResult`, and `GdprTrackerObservation` rows.
5. **Stage 5 — Background Jobs & Scheduling (`jobs/queue.py`, `worker.py`, `scheduler.py`):** Database-backed worker queue supporting pause, resume, cancellation, deduplication, and APScheduler recurring scans with mandatory authorization & scope re-validation.
