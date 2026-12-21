from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.compliance.hipaa.controls import HIPAA_CONTROLS
from app.core.exceptions import NotFoundError
from app.core.permissions import assert_resource_owner, get_optional_current_user, owner_filter
from app.database.database import get_db
from app.database.models import (
    AssessmentResult,
    ComplianceControl,
    ManualEvidence,
    Project,
    Scan,
    User,
)
from app.schemas.compliance import (
    ControlCheckResponse,
    HipaaAssessmentResponse,
    HipaaCategorySummaryResponse,
    ManualEvidenceCreateRequest,
)

router = APIRouter(tags=["HIPAA Assessment"])

_HIPAA_SCOPE_DISCLAIMER = (
    "Automated website scanning evaluates observable technical safeguard indicators only. "
    "It does not constitute official HIPAA certification or verify administrative, physical, "
    "workforce, or backend controls without documented manual evidence and reviewer approval."
)


def _build_hipaa_payload(
    db: Session, user: User | None = None, scan_id: str | None = None
) -> HipaaAssessmentResponse:
    if scan_id:
        target_scan = assert_resource_owner(
            db.query(Scan).filter(Scan.id == scan_id).first(), user, "Scan", scan_id
        )
    else:
        target_scan = (
            db.query(Scan)
            .filter(*owner_filter(Scan, user), Scan.status == "COMPLETED", Scan.frameworks.in_(["HIPAA", "BOTH"]))
            .order_by(Scan.completed_at.desc())
            .first()
        )

    results_by_ctrl: dict[str, AssessmentResult] = {}
    if target_scan:
        for res in (
            db.query(AssessmentResult)
            .filter(AssessmentResult.scan_id == target_scan.id, AssessmentResult.framework == "HIPAA")
            .all()
        ):
            results_by_ctrl[res.control_id] = res

    cat_map: dict[str, HipaaCategorySummaryResponse] = {}
    controls_out: list[ControlCheckResponse] = []

    for ctrl in HIPAA_CONTROLS:
        res = results_by_ctrl.get(ctrl.id)
        status_val = res.status if res else "NOT_TESTED"
        if ctrl.category not in cat_map:
            cat_map[ctrl.category] = HipaaCategorySummaryResponse(
                id=f"hipaa-{len(cat_map) + 1}",
                name=ctrl.category,
                safeguard_type=ctrl.safeguard_type,
                cfr_reference=ctrl.reference,
                passed=0,
                failed=0,
                warnings=0,
                manual_review=0,
            )
        cat = cat_map[ctrl.category]
        if status_val == "PASS":
            cat.passed += 1
        elif status_val in {"FAIL", "ERROR"}:
            cat.failed += 1
        elif status_val in {"WARNING", "NEEDS_REVIEW"}:
            cat.warnings += 1
        elif status_val == "MANUAL_REVIEW":
            cat.manual_review += 1

        controls_out.append(
            ControlCheckResponse(
                id=ctrl.id,
                control_ref=ctrl.reference,
                category=ctrl.category,
                safeguard_type=ctrl.safeguard_type,
                specification_type=ctrl.specification_type,
                automation_level=ctrl.automation_level,
                title=ctrl.title,
                description=ctrl.description,
                status=status_val,
                manual_verification_required=res.manual_verification_required if res else ctrl.manual_review_required,
                methodology=res.methodology if res else ctrl.assessment_method,
                expected_result=res.expected_result if res else ctrl.expected_result,
                actual_result=res.actual_result if res else "Not yet evaluated in a completed scan.",
                evidence_summary=res.evidence_summary if res else "No completed HIPAA scan yet.",
                remediation=res.remediation if res else ctrl.remediation_guidance,
                affected_url=res.affected_url if res else "",
                retest_status=res.retest_status if res else "INITIAL",
                approval_status=res.approval_status if res else "PENDING",
                last_checked_at=res.checked_at.strftime("%Y-%m-%d %H:%M") if res else "",
                is_illustrative=False,
            )
        )

    return HipaaAssessmentResponse(
        categories=list(cat_map.values()),
        controls=controls_out,
        scope_disclaimer=_HIPAA_SCOPE_DISCLAIMER,
    )


@router.get("/compliance/hipaa", response_model=HipaaAssessmentResponse)
def get_compliance_hipaa(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> HipaaAssessmentResponse:
    return _build_hipaa_payload(db, user=user)


@router.get("/hipaa/controls")
def list_hipaa_controls(
    db: Session = Depends(get_db),
    _user: User | None = Depends(get_optional_current_user),
) -> list[dict[str, object]]:
    return [
        {
            "id": c.id,
            "title": c.title,
            "category": c.category,
            "safeguardType": c.safeguard_type,
            "reference": c.reference,
            "specificationType": c.specification_type,
            "automationLevel": c.automation_level,
            "severity": c.default_severity,
            "manualReviewRequired": c.manual_review_required,
            "version": c.version,
        }
        for c in HIPAA_CONTROLS
    ]


@router.get("/hipaa/assessments", response_model=HipaaAssessmentResponse)
def get_hipaa_assessments(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> HipaaAssessmentResponse:
    return _build_hipaa_payload(db, user=user)


@router.get("/hipaa/assessments/{scan_id}", response_model=HipaaAssessmentResponse)
def get_hipaa_assessment_by_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> HipaaAssessmentResponse:
    return _build_hipaa_payload(db, user=user, scan_id=scan_id)


@router.post("/hipaa/manual-evidence", status_code=status.HTTP_201_CREATED)
def add_manual_evidence(
    payload: ManualEvidenceCreateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, str]:
    ctrl = db.query(ComplianceControl).filter(ComplianceControl.id == payload.control_id).first()
    if not ctrl:
        raise NotFoundError("ComplianceControl", payload.control_id)
    if payload.project_id:
        assert_resource_owner(
            db.query(Project).filter(Project.id == payload.project_id).first(),
            user,
            "Project",
            payload.project_id,
            owner_col="owner_id",
        )
    if payload.scan_id:
        assert_resource_owner(
            db.query(Scan).filter(Scan.id == payload.scan_id).first(),
            user,
            "Scan",
            payload.scan_id,
        )
    record = ManualEvidence(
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
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "id": record.id,
        "controlId": record.control_id,
        "reviewStatus": record.review_status,
        "reviewerName": record.reviewer_name,
    }
