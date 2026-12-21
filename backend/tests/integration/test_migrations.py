from __future__ import annotations

import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config


def test_alembic_upgrade_head_from_empty_sqlite(tmp_path: Path, monkeypatch) -> None:
    db_path = tmp_path / "fresh_migration.sqlite"
    backend_root = Path(__file__).resolve().parents[2]
    cfg = Config(str(backend_root / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_root / "app" / "database" / "migrations"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path.as_posix()}")

    # Override settings database path via env for env.py
    monkeypatch.setenv("DATABASE_PATH", str(db_path))
    from app.core.config import get_settings

    get_settings.cache_clear()
    try:
        command.upgrade(cfg, "head")
    finally:
        get_settings.cache_clear()

    conn = sqlite3.connect(db_path)
    tables = {
        row[0]
        for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    conn.close()

    expected = {
        "users",
        "projects",
        "project_scopes",
        "applicability_assessments",
        "scans",
        "scan_configurations",
        "scan_jobs",
        "compliance_controls",
        "assessment_results",
        "findings",
        "finding_history",
        "evidence",
        "gdpr_tracker_observations",
        "consent_test_results",
        "dsar_test_records",
        "reports",
        "manual_evidence",
        "reviewer_comments",
        "scan_schedules",
        "audit_logs",
        "application_settings",
        "user_sessions",
        "search_history",
    }
    assert expected.issubset(tables)
