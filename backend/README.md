# WebCompliance Scanner — Backend

Local-first FastAPI backend for **WebCompliance Scanner – HIPAA & GDPR Website Compliance Assessment Platform**.

## Stack

- **API Framework:** FastAPI + Pydantic v2 + OpenAPI (`/api/v1/docs`)
- **Database & Migrations:** SQLite (`WAL` mode) + SQLAlchemy 2.0 + Alembic
- **Scanning Engine:** HTTPX (redirect/SSRF-guarded), BeautifulSoup4 (`lxml`), Playwright (Chromium)
- **Compliance Engine:** Modular HIPAA (`45 CFR §164.312` indicators) & GDPR (`Art. 5–49` indicators) rules registry
- **Security & Privacy:** Argon2 password hashing, PyJWT local tokens, secret/PHI redaction filter, egress allowlisting, safe local storage path validation
- **Reports:** ReportLab (PDF), OpenPyXL (Excel), JSON, and CSV

## Setup & Installation (Windows PowerShell)

```powershell
cd C:\HIPAA\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\playwright.exe install chromium
```

## Database Migrations

```powershell
cd C:\HIPAA\backend
.\.venv\Scripts\alembic.exe upgrade head
```

## Run Backend API Server

```powershell
cd C:\HIPAA\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```

## Run Tests & Linter

```powershell
cd C:\HIPAA\backend
.\.venv\Scripts\pytest.exe -v
.\.venv\Scripts\ruff.exe check app tests
```

## Security & Scope Limitations

- Automated website scanning evaluates observable technical, HTTP, HTML, cookie, and browser indicators only; it does **not** prove complete HIPAA or GDPR legal compliance.
- Application-level egress rules block unapproved outbound scanner traffic; strict air-gapped audits should also enforce host-level firewall rules.
