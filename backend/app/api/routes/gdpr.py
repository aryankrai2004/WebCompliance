from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.compliance.gdpr.controls import GDPR_CONTROLS
from app.core.permissions import assert_resource_owner, get_optional_current_user, owner_filter
from app.database.database import get_db
from app.database.models import (
    AssessmentResult,
    ConsentTestResult,
    GdprTrackerObservation,
    Scan,
    User,
)
from app.schemas.compliance import (
    ConsentTestSummaryResponse,
    GdprAssessmentResponse,
    GdprCategoryMetricResponse,
    GdprTrackerResponse,
)

router = APIRouter(tags=["GDPR Assessment"])

_GDPR_SCOPE_DISCLAIMER = (
    "Automated GDPR website checks evaluate observable privacy notices, cookie banners, "
    "consent state transitions, pre-consent trackers, and forms. Legal bases, retention schedules, "
    "Art. 9 conditions, and international transfer safeguards require legal and organizational review."
)


def _build_gdpr_payload(
    db: Session, user: User | None = None, scan_id: str | None = None
) -> GdprAssessmentResponse:
    if scan_id:
        target_scan = assert_resource_owner(
            db.query(Scan).filter(Scan.id == scan_id).first(), user, "Scan", scan_id
        )
    else:
        target_scan = (
            db.query(Scan)
            .filter(*owner_filter(Scan, user), Scan.status == "COMPLETED", Scan.frameworks.in_(["GDPR", "BOTH"]))
            .order_by(Scan.completed_at.desc())
            .first()
        )

    results_by_ctrl: dict[str, AssessmentResult] = {}
    trackers_out: list[GdprTrackerResponse] = []
    consent_out: ConsentTestSummaryResponse | None = None

    if target_scan:
        for res in (
            db.query(AssessmentResult)
            .filter(AssessmentResult.scan_id == target_scan.id, AssessmentResult.framework == "GDPR")
            .all()
        ):
            results_by_ctrl[res.control_id] = res

        for trk in (
            db.query(GdprTrackerObservation)
            .filter(GdprTrackerObservation.scan_id == target_scan.id)
            .all()
        ):
            trackers_out.append(
                GdprTrackerResponse(
                    id=trk.id,
                    vendor_name=trk.vendor_name,
                    domain=trk.domain,
                    category=trk.category,
                    storage_type=trk.storage_type,
                    loaded_pre_consent=trk.loaded_pre_consent,
                    post_reject_blocked=trk.post_reject_blocked,
                    cookies_set_count=trk.cookies_set_count,
                    transfer_region=trk.transfer_region,
                    jurisdiction_status=trk.jurisdiction_status,
                    transfer_disclosure_found=trk.transfer_disclosure_found,
                    status=trk.status,
                )
            )

        c_row = (
            db.query(ConsentTestResult)
            .filter(ConsentTestResult.scan_id == target_scan.id)
            .first()
        )
        if c_row:
            consent_out = ConsentTestSummaryResponse(
                executed=c_row.executed,
                banner_detected=c_row.banner_detected,
                reject_button_detected=c_row.reject_button_detected,
                accept_button_detected=c_row.accept_button_detected,
                withdrawal_control_detected=c_row.withdrawal_control_detected,
                initial_cookies_count=c_row.initial_cookies_count,
                initial_storage_keys_count=c_row.initial_storage_keys_count,
                pre_consent_third_party_count=c_row.pre_consent_third_party_count,
                post_reject_cookies_count=c_row.post_reject_cookies_count,
                post_reject_third_party_count=c_row.post_reject_third_party_count,
                post_accept_cookies_count=c_row.post_accept_cookies_count,
                post_accept_third_party_count=c_row.post_accept_third_party_count,
                post_withdraw_cookies_count=c_row.post_withdraw_cookies_count,
                persisted_after_reload=c_row.persisted_after_reload,
            )

    categories_out: list[GdprCategoryMetricResponse] = []
    for ctrl in GDPR_CONTROLS:
        res = results_by_ctrl.get(ctrl.id)
        status_val = res.status if res else "NOT_TESTED"
        categories_out.append(
            GdprCategoryMetricResponse(
                id=ctrl.id,
                name=f"{ctrl.category}: {ctrl.title}",
                article_ref=ctrl.reference,
                status=status_val,
                summary=res.evidence_summary if res else "Run a GDPR scan or submit manual evidence to evaluate this control.",
                checks_passed=1 if status_val == "PASS" else 0,
                checks_total=1,
            )
        )

    return GdprAssessmentResponse(
        categories=categories_out,
        trackers=trackers_out,
        consent_test=consent_out,
        scope_disclaimer=_GDPR_SCOPE_DISCLAIMER,
    )


@router.get("/compliance/gdpr", response_model=GdprAssessmentResponse)
def get_compliance_gdpr(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> GdprAssessmentResponse:
    return _build_gdpr_payload(db, user=user)


@router.get("/gdpr/controls")
def list_gdpr_controls(
    _user: User | None = Depends(get_optional_current_user),
) -> list[dict[str, object]]:
    return [
        {
            "id": c.id,
            "title": c.title,
            "category": c.category,
            "reference": c.reference,
            "automationLevel": c.automation_level,
            "severity": c.default_severity,
            "manualReviewRequired": c.manual_review_required,
            "version": c.version,
        }
        for c in GDPR_CONTROLS
    ]


@router.get("/gdpr/assessments", response_model=GdprAssessmentResponse)
def get_gdpr_assessments(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> GdprAssessmentResponse:
    return _build_gdpr_payload(db, user=user)


@router.get("/gdpr/assessments/{scan_id}", response_model=GdprAssessmentResponse)
def get_gdpr_assessment_by_scan(
    scan_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> GdprAssessmentResponse:
    return _build_gdpr_payload(db, user=user, scan_id=scan_id)
