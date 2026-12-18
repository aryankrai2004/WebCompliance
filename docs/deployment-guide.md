# Local Deployment & Run Guide — WebCompliance Scanner

## 1. Prerequisites

- Python `3.10+` (`3.10.11` verified in `C:\HIPAA\backend\.venv`)
- Node.js + npm (`C:\HIPAA\frontend`)
- Local Playwright Chromium browser binary (installed in `.venv`)

## 2. Environment Configuration

Copy `.env.example` to `.env` in `C:\HIPAA` (and verify `C:\HIPAA\frontend\.env` sets `VITE_API_BASE_URL=http://127.0.0.1:8000`).  
Optional local OWASP ZAP integration defaults to disabled (`ZAP_ENABLED=false`, `ZAP_BASE_URL=http://127.0.0.1:8080`).

## 3. Database Setup & Migrations

```powershell
Set-Location C:\HIPAA\backend
.\.venv\Scripts\alembic.exe upgrade head
```

## 4. Running in Local Development

**Terminal 1 — FastAPI Backend (`127.0.0.1:8000`):**

```powershell
Set-Location C:\HIPAA\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — React Frontend (`127.0.0.1:5173`):**

```powershell
Set-Location C:\HIPAA\frontend
npm run dev
```

## 5. Production Local Deployment

1. Build static frontend assets:
   ```powershell
   Set-Location C:\HIPAA\frontend
   npm run build
   ```
   Serve `C:\HIPAA\frontend\dist` via a local reverse proxy (Nginx, Caddy, or IIS) bound to loopback or an internal admin interface.
2. Run FastAPI with a dedicated service supervisor binding strictly to `127.0.0.1:8000` (`uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1` — single worker preserves volatile in-memory synthetic credential and JWT revocation tables unless externalized).
3. Enforce host-level firewall / OS egress controls restricting outbound traffic from the backend service account if running strict air-gapped compliance assessments.
4. Schedule encrypted OS-level backups of `C:\HIPAA\local-data\database\`, `local-data\evidence\`, and `local-data\reports\`.
