from __future__ import annotations

from app.compliance.control_registry import CheckOutcome, RegisteredControl
from app.scanner.orchestrator import ScanCrawlContext


def _manual_gdpr_outcome(
    control_id: str,
    target_url: str,
    summary: str,
    remediation: str,
    expected: str,
) -> CheckOutcome:
    return CheckOutcome(
        control_id=control_id,
        status="MANUAL_REVIEW",
        confidence="Low",
        affected_url=target_url,
        methodology="Manual Organizational & Legal Governance Review",
        expected_result=expected,
        actual_result="Awaiting uploaded GDPR governance evidence and reviewer approval.",
        evidence_summary=summary,
        remediation=remediation,
        manual_verification_required=True,
    )


def _check_privacy_policy(ctx: ScanCrawlContext) -> CheckOutcome:
    policy_links = [link for d in ctx.discoveries for link in d.privacy_policy_links]
    if not policy_links:
        return CheckOutcome(
            control_id="GDPR-CHK-001",
            status="FAIL",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="HTML Privacy Notice Link Discovery",
            expected_result="Accessible Privacy Policy link published across site pages.",
            actual_result="No Privacy Policy link detected.",
            evidence_summary="No accessible Privacy Policy link detected across crawled pages.",
            remediation="Publish a clearly labeled Privacy Policy link in the site footer and data collection forms.",
            manual_verification_required=True,
        )
    return CheckOutcome(
        control_id="GDPR-CHK-001",
        status="PASS",
        confidence="High",
        affected_url=policy_links[0],
        methodology="HTML Privacy Notice Link Discovery",
        expected_result="Accessible Privacy Policy link published.",
        actual_result=f"Detected {len(set(policy_links))} privacy notice link(s).",
        evidence_summary=f"Detected {len(set(policy_links))} privacy notice link(s), e.g. {policy_links[0]}. Content completeness requires legal review.",
        remediation="Periodically review privacy policy completeness under Articles 12–14.",
        manual_verification_required=True,
    )


def _check_cookie_banner_and_consent(ctx: ScanCrawlContext) -> CheckOutcome:
    banner_html = any(d.cookie_banner_detected for d in ctx.discoveries)
    reject_html = any(d.cookie_reject_option_detected for d in ctx.discoveries)
    browser = ctx.browser_result
    banner_browser = bool(browser and browser.cookie_banner_visible)
    reject_browser = bool(browser and browser.reject_button_visible)

    has_banner = banner_html or banner_browser
    has_reject = reject_html or reject_browser

    if not has_banner:
        has_cookies = bool(
            any(p.cookies for p in ctx.http_pages)
            or (browser and browser.pre_consent_cookies)
            or any(d.external_domains for d in ctx.discoveries)
        )
        if has_cookies:
            return CheckOutcome(
                control_id="GDPR-CHK-002",
                status="FAIL",
                confidence="Medium",
                affected_url=ctx.target_url,
                methodology="Playwright & DOM Consent Banner Inspection",
                expected_result="Consent banner with equal Reject All and Accept All controls when non-essential cookies/scripts exist.",
                actual_result="Cookies or external trackers observed without detectable consent banner.",
                evidence_summary="Cookies or external resources observed without a detectable cookie consent banner.",
                remediation="Implement a Consent Management Platform (CMP) blocking non-essential cookies until affirmative opt-in.",
                manual_verification_required=True,
            )
        return CheckOutcome(
            control_id="GDPR-CHK-002",
            status="MANUAL_REVIEW",
            confidence="Low",
            affected_url=ctx.target_url,
            methodology="Playwright & DOM Consent Banner Inspection",
            expected_result="Consent banner present if non-essential storage/cookies are used.",
            actual_result="No cookie banner or cookies detected in passive crawl.",
            evidence_summary="No cookie banner or cookies detected in passive crawl; verify dynamically rendered consent flows.",
            remediation="Confirm whether strictly necessary cookies only are used.",
            manual_verification_required=True,
        )

    if not has_reject:
        return CheckOutcome(
            control_id="GDPR-CHK-002",
            status="WARNING",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="Playwright & DOM Consent Banner Inspection",
            expected_result="Equally prominent Reject All control alongside Accept All.",
            actual_result="Cookie banner detected without Reject/Decline button.",
            evidence_summary="Cookie consent interface detected, but an equally prominent Reject/Decline control was not detected automatically.",
            remediation="Provide an explicit 'Reject All' option alongside 'Accept All' on the first consent layer.",
            manual_verification_required=True,
        )

    if browser and browser.executed and browser.post_reject_third_party_domains:
        return CheckOutcome(
            control_id="GDPR-CHK-002",
            status="FAIL",
            confidence="High",
            affected_url=browser.page_url,
            methodology="Playwright Interactive Consent State Machine",
            expected_result="Clicking Reject All blocks optional third-party trackers.",
            actual_result=f"Post-reject requests observed to: {', '.join(browser.post_reject_third_party_domains[:3])}.",
            evidence_summary=f"After clicking Reject All, browser still initiated third-party requests to: {', '.join(browser.post_reject_third_party_domains[:4])}.",
            remediation="Ensure Reject All prevents all non-essential tracker requests and persists across reload.",
            manual_verification_required=True,
        )

    return CheckOutcome(
        control_id="GDPR-CHK-002",
        status="PASS",
        confidence="Medium",
        affected_url=ctx.target_url,
        methodology="Playwright Interactive Consent State Machine",
        expected_result="Consent banner with symmetric Reject/Accept and persistence.",
        actual_result="Consent banner and reject controls verified.",
        evidence_summary="Cookie consent interface and reject/decline indicators detected.",
        remediation="Verify consent withdrawal remains accessible on every page.",
        manual_verification_required=True,
    )


def _check_pre_consent_cookies_and_trackers(ctx: ScanCrawlContext) -> CheckOutcome:
    browser = ctx.browser_result
    ext_domains = sorted({dom for d in ctx.discoveries for dom in d.external_domains})

    if browser and browser.executed:
        pre_cookies = browser.pre_consent_cookies
        third_party_reqs = browser.third_party_request_domains
        storage_keys = [*browser.local_storage_keys, *browser.session_storage_keys]
        if pre_cookies and third_party_reqs:
            return CheckOutcome(
                control_id="GDPR-CHK-003",
                status="FAIL",
                confidence="High",
                affected_url=browser.page_url,
                methodology="Playwright Pre-Consent Cookie, Storage & Network Capture",
                expected_result="Zero non-essential cookies/trackers prior to affirmative consent.",
                actual_result=f"{len(pre_cookies)} pre-consent cookies, {len(third_party_reqs)} third-party domains, {len(storage_keys)} storage keys.",
                evidence_summary=(
                    f"Before any consent interaction, browser set {len(pre_cookies)} cookie(s), {len(storage_keys)} storage key(s), and "
                    f"observed requests to {len(third_party_reqs)} third-party domain(s): {', '.join(third_party_reqs[:4])}."
                ),
                remediation="Gate analytics/marketing tags and non-essential cookies/storage behind affirmative consent.",
                manual_verification_required=True,
            )
        if pre_cookies or storage_keys:
            return CheckOutcome(
                control_id="GDPR-CHK-003",
                status="WARNING",
                confidence="Medium",
                affected_url=browser.page_url,
                methodology="Playwright Pre-Consent Cookie, Storage & Network Capture",
                expected_result="Only strictly necessary cookies/storage before consent.",
                actual_result=f"{len(pre_cookies)} cookies, {len(storage_keys)} browser storage keys.",
                evidence_summary=f"Observed {len(pre_cookies)} cookie(s) and {len(storage_keys)} localStorage/sessionStorage key(s) before consent. Verify whether strictly necessary.",
                remediation="Classify cookies and storage keys; block non-essential items prior to opt-in.",
                manual_verification_required=True,
            )
        return CheckOutcome(
            control_id="GDPR-CHK-003",
            status="PASS",
            confidence="High",
            affected_url=browser.page_url,
            methodology="Playwright Pre-Consent Cookie, Storage & Network Capture",
            expected_result="Zero non-essential pre-consent cookies or trackers.",
            actual_result="Zero pre-consent cookies or storage keys observed.",
            evidence_summary="Zero cookies or browser storage keys set prior to consent during Playwright inspection.",
            remediation="Maintain pre-consent script blocking.",
            manual_verification_required=False,
        )

    if ext_domains:
        return CheckOutcome(
            control_id="GDPR-CHK-003",
            status="WARNING",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="Static HTML External Script Inspection",
            expected_result="External scripts gated behind consent.",
            actual_result=f"{len(ext_domains)} external domain(s) referenced.",
            evidence_summary=f"Browser inspection skipped/unavailable; static HTML references {len(ext_domains)} external domain(s): {', '.join(ext_domains[:4])}.",
            remediation="Verify external scripts and trackers are blocked until user consent.",
            manual_verification_required=True,
        )

    return CheckOutcome(
        control_id="GDPR-CHK-003",
        status="PASS",
        confidence="Medium",
        affected_url=ctx.target_url,
        methodology="Playwright & Static Tracker Inspection",
        expected_result="No unauthorized pre-consent trackers.",
        actual_result="No external script domains or pre-consent cookies observed.",
        evidence_summary="No external script domains or pre-consent cookies observed.",
        remediation="No action required.",
        manual_verification_required=False,
    )


def _check_data_collection_and_minimization(ctx: ScanCrawlContext) -> CheckOutcome:
    personal_forms = [
        f
        for d in ctx.discoveries
        for f in d.forms
        if f.personal_data_fields or f.is_contact_form or f.is_registration_form
    ]
    if not personal_forms:
        return CheckOutcome(
            control_id="GDPR-CHK-004",
            status="PASS",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="HTML Form Minimization Heuristic",
            expected_result="Personal data forms collect only necessary fields.",
            actual_result="No personal data collection forms observed.",
            evidence_summary="No personal data collection forms observed during bounded crawl.",
            remediation="Apply data minimization to any newly added forms.",
            manual_verification_required=False,
        )

    excessive = [
        f
        for f in personal_forms
        if len(f.personal_data_fields) >= 5 or (f.is_contact_form and len(f.input_names) >= 6)
    ]
    if excessive:
        sample = excessive[0]
        return CheckOutcome(
            control_id="GDPR-CHK-004",
            status="WARNING",
            confidence="Medium",
            affected_url=sample.page_url,
            methodology="HTML Form Minimization Heuristic",
            expected_result="Minimal required fields with privacy notice.",
            actual_result=f"Form collects {len(sample.input_names)} fields ({', '.join(sample.personal_data_fields[:5])}).",
            evidence_summary=f"Form collects {len(sample.input_names)} input fields including personal fields ({', '.join(sample.personal_data_fields[:5])}). Review data minimization.",
            remediation="Remove non-essential fields and display a concise collection notice near the form.",
            manual_verification_required=True,
        )

    return CheckOutcome(
        control_id="GDPR-CHK-004",
        status="MANUAL_REVIEW",
        confidence="Medium",
        affected_url=personal_forms[0].page_url,
        methodology="HTML Form Minimization Heuristic",
        expected_result="Each collected field justified by processing purpose.",
        actual_result=f"Detected {len(personal_forms)} personal data form(s).",
        evidence_summary=f"Detected {len(personal_forms)} personal data form(s). Verify purpose limitation and just-in-time privacy notices.",
        remediation="Confirm each collected field is strictly necessary for the stated purpose.",
        manual_verification_required=True,
    )


def _check_data_subject_rights(ctx: ScanCrawlContext) -> CheckOutcome:
    signals: dict[str, bool] = {}
    for d in ctx.discoveries:
        for k, v in d.gdpr_disclosure_signals.items():
            signals[k] = signals.get(k, False) or v

    rights_keys = ("access_rectification", "erasure_objection", "portability", "withdraw_consent")
    present = [k for k in rights_keys if signals.get(k)]
    missing = [k for k in rights_keys if not signals.get(k)]

    if len(present) == len(rights_keys):
        return CheckOutcome(
            control_id="GDPR-CHK-005",
            status="PASS",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="Privacy Notice & DSAR Disclosure Scan",
            expected_result="Disclosures cover Art. 15–22 rights and consent withdrawal.",
            actual_result="Core rights keywords observed.",
            evidence_summary="Detected disclosures referencing access/rectification, erasure/objection, portability, and consent withdrawal.",
            remediation="Verify DSAR workflow responsiveness and Art. 18/22 disclosures manually.",
            manual_verification_required=True,
        )
    if present:
        return CheckOutcome(
            control_id="GDPR-CHK-005",
            status="WARNING",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="Privacy Notice & DSAR Disclosure Scan",
            expected_result="Complete Art. 15–22 disclosures.",
            actual_result=f"Partial disclosures ({', '.join(present)}); missing ({', '.join(missing)}).",
            evidence_summary=f"Partial data subject rights disclosures found ({', '.join(present)}); missing indicators for: {', '.join(missing)}.",
            remediation="Document all GDPR Articles 15–22 rights and consent withdrawal mechanisms in the privacy notice.",
            manual_verification_required=True,
        )
    return CheckOutcome(
        control_id="GDPR-CHK-005",
        status="MANUAL_REVIEW",
        confidence="Low",
        affected_url=ctx.target_url,
        methodology="Privacy Notice & DSAR Disclosure Scan",
        expected_result="Accessible data subject rights disclosures.",
        actual_result="Rights disclosures not confirmed in crawled HTML.",
        evidence_summary="Could not confirm data subject rights disclosures in crawled pages (privacy notice may be external or PDF).",
        remediation="Verify accessibility of data subject rights and DSAR contact instructions.",
        manual_verification_required=True,
    )


def _check_legal_basis_retention_dpo(ctx: ScanCrawlContext) -> CheckOutcome:
    signals: dict[str, bool] = {}
    for d in ctx.discoveries:
        for k, v in d.gdpr_disclosure_signals.items():
            signals[k] = signals.get(k, False) or v

    keys = ("legal_basis", "retention", "dpo_contact", "policy_updated")
    found = [k for k in keys if signals.get(k)]
    if len(found) >= 3:
        return CheckOutcome(
            control_id="GDPR-CHK-006",
            status="PASS",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="GDPR Transparency Notice Indicator Scan",
            expected_result="Lawful basis, retention periods, DPO contact, and effective date disclosed.",
            actual_result=f"Found indicators: {', '.join(found)}.",
            evidence_summary=f"Detected transparency indicators for: {', '.join(found)}. Legal validity requires human review.",
            remediation="Verify stated retention schedules match backend deletion practices.",
            manual_verification_required=True,
        )
    return CheckOutcome(
        control_id="GDPR-CHK-006",
        status="MANUAL_REVIEW",
        confidence="Low",
        affected_url=ctx.target_url,
        methodology="GDPR Transparency Notice Indicator Scan",
        expected_result="Lawful basis, retention, and DPO contact disclosed.",
        actual_result=f"Found: {', '.join(found) or 'none'}.",
        evidence_summary=f"Detected indicators for [{', '.join(found) or 'none'}]; legal basis, retention periods, and DPO contact require legal/manual verification.",
        remediation="Confirm controller identity, DPO contact, lawful basis (Art. 6), and retention disclosures.",
        manual_verification_required=True,
    )


def _check_international_transfers(ctx: ScanCrawlContext) -> CheckOutcome:
    ext_domains = sorted({dom for d in ctx.discoveries for dom in d.external_domains})
    if ctx.browser_result and ctx.browser_result.third_party_request_domains:
        ext_domains = sorted(set(ext_domains) | set(ctx.browser_result.third_party_request_domains))

    transfer_disclosed = any(
        d.gdpr_disclosure_signals.get("international_transfer", False) for d in ctx.discoveries
    )

    if ext_domains and not transfer_disclosed:
        return CheckOutcome(
            control_id="GDPR-CHK-007",
            status="WARNING",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="External Domain & Transfer Safeguard Correlation",
            expected_result="Third-party jurisdictions verified and transfer safeguards (adequacy/SCCs) documented.",
            actual_result=f"{len(ext_domains)} external domain(s) without detected transfer disclosure.",
            evidence_summary=(
                f"Observed {len(ext_domains)} third-party domain(s) ({', '.join(ext_domains[:4])}) without detectable "
                "international transfer disclosure. External domain presence alone does not establish an unlawful transfer; verify vendor jurisdiction and SCCs."
            ),
            remediation="Audit third-party processor jurisdictions and document transfer safeguards (Art. 44–49, SCCs) in the privacy notice.",
            manual_verification_required=True,
        )
    if ext_domains:
        return CheckOutcome(
            control_id="GDPR-CHK-007",
            status="MANUAL_REVIEW",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="External Domain & Transfer Safeguard Correlation",
            expected_result="Valid Art. 28 DPAs and Chapter V transfer safeguards verified.",
            actual_result=f"{len(ext_domains)} external domain(s) with transfer disclosures present.",
            evidence_summary=f"Third-party domains observed ({', '.join(ext_domains[:4])}) alongside transfer keywords; verify vendor jurisdiction, DPA, and SCCs.",
            remediation="Confirm executed DPAs and adequacy/SCC documentation for each vendor.",
            manual_verification_required=True,
        )
    return CheckOutcome(
        control_id="GDPR-CHK-007",
        status="PASS",
        confidence="Medium",
        affected_url=ctx.target_url,
        methodology="External Domain & Transfer Safeguard Correlation",
        expected_result="No unverified third-party cross-border transfers.",
        actual_result="No third-party resource domains observed.",
        evidence_summary="No third-party resource domains observed during scan.",
        remediation="No action required.",
        manual_verification_required=False,
    )


def _check_security_of_processing(ctx: ScanCrawlContext) -> CheckOutcome:
    non_https = [p.final_url for p in ctx.http_pages if p.status_code > 0 and not p.is_https]
    if non_https:
        return CheckOutcome(
            control_id="GDPR-CHK-008",
            status="FAIL",
            confidence="High",
            affected_url=non_https[0],
            methodology="HTTPS Transport Encryption Check",
            expected_result="All personal data endpoints served over HTTPS.",
            actual_result=f"Unencrypted HTTP endpoint: {non_https[0]}.",
            evidence_summary=f"Unencrypted HTTP endpoint detected ({non_https[0]}) while processing web traffic.",
            remediation="Enforce HTTPS encryption in transit for all public and form endpoints.",
            manual_verification_required=False,
        )
    return CheckOutcome(
        control_id="GDPR-CHK-008",
        status="PASS",
        confidence="High",
        affected_url=ctx.target_url,
        methodology="HTTPS Transport Encryption Check",
        expected_result="All inspected endpoints use HTTPS.",
        actual_result="All endpoints use HTTPS.",
        evidence_summary="All inspected web endpoints use HTTPS transport encryption.",
        remediation="Ensure backend encryption at rest, pseudonymisation, and access controls are verified internally.",
        manual_verification_required=False,
    )


def _manual_gdpr(ctrl_id: str, summary: str, remediation: str, expected: str):
    return lambda ctx: _manual_gdpr_outcome(ctrl_id, ctx.target_url, summary, remediation, expected)


GDPR_CONTROLS: list[RegisteredControl] = [
    # --- Core Automated & Hybrid Website Controls ---
    RegisteredControl(
        id="GDPR-CHK-001",
        framework="GDPR",
        category="Transparency & Notices — Art. 12–14",
        safeguard_type="Transparency",
        title="Privacy Policy Availability & Accessibility",
        description="Verifies that a clearly labeled privacy policy link is accessible from crawled pages.",
        reference="GDPR Art. 12, 13, 14",
        specification_type="Required",
        applicability_conditions="Applies whenever personal data is collected directly or indirectly.",
        default_severity="High",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="Accessible privacy notice link present across site pages.",
        evidence_requirements="Discovered privacy notice URLs and legal completeness review.",
        remediation_guidance="Provide an accessible Privacy Policy link on every page.",
        reviewer_requirements="Legal review of Art. 13/14 required items.",
        manual_review_required=True,
        evaluator=_check_privacy_policy,
    ),
    RegisteredControl(
        id="GDPR-CHK-002",
        framework="GDPR",
        category="Principles & Consent — Art. 7",
        safeguard_type="Consent",
        title="Cookie Banner, Reject/Accept Symmetry & Withdrawal",
        description="Tests cookie consent interface behavior, Reject All blocking, and consent persistence.",
        reference="GDPR Art. 7 & ePrivacy Art. 5(3)",
        specification_type="Required",
        applicability_conditions="Applies when non-essential cookies or browser storage are used.",
        default_severity="High",
        assessment_method="HYBRID",
        automation_level="SEMI_AUTOMATED",
        expected_result="Equally prominent Reject All / Accept All and effective tracker blocking on Reject.",
        evidence_requirements="Playwright consent state-machine results and banner DOM observations.",
        remediation_guidance="Provide symmetric Reject All and Accept All controls and honor rejection.",
        reviewer_requirements="Verify legal classification of necessary vs optional cookies.",
        manual_review_required=True,
        evaluator=_check_cookie_banner_and_consent,
    ),
    RegisteredControl(
        id="GDPR-CHK-003",
        framework="GDPR",
        category="Principles & Consent — Art. 7",
        safeguard_type="Trackers",
        title="Pre-Consent Cookies, Browser Storage & Trackers",
        description="Inspects cookies, localStorage, sessionStorage, and third-party requests triggered before consent.",
        reference="GDPR Art. 7 / ePrivacy Art. 5(3)",
        specification_type="Required",
        applicability_conditions="Applies on initial page load prior to user consent.",
        default_severity="Critical",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="Zero non-essential cookies, storage keys, or third-party tracking requests before consent.",
        evidence_requirements="Playwright pre-consent cookies, storage keys, and network domains.",
        remediation_guidance="Block non-essential analytics and advertising scripts until opt-in consent.",
        reviewer_requirements="Confirm strictly necessary exemptions.",
        manual_review_required=True,
        evaluator=_check_pre_consent_cookies_and_trackers,
    ),
    RegisteredControl(
        id="GDPR-CHK-004",
        framework="GDPR",
        category="Principles & Privacy by Design — Art. 5, 25",
        safeguard_type="Minimization",
        title="Personal Data Forms, Minimization & Privacy by Default",
        description="Identifies forms collecting personal data and flags potential over-collection.",
        reference="GDPR Art. 5(1)(c), Art. 25",
        specification_type="Required",
        applicability_conditions="Applies to all forms collecting personal data.",
        default_severity="Medium",
        assessment_method="HYBRID",
        automation_level="SEMI_AUTOMATED",
        expected_result="Only strictly necessary fields collected with privacy-friendly defaults.",
        evidence_requirements="Form URLs and collected input field names.",
        remediation_guidance="Collect only fields strictly necessary for the stated purpose.",
        reviewer_requirements="Verify purpose-to-field justification.",
        manual_review_required=True,
        evaluator=_check_data_collection_and_minimization,
    ),
    RegisteredControl(
        id="GDPR-CHK-005",
        framework="GDPR",
        category="Data Subject Rights — Art. 15–22",
        safeguard_type="Rights",
        title="Data Subject Rights & Withdrawal Disclosures",
        description="Checks for disclosures covering access, rectification, erasure, restriction, portability, objection, and automated decisions.",
        reference="GDPR Art. 7(3), Art. 15–22",
        specification_type="Required",
        applicability_conditions="Applies to all data controllers under GDPR.",
        default_severity="Medium",
        assessment_method="HYBRID",
        automation_level="SEMI_AUTOMATED",
        expected_result="Clear disclosures and accessible workflows for Art. 15–22 rights.",
        evidence_requirements="Detected disclosure keywords and DSAR test tracking records.",
        remediation_guidance="Document all GDPR Articles 15–22 rights and DSAR request mechanisms.",
        reviewer_requirements="Verify operational DSAR fulfillment within 30 days.",
        manual_review_required=True,
        evaluator=_check_data_subject_rights,
    ),
    RegisteredControl(
        id="GDPR-CHK-006",
        framework="GDPR",
        category="Transparency & Lawfulness — Art. 5, 6, 13",
        safeguard_type="Governance",
        title="Lawful Basis, Storage Limitation & DPO Contact Disclosures",
        description="Inspects disclosures for lawful basis, retention periods, DPO contact, and policy update dates.",
        reference="GDPR Art. 5(1)(e), Art. 6, Art. 13(1)(b), Art. 13(2)(a)",
        specification_type="Required",
        applicability_conditions="Applies to all GDPR processing notices.",
        default_severity="Medium",
        assessment_method="HYBRID",
        automation_level="SEMI_AUTOMATED",
        expected_result="Lawful basis, retention criteria, and privacy/DPO contact published.",
        evidence_requirements="Extracted notice indicators and legal review confirmation.",
        remediation_guidance="State lawful basis, retention durations, and privacy contact details.",
        reviewer_requirements="Legal review of lawful bases and retention schedule.",
        manual_review_required=True,
        evaluator=_check_legal_basis_retention_dpo,
    ),
    RegisteredControl(
        id="GDPR-CHK-007",
        framework="GDPR",
        category="International Transfers — Art. 44–49",
        safeguard_type="Transfers",
        title="Third-Party Processors & International Transfer Safeguards",
        description="Correlates third-party domains with international transfer disclosures; requires jurisdiction & SCC evidence.",
        reference="GDPR Art. 28, Art. 44–49",
        specification_type="Required",
        applicability_conditions="Applies when third-party vendors or cross-border transfers exist.",
        default_severity="Medium",
        assessment_method="HYBRID",
        automation_level="SEMI_AUTOMATED",
        expected_result="Every third-party vendor mapped with jurisdiction, DPA, and Chapter V safeguard.",
        evidence_requirements="Observed third-party domains, vendor jurisdiction, and SCC/adequacy evidence.",
        remediation_guidance="Document third-party processors, jurisdictions, and SCC/adequacy mechanisms.",
        reviewer_requirements="Legal verification of vendor jurisdictions and SCCs.",
        manual_review_required=True,
        evaluator=_check_international_transfers,
    ),
    RegisteredControl(
        id="GDPR-CHK-008",
        framework="GDPR",
        category="Accountability & Security — Art. 32",
        safeguard_type="Security",
        title="Security of Processing — Encryption in Transit",
        description="Verifies all personal data pages and forms use HTTPS transport encryption.",
        reference="GDPR Art. 32(1)(a)",
        specification_type="Required",
        applicability_conditions="Applies to all websites processing personal data.",
        default_severity="High",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="All site pages and forms served over HTTPS.",
        evidence_requirements="HTTPS scheme check across crawled pages.",
        remediation_guidance="Serve all site pages and forms exclusively over HTTPS.",
        reviewer_requirements="Verify backend encryption at rest and pseudonymisation separately.",
        manual_review_required=False,
        evaluator=_check_security_of_processing,
    ),

    # --- Granular Principles, Special Categories & Governance Controls ---
    RegisteredControl(
        id="GDPR-CHK-009",
        framework="GDPR",
        category="Principles & Lawful Processing — Art. 5, 6",
        safeguard_type="Principles",
        title="Lawfulness, Fairness, Purpose Limitation & Accuracy (Art. 5 & 6)",
        description="Documents lawful basis per processing activity (Consent, Contract, Legal Obligation, Vital, Public, Legitimate Interest) and accuracy procedures.",
        reference="GDPR Art. 5(1)(a)-(d), Art. 6",
        specification_type="Required",
        applicability_conditions="Required for all personal data processing.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Each processing purpose mapped to a valid Art. 6 lawful basis and accuracy process.",
        evidence_requirements="Lawful basis register / RoPA extract and Legitimate Interest Assessments.",
        remediation_guidance="Upload lawful basis mapping and LIA documentation under Manual Evidence.",
        reviewer_requirements="Privacy / Legal reviewer approval.",
        manual_review_required=True,
        evaluator=_manual_gdpr(
            "GDPR-CHK-009",
            "Per-purpose Art. 6 lawful basis mapping, fairness, and accuracy controls require manual review.",
            "Upload lawful basis register and purpose documentation.",
            "All processing activities mapped to valid Art. 6 lawful basis.",
        ),
    ),
    RegisteredControl(
        id="GDPR-CHK-010",
        framework="GDPR",
        category="Special Category & Children's Data — Art. 8, 9, 10",
        safeguard_type="Special Category",
        title="Special Category Health/Biometric/Genetic Data (Art. 9), Art. 8 & Art. 10",
        description="Verifies explicit Art. 9(2) exceptions for health/biometric/genetic data, plus Art. 8 children's consent and Art. 10 criminal data controls where applicable.",
        reference="GDPR Art. 8, Art. 9, Art. 10",
        specification_type="Required",
        applicability_conditions="Applies whenever health, biometric, genetic, children's, or criminal data is processed.",
        default_severity="Critical",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Explicit Art. 9(2) condition documented for health/special-category data.",
        evidence_requirements="Art. 9 lawful condition record and explicit consent / healthcare basis evidence.",
        remediation_guidance="Document applicable Art. 9(2) condition and age-verification controls if applicable.",
        reviewer_requirements="DPO / Legal approval required.",
        manual_review_required=True,
        evaluator=_manual_gdpr(
            "GDPR-CHK-010",
            "Special-category health/biometric/genetic data (Art. 9) and children's consent (Art. 8) require legal & manual review.",
            "Upload Art. 9 processing condition documentation.",
            "Art. 9 special-category conditions verified.",
        ),
    ),
    RegisteredControl(
        id="GDPR-CHK-011",
        framework="GDPR",
        category="Data Subject Rights — Art. 15–17",
        safeguard_type="Rights",
        title="Right of Access, Data Portability & Rectification Workflows",
        description="Verifies operational and synthetic workflows for DSAR access (Art. 15), rectification (Art. 16), and machine-readable export (Art. 20).",
        reference="GDPR Art. 15, Art. 16, Art. 20",
        specification_type="Required",
        applicability_conditions="Required for controllers.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Operational DSAR access, rectification, and structured export workflows.",
        evidence_requirements="DSAR test records, export sample, and SOP.",
        remediation_guidance="Log synthetic/operational DSAR access, rectification, and export tests in Privacy Rights tracker.",
        reviewer_requirements="Privacy reviewer approval.",
        manual_review_required=True,
        evaluator=_manual_gdpr(
            "GDPR-CHK-011",
            "Access, rectification, and portability workflows require functional DSAR testing or operational evidence.",
            "Record DSAR tests and upload DSAR handling SOP.",
            "Access, rectification, and portability verified within 30-day SLA.",
        ),
    ),
    RegisteredControl(
        id="GDPR-CHK-012",
        framework="GDPR",
        category="Data Subject Rights — Art. 17–22",
        safeguard_type="Rights",
        title="Erasure, Restriction, Notification, Objection & Automated Decisions",
        description="Verifies erasure (Art. 17) accounting for lawful retention exceptions, restriction (Art. 18), notification (Art. 19), objection (Art. 21), and Art. 22 automated decision-making safeguards.",
        reference="GDPR Art. 17, Art. 18, Art. 19, Art. 21, Art. 22",
        specification_type="Required",
        applicability_conditions="Required for controllers; Art. 22 applies when solely automated decisions occur.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Documented erasure/restriction/objection workflows accounting for legal retention exceptions.",
        evidence_requirements="Erasure & retention exception SOP and Art. 22 safeguard review.",
        remediation_guidance="Upload erasure/restriction SOP and track requests in DSAR tracker.",
        reviewer_requirements="DPO / Legal approval.",
        manual_review_required=True,
        evaluator=_manual_gdpr(
            "GDPR-CHK-012",
            "Erasure, restriction, notification, objection, and automated decision-making safeguards require manual review.",
            "Upload DSAR erasure/exception policy and Art. 22 assessment.",
            "Art. 17–22 rights workflows and lawful retention exceptions verified.",
        ),
    ),
    RegisteredControl(
        id="GDPR-CHK-013",
        framework="GDPR",
        category="Accountability & Governance — Art. 24–26",
        safeguard_type="Governance",
        title="Controller Accountability, Privacy by Design & Joint Controllers",
        description="Verifies controller responsibility documentation, pseudonymisation/privacy-by-design architecture, and Art. 26 joint controller arrangements.",
        reference="GDPR Art. 24, Art. 25, Art. 26",
        specification_type="Required",
        applicability_conditions="Applies to controllers and joint controllers.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Documented technical & organizational measures, pseudonymisation, and joint controller agreements.",
        evidence_requirements="Privacy architecture doc and joint-controller arrangement (if applicable).",
        remediation_guidance="Upload privacy-by-design architecture and controller accountability records.",
        reviewer_requirements="Privacy Lead approval.",
        manual_review_required=True,
        evaluator=_manual_gdpr(
            "GDPR-CHK-013",
            "Controller accountability, pseudonymisation, and joint controller arrangements require manual evidence.",
            "Upload privacy-by-design documentation.",
            "Art. 24–26 accountability measures verified.",
        ),
    ),
    RegisteredControl(
        id="GDPR-CHK-014",
        framework="GDPR",
        category="Accountability & Governance — Art. 28–30",
        safeguard_type="Governance",
        title="Processor Agreements (DPAs), Authority & Records of Processing (RoPA)",
        description="Verifies executed Art. 28 Data Processing Agreements, Art. 29 authority controls, and Art. 30 Records of Processing Activities.",
        reference="GDPR Art. 28, Art. 29, Art. 30",
        specification_type="Required",
        applicability_conditions="Required when engaging processors and for Art. 30 record-keeping.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Up-to-date RoPA and executed Art. 28 DPAs with all processors.",
        evidence_requirements="RoPA export and executed DPA inventory.",
        remediation_guidance="Upload RoPA and processor DPA evidence under Manual Evidence.",
        reviewer_requirements="DPO / Legal approval.",
        manual_review_required=True,
        evaluator=_manual_gdpr(
            "GDPR-CHK-014",
            "Processor DPAs (Art. 28) and Records of Processing Activities (Art. 30) require manual document review.",
            "Upload RoPA and signed processor DPAs.",
            "Art. 28 DPAs and Art. 30 RoPA verified.",
        ),
    ),
    RegisteredControl(
        id="GDPR-CHK-015",
        framework="GDPR",
        category="Accountability & Governance — Art. 32–34",
        safeguard_type="Breach & Security",
        title="Storage Limitation, Backend Security & 72-Hour Breach Notification",
        description="Verifies backend encryption/pseudonymisation (Art. 32), storage deletion schedules (Art. 5(1)(e)), and 72-hour supervisory/individual breach notification (Art. 33–34).",
        reference="GDPR Art. 5(1)(e), Art. 32, Art. 33, Art. 34",
        specification_type="Required",
        applicability_conditions="Required for all controllers.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Documented retention deletion jobs, Art. 32 security measures, and 72h breach response playbook.",
        evidence_requirements="Breach response SOP, retention schedule, and backend security attestation.",
        remediation_guidance="Upload breach notification playbook (<=72h) and retention deletion evidence.",
        reviewer_requirements="Security & DPO approval.",
        manual_review_required=True,
        evaluator=_manual_gdpr(
            "GDPR-CHK-015",
            "Backend Art. 32 security, storage deletion schedules, and 72h breach notification (Art. 33–34) require manual review.",
            "Upload Breach Playbook and Data Retention Schedule.",
            "72h breach notification and storage limitation verified.",
        ),
    ),
    RegisteredControl(
        id="GDPR-CHK-016",
        framework="GDPR",
        category="Accountability & Governance — Art. 35–39",
        safeguard_type="Governance",
        title="DPIA, Prior Consultation & Data Protection Officer (DPO)",
        description="Verifies Data Protection Impact Assessments (Art. 35–36) for high-risk/health processing and DPO appointment/independence/tasks (Art. 37–39).",
        reference="GDPR Art. 35, Art. 36, Art. 37, Art. 38, Art. 39",
        specification_type="Required",
        applicability_conditions="Applies to high-risk or large-scale special category processing.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Completed DPIA for high-risk processing and DPO appointment/charter where required.",
        evidence_requirements="DPIA document and DPO appointment / assessment record.",
        remediation_guidance="Upload DPIA and DPO appointment documentation under Manual Evidence.",
        reviewer_requirements="DPO / Compliance Officer approval.",
        manual_review_required=True,
        evaluator=_manual_gdpr(
            "GDPR-CHK-016",
            "DPIA (Art. 35–36) and DPO governance (Art. 37–39) require manual evidence review.",
            "Upload DPIA and DPO appointment record.",
            "DPIA and DPO requirements verified.",
        ),
    ),
]
