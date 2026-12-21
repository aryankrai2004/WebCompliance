from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.core.permissions import assert_resource_owner, owner_filter
from app.database.models import (
    ApplicabilityAssessment,
    AssessmentResult,
    AuditLog,
    Evidence,
    Finding,
    ManualEvidence,
    Report,
    Scan,
    User,
)
from app.privacy.storage.local_storage import resolve_safe_local_path
from app.reports.generators.excel_generator import generate_excel_report
from app.reports.generators.pdf_generator import generate_pdf_report
from app.reports.generators.structured_generator import (
    generate_csv_report,
    generate_json_report,
)
from app.schemas.compliance import ReportGenerateRequest, ReportRecordResponse
from app.services import notification_service
from app.services.reset_service import safe_delete_local_files


def to_report_response(r: Report) -> ReportRecordResponse:
    return ReportRecordResponse(
        id=r.id,
        title=r.title,
        scan_id=r.scan_id,
        target_url=r.target_url,
        framework=r.framework,  # type: ignore[arg-type]
        generated_at=r.created_at.strftime("%Y-%m-%d %H:%M"),
        generated_by=r.generated_by,
        total_findings=r.total_findings,
        critical_count=r.critical_count,
        high_count=r.high_count,
        summary_note=r.summary_note,
        is_illustrative=False,
    )


def list_reports(db: Session, *, user: Optional[User] = None) -> list[ReportRecordResponse]:
    rows = (
        db.query(Report)
        .filter(*owner_filter(Report, user))
        .order_by(Report.created_at.desc())
        .all()
    )
    return [to_report_response(r) for r in rows]


def get_report(db: Session, report_id: str, *, user: Optional[User] = None) -> ReportRecordResponse:
    row = db.query(Report).filter(Report.id == report_id).first()
    assert_resource_owner(row, user, "Report", report_id)
    assert row is not None
    return to_report_response(row)


def generate_report(
    db: Session,
    payload: ReportGenerateRequest,
    *,
    generated_by: str = "Auditor",
    user: Optional[User] = None,
) -> ReportRecordResponse:
    settings = get_settings()
    scan = db.query(Scan).filter(Scan.id == payload.scan_id).first()
    assert_resource_owner(scan, user, "Scan", payload.scan_id)
    assert scan is not None

    findings_q = db.query(Finding).filter(Finding.scan_id == scan.id, *owner_filter(Finding, user))
    if payload.framework != "BOTH":
        findings_q = findings_q.filter(Finding.framework == payload.framework)
    findings = findings_q.all()

    results_q = db.query(AssessmentResult).filter(AssessmentResult.scan_id == scan.id)
    if payload.framework != "BOTH":
        results_q = results_q.filter(AssessmentResult.framework == payload.framework)
    results = results_q.all()

    evidences = db.query(Evidence).filter(Evidence.scan_id == scan.id, *owner_filter(Evidence, user)).all()
    ev_hash_by_ctrl = {e.control_id: e.sha256_digest for e in evidences}

    manual_evidences = db.query(ManualEvidence).filter(*owner_filter(ManualEvidence, user)).all()
    applicability = (
        db.query(ApplicabilityAssessment)
        .filter(ApplicabilityAssessment.id == scan.applicability_id)
        .first()
        if scan.applicability_id
        else None
    )

    passed_c = sum(1 for r in results if r.status == "PASS")
    failed_c = sum(1 for r in results if r.status in {"FAIL", "ERROR"})
    warning_c = sum(1 for r in results if r.status in {"WARNING", "NEEDS_REVIEW"})
    manual_c = sum(1 for r in results if r.status == "MANUAL_REVIEW")
    not_tested_c = sum(1 for r in results if r.status == "NOT_TESTED")
    not_applicable_c = sum(1 for r in results if r.status == "NOT_APPLICABLE")
    applicable_denom = max(0, len(results) - not_applicable_c)
    coverage_pct = (
        round(((passed_c + failed_c + warning_c) / applicable_denom) * 100, 1)
        if applicable_denom > 0
        else 0.0
    )

    critical_count = sum(1 for f in findings if f.severity == "Critical")
    high_count = sum(1 for f in findings if f.severity == "High")

    title = (
        payload.title.strip()
        if payload.title and payload.title.strip()
        else f"{scan.domain} — {payload.framework} Assessment Report"
    )
    summary_note = (
        f"Evaluated {applicable_denom} applicable controls ({passed_c} PASS, {failed_c} FAIL, "
        f"{warning_c} WARNING, {manual_c} MANUAL_REVIEW, {not_tested_c} NOT_TESTED, "
        f"{not_applicable_c} NOT_APPLICABLE; {coverage_pct}% automated coverage) across "
        f"{scan.pages_crawled} crawled page(s). "
        "Automated technical observations do not constitute legal certification."
    )

    report = Report(
        user_id=user.id if user else scan.user_id,
        project_id=scan.project_id,
        scan_id=scan.id,
        title=title,
        target_url=scan.target_url,
        framework=payload.framework,
        generated_by=generated_by,
        total_findings=len(findings),
        critical_count=critical_count,
        high_count=high_count,
        summary_note=summary_note,
    )
    db.add(report)
    db.flush()

    report_payload = {
        "report_id": report.id,
        "title": title,
        "scan_id": scan.id,
        "parent_scan_id": scan.parent_scan_id,
        "target_url": scan.target_url,
        "framework": payload.framework,
        "scan_date": (scan.completed_at or scan.created_at).strftime("%Y-%m-%d %H:%M"),
        "duration_seconds": scan.duration_seconds,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "generated_by": generated_by,
        "scope_summary": f"Authorized domain {scan.domain}; pages crawled: {scan.pages_crawled}",
        "applicability": {
            "hipaa": applicability.hipaa_applicable if applicability else "SELF_SELECTED",
            "gdpr": applicability.gdpr_applicable if applicability else "SELF_SELECTED",
            "hipaa_rationale": applicability.hipaa_rationale if applicability else "",
            "gdpr_rationale": applicability.gdpr_rationale if applicability else "",
        },
        "coverage": {
            "applicable_controls": applicable_denom,
            "passed": passed_c,
            "failed": failed_c,
            "warnings": warning_c,
            "manual_review": manual_c,
            "not_tested": not_tested_c,
            "not_applicable": not_applicable_c,
            "automated_coverage_percent": coverage_pct,
        },
        "consent_summary": json.loads(scan.consent_test_summary_json or "{}"),
        "security_summary": json.loads(scan.security_summary_json or "{}"),
        "synthetic_auth_summary": json.loads(scan.synthetic_auth_summary_json or "{}"),
        "total_findings": len(findings),
        "critical_count": critical_count,
        "high_count": high_count,
        "summary_note": summary_note,
        "disclaimer": (
            "Automated website scanning evaluates observable technical indicators only and does NOT "
            "constitute official HIPAA or GDPR certification or legal advice."
        ),
        "findings": [
            {
                "id": f.id,
                "framework": f.framework,
                "severity": f.severity,
                "assessment_status": f.assessment_status,
                "lifecycle_status": f.lifecycle_status,
                "retest_status": f.retest_status,
                "control_reference": f.control_reference,
                "title": f.title,
                "affected_url": f.affected_url,
                "evidence_summary": f.evidence_summary,
                "evidence_sha256": ev_hash_by_ctrl.get(f.control_id, ""),
                "remediation": f.remediation,
            }
            for f in findings
        ],
        "controls": [
            {
                "control_id": r.control_id,
                "framework": r.framework,
                "control_ref": r.control.reference if r.control else r.control_id,
                "specification_type": r.control.specification_type if r.control else "Required",
                "status": r.status,
                "manual_verification_required": r.manual_verification_required,
                "approval_status": r.approval_status,
                "reviewed_by": r.reviewed_by or "",
                "retest_status": r.retest_status,
                "affected_url": r.affected_url,
                "evidence_summary": r.evidence_summary,
                "evidence_sha256": ev_hash_by_ctrl.get(r.control_id, ""),
            }
            for r in results
        ],
        "manual_evidence": [
            {
                "id": m.id,
                "control_id": m.control_id,
                "category": m.category,
                "review_status": m.review_status,
                "approval_status": m.approval_status,
                "approved_by": m.approved_by or "",
                "attachment_name": m.attachment_name or "",
            }
            for m in manual_evidences
        ],
    }

    base_dir = settings.resolved_reports_dir
    pdf_path = resolve_safe_local_path(base_dir, f"{report.id}.pdf")
    xlsx_path = resolve_safe_local_path(base_dir, f"{report.id}.xlsx")
    json_path = resolve_safe_local_path(base_dir, f"{report.id}.json")
    csv_path = resolve_safe_local_path(base_dir, f"{report.id}.csv")

    generate_pdf_report(pdf_path, report_payload)
    generate_excel_report(xlsx_path, report_payload)
    generate_json_report(json_path, report_payload)
    generate_csv_report(csv_path, report_payload)

    report.pdf_path = str(pdf_path)
    report.excel_path = str(xlsx_path)
    report.json_path = str(json_path)
    report.csv_path = str(csv_path)

    db.add(
        AuditLog(
            user_id=report.user_id,
            actor=generated_by,
            action="REPORT_GENERATED",
            resource_type="report",
            resource_id=report.id,
            detail=f"Generated PDF/Excel/JSON/CSV report for scan {scan.id}",
        )
    )
    notification_service.create_notification(
        db,
        notification_type="REPORT_GENERATED",
        title=f"Report Generated: {report.title}",
        message=f"PDF, Excel, JSON, and CSV exports are ready for {scan.domain} ({report.id}).",
        severity="Info",
        user_id=report.user_id,
        project_id=scan.project_id,
        scan_id=scan.id,
        related_url="/reports",
    )
    db.commit()
    db.refresh(report)
    return to_report_response(report)


def get_report_file_path(
    db: Session,
    report_id: str,
    fmt: Literal["pdf", "xlsx", "json", "csv"],
    *,
    user: Optional[User] = None,
) -> Path:
    settings = get_settings()
    row = db.query(Report).filter(Report.id == report_id).first()
    assert_resource_owner(row, user, "Report", report_id)
    assert row is not None

    ext_map = {
        "pdf": f"{row.id}.pdf",
        "xlsx": f"{row.id}.xlsx",
        "json": f"{row.id}.json",
        "csv": f"{row.id}.csv",
    }
    safe_path = resolve_safe_local_path(settings.resolved_reports_dir, ext_map[fmt])
    if not safe_path.exists():
        raise NotFoundError("Report file", safe_path.name)
    return safe_path


def delete_report(db: Session, report_id: str, *, user: Optional[User] = None) -> dict[str, int]:
    settings = get_settings()
    row = db.query(Report).filter(Report.id == report_id).first()
    assert_resource_owner(row, user, "Report", report_id)
    assert row is not None

    files = [
        resolve_safe_local_path(settings.resolved_reports_dir, f"{row.id}.{ext}")
        for ext in ("pdf", "xlsx", "json", "csv")
    ]
    db.add(
        AuditLog(
            user_id=user.id if user else row.user_id,
            actor=user.username if user else "auditor",
            action="REPORT_DELETED",
            resource_type="report",
            resource_id=row.id,
            detail=f"Deleted report {row.id} ({row.title})",
        )
    )
    db.delete(row)
    db.commit()
    files_removed, _ = safe_delete_local_files(files, [])
    return {"deleted_count": 1, "files_removed": files_removed}


def delete_all_reports(db: Session, *, user: Optional[User] = None) -> dict[str, int]:
    settings = get_settings()
    rows = db.query(Report).filter(*owner_filter(Report, user)).all()
    files = [
        resolve_safe_local_path(settings.resolved_reports_dir, f"{r.id}.{ext}")
        for r in rows
        for ext in ("pdf", "xlsx", "json", "csv")
    ]
    deleted = int(
        db.query(Report).filter(*owner_filter(Report, user)).delete(synchronize_session=False)
    )
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=user.username if user else "auditor",
            action="ALL_REPORTS_DELETED",
            resource_type="report",
            resource_id=user.id if user else "",
            detail=f"Deleted {deleted} report(s)",
        )
    )
    db.commit()
    files_removed, _ = safe_delete_local_files(files, [])
    return {"deleted_count": deleted, "files_removed": files_removed}
