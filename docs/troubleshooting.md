# Troubleshooting Guide — WebCompliance Scanner

- **`SCOPE_VIOLATION` on localhost or internal targets:** By default, `ALLOW_PRIVATE_IP_TARGETS=false` blocks `127.0.0.1`, RFC 1918 ranges, and `169.254.169.254` to prevent SSRF. Only toggle `ALLOW_PRIVATE_IP_TARGETS=true` in isolated local testing environments.
- **`JWT_SECRET_KEY` startup ValueError in production:** When `APP_ENV=production`, `Settings` blocks known placeholder secrets and keys shorter than 32 characters. Generate a random hex/base64 secret before starting Uvicorn or Compose.
- **Playwright executable missing:** Run `playwright install chromium` inside `backend/.venv` (or rebuild `Dockerfile.backend`).
- **Worker not picking up scans in Docker Compose:** Confirm the `worker` container is running (`docker compose logs worker`) and both `backend` and `worker` mount the same `webcompliance_data` SQLite volume with `WORKER_MODE=external` on the backend.
- **Frontend shows standalone/mock state:** Verify `VITE_API_BASE_URL` matches the running backend (`http://127.0.0.1:8000` for Vite dev or `/` behind Nginx) and restart `npm run dev` after `.env` changes.
