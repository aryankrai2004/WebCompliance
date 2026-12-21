from __future__ import annotations

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings
from app.database.database import SessionLocal
from app.database.models import Project, ScanSchedule, User
from app.jobs.worker import schedule_background_scan
from app.schemas.scan import ScanCreateRequest
from app.services import notification_service, scan_service

logger = logging.getLogger("webcompliance.scheduler")

scheduler = AsyncIOScheduler()


async def _check_due_schedules() -> None:
    """Revalidate authorization and trigger due recurring project scans."""
    db = SessionLocal()
    try:
        active = db.query(ScanSchedule).filter(ScanSchedule.enabled.is_(True)).all()
        now = datetime.now(timezone.utc)
        for sched in active:
            if not sched.authorization_confirmed:
                logger.warning("Skipping schedule %s: authorization not confirmed.", sched.id)
                continue
            project = db.query(Project).filter(Project.id == sched.project_id).first()
            if not project or not project.scope or not project.scope.authorization_confirmed:
                continue

            # Trigger at most once per 24h unless cron is shorter (interval safety)
            if sched.last_run_at is not None:
                last_aware = (
                    sched.last_run_at
                    if sched.last_run_at.tzinfo is not None
                    else sched.last_run_at.replace(tzinfo=timezone.utc)
                )
                if (now - last_aware).total_seconds() < 3600:
                    continue

            try:
                fw_mode = sched.framework_mode if sched.framework_mode in {"hipaa", "gdpr", "both"} else "both"
                payload = ScanCreateRequest(
                    projectId=project.id,
                    targetUrl=project.target_url,
                    authorizationConfirmed=True,
                    authorizedTargetDomains=project.scope.authorized_domains,
                    approvedThirdPartyDomains=project.scope.approved_third_party_domains,
                    maxPages=project.scope.max_pages,
                    maxDepth=project.scope.max_depth,
                    requestTimeoutMs=project.scope.request_timeout_ms,
                    frameworkMode=fw_mode,  # type: ignore[arg-type]
                )
                owner_id = project.owner_id or sched.user_id
                owner = db.query(User).filter(User.id == owner_id).first() if owner_id else None
                scan = scan_service.create_scan(
                    db,
                    payload,
                    user=owner,
                    user_id=owner_id,
                    resolve_dns=True,
                    actor="scheduler",
                    scan_type="SCHEDULED",
                )
                sched.last_run_at = now
                notification_service.create_notification(
                    db,
                    user_id=owner_id,
                    notification_type="SCHEDULED_SCAN_EXECUTED",
                    title=f"Scheduled Scan Triggered: {project.domain}",
                    message=f"Recurring schedule {sched.id} launched scan {scan.id}.",
                    severity="Info",
                    project_id=project.id,
                    scan_id=scan.id,
                    related_url="/history",
                )
                db.commit()
                if get_settings().worker_mode == "embedded":
                    schedule_background_scan(scan.id)
                logger.info("Triggered scheduled scan %s for project %s.", scan.id, project.domain)
            except Exception as exc:
                logger.warning("Failed scheduled scan for %s: %s", project.domain, exc)
                try:
                    owner_id = project.owner_id or sched.user_id
                    notification_service.create_notification(
                        db,
                        user_id=owner_id,
                        notification_type="SCHEDULED_SCAN_FAILED",
                        title=f"Scheduled Scan Failed: {project.domain}",
                        message=f"Recurring schedule {sched.id} failed to start: {str(exc)[:300]}",
                        severity="High",
                        project_id=project.id,
                        related_url="/history",
                    )
                    db.commit()
                except Exception:
                    db.rollback()
    finally:
        db.close()


def start_scheduler() -> None:
    settings = get_settings()
    if settings.app_env == "test":
        return
    if not scheduler.running:
        scheduler.add_job(
            _check_due_schedules,
            trigger=IntervalTrigger(minutes=15),
            id="recurring_scan_check",
            replace_existing=True,
        )
        scheduler.start()


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
