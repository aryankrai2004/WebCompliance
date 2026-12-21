from __future__ import annotations

from typing import Literal, Optional

from pydantic import Field

from app.schemas.scan import CamelModel


class FrameworkSummaryResponse(CamelModel):
    framework: Literal["HIPAA", "GDPR"]
    total_controls: int
    passed: int
    failed: int
    warnings: int
    manual_review: int
    not_applicable: int
    not_tested: int = 0
    automated_coverage_percent: float = 0.0
    manual_coverage_percent: float = 0.0
    coverage_percent: float = 0.0
    is_illustrative: bool = False


class ControlCheckResponse(CamelModel):
    id: str
    control_ref: str
    category: str
    safeguard_type: str = ""
    specification_type: str = "Required"
    automation_level: str = "AUTOMATED"
    title: str
    description: str
    status: str
    manual_verification_required: bool
    methodology: str = ""
    expected_result: str = ""
    actual_result: str = ""
    evidence_summary: str
    remediation: str
    affected_url: str
    retest_status: str = "INITIAL"
    approval_status: str = "PENDING"
    last_checked_at: str
    is_illustrative: bool = False


class HipaaCategorySummaryResponse(CamelModel):
    id: str
    name: str
    safeguard_type: str
    cfr_reference: str
    passed: int
    failed: int
    warnings: int
    manual_review: int


class HipaaAssessmentResponse(CamelModel):
    categories: list[HipaaCategorySummaryResponse]
    controls: list[ControlCheckResponse]
    scope_disclaimer: str


class GdprCategoryMetricResponse(CamelModel):
    id: str
    name: str
    article_ref: str
    status: str
    summary: str
    checks_passed: int
    checks_total: int


class GdprTrackerResponse(CamelModel):
    id: str
    vendor_name: str
    domain: str
    category: str
    storage_type: str = "Network/Cookie"
    loaded_pre_consent: bool
    post_reject_blocked: Optional[bool] = None
    cookies_set_count: int
    transfer_region: str
    jurisdiction_status: str = "UNVERIFIED"
    transfer_disclosure_found: bool
    status: str


class ConsentTestSummaryResponse(CamelModel):
    executed: bool = False
    banner_detected: bool = False
    reject_button_detected: bool = False
    accept_button_detected: bool = False
    withdrawal_control_detected: bool = False
    initial_cookies_count: int = 0
    initial_storage_keys_count: int = 0
    pre_consent_third_party_count: int = 0
    post_reject_cookies_count: Optional[int] = None
    post_reject_third_party_count: Optional[int] = None
    post_accept_cookies_count: Optional[int] = None
    post_accept_third_party_count: Optional[int] = None
    post_withdraw_cookies_count: Optional[int] = None
    persisted_after_reload: Optional[bool] = None


class GdprAssessmentResponse(CamelModel):
    categories: list[GdprCategoryMetricResponse]
    trackers: list[GdprTrackerResponse]
    consent_test: Optional[ConsentTestSummaryResponse] = None
    scope_disclaimer: str


class FindingResponse(CamelModel):
    id: str
    scan_id: str
    framework: Literal["HIPAA", "GDPR"]
    title: str
    description: str
    affected_url: str
    control_reference: str
    severity: Literal["Critical", "High", "Medium", "Low"]
    confidence: Literal["High", "Medium", "Low"]
    assessment_status: str
    lifecycle_status: Literal["Open", "In Review", "Resolved", "Accepted Risk"]
    retest_status: str = "INITIAL"
    manual_review_required: bool
    evidence_summary: str
    remediation: str
    detected_at: str
    is_illustrative: bool = False


class FindingUpdateRequest(CamelModel):
    lifecycle_status: Literal["Open", "In Review", "Resolved", "Accepted Risk"]


class ReviewerCommentCreateRequest(CamelModel):
    author_name: str = Field(default="Auditor", min_length=1, max_length=120)
    comment: str = Field(min_length=1, max_length=4000)


class ManualEvidenceCreateRequest(CamelModel):
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
    control_id: str
    category: str = "HIPAA Policy"
    description: str = ""
    reviewer_name: str = Field(min_length=1, max_length=120)
    review_status: Literal["PASS", "FAIL", "WARNING", "MANUAL_REVIEW"] = "MANUAL_REVIEW"
    notes: str = Field(min_length=1, max_length=4000)
    expiration_date: Optional[str] = None


class ManualEvidenceReviewRequest(CamelModel):
    approval_status: Literal["APPROVED", "REJECTED", "NEEDS_INFO"]
    review_status: Literal["PASS", "FAIL", "WARNING", "MANUAL_REVIEW"]
    approved_by: str = Field(min_length=1, max_length=120)
    reviewer_notes: str = ""


class ManualEvidenceResponse(CamelModel):
    id: str
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
    control_id: str
    category: str
    description: str
    reviewer_name: str
    review_status: str
    approval_status: str
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    reviewer_notes: str
    notes: str
    expiration_date: Optional[str] = None
    attachment_name: Optional[str] = None
    attachment_size: Optional[int] = None
    created_at: str


class ApplicabilityCreateRequest(CamelModel):
    project_id: Optional[str] = None
    organization_name: str = ""
    hipaa_covered_entity: bool = False
    hipaa_business_associate: bool = False
    hipaa_handles_ephi: bool = False
    hipaa_healthcare_activities: bool = False
    hipaa_phi_on_behalf: bool = False
    gdpr_eu_establishment: bool = False
    gdpr_targets_eu_individuals: bool = False
    gdpr_monitors_eu_behavior: bool = False
    gdpr_processes_personal_data: bool = True
    gdpr_special_category_data: bool = False
    gdpr_role: Literal["Controller", "Processor", "Joint Controller"] = "Controller"
    gdpr_international_transfers: bool = False


class ApplicabilityResponse(ApplicabilityCreateRequest):
    id: str
    hipaa_applicable: str
    gdpr_applicable: str
    recommended_framework_mode: str
    hipaa_rationale: str
    gdpr_rationale: str
    requires_legal_review: bool
    created_at: str


class DsarTestCreateRequest(CamelModel):
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
    right_type: Literal[
        "Access",
        "Export",
        "Rectification",
        "Erasure",
        "Restriction",
        "Objection",
        "WithdrawConsent",
    ]
    target_endpoint: str = ""
    execution_mode: Literal["SYNTHETIC_API", "MANUAL_TRACKED"] = "MANUAL_TRACKED"
    status: Literal["PENDING", "PASSED", "FAILED", "LEGAL_EXCEPTION", "NEEDS_REVIEW"] = "PENDING"
    due_within_days: int = Field(default=30, ge=1, le=90)
    legal_exception_notes: str = ""
    response_summary: str = ""


class DsarTestResponse(DsarTestCreateRequest):
    id: str
    created_at: str


class ScanScheduleCreateRequest(CamelModel):
    project_id: str
    cron_expression: str = Field(min_length=3, max_length=64)
    framework_mode: Literal["hipaa", "gdpr", "both"] = "both"
    authorization_confirmed: bool
    enabled: bool = True


class ScanScheduleResponse(ScanScheduleCreateRequest):
    id: str
    last_run_at: Optional[str] = None
    created_at: str


class ReportGenerateRequest(CamelModel):
    scan_id: str
    framework: Literal["HIPAA", "GDPR", "BOTH"] = "BOTH"
    title: Optional[str] = None


class ReportRecordResponse(CamelModel):
    id: str
    title: str
    scan_id: str
    target_url: str
    framework: Literal["HIPAA", "GDPR", "BOTH"]
    generated_at: str
    generated_by: str
    total_findings: int
    critical_count: int
    high_count: int
    summary_note: str
    is_illustrative: bool = False


class AppSettingsSchema(CamelModel):
    organization_name: str
    auditor_name: str
    default_framework_mode: Literal["hipaa", "gdpr", "both"]
    local_privacy_mode_enabled: bool
    host_firewall_verified: bool
    block_external_telemetry: bool
    disable_external_ai: bool
    redact_sensitive_evidence: bool
    allowed_target_domains: list[str]
    evidence_storage_path: str
    report_storage_path: str
    database_path: str
    retention_days: int = Field(ge=7, le=3650)
    auto_purge_expired_scans: bool


class SystemHealthResponse(CamelModel):
    frontend_mode: str = "backend-connected"
    backend_reachable: bool = True
    sqlite_status: str
    playwright_status: str
    zap_status: str = "Disabled (Optional)"
    privacy_guarantee_note: str
    last_checked_at: str


class AlertHistoryEntry(CamelModel):
    timestamp: str
    actor: str
    action: str
    note: str = ""


class SecurityAlertResponse(CamelModel):
    id: str
    user_id: Optional[str] = None
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
    finding_id: Optional[str] = None
    control_id: str = ""
    framework: str = "SECURITY"
    title: str
    description: str
    severity: Literal["Critical", "High", "Medium", "Low"]
    category: str
    status: Literal["OPEN", "ACKNOWLEDGED", "IN_PROGRESS", "RESOLVED", "DISMISSED"]
    assigned_to: Optional[str] = None
    occurrence_count: int = 1
    related_resource: str
    is_read: bool = False
    created_at: str
    updated_at: str
    acknowledged_at: Optional[str] = None
    resolved_at: Optional[str] = None
    dismissed_at: Optional[str] = None
    history: list[AlertHistoryEntry] = Field(default_factory=list)


class AlertListResponse(CamelModel):
    items: list[SecurityAlertResponse]
    total: int
    open_count: int
    unread_count: int
    page: int = 1
    page_size: int = 50
    total_pages: int = 1


class AlertSummaryResponse(CamelModel):
    total: int
    open: int
    acknowledged: int
    in_progress: int
    resolved: int
    dismissed: int
    critical: int
    high: int
    medium: int
    low: int
    unread: int


class AlertActionRequest(CamelModel):
    note: str = ""


class AlertPatchRequest(CamelModel):
    status: Optional[Literal["OPEN", "ACKNOWLEDGED", "IN_PROGRESS", "RESOLVED", "DISMISSED"]] = None
    assigned_to: Optional[str] = Field(default=None, max_length=120)
    note: str = ""


class ResetAssessmentDataRequest(CamelModel):
    confirm_text: Optional[str] = Field(default=None, max_length=32)
    include_projects: bool = True
    include_scans: bool = True
    include_reports: bool = True
    include_alerts: bool = True
    include_notifications: bool = True
    include_schedules: bool = True
    include_manual_evidence: bool = True
    include_dsar: bool = True
    include_applicability: bool = True
    include_search_history: bool = False


class ResetAssessmentDataResponse(CamelModel):
    reset_completed: bool = True
    projects_deleted: int = 0
    scans_deleted: int = 0
    findings_deleted: int = 0
    evidence_deleted: int = 0
    reports_deleted: int = 0
    alerts_deleted: int = 0
    notifications_deleted: int = 0
    schedules_deleted: int = 0
    manual_evidence_deleted: int = 0
    dsar_deleted: int = 0
    applicability_deleted: int = 0
    search_history_deleted: int = 0
    files_removed: int = 0
    warnings: list[str] = Field(default_factory=list)
    message: str = "Assessment data reset completed."


class NotificationResponse(CamelModel):
    id: str
    user_id: Optional[str] = None
    project_id: Optional[str] = None
    scan_id: Optional[str] = None
    alert_id: Optional[str] = None
    notification_type: str
    title: str
    message: str
    severity: str = "Info"
    read: bool = False
    created_at: str
    read_at: Optional[str] = None
    related_url: str = ""


class NotificationListResponse(CamelModel):
    items: list[NotificationResponse]
    total: int
    unread_count: int
