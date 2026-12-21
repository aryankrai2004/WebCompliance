from __future__ import annotations

from fastapi import APIRouter

from app.api.routes import (
    admin,
    alerts,
    applicability,
    auth,
    dashboard,
    evidence,
    findings,
    gdpr,
    governance,
    health,
    hipaa,
    notifications,
    projects,
    reports,
    scans,
    search_history,
    settings,
    users,
)

api_router = APIRouter()

api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(users.account_router)
api_router.include_router(admin.router)
api_router.include_router(search_history.router)
api_router.include_router(dashboard.router)
api_router.include_router(projects.router)
api_router.include_router(applicability.router)
api_router.include_router(scans.router)
api_router.include_router(hipaa.router)
api_router.include_router(gdpr.router)
api_router.include_router(findings.router)
api_router.include_router(alerts.router)
api_router.include_router(notifications.router)
# IMPORTANT: governance.router defines static `/evidence/manual*` routes and MUST be included
# before `evidence.router` (`/evidence/{evidence_id}`) so FastAPI never shadows `/evidence/manual`.
api_router.include_router(governance.router)
api_router.include_router(evidence.router)
api_router.include_router(reports.router)
api_router.include_router(settings.router)
