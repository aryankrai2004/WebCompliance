from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.models import ApplicationSetting, AuditLog, User
from app.schemas.compliance import AppSettingsSchema, SystemHealthResponse

_DEFAULT_SETTINGS_KEY = "workspace_settings"


def _settings_key(user: Optional[User]) -> str:
    return f"workspace_settings:{user.id}" if user is not None else _DEFAULT_SETTINGS_KEY


def default_workspace_settings(user: Optional[User] = None) -> AppSettingsSchema:
    cfg = get_settings()
    return AppSettingsSchema(
        organization_name="Local Compliance Assessment Team",
        auditor_name=user.full_name if user is not None else "Compliance Auditor",
        default_framework_mode="both",
        local_privacy_mode_enabled=cfg.local_privacy_mode_enabled,
        host_firewall_verified=False,
        block_external_telemetry=cfg.block_external_telemetry,
        disable_external_ai=cfg.disable_external_ai,
        redact_sensitive_evidence=cfg.redact_sensitive_evidence,
        allowed_target_domains=[],
        evidence_storage_path=cfg.evidence_dir,
        report_storage_path=cfg.reports_dir,
        database_path=cfg.database_path,
        retention_days=cfg.retention_days,
        auto_purge_expired_scans=False,
    )


def get_workspace_settings(db: Session, *, user: Optional[User] = None) -> AppSettingsSchema:
    key = _settings_key(user)
    row = db.query(ApplicationSetting).filter(ApplicationSetting.key == key).first()
    if not row:
        return default_workspace_settings(user)
    data = json.loads(row.value_json)
    return AppSettingsSchema(**data)


def save_workspace_settings(
    db: Session,
    payload: AppSettingsSchema,
    actor: str = "auditor",
    *,
    user: Optional[User] = None,
) -> AppSettingsSchema:
    key = _settings_key(user)
    serialized = payload.model_dump_json(by_alias=True)
    row = db.query(ApplicationSetting).filter(ApplicationSetting.key == key).first()
    if row is None:
        row = ApplicationSetting(key=key, value_json=serialized)
        db.add(row)
    else:
        row.value_json = serialized
    db.add(
        AuditLog(
            user_id=user.id if user else None,
            actor=actor,
            action="SETTINGS_UPDATED",
            resource_type="settings",
            resource_id=key,
            detail="Updated local workspace privacy and retention configuration",
        )
    )
    db.commit()
    return payload


def get_system_health(db: Session) -> SystemHealthResponse:
    cfg = get_settings()
    sqlite_ok = "SQLite Connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        sqlite_ok = "SQLite Error"

    pw_status = "Playwright Not Installed"
    try:
        import playwright  # noqa: F401

        pw_status = "Playwright Ready (Local Chromium)"
    except ImportError:
        pass

    zap_status = f"Enabled ({cfg.zap_base_url})" if cfg.zap_enabled else "Disabled (Optional Local Daemon)"

    return SystemHealthResponse(
        frontend_mode="backend-connected",
        backend_reachable=True,
        sqlite_status=sqlite_ok,
        playwright_status=pw_status,
        zap_status=zap_status,
        privacy_guarantee_note=(
            "Backend stores data locally in SQLite and ./local-data/. "
            "Host firewall rules are still required if strict air-gapped network isolation is mandatory."
        ),
        last_checked_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
    )
