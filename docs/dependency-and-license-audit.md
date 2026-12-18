# Dependency & License Audit — WebCompliance Scanner

## 1. Repository License Decision

- **Selected License:** `Apache License 2.0` (`LICENSE`)
- **Copyright Attribution:** `Copyright 2026 WebCompliance Scanner Contributors`
- **Compatibility Finding:** All direct and transitive dependencies across both Python and npm use permissive (`MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `Apache-2.0`, `PSF-2.0`, `MIT-0`, `MIT-CMU`, `BlueOak-1.0.0`, `CC-BY-4.0`, `OFL-1.1`) or weak file-level copyleft (`MPL-2.0` for `certifi`, `pathspec`/`mozilla`) licenses compatible with `Apache-2.0`. Zero GPL or AGPL dependencies exist.

## 2. Backend Python Dependency Inventory (`59` Distributions)

Direct runtime requirements are declared in `backend/requirements.txt`, with exact locked transitive pins recorded in `backend/requirements-lock.txt`.

| Package | Version | License | Role |
|---|---|---|---|
| `fastapi` | `0.162.5` | MIT | HTTP API framework |
| `uvicorn` | `0.54.0` | BSD-3-Clause | ASGI server |
| `pydantic` / `pydantic-settings` | `2.14.4` / `2.15.0` | MIT | Validation & configuration |
| `SQLAlchemy` | `2.0.59` | MIT | Relational ORM |
| `alembic` | `1.20.1` | MIT | Schema migrations |
| `httpx` | `0.29.0` | BSD-3-Clause | Async HTTP scanner client |
| `beautifulsoup4` / `lxml` | `4.15.0` / `6.2.1` | MIT / BSD-3-Clause | HTML parsing & DOM extraction |
| `playwright` | `1.66.0` | Apache-2.0 | Local Chromium consent/DOM inspection |
| `PyJWT` | `2.15.1` | MIT | Local JWT tokens |
| `argon2-cffi` | `25.1.0` | MIT | Argon2id password hashing |
| `APScheduler` | `3.11.3` | MIT | Recurring local scan scheduler |
| `reportlab` | `5.1.0` | BSD | PDF report generation |
| `openpyxl` | `3.1.5` | MIT | Excel (`.xlsx`) export |
| `PyYAML` | `6.0.5` | MIT | OpenAPI YAML parsing |
| `python-multipart` | `0.0.32` | Apache-2.0 | Evidence upload form parsing |
| `python-dotenv` | `1.2.4` | BSD-3-Clause | Local `.env` loading |
| `pytest` / `pytest-asyncio` / `ruff` | `9.2.0` / `1.5.0` / `0.17.8` | MIT / Apache-2.0 / MIT | Test & lint tooling |

- **Python Vulnerability Scan Status:** Reproducible lockfile generated (`requirements-lock.txt`). `pip-audit` runs in CI via `.github/workflows/ci.yml` (offline local `.venv` does not have `pip-audit` pre-installed).

## 3. Frontend npm Dependency Inventory (`211` Installed Package Directories)

- **Vulnerability Audit (`npm audit --json`):** `0` critical, `0` high, `0` moderate, `0` low (`total: 0` across `264` tracked dependencies: `52` prod, `212` dev).
- **License Summary (`node_modules`):** `MIT` (`171`), `ISC` (`18`), `Apache-2.0` (`9`), `BSD-3-Clause` (`3`), `OFL-1.1` (`3`, `@fontsource` fonts), `BSD-2-Clause` (`2`), `MPL-2.0` (`2`), `CC-BY-4.0` (`1`), `BlueOak-1.0.0` (`1`), `MIT AND ISC AND BSD-3-Clause` (`1`).
- **Lockfile:** `frontend/package-lock.json` is committed and used via `npm ci` in Docker and CI.
