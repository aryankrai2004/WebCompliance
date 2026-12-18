# Bootstrap backend virtual environment, dependencies, Playwright Chromium, and SQLite migrations
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\..\backend")

if (-not (Test-Path ".venv")) {
  python -m venv .venv
}

.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\playwright.exe install chromium
.\.venv\Scripts\alembic.exe upgrade head

Write-Host "Backend setup complete."
