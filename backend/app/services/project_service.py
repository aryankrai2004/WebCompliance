from __future__ import annotations

from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.database.models import AuditLog, Project, ProjectScope
from app.scanner.scope_validator import ScopePolicy, ScopeValidator
from app.schemas.project import (
    ProjectCreateRequest,
    ProjectResponse,
    ProjectScopeInput,
    ProjectUpdateRequest,
)


def _to_project_response(project: Project) -> ProjectResponse:
    sc = project.scope
    scope_input = ProjectScopeInput(
        authorization_confirmed=sc.authorization_confirmed if sc else False,
        authorized_domains=[d for d in (sc.authorized_domains if sc else "").split(",") if d],
        approved_third_party_domains=[d for d in (sc.approved_third_party_domains if sc else "").split(",") if d],
        allowed_paths=[p for p in (sc.allowed_paths if sc else "").split(",") if p],
        excluded_paths=[p for p in (sc.excluded_paths if sc else "").split(",") if p],
        max_pages=sc.max_pages if sc else 150,
        max_depth=sc.max_depth if sc else 4,
        request_timeout_ms=sc.request_timeout_ms if sc else 8000,
    )
    return ProjectResponse(
        id=project.id,
        name=project.name,
        description=project.description,
        target_url=project.target_url,
        domain=project.domain,
        scope=scope_input,
        scan_count=len(project.scans),
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def _validate_target_and_scope(target_url: str, scope: ProjectScopeInput) -> str:
    settings = get_settings()
    policy = ScopePolicy(
        target_url=target_url,
        authorization_confirmed=scope.authorization_confirmed,
        authorized_domains={d.strip().lower() for d in scope.authorized_domains if d.strip()},
        approved_third_party_domains={d.strip().lower() for d in scope.approved_third_party_domains if d.strip()},
        allowed_paths=scope.allowed_paths,
        excluded_paths=scope.excluded_paths,
        allowed_ports=settings.allowed_port_set,
        allow_private_ips=settings.allow_private_ip_targets,
    )
    validator = ScopeValidator(policy)
    validator.validate_url(target_url, resolve_dns=False)
    return (urlsplit(target_url).hostname or "").lower()


def list_projects(db: Session) -> list[ProjectResponse]:
    rows = db.query(Project).order_by(Project.updated_at.desc()).all()
    return [_to_project_response(p) for p in rows]


def get_project(db: Session, project_id: str) -> ProjectResponse:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise NotFoundError("Project", project_id)
    return _to_project_response(project)


def create_project(db: Session, payload: ProjectCreateRequest, actor: str = "auditor") -> ProjectResponse:
    domain = _validate_target_and_scope(payload.target_url, payload.scope)
    project = Project(
        name=payload.name.strip(),
        description=payload.description.strip(),
        target_url=payload.target_url.strip(),
        domain=domain,
    )
    db.add(project)
    db.flush()

    auth_domains = payload.scope.authorized_domains or [domain]
    scope = ProjectScope(
        project_id=project.id,
        authorization_confirmed=payload.scope.authorization_confirmed,
        authorized_domains=",".join(auth_domains),
        approved_third_party_domains=",".join(payload.scope.approved_third_party_domains),
        allowed_paths=",".join(payload.scope.allowed_paths),
        excluded_paths=",".join(payload.scope.excluded_paths),
        max_pages=payload.scope.max_pages,
        max_depth=payload.scope.max_depth,
        request_timeout_ms=payload.scope.request_timeout_ms,
    )
    db.add(scope)
    db.add(
        AuditLog(
            actor=actor,
            action="PROJECT_CREATED",
            resource_type="project",
            resource_id=project.id,
            detail=f"Created project {project.name} ({domain})",
        )
    )
    db.commit()
    db.refresh(project)
    return _to_project_response(project)


def update_project(
    db: Session,
    project_id: str,
    payload: ProjectUpdateRequest,
    actor: str = "auditor",
) -> ProjectResponse:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise NotFoundError("Project", project_id)

    next_url = payload.target_url.strip() if payload.target_url else project.target_url
    next_scope = payload.scope or _to_project_response(project).scope
    domain = _validate_target_and_scope(next_url, next_scope)

    if payload.name is not None:
        project.name = payload.name.strip()
    if payload.description is not None:
        project.description = payload.description.strip()
    project.target_url = next_url
    project.domain = domain

    if project.scope is None:
        project.scope = ProjectScope(project_id=project.id)
    project.scope.authorization_confirmed = next_scope.authorization_confirmed
    project.scope.authorized_domains = ",".join(next_scope.authorized_domains or [domain])
    project.scope.approved_third_party_domains = ",".join(next_scope.approved_third_party_domains)
    project.scope.allowed_paths = ",".join(next_scope.allowed_paths)
    project.scope.excluded_paths = ",".join(next_scope.excluded_paths)
    project.scope.max_pages = next_scope.max_pages
    project.scope.max_depth = next_scope.max_depth
    project.scope.request_timeout_ms = next_scope.request_timeout_ms

    db.add(
        AuditLog(
            actor=actor,
            action="PROJECT_UPDATED",
            resource_type="project",
            resource_id=project.id,
            detail=f"Updated project {project.name}",
        )
    )
    db.commit()
    db.refresh(project)
    return _to_project_response(project)


def delete_project(db: Session, project_id: str, actor: str = "auditor") -> None:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise NotFoundError("Project", project_id)
    db.add(
        AuditLog(
            actor=actor,
            action="PROJECT_DELETED",
            resource_type="project",
            resource_id=project.id,
            detail=f"Deleted project {project.name} ({project.domain})",
        )
    )
    db.delete(project)
    db.commit()
