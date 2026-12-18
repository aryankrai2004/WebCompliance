from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

# Configure test environment before importing app modules
os.environ["APP_ENV"] = "test"
os.environ["AUTH_REQUIRED"] = "false"

from app.compliance.control_registry import sync_controls_to_db  # noqa: E402
from app.compliance.engine import ALL_CONTROLS  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.database.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def test_db_session(tmp_path: Path):
    db_file = tmp_path / "test_webcompliance.sqlite"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _pragmas(dbapi_connection, _record):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON;")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    session = TestingSession()
    sync_controls_to_db(session, ALL_CONTROLS)

    settings = get_settings()
    settings.reports_dir = str(tmp_path / "reports")
    settings.evidence_dir = str(tmp_path / "evidence")
    settings.scans_dir = str(tmp_path / "scans")

    try:
        yield session, TestingSession
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def api_client(test_db_session):
    session, _ = test_db_session

    def _override_get_db():
        try:
            yield session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
