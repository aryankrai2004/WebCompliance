from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def _detect_project_root() -> Path:
    env_root = os.environ.get("APP_PROJECT_ROOT", "").strip()
    if env_root:
        return Path(env_root).resolve()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "backend").is_dir() and (
            (parent / "local-data").is_dir() or (parent / ".env.example").is_file()
        ):
            return parent
    # Inside single-service container (/app/app/core/config.py)
    if here.parents[2].is_dir():
        return here.parents[2]
    return here.parents[3]


PROJECT_ROOT = _detect_project_root()
BACKEND_ROOT = PROJECT_ROOT / "backend" if (PROJECT_ROOT / "backend").is_dir() else PROJECT_ROOT

_INSECURE_JWT_PLACEHOLDERS = {
    "replace-with-local-random-secret",
    "local-dev-jwt-secret-change-for-production",
    "changeme",
    "secret",
    "development-secret",
}


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), str(BACKEND_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "WebCompliance Scanner"
    api_v1_prefix: str = "/api/v1"
    enable_openapi_docs: bool = True
    security_headers_enabled: bool = True

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://127.0.0.1:5173,http://localhost:5173"

    # Worker / Scheduler topology ("embedded" for single-process local dev, "external" for Docker worker)
    worker_mode: str = "embedded"
    scheduler_enabled: bool = True
    worker_poll_interval_seconds: float = 2.0

    # Local Authentication (JWT + Argon2 + HttpOnly Cookie Sessions)
    jwt_secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 14
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    auth_required: bool = True  # Multi-user isolation enforced by default; tests can explicitly override in conftest.py
    login_max_attempts: int = 5
    login_window_seconds: int = 300
    login_lockout_seconds: int = 300

    # Local Data & Storage paths (kept outside Git in local-data/)
    database_path: str = "./local-data/database/webcompliance.sqlite"
    scans_dir: str = "./local-data/scans"
    evidence_dir: str = "./local-data/evidence"
    reports_dir: str = "./local-data/reports"
    logs_dir: str = "./local-data/logs"

    # Privacy & Network Safety Defaults
    local_privacy_mode_enabled: bool = True
    block_external_telemetry: bool = True
    disable_external_ai: bool = True
    redact_sensitive_evidence: bool = True
    allow_private_ip_targets: bool = False
    allowed_target_ports: str = "80,443"
    default_request_timeout_ms: int = 8000
    max_crawl_pages: int = 200
    max_crawl_depth: int = 5
    max_redirects: int = 5
    scanner_rate_limit_rps: float = 4.0
    max_http_response_bytes: int = 2_000_000
    api_rate_limit_per_minute: int = 180
    alert_on_medium_findings: bool = True
    alert_on_low_findings: bool = False
    retention_days: int = 90

    @model_validator(mode="after")
    def _validate_production_secrets(self) -> "Settings":
        if self.app_env.strip().lower() == "production":
            key_clean = self.jwt_secret_key.strip()
            if key_clean.lower() in _INSECURE_JWT_PLACEHOLDERS or len(key_clean) < 32:
                raise ValueError(
                    "In production mode (APP_ENV=production), JWT_SECRET_KEY must be a unique "
                    "random secret of at least 32 characters and not a placeholder value."
                )
        return self

    # Optional Local AI (disabled by default, never required)
    ollama_enabled: bool = False
    ollama_base_url: str = "http://127.0.0.1:11434"

    # Optional Local OWASP ZAP Daemon (disabled by default; passive-first, active gated by explicit approval)
    zap_enabled: bool = False
    zap_base_url: str = "http://127.0.0.1:8080"
    zap_api_key: str = ""

    # Manual Evidence Upload Safety
    max_manual_evidence_bytes: int = 10 * 1024 * 1024

    def resolve_path(self, configured: str) -> Path:
        p = Path(configured)
        if p.is_absolute():
            return p
        return (PROJECT_ROOT / p).resolve()

    @property
    def resolved_database_path(self) -> Path:
        return self.resolve_path(self.database_path)

    @property
    def resolved_scans_dir(self) -> Path:
        return self.resolve_path(self.scans_dir)

    @property
    def resolved_evidence_dir(self) -> Path:
        return self.resolve_path(self.evidence_dir)

    @property
    def resolved_reports_dir(self) -> Path:
        return self.resolve_path(self.reports_dir)

    @property
    def resolved_logs_dir(self) -> Path:
        return self.resolve_path(self.logs_dir)

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_port_set(self) -> set[int]:
        ports: set[int] = set()
        for part in self.allowed_target_ports.split(","):
            part = part.strip()
            if part.isdigit():
                ports.add(int(part))
        return ports or {80, 443}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    for folder in (
        settings.resolved_database_path.parent,
        settings.resolved_scans_dir,
        settings.resolved_evidence_dir,
        settings.resolved_reports_dir,
        settings.resolved_logs_dir,
    ):
        folder.mkdir(parents=True, exist_ok=True)
    return settings
