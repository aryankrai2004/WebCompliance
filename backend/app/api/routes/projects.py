from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.permissions import get_optional_current_user
from app.database.database import get_db
from app.database.models import User
from app.schemas.project import ProjectCreateRequest, ProjectResponse, ProjectUpdateRequest
from app.services import project_service

router = APIRouter(prefix="/projects", tags=["Projects"])


@router.get("", response_model=list[ProjectResponse])
def list_projects(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> list[ProjectResponse]:
    return project_service.list_projects(db, user=user)


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ProjectResponse:
    actor = user.username if user else "auditor"
    return project_service.create_project(db, payload, actor=actor, user=user)


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ProjectResponse:
    return project_service.get_project(db, project_id, user=user)


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: str,
    payload: ProjectUpdateRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ProjectResponse:
    actor = user.username if user else "auditor"
    return project_service.update_project(db, project_id, payload, actor=actor, user=user)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> None:
    actor = user.username if user else "auditor"
    project_service.delete_project(db, project_id, actor=actor, user=user)
