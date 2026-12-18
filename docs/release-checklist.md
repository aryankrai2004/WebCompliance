# Open-Source Release Checklist — WebCompliance Scanner

- [x] Real secrets, `.env`, and runtime SQLite/evidence/logs excluded via `.gitignore` and `.dockerignore`.
- [x] `.env.example` contains safe placeholders only; production validator blocks weak `JWT_SECRET_KEY`.
- [x] `LICENSE` (Apache-2.0) and community files (`CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`) present.
- [x] GitHub Issue & PR templates plus GitHub Actions CI workflows configured under `.github/`.
- [x] Dependency lockfiles (`backend/requirements-lock.txt`, `frontend/package-lock.json`) committed and audited.
- [x] SSRF, DNS rebinding protection, HTTP streaming response limits, JWT token revocation on logout, and API security headers enforced.
- [x] HIPAA/GDPR non-certification disclaimers and accurate coverage rules verified across UI and reports.
- [ ] Run `docker compose up --build` in an environment with an active Docker daemon to verify live multi-container startup before tagging release.
