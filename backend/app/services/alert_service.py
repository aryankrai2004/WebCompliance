from __future__ import annotations

import json
from datetime import datetime, timezone
from math import ceil
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.permissions import assert_resource_owner, owner_filter
from app.database.models import AuditLog, Finding, Scan, SecurityAlert, User
from app.privacy.redaction.redactor import redact_text, redact_url
from app.schemas.compliance import (
    AlertHistoryEntry,
    AlertListResponse,
    AlertPatchRequest,
    AlertSummaryResponse,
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

_PRIVACY_CONTROL_IDS = {"GDPR-CHK-002", "GDPR-CHK-003", "HIPAA-CHK-004"}
_ACTIVE_ALERT_STATUSES = ("OPEN", "ACKNOWLEDGED", "IN_PROGRESS")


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
    valid_statuses = {"OPEN", "ACKNOWLEDGED", "IN_PROGRESS", "RESOLVED", "DISMISSED"}
    st = row.status if row.status in valid_statuses else "OPEN"
    return SecurityAlertResponse(
        id=row.id,
        user_id=row.user_id,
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
        assigned_to=row.assigned_to,
        occurrence_count=getattr(row, "occurrence_count", 1) or 1,
        related_resource=row.related_resource,
        is_read=row.is_read,
        created_at=_fmt(row.created_at),
        updated_at=_fmt(row.updated_at),
        acknowledged_at=_fmt(row.acknowledged_at) or None,
        resolved_at=_fmt(row.resolved_at) or None,
        dismissed_at=_fmt(getattr(row, "dismissed_at", None)) or None,
        history=_parse_history(row.history_json),
    )


def _upsert_alert(
    db: Session,
    *,
    user_id: Optional[str],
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
    """Create or idempotently update a user-scoped alert, reopening if previously resolved/dismissed."""
    q = db.query(SecurityAlert).filter(
        SecurityAlert.fingerprint == fingerprint,
        SecurityAlert.is_legacy_unassigned.is_(False),
    )
    if user_id is not None:
        q = q.filter(SecurityAlert.user_id == user_id)
    else:
        q = q.filter(SecurityAlert.user_id.is_(None))
    existing = q.order_by(SecurityAlert.created_at.desc()).first()
    now = datetime.now(timezone.utc)

    if existing and existing.status in _ACTIVE_ALERT_STATUSES:
        rank = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
        changed = False
        existing.occurrence_count = (existing.occurrence_count or 1) + 1
        if rank.get(severity, 0) > rank.get(existing.severity, 0):
            _append_history(
                existing,
                "alert-engine",
                "SEVERITY_ESCALATED",
                f"Severity raised from {existing.severity} to {severity} during scan {scan_id or ''}.",
            )
            existing.severity = severity
            changed = True
        else:
            _append_history(
                existing,
                "alert-engine",
                "RE_OBSERVED",
                f"Observed again in scan {scan_id or ''} (occurrence #{existing.occurrence_count}).",
            )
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
                user_id=user_id,
                project_id=project_id,
                scan_id=scan_id,
                alert_id=existing.id,
                related_url="/alerts",
            )
        return existing, False

    if existing and existing.status in {"RESOLVED", "DISMISSED"}:
        existing.status = "OPEN"
        existing.is_read = False
        existing.scan_id = scan_id
        existing.finding_id = finding_id
        existing.resolved_at = None
        existing.dismissed_at = None
        existing.occurrence_count = (existing.occurrence_count or 1) + 1
        existing.updated_at = now
        _append_history(existing, "alert-engine", "REAPPEARED", reason_note)
        notification_service.create_notification(
            db,
            notification_type="ALERT_CREATED",
            title=f"Resolved Issue Reappeared: {existing.title}",
            message=f"Previously closed alert reappeared on {related_resource}.",
            severity=severity,
            user_id=user_id,
            project_id=project_id,
            scan_id=scan_id,
            alert_id=existing.id,
            related_url="/alerts",
        )
        return existing, True

    alert = SecurityAlert(
        user_id=user_id,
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
        occurrence_count=1,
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
        user_id=user_id,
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
    """Evaluate persisted findings from a scan and generate user-scoped deduplicated alerts."""
    settings = get_settings()
    created_or_reopened = 0
    scope_key = scan.project_id or scan.domain
    user_key = scan.user_id or "anon"

    for f in findings:
        # Never alert on routine manual checklist placeholders
        if f.assessment_status == "MANUAL_REVIEW":
            continue

        is_critical_or_high = f.severity in {"Critical", "High"}
        is_important_failure = (
            f.control_id in _IMPORTANT_CONTROL_IDS and f.assessment_status in {"FAIL", "ERROR"}
        )
        is_privacy_failure = (
            f.control_id in _PRIVACY_CONTROL_IDS and f.assessment_status in {"FAIL", "ERROR"}
        )
        is_medium_rule = (
            f.severity == "Medium"
            and settings.alert_on_medium_findings
            and f.assessment_status in {"FAIL", "ERROR"}
        )
        is_low_rule = f.severity == "Low" and settings.alert_on_low_findings
        is_recurring_regression = f.retest_status == "RECURRING" and f.assessment_status in {
            "FAIL",
            "ERROR",
        }

        if not (
            is_critical_or_high
            or is_important_failure
            or is_privacy_failure
            or is_medium_rule
            or is_low_rule
            or is_recurring_regression
        ):
            continue

        effective_severity = f.severity
        if is_privacy_failure and effective_severity in {"Low", "Medium"}:
            effective_severity = "High"

        cat = (
            "Privacy Enforcement Failure"
            if is_privacy_failure
            else (f"{f.framework} Control Failure" if f.assessment_status in {"FAIL", "ERROR"} else "Security Finding")
        )
        if is_recurring_regression:
            reason = f"Finding recurred during retest scan {scan.id} (control {f.control_id})."
        elif is_privacy_failure:
            reason = f"Required local privacy/consent enforcement failed for {f.control_id}."
        elif is_critical_or_high:
            reason = f"{effective_severity} severity {f.framework} issue detected on {f.affected_url}."
        else:
            reason = f"{f.framework} safeguard ({f.control_id}) failed automated check."

        fp = f"{user_key}:{scope_key}:{f.control_id}:{f.framework}"
        _, did_create = _upsert_alert(
            db,
            user_id=scan.user_id,
            fingerprint=fp[:160],
            project_id=scan.project_id,
            scan_id=scan.id,
            finding_id=f.id,
            control_id=f.control_id,
            framework=f.framework,
            title=f.title,
            description=f"{f.description} Evidence: {f.evidence_summary}",
            severity=effective_severity,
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
    user_key = scan.user_id or "anon"
    fp = f"{user_key}:SCAN_FAILURE:{scope_key}:{scan.id}"
    alert, _ = _upsert_alert(
        db,
        user_id=scan.user_id,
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


def sync_alerts_on_finding_resolved(
    db: Session,
    finding: Finding,
    *,
    actor: str = "auditor",
) -> None:
    """When a finding is resolved, transition matching active alerts while preserving alert history."""
    q = db.query(SecurityAlert).filter(
        *owner_filter(SecurityAlert, None) if finding.user_id is None else [
            SecurityAlert.user_id == finding.user_id,
            SecurityAlert.is_legacy_unassigned.is_(False),
        ],
        SecurityAlert.finding_id == finding.id,
        SecurityAlert.status.in_(list(_ACTIVE_ALERT_STATUSES)),
    )
    now = datetime.now(timezone.utc)
    for alert in q.all():
        prev = alert.status
        alert.status = "RESOLVED"
        alert.resolved_at = now
        alert.is_read = True
        _append_history(
            alert,
            actor,
            "RESOLVED",
            f"Linked finding {finding.id} marked Resolved ({prev} -> RESOLVED).",
        )
        notification_service.create_notification(
            db,
            notification_type="ALERT_RESOLVED",
            title=f"Alert Resolved: {alert.title}",
            message=f"Alert resolved following resolution of finding {finding.id}.",
            severity="Info",
            user_id=alert.user_id,
            project_id=alert.project_id,
            scan_id=alert.scan_id,
            alert_id=alert.id,
            related_url="/alerts",
        )


def list_alerts(
    db: Session,
    *,
    user: Optional[User] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    framework: Optional[str] = None,
    project_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    search: Optional[str] = None,
    sort: str = "newest",
    page: int = 1,
    page_size: int = 50,
) -> AlertListResponse:
    base = db.query(SecurityAlert).filter(*owner_filter(SecurityAlert, user))
    q = base
    if severity and severity != "ALL":
        q = q.filter(SecurityAlert.severity == severity)
    if status and status != "ALL":
        if status.upper() == "ACTIVE":
            q = q.filter(SecurityAlert.status.in_(list(_ACTIVE_ALERT_STATUSES)))
        else:
            q = q.filter(SecurityAlert.status == status.upper())
    if framework and framework != "ALL":
        q = q.filter(SecurityAlert.framework == framework.upper())
    if project_id and project_id != "ALL":
        q = q.filter(SecurityAlert.project_id == project_id)
    if date_from:
        try:
            q = q.filter(SecurityAlert.created_at >= datetime.fromisoformat(date_from))
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            if len(date_to.strip()) == 10:
                dt_to = dt_to.replace(hour=23, minute=59, second=59)
            q = q.filter(SecurityAlert.created_at <= dt_to)
        except ValueError:
            pass

    rows = q.order_by(
        SecurityAlert.created_at.asc() if sort == "oldest" else SecurityAlert.created_at.desc()
    ).all()
    if sort == "severity":
        sev_rank = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
        rows.sort(key=lambda r: sev_rank.get(r.severity, 9))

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

    total = len(rows)
    safe_size = max(1, min(page_size, 100))
    total_pages = max(1, ceil(total / safe_size)) if total else 1
    safe_page = max(1, min(page, total_pages))
    paged = rows[(safe_page - 1) * safe_size : safe_page * safe_size]

    open_count = base.filter(SecurityAlert.status.in_(list(_ACTIVE_ALERT_STATUSES))).count()
    unread_count = base.filter(SecurityAlert.is_read.is_(False)).count()
    return AlertListResponse(
        items=[to_alert_response(r) for r in paged],
        total=total,
        open_count=open_count,
        unread_count=unread_count,
        page=safe_page,
        page_size=safe_size,
        total_pages=total_pages,
    )


def get_alert_summary(db: Session, *, user: Optional[User] = None) -> AlertSummaryResponse:
    rows = db.query(SecurityAlert).filter(*owner_filter(SecurityAlert, user)).all()
    return AlertSummaryResponse(
        total=len(rows),
        open=sum(1 for r in rows if r.status == "OPEN"),
        acknowledged=sum(1 for r in rows if r.status == "ACKNOWLEDGED"),
        in_progress=sum(1 for r in rows if r.status == "IN_PROGRESS"),
        resolved=sum(1 for r in rows if r.status == "RESOLVED"),
        dismissed=sum(1 for r in rows if r.status == "DISMISSED"),
        critical=sum(1 for r in rows if r.severity == "Critical" and r.status in _ACTIVE_ALERT_STATUSES),
        high=sum(1 for r in rows if r.severity == "High" and r.status in _ACTIVE_ALERT_STATUSES),
        medium=sum(1 for r in rows if r.severity == "Medium" and r.status in _ACTIVE_ALERT_STATUSES),
        low=sum(1 for r in rows if r.severity == "Low" and r.status in _ACTIVE_ALERT_STATUSES),
        unread=sum(1 for r in rows if not r.is_read),
    )


def get_unread_alert_count(db: Session, *, user: Optional[User] = None) -> dict[str, int]:
    cnt = (
        db.query(SecurityAlert)
        .filter(*owner_filter(SecurityAlert, user), SecurityAlert.is_read.is_(False))
        .count()
    )
    return {"unread_count": cnt}


def mark_all_alerts_read(db: Session, *, user: Optional[User] = None) -> dict[str, int]:
    rows = (
        db.query(SecurityAlert)
        .filter(*owner_filter(SecurityAlert, user), SecurityAlert.is_read.is_(False))
        .all()
    )
    for r in rows:
        r.is_read = True
    db.commit()
    return {"marked_read": len(rows)}


def get_alert(db: Session, alert_id: str, *, user: Optional[User] = None) -> SecurityAlertResponse:
    row = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    assert_resource_owner(row, user, "SecurityAlert", alert_id)
    assert row is not None
    if not row.is_read:
        row.is_read = True
        db.commit()
        db.refresh(row)
    return to_alert_response(row)


def get_alert_history(
    db: Session, alert_id: str, *, user: Optional[User] = None
) -> list[AlertHistoryEntry]:
    row = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    assert_resource_owner(row, user, "SecurityAlert", alert_id)
    assert row is not None
    return _parse_history(row.history_json)


def transition_alert_status(
    db: Session,
    alert_id: str,
    new_status: str,
    *,
    user: Optional[User] = None,
    actor: str = "auditor",
    note: str = "",
) -> SecurityAlertResponse:
    row = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    assert_resource_owner(row, user, "SecurityAlert", alert_id)
    assert row is not None

    now = datetime.now(timezone.utc)
    prev = row.status
    row.status = new_status
    row.is_read = True
    if new_status == "ACKNOWLEDGED":
        row.acknowledged_at = now
    elif new_status == "RESOLVED":
        row.resolved_at = now
    elif new_status == "DISMISSED":
        row.dismissed_at = now
    elif new_status == "OPEN":
        row.resolved_at = None
        row.dismissed_at = None

    _append_history(row, actor, new_status, note or f"Status transitioned {prev} -> {new_status}")
    db.add(
        AuditLog(
            user_id=user.id if user else row.user_id,
            actor=actor,
            action=f"ALERT_{new_status}",
            resource_type="alert",
            resource_id=row.id,
            detail=f"Alert '{row.title}' moved from {prev} to {new_status}",
        )
    )
    notification_service.create_notification(
        db,
        notification_type="ALERT_RESOLVED" if new_status == "RESOLVED" else "ALERT_STATUS_CHANGED",
        title=f"Alert {new_status.replace('_', ' ').title()}: {row.title}",
        message=f"Alert transitioned from {prev} to {new_status} by {actor}.",
        severity=row.severity if new_status == "OPEN" else "Info",
        user_id=row.user_id,
        project_id=row.project_id,
        scan_id=row.scan_id,
        alert_id=row.id,
        related_url="/alerts",
    )
    db.commit()
    db.refresh(row)
    return to_alert_response(row)


def patch_alert(
    db: Session,
    alert_id: str,
    payload: AlertPatchRequest,
    *,
    user: Optional[User] = None,
    actor: str = "auditor",
) -> SecurityAlertResponse:
    row = db.query(SecurityAlert).filter(SecurityAlert.id == alert_id).first()
    assert_resource_owner(row, user, "SecurityAlert", alert_id)
    assert row is not None

    if payload.assigned_to is not None:
        row.assigned_to = payload.assigned_to.strip() or None
        _append_history(row, actor, "ASSIGNED", f"Assigned to {row.assigned_to or 'unassigned'}")

    if payload.status is not None and payload.status != row.status:
        return transition_alert_status(
            db, alert_id, payload.status, user=user, actor=actor, note=payload.note
        )

    if payload.note.strip():
        _append_history(row, actor, "NOTE_ADDED", payload.note.strip())

    db.commit()
    db.refresh(row)
    return to_alert_response(row)


def clear_alerts(db: Session, *, user: Optional[User] = None) -> dict[str, int]:
    deleted = int(
        db.query(SecurityAlert)
        .filter(*owner_filter(SecurityAlert, user))
        .delete(synchronize_session=False)
    )
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=user.username if user else "auditor",
            action="ALERTS_CLEARED",
            resource_type="alert",
            resource_id=user.id if user else "",
            detail=f"Cleared {deleted} security alert(s)",
        )
    )
    db.commit()
    return {"deleted_count": deleted}
