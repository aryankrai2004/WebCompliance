# WebCompliance Scanner

**Local-First HIPAA & GDPR Website Compliance Assessment Platform**

WebCompliance Scanner is a self-hosted, open-source platform for assessing authorized websites and web APIs against technical security and privacy indicators aligned with **HIPAA (45 CFR Part 164)** and **GDPR (Regulation (EU) 2016/679)**. Designed with a strict **local-first architecture**, all scan execution, evidence storage, SQLite databases, and PDF/Excel/JSON/CSV reports remain on your infrastructure—with zero telemetry, zero cloud uploads, and zero required external AI APIs.

> **Important Compliance Disclaimer:** WebCompliance Scanner is an assessment and evidence-management tool, **not** an official HIPAA or GDPR certification body or substitute for legal counsel. Automated web checks only inspect observable HTTP, TLS, DOM, browser storage, and API responses; internal organizational, administrative, physical, contractual, and backend security controls require human evidence review and qualified compliance sign-off.

---

## Key Features

- **Authorized Target & SSRF Controls:** Mandatory explicit authorization confirmation, domain/path allowlists and exclusions, DNS resolution validation, private/loopback/metadata IP blocking (`169.254.169.254`, RFC 1918), redirect destination revalidation, bounded streaming response caps, and configurable crawl limits.
- **Multi-Stage Scanning Engine:**
  - HTTPX transport & security header inspection (HSTS, CSP, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, cache control).
  - Direct TLS 1.2/1.3 & X.509 certificate verification.
  - CORS misconfiguration, form CSRF tokens, HTTP method/404 stack trace leakage, exposed secret pattern matching, and opt-in non-destructive canary probes.
  - OpenAPI 3.x / Swagger JSON & YAML endpoint auth/schema inspection.
  - Optional local OWASP ZAP connector (`ZAP_ENABLED=false` by default).
- **Playwright Privacy & Auth State Machine:** Headless Chromium inspection of pre-consent cookies/storage/third-party beacons, `Reject All` enforcement + reload persistence, `Accept All` & withdrawal controls, plus volatile RAM-only synthetic authentication, session rotation, logout invalidation, cross-account IDOR checks, and DSAR export checks.
- **Granular Control Registries & Applicability Assessment:**
  - **30 HIPAA controls** (8 automated, 3 semi-automated, 19 manual organizational controls with explicit **Required** / **Addressable** tracking).
  - **16 GDPR controls** (3 automated, 5 semi-automated, 8 manual governance & DSAR workflows across Articles 5–49).
  - Dedicated applicability onboarding wizard avoiding URL/IP guesswork.
- **Manual Governance & Reporting:** Secure attachment uploads with extension/size validation and SHA-256 digests, reviewer approvals, DSAR SLA & lawful retention exception tracking, finding comments/history, retests & baseline comparisons, and downloadable **PDF, Excel (`.xlsx`), JSON, and CSV** reports.

## Architecture Overview

- `frontend/` — React 19, TypeScript, Tailwind CSS v3, Recharts, bundled `@fontsource` fonts (no external CDNs).
- `backend/` — Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, SQLite (WAL mode), Alembic, HTTPX, BeautifulSoup4, Playwright, ReportLab, OpenPyXL.
- `worker/` — Standalone asynchronous scan worker and APScheduler runner sharing the SQLite database & `local-data/` volumes.
- `deployment/` — Multi-stage Dockerfiles (`deployment/docker/`) and hardened Nginx reverse proxy (`deployment/nginx/`).
- `local-data/` — Local runtime databases, redacted evidence JSON, uploaded attachments, reports, and logs (ignored by Git).

## Screenshots

> _UI Preview Placeholders:_ Add captured screenshots of the Compliance Overview dashboard, New Scan Wizard, Manual Governance Workspace, and PDF Report preview into `docs/assets/` before tagging a public GitHub release.

## System Requirements

- **Docker option:** Docker Engine `24+` and Docker Compose v2.
- **Manual local option:** Python `3.10+` (`3.11+` recommended), Node.js `20+` / npm `10+`, and Chromium system libraries for Playwright.

---

## Quick Start with Docker Compose

```bash
git clone <repository-url>
cd webcompliance-scanner
cp .env.example .env
# Generate and set a strong >=32-character JWT_SECRET_KEY in .env before production use
docker compose up --build
```

- **Web UI (via Nginx):** `http://127.0.0.1:8080`
- **Backend API & Swagger Docs:** `http://127.0.0.1:8000/api/v1/docs`
- **API Healthcheck:** `http://127.0.0.1:8000/api/v1/health`

See [docs/deployment-guide.md](docs/deployment-guide.md) for persistent volume backups and reverse-proxy TLS configuration.

## Manual Local Installation (Without Docker)

### Linux / macOS

```bash
cp .env.example .env
chmod +x scripts/setup/setup_local.sh scripts/development/start_local.sh
./scripts/setup/setup_local.sh
./scripts/development/start_local.sh
```

### Windows (PowerShell)

```powershell
Copy-Item .env.example .env
.\scripts\setup\setup_backend.ps1
Set-Location frontend; npm ci; Set-Location ..
```

Start the API and UI in two terminals:

```powershell
# Terminal 1 (Backend on http://127.0.0.1:8000)
.\scripts\development\start_backend.ps1

# Terminal 2 (Frontend on http://127.0.0.1:5173)
.\scripts\development\start_frontend.ps1
```

## Safe Demonstration Seed Data

To populate clearly labeled `[DEMO]` synthetic sample projects, findings, manual evidence, and DSAR items using reserved RFC 2606 domains (`portal.example.org`), run:

```bash
python scripts/maintenance/seed_demo_data.py
```

## Running Tests & Quality Checks

**Backend (`backend/`):**

```bash
ruff check app tests
pytest -v
```

**Frontend (`frontend/`):**

```bash
npm run test
npm run typecheck
npm run build
```

## Security Limitations & Governance

- Host-level firewall / container egress restrictions are recommended in addition to application-level `ScopeValidator` and `NetworkEgressPolicy` checks during sensitive audits.
- Volatile RAM-only synthetic credentials require running the backend in single-worker mode (`--workers 1`).
- See [SECURITY.md](SECURITY.md), [docs/security-model.md](docs/security-model.md), and [docs/compliance-limitations.md](docs/compliance-limitations.md).

## Contributing & License

- Contributions welcome! Read [CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
- Licensed under the **Apache License 2.0** — see [LICENSE](LICENSE).

# Backend (if restarting manually)
C:\HIPAA\scripts\development\start_backend.ps1

# Frontend (if restarting manually)
C:\HIPAA\scripts\development\start_frontend.ps1

# Expose frontend + proxied /api through ngrok
ngrok http 5173