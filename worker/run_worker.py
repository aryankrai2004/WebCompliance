"""Standalone background scan worker and recurring scheduler entrypoint.

Run from repository root or container with PYTHONPATH pointing to backend/:
    python worker/run_worker.py
"""
from __future__ import annotations

import asyncio
import logging
import signal
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if BACKEND_DIR.is_dir() and str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.compliance.control_registry import sync_controls_to_db  # noqa: E402
from app.compliance.engine import ALL_CONTROLS  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.database.database import SessionLocal, init_db  # noqa: E402
from app.database.models import ScanJob  # noqa: E402
from app.jobs.scheduler import start_scheduler, stop_scheduler  # noqa: E402
from app.jobs.worker import execute_scan_job  # noqa: E402

logger = logging.getLogger("webcompliance.worker.runner")


async def worker_loop(stop_event: asyncio.Event) -> None:
    settings = get_settings()
    init_db()
    db = SessionLocal()
    try:
        sync_controls_to_db(db, ALL_CONTROLS)
    finally:
        db.close()

    start_scheduler()
    logger.info(
        "Standalone worker started (poll=%.1fs).",
        settings.worker_poll_interval_seconds,
    )
    try:
        while not stop_event.is_set():
            next_scan_id: str | None = None
            db = SessionLocal()
            try:
                queued = (
                    db.query(ScanJob)
                    .filter(ScanJob.status == "QUEUED", ScanJob.cancel_requested.is_(False))
                    .order_by(ScanJob.created_at.asc())
                    .first()
                )
                if queued:
                    queued.status = "RUNNING"
                    db.commit()
                    next_scan_id = queued.scan_id
            finally:
                db.close()

            if next_scan_id:
                await execute_scan_job(next_scan_id)
            else:
                try:
                    await asyncio.wait_for(
                        stop_event.wait(),
                        timeout=settings.worker_poll_interval_seconds,
                    )
                except asyncio.TimeoutError:
                    continue
    finally:
        stop_scheduler()
        logger.info("Standalone worker shut down cleanly.")


def main() -> None:
    settings = get_settings()
    configure_logging(settings.resolved_logs_dir)
    stop_event = asyncio.Event()

    def _request_stop(*_args: object) -> None:
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, _request_stop)
        except (ValueError, OSError):
            pass

    asyncio.run(worker_loop(stop_event))


if __name__ == "__main__":
    main()
