# API Documentation — WebCompliance Scanner

Base prefix: `/api/v1` (interactive OpenAPI Swagger UI available at `/api/v1/docs` when `ENABLE_OPENAPI_DOCS=true`).

## Core Endpoints

| Group | Method & Path | Purpose |
|---|---|---|
| Health | `GET /api/v1/health` | Backend, SQLite, and local privacy readiness check |
| Auth | `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me` | Local Argon2id user management, JWT login, and token revocation (`revoked_tokens`) |
| Projects | `GET/POST /api/v1/projects`, `GET/PUT/DELETE /api/v1/projects/{id}` | Authorized project & crawl scope CRUD |
| Applicability | `GET/POST /api/v1/applicability` | HIPAA & GDPR applicability onboarding questionnaire |
| Scans | `POST /api/v1/scans/validate-url`, `GET/POST /api/v1/scans`, `GET /api/v1/scans/{id}/progress`, `POST /api/v1/scans/{id}/{pause,resume,cancel,retest}`, `GET /api/v1/scans/compare` | Preflight validation, background scan lifecycle, retesting & baseline comparison |
| Compliance | `GET /api/v1/compliance/hipaa`, `GET /api/v1/compliance/gdpr` | Registry results, coverage metrics, consent state telemetry & tracker list |
| Findings & Evidence | `GET/PATCH /api/v1/findings/{id}`, `GET/POST /api/v1/findings/{id}/comments`, `GET /api/v1/findings/{id}/history`, `GET /api/v1/evidence` | Finding filtering, lifecycle updates, reviewer notes, audit trail & redacted evidence hashes |
| Manual Governance | `GET/POST /api/v1/evidence/manual`, `POST /api/v1/evidence/manual/{id}/upload`, `GET /api/v1/evidence/manual/{id}/download`, `PATCH /api/v1/evidence/manual/{id}/review`, `GET/POST /api/v1/dsar`, `GET/POST/DELETE /api/v1/schedules` | Organizational evidence, attachments, reviewer approvals, DSAR tracking & schedules |
| Reports & Settings | `GET/POST /api/v1/reports`, `GET /api/v1/reports/{id}/download?format={pdf,xlsx,json,csv}`, `GET/PUT /api/v1/settings` | Multi-format report generation & workspace privacy settings |
