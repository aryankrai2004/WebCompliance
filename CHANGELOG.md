# Changelog

All notable changes to **WebCompliance Scanner** are documented in this file.

## [1.0.0] - 2026-12-18

### Added
- **Compliance Assessment Engines:** 30 granular HIPAA controls (Privacy, Administrative §164.308, Physical §164.310, Technical §164.312, Breach Notification, Accountability with Required/Addressable flags) and 16 granular GDPR controls (Articles 5–49).
- **Multi-Stage Scanner & Browser Engine:** HTTPX streaming analyzer, TLS 1.2/1.3 & X.509 inspector, security analyzer (CORS/CSP/CSRF/leakage/secrets/optional canary probes), OpenAPI 3.x inspector, optional local OWASP ZAP client, and Playwright 10-step consent state machine + volatile synthetic auth runner.
- **Security & Auth Hardening:** Argon2id password hashing, JWT authentication with SQLite-persisted token revocation (`revoked_tokens`), production `JWT_SECRET_KEY` placeholder validation, API security response headers, DNS-cached SSRF protection in HTTP and Playwright interceptors, and local evidence redaction.
- **Governance & Operational Workflows:** Regulatory applicability wizard, manual evidence attachments with SHA-256 verification and reviewer approvals, DSAR tracking, finding comments & lifecycle history, APScheduler recurring scans, retest comparisons, and PDF/Excel/JSON/CSV report generation.
- **Self-Hosting & CI/CD:** Dedicated standalone worker (`worker/run_worker.py`), multi-stage backend/frontend Dockerfiles, unprivileged Nginx reverse proxy, `docker-compose.yml`, documentation suite, and GitHub Actions CI workflow.
