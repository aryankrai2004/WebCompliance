from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.compliance.applicability import ApplicabilityInput, evaluate_applicability
from app.core.config import get_settings
from app.core.exceptions import AuthorizationRequiredError, NotFoundError, PrivacyPolicyError
from app.core.permissions import assert_resource_owner, owner_filter
from app.database.models import (
    ApplicabilityAssessment,
    AssessmentResult,
    AuditLog,
    ComplianceControl,
    DsarTestRecord,
    ManualEvidence,
    Project,
    Scan,
    ScanSchedule,
    User,
)
from app.privacy.storage.local_storage import resolve_safe_local_path, sanitize_filename
from app.schemas.compliance import (
    ApplicabilityCreateRequest,
    ApplicabilityResponse,
    DsarTestCreateRequest,
    DsarTestResponse,
    ManualEvidenceCreateRequest,
    ManualEvidenceResponse,
    ManualEvidenceReviewRequest,
    ScanScheduleCreateRequest,
    ScanScheduleResponse,
)

ALLOWED_EVIDENCE_EXTENSIONS = {
    ".pdf",
    ".txt",
    ".md",
    ".json",
    ".csv",
    ".png",
    ".jpg",
    ".jpeg",
    ".docx",
    ".xlsx",
}


# --- Applicability Questionnaire ---


def _to_applicability_response(row: ApplicabilityAssessment) -> ApplicabilityResponse:
    return ApplicabilityResponse(
        id=row.id,
        project_id=row.project_id,
        organization_name=row.organization_name,
        hipaa_covered_entity=row.hipaa_covered_entity,
        hipaa_business_associate=row.hipaa_business_associate,
        hipaa_handles_ephi=row.hipaa_handles_ephi,
        hipaa_healthcare_activities=row.hipaa_healthcare_activities,
        hipaa_phi_on_behalf=row.hipaa_phi_on_behalf,
        gdpr_eu_establishment=row.gdpr_eu_establishment,
        gdpr_targets_eu_individuals=row.gdpr_targets_eu_individuals,
        gdpr_monitors_eu_behavior=row.gdpr_monitors_eu_behavior,
        gdpr_processes_personal_data=row.gdpr_processes_personal_data,
        gdpr_special_category_data=row.gdpr_special_category_data,
        gdpr_role=row.gdpr_role,  # type: ignore[arg-type]
        gdpr_international_transfers=row.gdpr_international_transfers,
        hipaa_applicable=row.hipaa_applicable,
        gdpr_applicable=row.gdpr_applicable,
        recommended_framework_mode=row.recommended_framework_mode,
        hipaa_rationale=row.hipaa_rationale,
        gdpr_rationale=row.gdpr_rationale,
        requires_legal_review=row.requires_legal_review,
        created_at=row.created_at.strftime("%Y-%m-%d %H:%M"),
    )


def create_applicability_assessment(
    db: Session,
    payload: ApplicabilityCreateRequest,
    actor: str = "auditor",
    *,
    user: Optional[User] = None,
) -> ApplicabilityResponse:
    if payload.project_id:
        proj = db.query(Project).filter(Project.id == payload.project_id).first()
        assert_resource_owner(proj, user, "Project", payload.project_id, owner_col="owner_id")
    eval_res = evaluate_applicability(
        ApplicabilityInput(
            organization_name=payload.organization_name,
            hipaa_covered_entity=payload.hipaa_covered_entity,
            hipaa_business_associate=payload.hipaa_business_associate,
            hipaa_handles_ephi=payload.hipaa_handles_ephi,
            hipaa_healthcare_activities=payload.hipaa_healthcare_activities,
            hipaa_phi_on_behalf=payload.hipaa_phi_on_behalf,
            gdpr_eu_establishment=payload.gdpr_eu_establishment,
            gdpr_targets_eu_individuals=payload.gdpr_targets_eu_individuals,
            gdpr_monitors_eu_behavior=payload.gdpr_monitors_eu_behavior,
            gdpr_processes_personal_data=payload.gdpr_processes_personal_data,
            gdpr_special_category_data=payload.gdpr_special_category_data,
            gdpr_role=payload.gdpr_role,
            gdpr_international_transfers=payload.gdpr_international_transfers,
        )
    )
    row = ApplicabilityAssessment(
        user_id=user.id if user else None,
        project_id=payload.project_id,
        organization_name=payload.organization_name,
        hipaa_covered_entity=payload.hipaa_covered_entity,
        hipaa_business_associate=payload.hipaa_business_associate,
        hipaa_handles_ephi=payload.hipaa_handles_ephi,
        hipaa_healthcare_activities=payload.hipaa_healthcare_activities,
        hipaa_phi_on_behalf=payload.hipaa_phi_on_behalf,
        gdpr_eu_establishment=payload.gdpr_eu_establishment,
        gdpr_targets_eu_individuals=payload.gdpr_targets_eu_individuals,
        gdpr_monitors_eu_behavior=payload.gdpr_monitors_eu_behavior,
        gdpr_processes_personal_data=payload.gdpr_processes_personal_data,
        gdpr_special_category_data=payload.gdpr_special_category_data,
        gdpr_role=payload.gdpr_role,
        gdpr_international_transfers=payload.gdpr_international_transfers,
        hipaa_applicable=eval_res.hipaa_applicable,
        gdpr_applicable=eval_res.gdpr_applicable,
        recommended_framework_mode=eval_res.recommended_framework_mode,
        hipaa_rationale=eval_res.hipaa_rationale,
        gdpr_rationale=eval_res.gdpr_rationale,
        requires_legal_review=eval_res.requires_legal_review,
    )
    db.add(row)
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=actor,
            action="APPLICABILITY_EVALUATED",
            resource_type="applicability",
            resource_id=row.id,
            detail=f"HIPAA={eval_res.hipaa_applicable}, GDPR={eval_res.gdpr_applicable}",
        )
    )
    db.commit()
    db.refresh(row)
    return _to_applicability_response(row)


def list_applicability_assessments(
    db: Session, *, user: Optional[User] = None
) -> list[ApplicabilityResponse]:
    rows = (
        db.query(ApplicabilityAssessment)
        .filter(*owner_filter(ApplicabilityAssessment, user))
        .order_by(ApplicabilityAssessment.created_at.desc())
        .all()
    )
    return [_to_applicability_response(r) for r in rows]


# --- Manual Evidence, Upload & Reviewer Approval ---


def _to_manual_evidence_response(row: ManualEvidence) -> ManualEvidenceResponse:
    return ManualEvidenceResponse(
        id=row.id,
        project_id=row.project_id,
        scan_id=row.scan_id,
        control_id=row.control_id,
        category=row.category,
        description=row.description,
        reviewer_name=row.reviewer_name,
        review_status=row.review_status,
        approval_status=row.approval_status,
        approved_by=row.approved_by,
        approved_at=row.approved_at.strftime("%Y-%m-%d %H:%M") if row.approved_at else None,
        reviewer_notes=row.reviewer_notes,
        notes=row.notes,
        expiration_date=row.expiration_date,
        attachment_name=row.attachment_name,
        attachment_size=row.attachment_size,
        created_at=row.created_at.strftime("%Y-%m-%d %H:%M"),
    )


def list_manual_evidence(
    db: Session,
    *,
    user: Optional[User] = None,
    control_id: Optional[str] = None,
    scan_id: Optional[str] = None,
) -> list[ManualEvidenceResponse]:
    q = db.query(ManualEvidence).filter(*owner_filter(ManualEvidence, user))
    if control_id:
        q = q.filter(ManualEvidence.control_id == control_id)
    if scan_id:
        q = q.filter(ManualEvidence.scan_id == scan_id)
    rows = q.order_by(ManualEvidence.created_at.desc()).all()
    return [_to_manual_evidence_response(r) for r in rows]


def create_manual_evidence(
    db: Session,
    payload: ManualEvidenceCreateRequest,
    actor: str = "auditor",
    *,
    user: Optional[User] = None,
) -> ManualEvidenceResponse:
    ctrl = db.query(ComplianceControl).filter(ComplianceControl.id == payload.control_id).first()
    if not ctrl:
        raise NotFoundError("ComplianceControl", payload.control_id)
    if payload.project_id:
        proj = db.query(Project).filter(Project.id == payload.project_id).first()
        assert_resource_owner(proj, user, "Project", payload.project_id, owner_col="owner_id")
    if payload.scan_id:
        scan = db.query(Scan).filter(Scan.id == payload.scan_id).first()
        assert_resource_owner(scan, user, "Scan", payload.scan_id)
    row = ManualEvidence(
        user_id=user.id if user else None,
        project_id=payload.project_id,
        scan_id=payload.scan_id,
        control_id=payload.control_id,
        category=payload.category,
        description=payload.description,
        reviewer_name=payload.reviewer_name,
        review_status=payload.review_status,
        notes=payload.notes,
        expiration_date=payload.expiration_date,
    )
    db.add(row)
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=actor,
            action="MANUAL_EVIDENCE_CREATED",
            resource_type="manual_evidence",
            resource_id=row.id,
            detail=f"Added manual evidence for {payload.control_id} ({payload.category})",
        )
    )
    db.commit()
    db.refresh(row)
    return _to_manual_evidence_response(row)


async def upload_manual_evidence_attachment(
    db: Session,
    evidence_id: str,
    file: UploadFile,
    actor: str = "auditor",
    *,
    user: Optional[User] = None,
) -> ManualEvidenceResponse:
    settings = get_settings()
    row = db.query(ManualEvidence).filter(ManualEvidence.id == evidence_id).first()
    assert_resource_owner(row, user, "ManualEvidence", evidence_id)
    assert row is not None

    orig_name = file.filename or "attachment.bin"
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_EVIDENCE_EXTENSIONS:
        raise PrivacyPolicyError(
            f"Unsupported evidence file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EVIDENCE_EXTENSIONS))}"
        )

    raw_bytes = await file.read()
    if len(raw_bytes) > settings.max_manual_evidence_bytes:
        raise PrivacyPolicyError(
            f"Evidence file exceeds maximum size limit ({settings.max_manual_evidence_bytes} bytes)."
        )

    safe_name = sanitize_filename(orig_name)
    dest = resolve_safe_local_path(
        settings.resolved_evidence_dir, "manual", row.id, safe_name
    )
    dest.write_bytes(raw_bytes)

    row.attachment_path = str(dest)
    row.attachment_name = safe_name
    row.attachment_size = len(raw_bytes)
    row.attachment_mime = file.content_type or "application/octet-stream"
    db.add(
        AuditLog(
            actor=actor,
            action="MANUAL_EVIDENCE_UPLOADED",
            resource_type="manual_evidence",
            resource_id=row.id,
            detail=f"Uploaded attachment {safe_name} ({len(raw_bytes)} bytes)",
        )
    )
    db.commit()
    db.refresh(row)
    return _to_manual_evidence_response(row)


def get_manual_evidence_attachment_path(
    db: Session, evidence_id: str, *, user: Optional[User] = None
) -> tuple[Path, str]:
    settings = get_settings()
    row = db.query(ManualEvidence).filter(ManualEvidence.id == evidence_id).first()
    assert_resource_owner(row, user, "ManualEvidence", evidence_id)
    assert row is not None
    if not row.attachment_name:
        raise NotFoundError("ManualEvidence attachment", evidence_id)
    path = resolve_safe_local_path(
        settings.resolved_evidence_dir, "manual", row.id, row.attachment_name
    )
    if not path.exists():
        raise NotFoundError("ManualEvidence file", row.attachment_name)
    return path, row.attachment_name


def review_manual_evidence(
    db: Session,
    evidence_id: str,
    payload: ManualEvidenceReviewRequest,
    *,
    user: Optional[User] = None,
) -> ManualEvidenceResponse:
    row = db.query(ManualEvidence).filter(ManualEvidence.id == evidence_id).first()
    assert_resource_owner(row, user, "ManualEvidence", evidence_id)
    assert row is not None

    now = datetime.now(timezone.utc)
    row.approval_status = payload.approval_status
    row.review_status = payload.review_status
    row.approved_by = payload.approved_by
    row.approved_at = now
    row.reviewer_notes = payload.reviewer_notes

    # Update linked AssessmentResult if scan_id is present
    if row.scan_id:
        res = (
            db.query(AssessmentResult)
            .filter(
                AssessmentResult.scan_id == row.scan_id,
                AssessmentResult.control_id == row.control_id,
            )
            .first()
        )
        if res:
            res.approval_status = payload.approval_status
            res.reviewed_by = payload.approved_by
            res.reviewed_at = now
            if payload.approval_status == "APPROVED":
                res.status = payload.review_status

    db.add(
        AuditLog(
            actor=payload.approved_by,
            action="MANUAL_EVIDENCE_REVIEWED",
            resource_type="manual_evidence",
            resource_id=row.id,
            detail=f"{row.control_id}: {payload.approval_status} ({payload.review_status})",
        )
    )
    db.commit()
    db.refresh(row)
    return _to_manual_evidence_response(row)


# --- DSAR Request Tracking ---


def list_dsar_records(db: Session, *, user: Optional[User] = None) -> list[DsarTestResponse]:
    rows = (
        db.query(DsarTestRecord)
        .filter(*owner_filter(DsarTestRecord, user))
        .order_by(DsarTestRecord.created_at.desc())
        .all()
    )
    return [
        DsarTestResponse(
            id=r.id,
            project_id=r.project_id,
            scan_id=r.scan_id,
            right_type=r.right_type,  # type: ignore[arg-type]
            target_endpoint=r.target_endpoint,
            execution_mode=r.execution_mode,  # type: ignore[arg-type]
            status=r.status,  # type: ignore[arg-type]
            due_within_days=r.due_within_days,
            legal_exception_notes=r.legal_exception_notes,
            response_summary=r.response_summary,
            created_at=r.created_at.strftime("%Y-%m-%d %H:%M"),
        )
        for r in rows
    ]


def create_dsar_record(
    db: Session,
    payload: DsarTestCreateRequest,
    actor: str = "auditor",
    *,
    user: Optional[User] = None,
) -> DsarTestResponse:
    if payload.project_id:
        proj = db.query(Project).filter(Project.id == payload.project_id).first()
        assert_resource_owner(proj, user, "Project", payload.project_id, owner_col="owner_id")
    if payload.scan_id:
        scan = db.query(Scan).filter(Scan.id == payload.scan_id).first()
        assert_resource_owner(scan, user, "Scan", payload.scan_id)
    row = DsarTestRecord(
        user_id=user.id if user else None,
        project_id=payload.project_id,
        scan_id=payload.scan_id,
        right_type=payload.right_type,
        target_endpoint=payload.target_endpoint,
        execution_mode=payload.execution_mode,
        status=payload.status,
        due_within_days=payload.due_within_days,
        legal_exception_notes=payload.legal_exception_notes,
        response_summary=payload.response_summary,
    )
    db.add(row)
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=actor,
            action="DSAR_RECORD_CREATED",
            resource_type="dsar",
            resource_id=row.id,
            detail=f"Logged GDPR {payload.right_type} check ({payload.status})",
        )
    )
    db.commit()
    db.refresh(row)
    return DsarTestResponse(
        id=row.id,
        project_id=row.project_id,
        scan_id=row.scan_id,
        right_type=row.right_type,  # type: ignore[arg-type]
        target_endpoint=row.target_endpoint,
        execution_mode=row.execution_mode,  # type: ignore[arg-type]
        status=row.status,  # type: ignore[arg-type]
        due_within_days=row.due_within_days,
        legal_exception_notes=row.legal_exception_notes,
        response_summary=row.response_summary,
        created_at=row.created_at.strftime("%Y-%m-%d %H:%M"),
    )


# --- Scan Schedules ---


def _to_schedule_response(row: ScanSchedule) -> ScanScheduleResponse:
    return ScanScheduleResponse(
        id=row.id,
        project_id=row.project_id,
        cron_expression=row.cron_expression,
        framework_mode=row.framework_mode,  # type: ignore[arg-type]
        authorization_confirmed=row.authorization_confirmed,
        enabled=row.enabled,
        last_run_at=row.last_run_at.strftime("%Y-%m-%d %H:%M") if row.last_run_at else None,
        created_at=row.created_at.strftime("%Y-%m-%d %H:%M"),
    )


def list_schedules(db: Session, *, user: Optional[User] = None) -> list[ScanScheduleResponse]:
    rows = (
        db.query(ScanSchedule)
        .filter(*owner_filter(ScanSchedule, user))
        .order_by(ScanSchedule.created_at.desc())
        .all()
    )
    return [_to_schedule_response(r) for r in rows]


def create_schedule(
    db: Session,
    payload: ScanScheduleCreateRequest,
    actor: str = "auditor",
    *,
    user: Optional[User] = None,
) -> ScanScheduleResponse:
    if not payload.authorization_confirmed:
        raise AuthorizationRequiredError(
            "Explicit authorization confirmation is required to schedule recurring scans."
        )
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    assert_resource_owner(project, user, "Project", payload.project_id, owner_col="owner_id")
    assert project is not None

    row = ScanSchedule(
        user_id=user.id if user else project.owner_id,
        project_id=payload.project_id,
        cron_expression=payload.cron_expression,
        framework_mode=payload.framework_mode,
        authorization_confirmed=payload.authorization_confirmed,
        enabled=payload.enabled,
    )
    db.add(row)
    db.add(
        AuditLog(
            user_id=user.id if user else row.user_id,
            actor=actor,
            action="SCHEDULE_CREATED",
            resource_type="schedule",
            resource_id=row.id,
            detail=f"Scheduled {payload.framework_mode} scans for project {project.domain}",
        )
    )
    db.commit()
    db.refresh(row)
    return _to_schedule_response(row)


def delete_schedule(
    db: Session, schedule_id: str, actor: str = "auditor", *, user: Optional[User] = None
) -> None:
    row = db.query(ScanSchedule).filter(ScanSchedule.id == schedule_id).first()
    assert_resource_owner(row, user, "ScanSchedule", schedule_id)
    assert row is not None
    db.add(
        AuditLog(
            user_id=user.id if user else row.user_id,
            actor=actor,
            action="SCHEDULE_DELETED",
            resource_type="schedule",
            resource_id=row.id,
            detail=f"Deleted schedule {row.id}",
        )
    )
    db.delete(row)
    db.commit()
