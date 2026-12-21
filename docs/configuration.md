# Configuration Reference — WebCompliance Scanner

Settings are loaded from `.env` at the repository root (or environment variables) via Pydantic Settings (`backend/app/core/config.py`).

| Variable | Default | Description |
|---|---|---|
| `ENVIRONMENT` / `APP_ENV` | `development` | Set to `production` to enforce strict `JWT_SECRET_KEY` validation and disable CORS dev diagnostics. |
| `AUTH_REQUIRED` | `true` | Require Bearer JWT / cookie authentication across workspace API routes when `true`. |
| `ENABLE_OPENAPI_DOCS` | `true` | Toggle `/api/v1/openapi.json` and `/api/v1/docs`. |
| `SECURITY_HEADERS_ENABLED` | `true` | Emit `nosniff`, `X-Frame-Options`, `Referrer-Policy`, and `no-store` headers. |
| `FRONTEND_URL` | `http://localhost:5173` | Active frontend origin (used by Vite `allowedHosts` and FastAPI CORS). |
| `BACKEND_URL` | `http://127.0.0.1:8000` | Backend base URL reference. |
| `CORS_ALLOWED_ORIGINS` / `CORS_ORIGINS` | `http://127.0.0.1:5173,http://localhost:5173` | Comma-separated explicitly permitted origins (never `*`). |
| `ALLOW_LOCAL_DEV_ORIGINS` | `true` | Automatically allows local `localhost`/`127.0.0.1` ports when `APP_ENV != production`. |
| `ALLOW_DYNAMIC_NGROK_ORIGINS` | `false` | Optional controlled HTTPS-only `ngrok-free.dev`/`ngrok.io` regex in non-production. |
| `TRUSTED_PROXY_IPS` | `127.0.0.1,::1` | Proxy peer IPs trusted for `X-Forwarded-Proto` / `X-Forwarded-For`. |
| `CORS_DIAGNOSTICS_ENABLED` | `true` | Log rejected `OPTIONS` preflight origin/headers safely outside production. |
| `WORKER_MODE` | `embedded` | `embedded` runs scan jobs in FastAPI; `external` delegates to `worker/run_worker.py`. |
| `SCHEDULER_ENABLED` | `true` | Enable APScheduler recurring scan loop (`false` on API when external worker runs it). |
| `JWT_SECRET_KEY` | Random ephemeral or `.env` | Must be `>=32` non-placeholder characters when `APP_ENV=production`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` | JWT expiration window in minutes. |
| `VITE_API_BASE_URL` | `http://127.0.0.1:8000` | Frontend API origin (`/` for Nginx same-origin Docker proxy). |
| `ALLOW_PRIVATE_IP_TARGETS` | `false` | Must remain `false` outside explicit local test harnesses (SSRF protection). |
| `ALLOWED_TARGET_PORTS` | `80,443` | Comma-separated destination ports permitted by `ScopeValidator`. |
| `MAX_CRAWL_PAGES` / `MAX_CRAWL_DEPTH` | `200` / `5` | Default crawler caps. |
| `SCANNER_RATE_LIMIT_RPS` | `4.0` | Maximum outbound request rate per second during crawl. |
| `MAX_HTTP_RESPONSE_BYTES` | `2000000` | Streaming HTTP body read ceiling. |
| `ZAP_ENABLED` / `ZAP_BASE_URL` | `false` / `http://127.0.0.1:8080` | Optional local OWASP ZAP daemon integration. |
| `OLLAMA_ENABLED` / `OLLAMA_BASE_URL` | `false` / `http://127.0.0.1:11434` | Optional local-only Ollama endpoint guard. |
