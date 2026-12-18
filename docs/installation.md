# Installation Guide — WebCompliance Scanner

## 1. Option A — Docker Compose (Recommended)

### Prerequisites
- Docker Engine `24+` and Docker Compose v2

### Steps
1. Clone the repository and enter the directory:
   ```bash
   git clone <repository-url>
   cd webcompliance-scanner
   ```
2. Create local configuration from `.env.example`:
   ```bash
   cp .env.example .env
   ```
   Replace `JWT_SECRET_KEY` with a strong random secret (`>= 32` characters if running with `APP_ENV=production`).
3. Build and launch all services (`backend`, `worker`, `frontend` Nginx proxy):
   ```bash
   docker compose up --build
   ```
4. Access the application:
   - **Frontend UI:** `http://127.0.0.1:8080`
   - **Backend API & Swagger Docs:** `http://127.0.0.1:8000/api/v1/docs`

---

## 2. Option B — Manual Local Installation (Without Docker)

### Prerequisites
- Python `3.10+` (`3.11+` recommended)
- Node.js `20+` and npm `10+`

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
Run `.\scripts\development\start_backend.ps1` and `.\scripts\development\start_frontend.ps1` in two terminals, and open `http://127.0.0.1:5173`.
