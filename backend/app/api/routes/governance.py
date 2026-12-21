from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, File, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.compliance import (
    DsarTestCreateRequest,
    DsarTestResponse,
    ManualEvidenceCreateRequest,
    ManualEvidenceResponse,
    ManualEvidenceReviewRequest,
    ScanScheduleCreateRequest,
    ScanScheduleResponse,
)
from app.services import governance_service

router = APIRouter(tags=["Governance, DSAR & Scheduling"])


@router.get("/evidence/manual", response_model=list[ManualEvidenceResponse])
def list_manual_evidence(
    control_id: Optional[str] = None,
    scan_id: Optional[str] = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[ManualEvidenceResponse]:
    return governance_service.list_manual_evidence(db, control_id=control_id, scan_id=scan_id, user=user)


@router.post(
    "/evidence/manual",
    response_model=ManualEvidenceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_manual_evidence(
    payload: ManualEvidenceCreateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ManualEvidenceResponse:
    actor = user.username if user else "auditor"
    return governance_service.create_manual_evidence(db, payload, actor=actor, user=user)


@router.post("/evidence/manual/{evidence_id}/upload", response_model=ManualEvidenceResponse)
async def upload_manual_evidence(
    evidence_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ManualEvidenceResponse:
    actor = user.username if user else "auditor"
    return await governance_service.upload_manual_evidence_attachment(
        db, evidence_id, file, actor=actor, user=user
    )


@router.get("/evidence/manual/{evidence_id}/download")
def download_manual_evidence(
    evidence_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> FileResponse:
    path, filename = governance_service.get_manual_evidence_attachment_path(db, evidence_id, user=user)
    return FileResponse(path=str(path), filename=filename)


@router.patch("/evidence/manual/{evidence_id}/review", response_model=ManualEvidenceResponse)
@router.post("/evidence/manual/{evidence_id}/review", response_model=ManualEvidenceResponse)
def review_manual_evidence(
    evidence_id: str,
    payload: ManualEvidenceReviewRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ManualEvidenceResponse:
    return governance_service.review_manual_evidence(db, evidence_id, payload, user=user)


# --- DSAR Privacy Rights Tracking ---


@router.get("/dsar", response_model=list[DsarTestResponse])
def list_dsar(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[DsarTestResponse]:
    return governance_service.list_dsar_records(db, user=user)


@router.post("/dsar", response_model=DsarTestResponse, status_code=status.HTTP_201_CREATED)
def create_dsar(
    payload: DsarTestCreateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> DsarTestResponse:
    actor = user.username if user else "auditor"
    return governance_service.create_dsar_record(db, payload, actor=actor, user=user)


# --- Scan Schedules ---


@router.get("/schedules", response_model=list[ScanScheduleResponse])
def list_schedules(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[ScanScheduleResponse]:
    return governance_service.list_schedules(db, user=user)


@router.post("/schedules", response_model=ScanScheduleResponse, status_code=status.HTTP_201_CREATED)
def create_schedule(
    payload: ScanScheduleCreateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ScanScheduleResponse:
    actor = user.username if user else "auditor"
    return governance_service.create_schedule(db, payload, actor=actor, user=user)


@router.delete("/schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_schedule(
    schedule_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> None:
    actor = user.username if user else "auditor"
    governance_service.delete_schedule(db, schedule_id, actor=actor, user=user)
