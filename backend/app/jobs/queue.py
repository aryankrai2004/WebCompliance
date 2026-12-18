from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.database.models import Scan, ScanJob


def enqueue_scan_job(db: Session, scan: Scan) -> ScanJob:
    """Create a queued job in SQLite while preventing duplicate active jobs for the same scan."""
    existing = (
        db.query(ScanJob)
        .filter(ScanJob.scan_id == scan.id, ScanJob.status.in_(["QUEUED", "RUNNING", "PAUSED"]))
        .first()
    )
    if existing:
        raise ConflictError(f"Scan '{scan.id}' already has an active background job.")

    job = ScanJob(scan_id=scan.id, status="QUEUED")
    scan.status = "QUEUED"
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def request_job_pause(db: Session, scan_id: str) -> Scan:
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise NotFoundError("Scan", scan_id)

    job = db.query(ScanJob).filter(ScanJob.scan_id == scan_id).first()
    if job and job.status in {"QUEUED", "RUNNING"}:
        job.pause_requested = True
        job.status = "PAUSED"
        scan.status = "PAUSED"
        scan.current_stage = "Paused by Operator"
    db.commit()
    db.refresh(scan)
    return scan


def request_job_resume(db: Session, scan_id: str) -> Scan:
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise NotFoundError("Scan", scan_id)

    job = db.query(ScanJob).filter(ScanJob.scan_id == scan_id).first()
    if job and (job.pause_requested or job.status == "PAUSED"):
        job.pause_requested = False
        job.status = "RUNNING"
        scan.status = "RUNNING"
        scan.current_stage = "Resuming Scan"
    db.commit()
    db.refresh(scan)
    return scan


def request_job_cancellation(db: Session, scan_id: str) -> Scan:
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise NotFoundError("Scan", scan_id)

    job = db.query(ScanJob).filter(ScanJob.scan_id == scan_id).first()
    if job and job.status in {"QUEUED", "RUNNING", "PAUSED"}:
        job.cancel_requested = True
        job.pause_requested = False
        if job.status in {"QUEUED", "PAUSED"}:
            job.status = "CANCELLED"
            scan.status = "CANCELLED"
            scan.current_stage = "Cancelled"
    elif scan.status in {"PENDING", "QUEUED", "RUNNING", "PAUSED"}:
        scan.status = "CANCELLED"
        scan.current_stage = "Cancelled"

    db.commit()
    db.refresh(scan)
    return scan
