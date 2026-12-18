from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.compliance import SystemHealthResponse
from app.services.settings_service import get_system_health

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=SystemHealthResponse)
def health(db: Session = Depends(get_db)) -> SystemHealthResponse:
    return get_system_health(db)
