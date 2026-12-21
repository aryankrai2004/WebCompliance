from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.permissions import require_admin_role
from app.database.database import get_db
from app.database.models import (
    ApplicabilityAssessment,
    AuditLog,
    DsarTestRecord,
    Evidence,
    Finding,
    ManualEvidence,
    Notification,
    Project,
    Report,
    ReviewerComment,
    Scan,
    ScanSchedule,
    SecurityAlert,
    User,
)

router = APIRouter(prefix="/admin", tags=["Administration"])


class LegacyClaimRequest(BaseModel):
    target_user_id: str = Field(..., min_length=3, max_length=64)


@router.get("/legacy-records")
def list_legacy_unassigned_records(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin_role),
) -> dict[str, object]:
    """List pre-isolation legacy unassigned record counts for administrator reconciliation."""
    scans = db.query(Scan).filter(Scan.is_legacy_unassigned.is_(True)).all()
    projects = db.query(Project).filter(Project.is_legacy_unassigned.is_(True)).all()
    reports = db.query(Report).filter(Report.is_legacy_unassigned.is_(True)).all()
    return {
        "counts": {
            "projects": len(projects),
            "scans": len(scans),
            "findings": db.query(Finding).filter(Finding.is_legacy_unassigned.is_(True)).count(),
            "evidence": db.query(Evidence).filter(Evidence.is_legacy_unassigned.is_(True)).count(),
            "reports": len(reports),
            "alerts": db.query(SecurityAlert).filter(SecurityAlert.is_legacy_unassigned.is_(True)).count(),
            "notifications": db.query(Notification).filter(Notification.is_legacy_unassigned.is_(True)).count(),
        },
        "scanIds": [s.id for s in scans],
        "reportIds": [r.id for r in reports],
    }


@router.post("/legacy-records/claim")
def claim_legacy_unassigned_records(
    payload: LegacyClaimRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin_role),
) -> dict[str, object]:
    """Explicitly assign orphaned pre-migration legacy records to an active user (admin only)."""
    target_user = db.query(User).filter(User.id == payload.target_user_id, User.is_active.is_(True)).first()
    if not target_user:
        raise NotFoundError("User", payload.target_user_id)

    proj_updated = (
        db.query(Project)
        .filter(Project.is_legacy_unassigned.is_(True))
        .update({Project.owner_id: target_user.id, Project.is_legacy_unassigned: False}, synchronize_session=False)
    )
    updated_totals = {"projects": int(proj_updated)}
    for name, model in (
        ("scans", Scan),
        ("findings", Finding),
        ("evidence", Evidence),
        ("reports", Report),
        ("alerts", SecurityAlert),
        ("notifications", Notification),
        ("manualEvidence", ManualEvidence),
        ("dsar", DsarTestRecord),
        ("schedules", ScanSchedule),
        ("applicability", ApplicabilityAssessment),
    ):
        count = (
            db.query(model)
            .filter(model.is_legacy_unassigned.is_(True))
            .update({model.user_id: target_user.id, model.is_legacy_unassigned: False}, synchronize_session=False)
        )
        updated_totals[name] = int(count)
    comment_count = (
        db.query(ReviewerComment)
        .filter(ReviewerComment.finding_id.in_(db.query(Finding.id).filter(Finding.user_id == target_user.id)), ReviewerComment.user_id.is_(None))
        .update({ReviewerComment.user_id: target_user.id}, synchronize_session=False)
    )
    updated_totals["comments"] = int(comment_count)

    db.add(
        AuditLog(
            user_id=admin.id,
            actor=admin.username,
            action="LEGACY_RECORDS_CLAIMED",
            resource_type="user",
            resource_id=target_user.id,
            detail=f"Assigned legacy unassigned records to {target_user.email}",
        )
    )
    db.commit()
    return {"assignedToUserId": target_user.id, "updated": updated_totals}
