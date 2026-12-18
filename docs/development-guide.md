# Development Guide — WebCompliance Scanner

## Repository Layout

- `backend/` — FastAPI application, SQLAlchemy models, Alembic migrations, scanner & compliance engines, Pytest suite.
- `worker/` — Standalone background worker & scheduler runner (`run_worker.py`).
- `frontend/` — React 19 + TypeScript + Tailwind CSS UI and Vitest tests.
- `deployment/` — Multi-stage Dockerfiles (`docker/`) and Nginx config (`nginx/`).
- `scripts/` — Bootstrap, local startup, and `[DEMO]` seeding utilities.
- `docs/` — Architecture, compliance catalog, API, security, deployment, and testing guides.

## Local Development Commands

- **Backend Lint & Tests:**
  ```bash
  cd backend
  ruff check app tests
  pytest -v
  ```
- **Create a New Alembic Migration:**
  ```bash
  cd backend
  alembic revision --autogenerate -m "describe_change"
  alembic upgrade head
  ```
- **Frontend Tests, Typecheck & Build:**
  ```bash
  cd frontend
  npm run test
  npm run typecheck
  npm run build
  ```
- **Seed Safe Demo Data:** `python scripts/maintenance/seed_demo_data.py`
