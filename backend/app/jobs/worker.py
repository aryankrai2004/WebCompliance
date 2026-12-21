from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional

import httpx
from sqlalchemy.orm import sessionmaker

from app.compliance.engine import evaluate_and_persist_scan
from app.core.config import get_settings
from app.database.database import SessionLocal
from app.database.models import AuditLog, Scan, ScanConfiguration, ScanJob
from app.privacy.redaction.redactor import redact_text
from app.scanner.browser.synthetic_auth_runner import EphemeralSyntheticAccount
from app.scanner.orchestrator import run_scan_pipeline
from app.scanner.scope_validator import ScopePolicy, parse_domain_csv
from app.services import alert_service, notification_service

logger = logging.getLogger("webcompliance.worker")

# Volatile in-memory store for ephemeral synthetic credentials (never persisted to SQLite/logs)
_EPHEMERAL_SYNTHETIC_ACCOUNTS: dict[str, EphemeralSyntheticAccount] = {}


def register_ephemeral_synthetic_account(
    scan_id: str,
    account: EphemeralSyntheticAccount,
) -> None:
    _EPHEMERAL_SYNTHETIC_ACCOUNTS[scan_id] = account


def _pop_ephemeral_synthetic_account(scan_id: str) -> Optional[EphemeralSyntheticAccount]:
    return _EPHEMERAL_SYNTHETIC_ACCOUNTS.pop(scan_id, None)


def _ts_str(dt: datetime | None = None) -> str:
    target = dt or datetime.now(timezone.utc)
    return target.strftime("%Y-%m-%d %H:%M")


def _append_log(scan: Scan, level: str, stage: str, message: str) -> None:
    logs: list[dict[str, Any]] = json.loads(scan.logs_json or "[]")
    logs.append(
        {
            "id": f"log-{len(logs) + 1}",
            "timestamp": _ts_str(),
            "level": level,
            "stage": stage,
            "message": redact_text(message, 400),
        }
    )
    scan.logs_json = json.dumps(logs[-250:])


def _update_step(scan: Scan, active_stage: str, status_override: str | None = None) -> None:
    steps: list[dict[str, Any]] = json.loads(scan.steps_json or "[]")
    stage_order = {
        "Target Validation": 0,
        "HTTP & Discovery": 1,
        "Security Analysis": 2,
        "Browser Inspection": 3,
        "Synthetic Auth": 4,
        "API Discovery": 5,
        "Compliance Evaluation": 6,
    }
    idx_active = stage_order.get(active_stage, -1)
    for i, st in enumerate(steps):
        if status_override == "CANCELLED" and st.get("status") in {"in_progress", "pending", "paused"}:
            st["status"] = "cancelled"
        elif status_override == "COMPLETED":
            st["status"] = "completed"
        elif idx_active >= 0:
            if i < idx_active:
                st["status"] = "completed"
            elif i == idx_active:
                st["status"] = "in_progress"
    scan.steps_json = json.dumps(steps)


async def execute_scan_job(
    scan_id: str,
    *,
    session_factory: sessionmaker = SessionLocal,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    resolve_dns: bool = True,
) -> None:
    """Run a scan job end-to-end and persist incremental progress, results, and findings."""
    settings = get_settings()
    synthetic_account = _pop_ephemeral_synthetic_account(scan_id)
    db = session_factory()
    try:
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        job = db.query(ScanJob).filter(ScanJob.scan_id == scan_id).first()
        cfg = db.query(ScanConfiguration).filter(ScanConfiguration.scan_id == scan_id).first()
        if not scan or not cfg:
            return

        if job and job.cancel_requested:
            scan.status = "CANCELLED"
            job.status = "CANCELLED"
            db.commit()
            return

        now = datetime.now(timezone.utc)
        scan.status = "RUNNING"
        scan.started_at = scan.started_at or now
        scan.current_stage = "Target Validation"
        scan.progress_percent = 5
        if job:
            job.status = "RUNNING"
            job.attempts += 1
        _append_log(scan, "INFO", "Queue", f"Worker started scan {scan.id} for {scan.domain}.")
        notification_service.create_notification(
            db,
            user_id=scan.user_id,
            notification_type="SCAN_STARTED",
            title=f"Scan Started: {scan.domain}",
            message=f"Background worker started {scan.frameworks} assessment ({scan.id}) for {scan.target_url}.",
            severity="Info",
            project_id=scan.project_id,
            scan_id=scan.id,
            related_url="/scan/execution",
        )
        db.commit()

        modules = json.loads(cfg.modules_json or "{}")
        policy = ScopePolicy(
            target_url=scan.target_url,
            authorization_confirmed=cfg.authorization_confirmed,
            authorized_domains=parse_domain_csv(cfg.authorized_target_domains),
            approved_third_party_domains=parse_domain_csv(cfg.approved_third_party_domains),
            allowed_ports=settings.allowed_port_set,
            allow_private_ips=settings.allow_private_ip_targets or transport is not None,
            max_pages=cfg.max_pages,
            max_depth=cfg.max_depth,
            max_redirects=settings.max_redirects,
            request_timeout_ms=cfg.request_timeout_ms,
        )

        def should_pause() -> bool:
            db.expire_all()
            j = db.query(ScanJob).filter(ScanJob.scan_id == scan_id).first()
            return bool(j and j.pause_requested and not j.cancel_requested)

        def should_cancel() -> bool:
            db.expire_all()
            j = db.query(ScanJob).filter(ScanJob.scan_id == scan_id).first()
            return bool(j and j.cancel_requested)

        def on_progress(stage: str, pct: int, pages: int, level: str, msg: str) -> None:
            scan.current_stage = stage
            scan.progress_percent = pct
            scan.pages_crawled = pages
            _update_step(scan, stage)
            _append_log(scan, level, stage, msg)
            db.commit()

        ctx = await run_scan_pipeline(
            policy,
            use_browser=bool(modules.get("browserInspection", True)),
            run_consent_state_machine=bool(modules.get("cookieAndTrackerInspection", True)),
            active_security_probing=bool(modules.get("activeSecurityProbing", False)),
            allow_zap_active=bool(modules.get("allowZapActive", False)),
            openapi_spec_raw=cfg.openapi_spec_raw,
            synthetic_account=synthetic_account,
            transport=transport,
            resolve_dns=resolve_dns,
            should_pause=should_pause,
            should_cancel=should_cancel,
            on_progress=on_progress,
        )

        if ctx.cancelled:
            scan.status = "CANCELLED"
            scan.completed_at = datetime.now(timezone.utc)
            _update_step(scan, "Cancelled", status_override="CANCELLED")
            if job:
                job.status = "CANCELLED"
            notification_service.create_notification(
                db,
                user_id=scan.user_id,
                notification_type="SCAN_CANCELLED",
                title=f"Scan Cancelled: {scan.domain}",
                message=f"Assessment {scan.id} was cancelled before completion.",
                severity="Info",
                project_id=scan.project_id,
                scan_id=scan.id,
                related_url="/history",
            )
            db.commit()
            return

        scan.current_stage = "Compliance Evaluation"
        scan.progress_percent = 90
        scan.pages_crawled = len(ctx.http_pages)
        _update_step(scan, "Compliance Evaluation")
        _append_log(scan, "INFO", "Compliance", "Evaluating HIPAA & GDPR compliance controls.")
        db.commit()

        framework_mode = cfg.framework_mode
        if framework_mode not in {"hipaa", "gdpr", "both"}:
            framework_mode = "both"

        summary = evaluate_and_persist_scan(db, scan, ctx, framework_mode)  # type: ignore[arg-type]

        finished = datetime.now(timezone.utc)
        scan.status = "COMPLETED"
        scan.current_stage = "Assessment Complete"
        scan.progress_percent = 100
        scan.completed_at = finished
        if scan.started_at:
            started_aware = (
                scan.started_at
                if scan.started_at.tzinfo is not None
                else scan.started_at.replace(tzinfo=timezone.utc)
            )
            scan.duration_seconds = max(1, int((finished - started_aware).total_seconds()))
        _update_step(scan, "Compliance Evaluation", status_override="COMPLETED")
        _append_log(
            scan,
            "PASS",
            "Complete",
            f"Assessment finished ({summary.controls_evaluated} controls evaluated, {summary.findings_created} findings).",
        )
        if job:
            job.status = "COMPLETED"

        db.add(
            AuditLog(
                user_id=scan.user_id,
                actor="worker",
                action="SCAN_COMPLETED",
                resource_type="scan",
                resource_id=scan.id,
                detail=f"Completed {scan.domain} ({summary.findings_created} findings)",
            )
        )
        notification_service.create_notification(
            db,
            user_id=scan.user_id,
            notification_type="SCAN_COMPLETED",
            title=f"Scan Completed: {scan.domain}",
            message=f"Assessment {scan.id} finished ({summary.controls_evaluated} controls, {summary.findings_created} findings).",
            severity="Info" if summary.findings_created == 0 else "Medium",
            project_id=scan.project_id,
            scan_id=scan.id,
            related_url="/history",
        )
        db.commit()

    except Exception as exc:
        logger.exception("Scan job %s failed", scan_id)
        try:
            scan = db.query(Scan).filter(Scan.id == scan_id).first()
            job = db.query(ScanJob).filter(ScanJob.scan_id == scan_id).first()
            err_safe = redact_text(str(exc), 400)
            if scan:
                scan.status = "FAILED"
                scan.current_stage = "Failed"
                scan.error_message = err_safe
                scan.completed_at = datetime.now(timezone.utc)
                _append_log(scan, "ERROR", "Failure", err_safe)
                alert_service.generate_scan_failure_alert(db, scan, err_safe)
                notification_service.create_notification(
                    db,
                    user_id=scan.user_id,
                    notification_type="SCAN_FAILED",
                    title=f"Scan Failed: {scan.domain}",
                    message=f"Assessment {scan.id} failed unexpectedly: {err_safe}",
                    severity="High",
                    project_id=scan.project_id,
                    scan_id=scan.id,
                    related_url="/history",
                )
            if job:
                job.status = "FAILED"
                job.last_error = err_safe
            db.commit()
        except Exception:
            db.rollback()
    finally:
        synthetic_account = None
        db.close()


def schedule_background_scan(scan_id: str) -> None:
    """Dispatch scan job onto the running asyncio event loop."""
    asyncio.create_task(execute_scan_job(scan_id))
