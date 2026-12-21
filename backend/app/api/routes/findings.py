from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.compliance import (
    FindingResponse,
    FindingUpdateRequest,
    ReviewerCommentCreateRequest,
)
from app.services import findings_service

router = APIRouter(prefix="/findings", tags=["Findings"])


@router.get("", response_model=list[FindingResponse])
def list_findings(
    scan_id: Optional[str] = None,
    framework: Optional[str] = None,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[FindingResponse]:
    return findings_service.list_findings(
        db,
        user=user,
        scan_id=scan_id,
        framework=framework,
        severity=severity,
        status=status,
        search=search,
    )


@router.delete("")
def delete_all_findings(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, int]:
    actor = user.username if user else "auditor"
    return findings_service.delete_findings_and_evidence(db, user=user, actor=actor)


@router.get("/{finding_id}", response_model=FindingResponse)
def get_finding(
    finding_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> FindingResponse:
    return findings_service.get_finding(db, finding_id, user=user)


@router.patch("/{finding_id}", response_model=FindingResponse)
def update_finding(
    finding_id: str,
    payload: FindingUpdateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> FindingResponse:
    actor = user.username if user else "auditor"
    return findings_service.update_finding_status(
        db, finding_id, payload.lifecycle_status, user=user, actor=actor
    )


@router.get("/{finding_id}/evidence")
def get_finding_evidence(
    finding_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[dict[str, str]]:
    return findings_service.list_finding_evidence(db, finding_id, user=user)


@router.get("/{finding_id}/comments")
def list_comments(
    finding_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[dict[str, str]]:
    return findings_service.list_reviewer_comments(db, finding_id, user=user)


@router.post("/{finding_id}/comments", status_code=status.HTTP_201_CREATED)
def add_comment(
    finding_id: str,
    payload: ReviewerCommentCreateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, str]:
    return findings_service.add_reviewer_comment(
        db, finding_id, payload.author_name, payload.comment, user=user
    )


@router.get("/{finding_id}/history")
def get_finding_history(
    finding_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[dict[str, str]]:
    return findings_service.list_finding_history(db, finding_id, user=user)
