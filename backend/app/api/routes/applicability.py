from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.compliance import ApplicabilityCreateRequest, ApplicabilityResponse
from app.services import governance_service

router = APIRouter(prefix="/applicability", tags=["Regulatory Applicability"])


@router.get("", response_model=list[ApplicabilityResponse])
def list_applicability(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[ApplicabilityResponse]:
    return governance_service.list_applicability_assessments(db, user=user)


@router.post("", response_model=ApplicabilityResponse, status_code=status.HTTP_201_CREATED)
def evaluate_and_save_applicability(
    payload: ApplicabilityCreateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ApplicabilityResponse:
    actor = user.username if user else "auditor"
    return governance_service.create_applicability_assessment(db, payload, actor=actor, user=user)
