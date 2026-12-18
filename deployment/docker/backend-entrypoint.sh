#!/bin/sh
set -eu

mkdir -p /data/local-data/database /data/local-data/scans /data/local-data/evidence /data/local-data/reports /data/local-data/logs
cd /app/backend
alembic upgrade head

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
