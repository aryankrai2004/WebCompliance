from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ApplicabilityInput:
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
    gdpr_role: str = "Controller"
    gdpr_international_transfers: bool = False


@dataclass
class ApplicabilityEvaluation:
    hipaa_applicable: str  # APPLICABLE | NOT_APPLICABLE | NEEDS_REVIEW
    gdpr_applicable: str  # APPLICABLE | NOT_APPLICABLE | NEEDS_REVIEW
    recommended_framework_mode: str  # hipaa | gdpr | both
    hipaa_rationale: str
    gdpr_rationale: str
    requires_legal_review: bool


def evaluate_applicability(data: ApplicabilityInput) -> ApplicabilityEvaluation:
    """
    Determine regulatory applicability strictly from declared organizational activities.
    Never infers applicability solely from URL or IP address.
    """
    hipaa_triggers: list[str] = []
    if data.hipaa_covered_entity:
        hipaa_triggers.append("Covered Entity (health plan, clearinghouse, or healthcare provider)")
    if data.hipaa_business_associate or data.hipaa_phi_on_behalf:
        hipaa_triggers.append("Business Associate handling PHI on behalf of a covered entity")
    if data.hipaa_handles_ephi:
        hipaa_triggers.append("Creates, receives, maintains, or transmits electronic PHI (ePHI)")

    if hipaa_triggers:
        hipaa_status = "APPLICABLE"
        hipaa_rationale = "HIPAA likely applies based on: " + "; ".join(hipaa_triggers) + "."
    elif data.hipaa_healthcare_activities:
        hipaa_status = "NEEDS_REVIEW"
        hipaa_rationale = (
            "Healthcare-related activities reported without explicit Covered Entity / Business Associate "
            "designation. Legal counsel should verify whether HIPAA or consumer health privacy laws apply."
        )
    else:
        hipaa_status = "NOT_APPLICABLE"
        hipaa_rationale = "No Covered Entity, Business Associate, or ePHI handling indicators declared."

    gdpr_triggers: list[str] = []
    if data.gdpr_eu_establishment:
        gdpr_triggers.append("Establishment in the EU/EEA (GDPR Art. 3(1))")
    if data.gdpr_targets_eu_individuals:
        gdpr_triggers.append("Offering goods or services to individuals in the EU/EEA (GDPR Art. 3(2)(a))")
    if data.gdpr_monitors_eu_behavior:
        gdpr_triggers.append("Monitoring behavior of individuals in the EU/EEA (GDPR Art. 3(2)(b))")

    if gdpr_triggers and data.gdpr_processes_personal_data:
        gdpr_status = "APPLICABLE"
        extras: list[str] = []
        if data.gdpr_special_category_data:
            extras.append("Article 9 special-category/health data safeguards required")
        if data.gdpr_international_transfers:
            extras.append("Chapter V international transfer safeguards required")
        suffix = f" Additional obligations: {'; '.join(extras)}." if extras else ""
        gdpr_rationale = (
            f"GDPR likely applies ({data.gdpr_role}): " + "; ".join(gdpr_triggers) + f".{suffix}"
        )
    elif data.gdpr_processes_personal_data and (data.gdpr_special_category_data or data.gdpr_international_transfers):
        gdpr_status = "NEEDS_REVIEW"
        gdpr_rationale = (
            "Personal/special-category data processing reported without confirmed EU/EEA territorial nexus. "
            "Verify territorial scope under GDPR Art. 3."
        )
    else:
        gdpr_status = "NOT_APPLICABLE"
        gdpr_rationale = "No EU/EEA establishment, targeting, or behavioral monitoring declared."

    hipaa_on = hipaa_status in {"APPLICABLE", "NEEDS_REVIEW"}
    gdpr_on = gdpr_status in {"APPLICABLE", "NEEDS_REVIEW"}
    if hipaa_on and gdpr_on:
        mode = "both"
    elif hipaa_on:
        mode = "hipaa"
    elif gdpr_on:
        mode = "gdpr"
    else:
        mode = "both"

    return ApplicabilityEvaluation(
        hipaa_applicable=hipaa_status,
        gdpr_applicable=gdpr_status,
        recommended_framework_mode=mode,
        hipaa_rationale=hipaa_rationale,
        gdpr_rationale=gdpr_rationale,
        requires_legal_review=True,
    )
