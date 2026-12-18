from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.database.models import AuditLog, Finding, Scan, SecurityAlert
from app.privacy.redaction.redactor import redact_text, redact_url
from app.schemas.compliance import (
    AlertHistoryEntry,
    AlertListResponse,
    SecurityAlertResponse,
)
from app.services import notification_service

_IMPORTANT_CONTROL_IDS = {
    "HIPAA-CHK-001",
    "HIPAA-CHK-003",
    "HIPAA-CHK-004",
    "HIPAA-CHK-005",
    "HIPAA-CHK-011",
    "HIPAA-CHK-012",
    "GDPR-CHK-001",
    "GDPR-CHK-002",
    "GDPR-CHK-003",
    "GDPR-CHK-008",
}


def _fmt(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.strftime("%Y-%m-%d %H:%M")


def _parse_history(raw: str) -> list[AlertHistoryEntry]:
    try:
        items = json.loads(raw or "[]")
        return [AlertHistoryEntry(**i) for i in items]
    except Exception:
        return []


def _append_history(alert: SecurityAlert, actor: str, action: str, note: str = "") -> None:
    try:
        items = json.loads(alert.history_json or "[]")
    except Exception:
        items = []
    items.append(
        {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
            "actor": actor,
            "action": action,
            "note": redact_text(note, 300),
        }
    )
    alert.history_json = json.dumps(items[-50:])


def to_alert_response(row: SecurityAlert) -> SecurityAlertResponse:
    sev = row.severity if row.severity in {"Critical", "High", "Medium", "Low"} else "Medium"
    st = row.status if row.status in {"OPEN", "ACKNOWLEDGED", "RESOLVED"} else "OPEN"
    return SecurityAlertResponse(
        id=row.id,
        project_id=row.project_id,
        scan_id=row.scan_id,
        finding_id=row.finding_id,
        control_id=row.control_id,
        framework=row.framework,
        title=row.title,
        description=row.description,
        severity=sev,  # type: ignore[arg-type]
        category=row.category,
        status=st,  # type: ignore[arg-type]
        related_resource=row.related_resource,
        is_read=row.is_read,
        created_at=_fmt(row.created_at),
        updated_at=_fmt(row.updated_at),
        acknowledged_at=_fmt(row.acknowledged_at) or None,
        resolved_at=_fmt(row.resolved_at) or None,
        history=_parse_history(row.history_json),
    )


def _upsert_alert(
    db: Session,
    *,
    fingerprint: str,
    project_id: Optional[str],
    scan_id: Optional[str],
    finding_id: Optional[str],
    control_id: str,
    framework: str,
    title: str,
    description: str,
    severity: str,
    category: str,
    related_resource: str,
    reason_note: str,
) -> tuple[SecurityAlert, bool]:
    """Create or idempotently update an alert, reopening only if previously resolved."""
    existing = (
        db.query(SecurityAlert)
        .filter(SecurityAlert.fingerprint == fingerprint)
        .order_by(SecurityAlert.created_at.desc())
        .first()
    )
    now = datetime.now(timezone.utc)

    if existing and existing.status in {"OPEN", "ACKNOWLEDGED"}:
        # Escalate severity if newly worse; avoid duplicate alerts
        rank = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
        changed = False
        if rank.get(severity, 0) > rank.get(existing.severity, 0):
            _append_history(
                existing,
                "alert-engine",
                "SEVERITY_ESCALATED",
                f"Severity raised from {existing.severity} to {severity} during scan {scan_id or ''}.",
            )
            existing.severity = severity
            changed = True
        existing.scan_id = scan_id
        existing.finding_id = finding_id
        existing.updated_at = now
        if changed:
            notification_service.create_notification(
                db,
                notification_type="ALERT_STATUS_CHANGED",
                title=f"Alert Escalated ({severity}): {existing.title}",
                message=f"Severity increased to {severity} for {related_resource}.",
                severity=severity,
                project_id=project_id,
                scan_id=scan_id,
                alert_id=existing.id,
                related_url="/alerts",
            )
        return existing, False

    if existing and existing.status == "RESOLVED":
        existing.status = "OPEN"
        existing.is_read = False
        existing.scan_id = scan_id
        existing.finding_id = finding_id
        existing.resolved_at = None
        existing.updated_at = now
        _append_history(existing, "alert-engine", "REAPPEARED", reason_note)
        notification_service.create_notification(
            db,
            notification_type="ALERT_CREATED",
            title=f"Resolved Issue Reappeared: {existing.title}",
            message=f"Previously resolved issue reappeared on {related_resource}.",
            severity=severity,
            project_id=project_id,
            scan_id=scan_id,
            alert_id=existing.id,
            related_url="/alerts",
        )
        return existing, True

    alert = SecurityAlert(
        project_id=project_id,
        scan_id=scan_id,
        finding_id=finding_id,
        control_id=control_id,
        framework=framework,
        title=redact_text(title, 250),
        description=redact_text(description, 1000),
        severity=severity,
        category=category,
        status="OPEN",
        fingerprint=fingerprint,
        related_resource=redact_url(related_resource)[:1000],
        is_read=False,
    )
    _append_history(alert, "alert-engine", "CREATED", reason_note)
    db.add(alert)
    db.flush()
    notification_service.create_notification(
        db,
        notification_type="ALERT_CREATED",
        title=f"New {severity} Alert: {alert.title}",
        message=f"{category} alert triggered for {alert.related_resource}.",
        severity=severity,
        project_id=project_id,
        scan_id=scan_id,
        alert_id=alert.id,
        related_url="/alerts",
    )
    return alert, True


def generate_alerts_for_completed_scan(
    db: Session,
    scan: Scan,
    findings: list[Finding],
) -> int:
    """Evaluate persisted findings from a scan and generate deduplicated security/compliance alerts."""
    created_or_reopened = 0
    scope_key = scan.project_id or scan.domain

    for f in findings:
        # Never alert on informational items or routine manual-only placeholders
        if f.assessment_status == "MANUAL_REVIEW":
            continue

        is_critical_or_high = f.severity in {"Critical", "High"}
        is_important_failure = (
            f.control_id in _IMPORTANT_CONTROL_IDS and f.assessment_status in {"FAIL", "ERROR"}
        )
        is_recurring_regression = f.retest_status == "RECURRING" and f.assessment_status in {
            "FAIL",
            "ERROR",
        }

        if not (is_critical_or_high or is_important_failure or is_recurring_regression):
            continue

        cat = f"{f.framework} Control Failure" if f.assessment_status in {"FAIL", "ERROR"} else "Security Finding"
        if is_recurring_regression:
            reason = f"Finding recurred during retest scan {scan.id} (control {f.control_id})."
        elif is_critical_or_high:
            reason = f"{f.severity} severity {f.framework} issue detected on {f.affected_url}."
        else:
            reason = f"Important {f.framework} safeguard ({f.control_id}) failed automated check."

        fp = f"{scope_key}:{f.control_id}:{f.framework}"
        _, did_create = _upsert_alert(
            db,
            fingerprint=fp[:160],
            project_id=scan.project_id,
            scan_id=scan.id,
            finding_id=f.id,
            control_id=f.control_id,
            framework=f.framework,
            title=f.title,
            description=f"{f.description} Evidence: {f.evidence_summary}",
            severity=f.severity,
            category=cat,
            related_resource=f.affected_url or scan.target_url,
            reason_note=reason,
        )
        if did_create:
            created_or_reopened += 1

    return created_or_reopened


def generate_scan_failure_alert(
    db: Session,
    scan: Scan,
    error_message: str,
) -> SecurityAlert:
    """Create a High-severity operational alert when a scan fails unexpectedly."""
    scope_key = scan.project_id or scan.domain
    fp = f"SCAN_FAILURE:{scope_key}:{scan.id}"
    alert, _ = _upsert_alert(
        db,
        fingerprint=fp[:160],
        project_id=scan.project_id,
        scan_id=scan.id,
        finding_id=None,
        control_id="SCAN-EXEC",
        framework=scan.frameworks,
        title=f"Scan Failed Unexpectedly: {scan.domain}",
        description=f"Assessment {scan.id} against {scan.target_url} failed: {redact_text(error_message, 500)}",
        severity="High",
        category="Scan Failure",
        related_resource=scan.target_url,
        reason_note=f"Unexpected execution failure in scan {scan.id}.",
    )
    return alert


def list_alerts(
    db: Session,
    *,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    project_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search: Optional[str] = None,
) -> AlertListResponse:
    q = db.query(SecurityAlert)
    if severity and severity != "ALL":
        q = q.filter(SecurityAlert.severity == severity)
    if status and status != "ALL":
        q = q.filter(SecurityAlert.status == status.upper())
    if project_id and project_id != "ALL":
        q = q.filter(SecurityAlert.project_id == project_id)
    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from)
            q = q.filter(SecurityAlert.created_at >= dt_from)
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            q = q.filter(SecurityAlert.created_at <= dt_to)
        except ValueError:
            pass

    rows = q.order_by(SecurityAlert.created_at.desc()).all()
    if search and search.strip():
        needle = search.strip().lower()
        rows = [
            r
            for r in rows
            if needle in r.title.lower()
            or needle in r.description.lower()
            or needle in r.related_resource.lower()
            or needle in r.control_id.lower()
        ]

    open_count = db.query(SecurityAlert).filter(SecurityAlert.status.in_(["OPEN", "ACKNOWLEDGED"])).count()
    unread_count = db.query(SecurityAlert).filter(SecurityAlert.is_read.is_(False)).count()
    return AlertListResponse(
        items=[to_alert_response(r) for r in rows],
        total=len(rows),
        open_count=open_count,
        unread_count=unread_count,
    )


def get_alert(db: Session, alert_id: str) -> SecurityAlertResponse:
    row = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    if not row:
        raise NotFoundError("SecurityAlert", alert_id)
    if not row.is_read:
        row.is_read = True
        db.commit()
        db.refresh(row)
    return to_alert_response(row)


def transition_alert_status(
    db: Session,
    alert_id: str,
    new_status: str,
    *,
    actor: str = "auditor",
    note: str = "",
) -> SecurityAlertResponse:
    row = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    if not row:
        raise NotFoundError("SecurityAlert", alert_id)

    now = datetime.now(timezone.utc)
    prev = row.status
    row.status = new_status
    row.is_read = True
    if new_status == "ACKNOWLEDGED":
        row.acknowledged_at = now
    elif new_status == "RESOLVED":
        row.resolved_at = now
    elif new_status == "OPEN":
        row.resolved_at = None

    _append_history(row, actor, new_status, note or f"Status transitioned {prev} -> {new_status}")
    db.add(
        AuditLog(
            actor=actor,
            action=f"ALERT_{new_status}",
            resource_type="alert",
            resource_id=row.id,
            detail=f"Alert '{row.title}' moved from {prev} to {new_status}",
        )
    )
    notification_service.create_notification(
        db,
        notification_type="ALERT_STATUS_CHANGED",
        title=f"Alert {new_status.title()}: {row.title}",
        message=f"Alert transitioned from {prev} to {new_status} by {actor}.",
        severity=row.severity if new_status == "OPEN" else "Info",
        project_id=row.project_id,
        scan_id=row.scan_id,
        alert_id=row.id,
        related_url="/alerts",
    )
    db.commit()
    db.refresh(row)
    return to_alert_response(row)
