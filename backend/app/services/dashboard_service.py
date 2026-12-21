from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.compliance.gdpr.controls import GDPR_CONTROLS
from app.compliance.hipaa.controls import HIPAA_CONTROLS
from app.core.permissions import owner_filter
from app.database.models import (
    AssessmentResult,
    AuditLog,
    Finding,
    ManualEvidence,
    Notification,
    Project,
    Scan,
    SecurityAlert,
    User,
)
from app.schemas.compliance import FrameworkSummaryResponse
from app.services.alert_service import to_alert_response


def _compute_framework_summary(
    db: Session,
    framework: str,
    *,
    user: Optional[User] = None,
    project_id: Optional[str] = None,
) -> FrameworkSummaryResponse:
    total_registered = len(HIPAA_CONTROLS) if framework == "HIPAA" else len(GDPR_CONTROLS)
    q = db.query(Scan).filter(
        *owner_filter(Scan, user),
        Scan.status == "COMPLETED",
        Scan.frameworks.in_([framework, "BOTH"]),
    )
    if project_id and project_id != "ALL":
        q = q.filter(Scan.project_id == project_id)
    latest_scan = q.order_by(Scan.completed_at.desc()).first()

    if not latest_scan:
        return FrameworkSummaryResponse(
            framework=framework,  # type: ignore[arg-type]
            total_controls=total_registered,
            passed=0,
            failed=0,
            warnings=0,
            manual_review=0,
            not_applicable=0,
            not_tested=total_registered,
            automated_coverage_percent=0.0,
            manual_coverage_percent=0.0,
            coverage_percent=0.0,
            is_illustrative=False,
        )

    results = (
        db.query(AssessmentResult)
        .filter(AssessmentResult.scan_id == latest_scan.id, AssessmentResult.framework == framework)
        .all()
    )
    passed = sum(1 for r in results if r.status == "PASS")
    failed = sum(1 for r in results if r.status in {"FAIL", "ERROR"})
    warnings = sum(1 for r in results if r.status in {"WARNING", "NEEDS_REVIEW"})
    manual_review = sum(1 for r in results if r.status == "MANUAL_REVIEW")
    not_applicable = sum(1 for r in results if r.status == "NOT_APPLICABLE")
    not_tested = sum(1 for r in results if r.status == "NOT_TESTED")

    applicable_denom = max(0, len(results) - not_applicable)
    automated_evaluated = sum(
        1
        for r in results
        if r.control
        and r.control.automation_level in {"AUTOMATED", "SEMI_AUTOMATED"}
        and r.status in {"PASS", "FAIL", "WARNING"}
    )
    automated_total = sum(
        1
        for r in results
        if r.control
        and r.control.automation_level in {"AUTOMATED", "SEMI_AUTOMATED"}
        and r.status != "NOT_APPLICABLE"
    )
    manual_total = sum(
        1
        for r in results
        if r.control
        and r.control.automation_level == "MANUAL"
        and r.status != "NOT_APPLICABLE"
    )
    approved_manual = (
        db.query(ManualEvidence)
        .filter(*owner_filter(ManualEvidence, user), ManualEvidence.approval_status == "APPROVED")
        .count()
    )
    manual_cov = (
        round((min(approved_manual, manual_total) / manual_total) * 100, 1)
        if manual_total > 0
        else 0.0
    )
    auto_cov = (
        round((automated_evaluated / automated_total) * 100, 1)
        if automated_total > 0
        else 0.0
    )
    evaluated_total = passed + failed + warnings
    overall_cov = (
        round((evaluated_total / applicable_denom) * 100, 1)
        if applicable_denom > 0
        else 0.0
    )

    return FrameworkSummaryResponse(
        framework=framework,  # type: ignore[arg-type]
        total_controls=applicable_denom,
        passed=passed,
        failed=failed,
        warnings=warnings,
        manual_review=manual_review,
        not_applicable=not_applicable,
        not_tested=not_tested,
        automated_coverage_percent=auto_cov,
        manual_coverage_percent=manual_cov,
        coverage_percent=overall_cov,
        is_illustrative=False,
    )


def get_dashboard_summary(
    db: Session,
    *,
    user: Optional[User] = None,
    days: int | None = None,
    project_id: Optional[str] = None,
) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days) if days and days > 0 else None

    scans_q = db.query(Scan).filter(*owner_filter(Scan, user))
    findings_q = db.query(Finding).filter(*owner_filter(Finding, user))
    if project_id and project_id != "ALL":
        scans_q = scans_q.filter(Scan.project_id == project_id)
        findings_q = findings_q.filter(Finding.project_id == project_id)
    if cutoff:
        scans_q = scans_q.filter(Scan.created_at >= cutoff)
        findings_q = findings_q.filter(Finding.created_at >= cutoff)

    scans = scans_q.all()
    findings = findings_q.all()
    projects = db.query(Project).filter(*owner_filter(Project, user, owner_col="owner_id")).all()
    projects_by_id = {p.id: p.name for p in projects}

    res_q = db.query(AssessmentResult).filter(AssessmentResult.status != "NOT_APPLICABLE")
    if scans:
        scan_ids = [s.id for s in scans]
        hipaa_evaluated_count = res_q.filter(
            AssessmentResult.scan_id.in_(scan_ids),
            AssessmentResult.framework == "HIPAA",
        ).count()
        gdpr_evaluated_count = res_q.filter(
            AssessmentResult.scan_id.in_(scan_ids),
            AssessmentResult.framework == "GDPR",
        ).count()
    else:
        hipaa_evaluated_count = 0
        gdpr_evaluated_count = 0

    chart_days = days if days and days in {7, 14, 30} else 7
    activity_7d: list[dict[str, Any]] = []
    for offset in range(chart_days - 1, -1, -1):
        day_dt = now - timedelta(days=offset)
        day_start = day_dt.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)
        count = 0
        for s in scans:
            created = s.created_at if s.created_at.tzinfo else s.created_at.replace(tzinfo=timezone.utc)
            if day_start <= created < day_end:
                count += 1
        activity_7d.append(
            {
                "day": day_dt.strftime("%m/%d") if chart_days > 7 else day_dt.strftime("%a"),
                "label": day_dt.strftime("%d") if chart_days > 7 else day_dt.strftime("%a")[0],
                "scans": count,
            }
        )

    audit_q = db.query(AuditLog)
    if user is not None:
        audit_q = audit_q.filter(AuditLog.user_id == user.id)
    else:
        audit_q = audit_q.filter(AuditLog.user_id.is_(None))
    audit_rows = audit_q.order_by(AuditLog.timestamp.desc()).limit(10).all()
    recent_activity = [
        {
            "id": a.id,
            "timestamp": a.timestamp.strftime("%Y-%m-%d %H:%M"),
            "type": "scan_completed" if "SCAN" in a.action else "config_updated",
            "message": a.detail or a.action,
            "meta": f"{a.timestamp.strftime('%Y-%m-%d %H:%M')} · {a.resource_type}",
            "isIllustrative": False,
        }
        for a in audit_rows
    ]

    alerts_q = db.query(SecurityAlert).filter(*owner_filter(SecurityAlert, user))
    if project_id and project_id != "ALL":
        alerts_q = alerts_q.filter(SecurityAlert.project_id == project_id)
    recent_alerts = [
        to_alert_response(a).model_dump(by_alias=True)
        for a in alerts_q.order_by(SecurityAlert.created_at.desc()).limit(6).all()
    ]
    open_alerts_count = alerts_q.filter(
        SecurityAlert.status.in_(["OPEN", "ACKNOWLEDGED", "IN_PROGRESS"])
    ).count()
    unread_alerts_count = alerts_q.filter(SecurityAlert.is_read.is_(False)).count()
    unread_notifications = (
        db.query(Notification)
        .filter(*owner_filter(Notification, user), Notification.is_read.is_(False))
        .count()
    )

    # Project-wise breakdown
    proj_map: dict[str, dict[str, Any]] = {}
    for p in projects:
        proj_map[p.id] = {
            "projectId": p.id,
            "projectName": p.name,
            "scansCount": 0,
            "findingsCount": 0,
        }
    for s in scans:
        key = s.project_id or "standalone"
        if key not in proj_map:
            proj_map[key] = {
                "projectId": key,
                "projectName": projects_by_id.get(key, "Standalone Scans"),
                "scansCount": 0,
                "findingsCount": 0,
            }
        proj_map[key]["scansCount"] += 1
        proj_map[key]["findingsCount"] += s.findings_count

    findings_by_framework = {
        "HIPAA": sum(1 for f in findings if f.framework == "HIPAA"),
        "GDPR": sum(1 for f in findings if f.framework == "GDPR"),
    }

    scan_status_dist = {
        "completed": sum(1 for s in scans if s.status == "COMPLETED"),
        "running": sum(1 for s in scans if s.status in {"RUNNING", "QUEUED", "PENDING", "PAUSED"}),
        "failed": sum(1 for s in scans if s.status == "FAILED"),
        "cancelled": sum(1 for s in scans if s.status == "CANCELLED"),
    }

    return {
        "totalProjects": len(projects),
        "totalScans": len(scans),
        "completedScans": scan_status_dist["completed"],
        "runningScans": scan_status_dist["running"],
        "failedScans": scan_status_dist["failed"],
        "totalFindings": len(findings),
        "criticalFindings": sum(1 for f in findings if f.severity == "Critical"),
        "highFindings": sum(1 for f in findings if f.severity == "High"),
        "mediumFindings": sum(1 for f in findings if f.severity == "Medium"),
        "lowFindings": sum(1 for f in findings if f.severity == "Low"),
        "openFindings": sum(1 for f in findings if f.lifecycle_status in {"Open", "In Review"}),
        "resolvedFindings": sum(1 for f in findings if f.lifecycle_status == "Resolved"),
        "unreadAlerts": unread_alerts_count,
        "openAlerts": open_alerts_count,
        "unreadNotifications": unread_notifications,
        "totalHipaaChecksEvaluated": hipaa_evaluated_count,
        "totalGdprChecksEvaluated": gdpr_evaluated_count,
        "manualReviewCount": sum(
            1 for f in findings if f.manual_review_required and f.lifecycle_status != "Resolved"
        ),
        "findingsByFramework": findings_by_framework,
        "scanStatusDistribution": scan_status_dist,
        "projectActivity": list(proj_map.values()),
        "recentAlerts": recent_alerts,
        "hipaa": _compute_framework_summary(db, "HIPAA", user=user, project_id=project_id).model_dump(
            by_alias=True
        ),
        "gdpr": _compute_framework_summary(db, "GDPR", user=user, project_id=project_id).model_dump(
            by_alias=True
        ),
        "activity7d": activity_7d,
        "recentActivity": recent_activity,
    }
