from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppBaseException
from app.core.permissions import owner_filter
from app.database.models import (
    ApplicabilityAssessment,
    AssessmentResult,
    AuditLog,
    ConsentTestResult,
    DsarTestRecord,
    Evidence,
    Finding,
    FindingHistory,
    GdprTrackerObservation,
    ManualEvidence,
    Notification,
    Project,
    ProjectScope,
    Report,
    ReviewerComment,
    Scan,
    ScanConfiguration,
    ScanJob,
    ScanSchedule,
    SearchHistory,
    SecurityAlert,
    User,
)
from app.schemas.compliance import ResetAssessmentDataRequest, ResetAssessmentDataResponse


def _is_within_any_root(candidate: Path, roots: tuple[Path, ...]) -> bool:
    try:
        resolved = candidate.resolve()
    except OSError:
        return False
    for root in roots:
        try:
            resolved.relative_to(root.resolve())
            return True
        except ValueError:
            continue
    return False


def safe_delete_local_files(
    file_paths: list[Path],
    dir_paths: list[Path],
) -> tuple[int, list[str]]:
    """Safely remove files and directories strictly contained within configured storage roots."""
    settings = get_settings()
    allowed_roots = (
        settings.resolved_evidence_dir,
        settings.resolved_reports_dir,
        settings.resolved_scans_dir,
    )
    removed = 0
    warnings: list[str] = []

    for fp in file_paths:
        if not _is_within_any_root(fp, allowed_roots):
            continue
        try:
            if fp.is_file():
                fp.unlink()
                removed += 1
        except OSError as exc:
            warnings.append(f"Could not delete file {fp.name}: {exc}")

    for dp in dir_paths:
        if not _is_within_any_root(dp, allowed_roots):
            continue
        # Never delete the root storage directories themselves
        if dp.resolve() in {r.resolve() for r in allowed_roots}:
            continue
        try:
            if dp.is_dir():
                shutil.rmtree(dp, ignore_errors=False)
                removed += 1
        except OSError as exc:
            warnings.append(f"Could not delete directory {dp.name}: {exc}")

    return removed, warnings


def _collect_report_files(reports: list[Report]) -> list[Path]:
    settings = get_settings()
    files: list[Path] = []
    for r in reports:
        for attr in ("pdf_path", "excel_path", "json_path", "csv_path"):
            raw = getattr(r, attr, None)
            if raw:
                files.append(Path(raw))
        for ext in ("pdf", "xlsx", "json", "csv"):
            files.append(settings.resolved_reports_dir / f"{r.id}.{ext}")
    return files


def delete_scans_and_artifacts(
    db: Session,
    scan_ids: list[str],
    *,
    user: Optional[User] = None,
) -> dict[str, int]:
    """Delete specified scans and their dependent findings, evidence, alerts, and reports safely."""
    from app.jobs.worker import _pop_ephemeral_synthetic_account

    if not scan_ids:
        return {"scans": 0, "findings": 0, "evidence": 0, "reports": 0, "alerts": 0, "files": 0}

    settings = get_settings()
    for sid in scan_ids:
        _pop_ephemeral_synthetic_account(sid)

    # Mark active jobs cancelled before removal
    active_jobs = db.query(ScanJob).filter(ScanJob.scan_id.in_(scan_ids)).all()
    for job in active_jobs:
        job.cancel_requested = True
        job.status = "CANCELLED"
    db.flush()

    evidences = db.query(Evidence).filter(Evidence.scan_id.in_(scan_ids)).all()
    reports = db.query(Report).filter(Report.scan_id.in_(scan_ids)).all()
    findings = db.query(Finding).filter(Finding.scan_id.in_(scan_ids)).all()
    finding_ids = [f.id for f in findings]

    files_to_remove: list[Path] = [Path(e.file_path) for e in evidences if e.file_path]
    files_to_remove.extend(_collect_report_files(reports))
    dirs_to_remove: list[Path] = [settings.resolved_evidence_dir / sid for sid in scan_ids]

    alerts = db.query(SecurityAlert).filter(SecurityAlert.scan_id.in_(scan_ids)).all()
    alert_ids = [a.id for a in alerts]

    if alert_ids:
        db.query(Notification).filter(Notification.alert_id.in_(alert_ids)).delete(
            synchronize_session=False
        )
    db.query(Notification).filter(Notification.scan_id.in_(scan_ids)).delete(synchronize_session=False)
    alerts_deleted = int(
        db.query(SecurityAlert)
        .filter(SecurityAlert.scan_id.in_(scan_ids))
        .delete(synchronize_session=False)
    )
    reports_deleted = int(
        db.query(Report).filter(Report.scan_id.in_(scan_ids)).delete(synchronize_session=False)
    )
    if finding_ids:
        db.query(ReviewerComment).filter(ReviewerComment.finding_id.in_(finding_ids)).delete(
            synchronize_session=False
        )
        db.query(FindingHistory).filter(FindingHistory.finding_id.in_(finding_ids)).delete(
            synchronize_session=False
        )
    evidence_deleted = int(
        db.query(Evidence).filter(Evidence.scan_id.in_(scan_ids)).delete(synchronize_session=False)
    )
    findings_deleted = int(
        db.query(Finding).filter(Finding.scan_id.in_(scan_ids)).delete(synchronize_session=False)
    )
    db.query(AssessmentResult).filter(AssessmentResult.scan_id.in_(scan_ids)).delete(
        synchronize_session=False
    )
    db.query(ConsentTestResult).filter(ConsentTestResult.scan_id.in_(scan_ids)).delete(
        synchronize_session=False
    )
    db.query(GdprTrackerObservation).filter(GdprTrackerObservation.scan_id.in_(scan_ids)).delete(
        synchronize_session=False
    )
    db.query(ManualEvidence).filter(ManualEvidence.scan_id.in_(scan_ids)).update(
        {ManualEvidence.scan_id: None}, synchronize_session=False
    )
    db.query(DsarTestRecord).filter(DsarTestRecord.scan_id.in_(scan_ids)).update(
        {DsarTestRecord.scan_id: None}, synchronize_session=False
    )
    db.query(ScanJob).filter(ScanJob.scan_id.in_(scan_ids)).delete(synchronize_session=False)
    db.query(ScanConfiguration).filter(ScanConfiguration.scan_id.in_(scan_ids)).delete(
        synchronize_session=False
    )
    scans_deleted = int(
        db.query(Scan).filter(Scan.id.in_(scan_ids), *owner_filter(Scan, user)).delete(
            synchronize_session=False
        )
    )

    return {
        "scans": scans_deleted,
        "findings": findings_deleted,
        "evidence": evidence_deleted,
        "reports": reports_deleted,
        "alerts": alerts_deleted,
        "_files": files_to_remove,  # type: ignore[dict-item]
        "_dirs": dirs_to_remove,  # type: ignore[dict-item]
    }


def reset_user_assessment_data(
    db: Session,
    payload: ResetAssessmentDataRequest,
    *,
    user: Optional[User] = None,
) -> ResetAssessmentDataResponse:
    """Safely reset selected or all assessment data strictly for the authenticated user."""
    is_full_reset = (
        payload.include_projects
        and payload.include_scans
        and payload.include_reports
        and payload.include_alerts
    )
    if is_full_reset and (payload.confirm_text or "").strip().upper() != "RESET":
        raise AppBaseException(
            message='Type "RESET" to confirm resetting all assessment data.',
            code="CONFIRMATION_REQUIRED",
            status_code=422,
            details={"field": "confirm_text"},
        )

    settings = get_settings()
    files_to_remove: list[Path] = []
    dirs_to_remove: list[Path] = []
    counts = {
        "projects": 0,
        "scans": 0,
        "findings": 0,
        "evidence": 0,
        "reports": 0,
        "alerts": 0,
        "notifications": 0,
        "schedules": 0,
        "manual_evidence": 0,
        "dsar": 0,
        "applicability": 0,
        "search_history": 0,
    }

    if payload.include_scans:
        user_scan_ids = [
            row[0] for row in db.query(Scan.id).filter(*owner_filter(Scan, user)).all()
        ]
        res = delete_scans_and_artifacts(db, user_scan_ids, user=user)
        counts["scans"] = int(res["scans"])
        counts["findings"] = int(res["findings"])
        counts["evidence"] = int(res["evidence"])
        counts["reports"] = int(res["reports"])
        counts["alerts"] = int(res["alerts"])
        files_to_remove.extend(res.get("_files", []))  # type: ignore[arg-type]
        dirs_to_remove.extend(res.get("_dirs", []))  # type: ignore[arg-type]

    if payload.include_reports and not payload.include_scans:
        user_reports = db.query(Report).filter(*owner_filter(Report, user)).all()
        files_to_remove.extend(_collect_report_files(user_reports))
        counts["reports"] = int(
            db.query(Report).filter(*owner_filter(Report, user)).delete(synchronize_session=False)
        )

    if payload.include_alerts:
        rem_alerts = int(
            db.query(SecurityAlert)
            .filter(*owner_filter(SecurityAlert, user))
            .delete(synchronize_session=False)
        )
        counts["alerts"] += rem_alerts

    if payload.include_notifications:
        counts["notifications"] = int(
            db.query(Notification)
            .filter(*owner_filter(Notification, user))
            .delete(synchronize_session=False)
        )

    if payload.include_manual_evidence:
        mevs = db.query(ManualEvidence).filter(*owner_filter(ManualEvidence, user)).all()
        for m in mevs:
            if m.attachment_path:
                files_to_remove.append(Path(m.attachment_path))
            dirs_to_remove.append(settings.resolved_evidence_dir / "manual" / m.id)
        counts["manual_evidence"] = int(
            db.query(ManualEvidence)
            .filter(*owner_filter(ManualEvidence, user))
            .delete(synchronize_session=False)
        )

    if payload.include_dsar:
        counts["dsar"] = int(
            db.query(DsarTestRecord)
            .filter(*owner_filter(DsarTestRecord, user))
            .delete(synchronize_session=False)
        )

    if payload.include_applicability:
        counts["applicability"] = int(
            db.query(ApplicabilityAssessment)
            .filter(*owner_filter(ApplicabilityAssessment, user))
            .delete(synchronize_session=False)
        )

    if payload.include_schedules:
        counts["schedules"] = int(
            db.query(ScanSchedule)
            .filter(*owner_filter(ScanSchedule, user))
            .delete(synchronize_session=False)
        )

    if payload.include_projects:
        proj_ids = [
            r[0]
            for r in db.query(Project.id)
            .filter(*owner_filter(Project, user, owner_col="owner_id"))
            .all()
        ]
        if proj_ids:
            db.query(ScanSchedule).filter(ScanSchedule.project_id.in_(proj_ids)).delete(
                synchronize_session=False
            )
            db.query(ProjectScope).filter(ProjectScope.project_id.in_(proj_ids)).delete(
                synchronize_session=False
            )
            counts["projects"] = int(
                db.query(Project).filter(Project.id.in_(proj_ids)).delete(synchronize_session=False)
            )

    if payload.include_search_history and user is not None:
        counts["search_history"] = int(
            db.query(SearchHistory).filter(SearchHistory.user_id == user.id).delete(
                synchronize_session=False
            )
        )

    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=user.username if user else "auditor",
            action="USER_ASSESSMENT_DATA_RESET",
            resource_type="account_data",
            resource_id=user.id if user else "",
            detail=(
                f"Reset assessment data (projects={counts['projects']}, scans={counts['scans']}, "
                f"findings={counts['findings']}, reports={counts['reports']}, alerts={counts['alerts']})"
            ),
        )
    )
    db.commit()

    removed_files, warnings = safe_delete_local_files(files_to_remove, dirs_to_remove)
    return ResetAssessmentDataResponse(
        reset_completed=True,
        projects_deleted=counts["projects"],
        scans_deleted=counts["scans"],
        findings_deleted=counts["findings"],
        evidence_deleted=counts["evidence"],
        reports_deleted=counts["reports"],
        alerts_deleted=counts["alerts"],
        notifications_deleted=counts["notifications"],
        schedules_deleted=counts["schedules"],
        manual_evidence_deleted=counts["manual_evidence"],
        dsar_deleted=counts["dsar"],
        applicability_deleted=counts["applicability"],
        search_history_deleted=counts["search_history"],
        files_removed=removed_files,
        warnings=warnings,
        message="Your assessment data has been reset cleanly.",
    )
