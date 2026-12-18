from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import Evidence

router = APIRouter(prefix="/evidence", tags=["Evidence"])


@router.get("")
def list_evidence(
    scan_id: Optional[str] = None,
    db: Session = Depends(get_db),
    _user=Depends(get_optional_current_user),
) -> list[dict[str, str]]:
    q = db.query(Evidence)
    if scan_id:
        q = q.filter(Evidence.scan_id == scan_id)
    rows = q.order_by(Evidence.created_at.desc()).all()
    return [
        {
            "id": e.id,
            "scanId": e.scan_id,
            "findingId": e.finding_id or "",
            "controlId": e.control_id,
            "evidenceType": e.evidence_type,
            "affectedUrl": e.affected_url,
            "redactedSummary": e.redacted_summary,
            "sha256Digest": e.sha256_digest,
        }
        for e in rows
    ]


@router.get("/{evidence_id}")
def get_evidence(
    evidence_id: str,
    db: Session = Depends(get_db),
    _user=Depends(get_optional_current_user),
) -> dict[str, str]:
    e = db.query(Evidence).filter(Evidence.id == evidence_id).first()
    if not e:
        raise NotFoundError("Evidence", evidence_id)
    return {
        "id": e.id,
        "scanId": e.scan_id,
        "findingId": e.finding_id or "",
        "controlId": e.control_id,
        "evidenceType": e.evidence_type,
        "affectedUrl": e.affected_url,
        "redactedSummary": e.redacted_summary,
        "sha256Digest": e.sha256_digest,
    }
