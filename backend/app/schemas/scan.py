from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


def to_camel(string: str) -> str:
    parts = string.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class ScanModulesConfig(CamelModel):
    passive_assessment: bool = True
    browser_inspection: bool = True
    cookie_and_tracker_inspection: bool = True
    api_endpoint_inspection: bool = False
    synthetic_auth_testing: bool = False
    active_security_probing: bool = False
    allow_zap_active: bool = False


class PrivacySafeguardsConfig(CamelModel):
    local_only_processing: bool = True
    no_external_ai_apis: bool = True
    no_cloud_uploads: bool = True
    sensitive_data_redaction: bool = True
    outbound_scope_only: bool = True


class EphemeralSyntheticAuthInput(CamelModel):
    """Volatile synthetic credentials; held strictly in memory and never persisted."""

    login_url: str = ""
    username_field: str = "username"
    password_field: str = "password"
    username: str = ""
    password: str = ""
    logout_url: Optional[str] = None
    profile_url: Optional[str] = None
    cross_account_resource_url: Optional[str] = None
    dsar_export_url: Optional[str] = None


class ScanCreateRequest(CamelModel):
    project_id: Optional[str] = None
    parent_scan_id: Optional[str] = None
    applicability_id: Optional[str] = None
    target_url: str = Field(min_length=8, max_length=1024)
    authorization_confirmed: bool
    authorized_target_domains: str = ""
    approved_third_party_domains: str = ""
    max_pages: int = Field(default=150, ge=1, le=2000)
    max_depth: int = Field(default=4, ge=1, le=10)
    request_timeout_ms: int = Field(default=8000, ge=1000, le=60000)
    framework_mode: Literal["hipaa", "gdpr", "both"] = "both"
    modules: ScanModulesConfig = Field(default_factory=ScanModulesConfig)
    privacy_safeguards: PrivacySafeguardsConfig = Field(default_factory=PrivacySafeguardsConfig)
    openapi_spec_raw: Optional[str] = None
    synthetic_account: Optional[EphemeralSyntheticAuthInput] = None


class UrlValidateRequest(BaseModel):
    url: str = Field(min_length=1, max_length=1024)


class UrlValidateResponse(CamelModel):
    valid: bool
    domain: str
    reachable: bool
    https_enabled: bool
    tls_summary: str
    message: str


class ScanRecordResponse(CamelModel):
    id: str
    project_id: Optional[str] = None
    parent_scan_id: Optional[str] = None
    scan_type: str = "INITIAL"
    target_url: str
    domain: str
    frameworks: Literal["HIPAA", "GDPR", "BOTH"]
    started_at: str
    completed_at: str
    duration_seconds: int
    status: Literal["idle", "running", "paused", "completed", "cancelled", "failed"]
    hipaa_status: str
    gdpr_status: str
    findings_count: int
    pages_crawled: int
    total_checks: int = 0
    passed_checks: int = 0
    failed_checks: int = 0
    warning_checks: int = 0
    manual_checks: int = 0
    not_tested_checks: int = 0
    not_applicable_checks: int = 0
    critical_findings: int = 0
    high_findings: int = 0
    medium_findings: int = 0
    low_findings: int = 0
    error_message: Optional[str] = None
    is_illustrative: bool = False


class ScanStageStepSchema(CamelModel):
    id: str
    label: str
    description: str
    status: Literal["completed", "in_progress", "pending", "paused", "cancelled"]


class ScanLogEntrySchema(CamelModel):
    id: str
    timestamp: str
    level: Literal["INFO", "WARN", "ERROR", "PASS"]
    stage: str
    message: str


class ScanExecutionResponse(CamelModel):
    scan_id: str
    target_url: str
    frameworks: Literal["HIPAA", "GDPR", "BOTH"]
    status: Literal["idle", "running", "paused", "completed", "cancelled", "failed"]
    progress_percent: int
    current_stage: str
    started_at: str
    elapsed_seconds: int
    pages_scanned: int
    total_pages_planned: int
    steps: list[ScanStageStepSchema]
    logs: list[ScanLogEntrySchema]
    consent_summary: dict[str, Any] = Field(default_factory=dict)
    security_summary: dict[str, Any] = Field(default_factory=dict)
    synthetic_auth_summary: dict[str, Any] = Field(default_factory=dict)
