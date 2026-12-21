from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field, model_validator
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

    app_env: str = Field(
        default="development",
        validation_alias=AliasChoices("ENVIRONMENT", "APP_ENV"),
    )
    app_name: str = "WebCompliance Scanner"
    api_v1_prefix: str = "/api/v1"
    enable_openapi_docs: bool = True
    security_headers_enabled: bool = True

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    frontend_url: str = Field(
        default="http://localhost:5173",
        validation_alias=AliasChoices("FRONTEND_URL"),
    )
    backend_url: str = Field(
        default="http://127.0.0.1:8000",
        validation_alias=AliasChoices("BACKEND_URL"),
    )
    cors_origins: str = Field(
        default="http://127.0.0.1:5173,http://localhost:5173",
        validation_alias=AliasChoices("CORS_ALLOWED_ORIGINS", "CORS_ORIGINS"),
    )
    allow_local_dev_origins: bool = True
    allow_dynamic_ngrok_origins: bool = False
    trusted_proxy_ips: str = "127.0.0.1,::1"
    cors_diagnostics_enabled: bool = True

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

    @staticmethod
    def _normalize_origin(raw: str) -> str:
        val = raw.strip().rstrip("/")
        if not val:
            return ""
        if val == "*":
            raise ValueError(
                "Wildcard '*' is forbidden in CORS_ALLOWED_ORIGINS when allow_credentials=True."
            )
        parsed = urlsplit(val)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError(
                f"Invalid origin '{raw}': expected explicit http(s)://host[:port] URL."
            )
        if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
            raise ValueError(
                f"Origin '{raw}' must not contain path, query, or fragment components."
            )
        return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"

    @model_validator(mode="after")
    def _validate_production_secrets(self) -> "Settings":
        env_clean = self.app_env.strip().lower()
        if env_clean == "production":
            key_clean = self.jwt_secret_key.strip()
            if key_clean.lower() in _INSECURE_JWT_PLACEHOLDERS or len(key_clean) < 32:
                raise ValueError(
                    "In production mode (APP_ENV=production), JWT_SECRET_KEY must be a unique "
                    "random secret of at least 32 characters and not a placeholder value."
                )
        # Validate explicit CORS origins, frontend_url, and backend_url on startup
        for item in self.cors_origins.split(","):
            if item.strip():
                self._normalize_origin(item)
        if self.frontend_url.strip():
            self._normalize_origin(self.frontend_url)
        if self.backend_url.strip():
            parsed_backend = urlsplit(self.backend_url.strip())
            if parsed_backend.scheme not in {"http", "https"} or not parsed_backend.netloc:
                raise ValueError(f"Invalid BACKEND_URL '{self.backend_url}'.")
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
        origins: list[str] = []

        def _add(candidate: str) -> None:
            norm = self._normalize_origin(candidate)
            if norm and norm not in origins:
                origins.append(norm)

        for origin in self.cors_origins.split(","):
            if origin.strip():
                _add(origin)

        if self.frontend_url.strip():
            _add(self.frontend_url)

        if self.allow_local_dev_origins and self.app_env.strip().lower() != "production":
            for local_origin in (
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                "http://localhost:8080",
                "http://127.0.0.1:8080",
            ):
                _add(local_origin)

        return origins

    @property
    def cors_origin_regex(self) -> str | None:
        """Controlled HTTPS-only ngrok origin regex; never active in production."""
        if self.allow_dynamic_ngrok_origins and self.app_env.strip().lower() != "production":
            return (
                r"^https://[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
                r"\.(?:ngrok-free\.dev|ngrok-free\.app|ngrok\.io|ngrok\.app)$"
            )
        return None

    @property
    def trusted_proxy_ip_set(self) -> set[str]:
        return {ip.strip() for ip in self.trusted_proxy_ips.split(",") if ip.strip()}

    @property
    def is_cors_diagnostics_active(self) -> bool:
        return self.cors_diagnostics_enabled and self.app_env.strip().lower() != "production"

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
