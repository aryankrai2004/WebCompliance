from __future__ import annotations

from app.compliance.control_registry import CheckOutcome, RegisteredControl
from app.privacy.redaction.redactor import redact_text, redact_url
from app.scanner.orchestrator import ScanCrawlContext


def _manual_hipaa_outcome(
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
        methodology="Manual Organizational Evidence & Questionnaire Review",
        expected_result=expected,
        actual_result="Awaiting uploaded organizational evidence and reviewer approval.",
        evidence_summary=summary,
        remediation=remediation,
        manual_verification_required=True,
    )


def _check_https_enforcement(ctx: ScanCrawlContext) -> CheckOutcome:
    if not ctx.http_pages:
        return CheckOutcome(
            control_id="HIPAA-CHK-001",
            status="ERROR",
            confidence="Low",
            affected_url=ctx.target_url,
            methodology="HTTPX Transport & HSTS Inspection",
            expected_result="All pages served over HTTPS with Strict-Transport-Security header.",
            actual_result="No HTTP responses captured.",
            evidence_summary="No HTTP responses were captured during scan.",
            remediation="Verify target reachability and re-run assessment.",
            manual_verification_required=True,
        )

    non_https = [p.final_url for p in ctx.http_pages if p.status_code > 0 and not p.is_https]
    root = ctx.http_pages[0]
    hsts = root.headers.get("strict-transport-security", "")

    if non_https:
        return CheckOutcome(
            control_id="HIPAA-CHK-001",
            status="FAIL",
            confidence="High",
            affected_url=non_https[0],
            methodology="HTTPX Transport & HSTS Inspection",
            expected_result="All pages served over HTTPS with HSTS.",
            actual_result=f"{len(non_https)} endpoint(s) served over HTTP.",
            evidence_summary=f"Observed {len(non_https)} endpoint(s) served over unencrypted HTTP (e.g. {non_https[0]}).",
            remediation="Enforce HTTPS across all routes and configure Strict-Transport-Security with max-age>=31536000.",
            manual_verification_required=False,
            technical_explanation="Unencrypted HTTP permits passive interception of credentials and potential ePHI.",
            impact="Transmission confidentiality and integrity cannot be assured over plaintext HTTP.",
        )

    if ctx.http_redirects_to_https is False:
        return CheckOutcome(
            control_id="HIPAA-CHK-001",
            status="WARNING",
            confidence="High",
            affected_url=root.final_url,
            methodology="HTTPX Transport & HSTS Inspection",
            expected_result="HTTP port 80 redirects cleanly to HTTPS.",
            actual_result="HTTP request did not redirect to HTTPS.",
            evidence_summary="HTTPS is active, but plaintext HTTP probe did not return an HTTPS redirect.",
            remediation="Configure HTTP-to-HTTPS 301 permanent redirect and HSTS.",
            manual_verification_required=False,
        )

    if not hsts:
        return CheckOutcome(
            control_id="HIPAA-CHK-001",
            status="WARNING",
            confidence="High",
            affected_url=root.final_url,
            methodology="HTTPX Transport & HSTS Inspection",
            expected_result="Strict-Transport-Security header present on HTTPS responses.",
            actual_result="HSTS header absent.",
            evidence_summary=f"HTTPS active on {len(ctx.http_pages)} page(s), but Strict-Transport-Security (HSTS) header was absent.",
            remediation="Add Strict-Transport-Security: max-age=31536000; includeSubDomains.",
            manual_verification_required=False,
        )

    return CheckOutcome(
        control_id="HIPAA-CHK-001",
        status="PASS",
        confidence="High",
        affected_url=root.final_url,
        methodology="HTTPX Transport & HSTS Inspection",
        expected_result="HTTPS enforced with HSTS.",
        actual_result="HTTPS and HSTS verified.",
        evidence_summary=f"All {len(ctx.http_pages)} scanned page(s) use HTTPS; HSTS observed: {redact_text(hsts, 120)}.",
        remediation="Maintain HSTS and TLS certificate renewal automation.",
        manual_verification_required=False,
    )


def _check_security_headers(ctx: ScanCrawlContext) -> CheckOutcome:
    if not ctx.http_pages:
        return CheckOutcome(
            control_id="HIPAA-CHK-002",
            status="NOT_TESTED",
            confidence="Low",
            affected_url=ctx.target_url,
            methodology="Multi-Page Security Header Audit",
            expected_result="CSP, XCTO, Referrer-Policy, Permissions-Policy, and framing headers configured.",
            actual_result="No HTTP responses available.",
            evidence_summary="No HTTP responses available to inspect headers.",
            remediation="Ensure target responds over HTTP/HTTPS.",
            manual_verification_required=True,
        )
    root = ctx.http_pages[0]
    missing: list[str] = []
    for hdr in ("content-security-policy", "x-content-type-options", "referrer-policy", "permissions-policy"):
        if hdr not in root.headers:
            missing.append(hdr)
    if "x-frame-options" not in root.headers and "frame-ancestors" not in root.headers.get("content-security-policy", "").lower():
        missing.append("x-frame-options / frame-ancestors")

    sec = ctx.security_summary
    weak_csp = sec.weak_csp_directives if sec else []
    inconsistencies = sec.header_inconsistencies if sec else []

    if len(missing) >= 3:
        return CheckOutcome(
            control_id="HIPAA-CHK-002",
            status="FAIL",
            confidence="High",
            affected_url=root.final_url,
            methodology="Multi-Page Security Header Audit",
            expected_result="Strong defense-in-depth HTTP security headers across pages.",
            actual_result=f"Missing: {', '.join(missing)}.",
            evidence_summary=f"Missing key browser security headers: {', '.join(missing)}.",
            remediation="Configure strong CSP, X-Content-Type-Options: nosniff, Referrer-Policy: no-referrer, Permissions-Policy, and frame-ancestors 'none'.",
            manual_verification_required=False,
        )
    if missing or weak_csp or inconsistencies:
        notes: list[str] = []
        if missing:
            notes.append(f"Missing headers: {', '.join(missing)}")
        if weak_csp:
            notes.append(f"Weak CSP directives: {', '.join(weak_csp[:3])}")
        if inconsistencies:
            notes.extend(inconsistencies[:2])
        return CheckOutcome(
            control_id="HIPAA-CHK-002",
            status="WARNING",
            confidence="High",
            affected_url=root.final_url,
            methodology="Multi-Page Security Header Audit",
            expected_result="Consistent strong security headers across all pages.",
            actual_result="; ".join(notes),
            evidence_summary="; ".join(notes),
            remediation="Harden CSP directives (avoid unsafe-inline/unsafe-eval) and standardize headers across routes.",
            manual_verification_required=False,
        )
    return CheckOutcome(
        control_id="HIPAA-CHK-002",
        status="PASS",
        confidence="High",
        affected_url=root.final_url,
        methodology="Multi-Page Security Header Audit",
        expected_result="Strong defense-in-depth security headers present.",
        actual_result="All audited security headers observed without weak CSP directives.",
        evidence_summary="CSP, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, and framing protections observed.",
        remediation="No action required.",
        manual_verification_required=False,
    )


def _check_cookie_security(ctx: ScanCrawlContext) -> CheckOutcome:
    all_cookies = [c for p in ctx.http_pages for c in p.cookies]
    if ctx.synthetic_auth_result and ctx.synthetic_auth_result.session_cookies:
        all_cookies = [*all_cookies, *ctx.synthetic_auth_result.session_cookies]

    if not all_cookies:
        return CheckOutcome(
            control_id="HIPAA-CHK-003",
            status="MANUAL_REVIEW",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="HTTP Set-Cookie & Synthetic Session Inspection",
            expected_result="All session cookies set Secure, HttpOnly, and SameSite=Lax/Strict.",
            actual_result="No Set-Cookie headers observed.",
            evidence_summary="No Set-Cookie headers observed; authenticated session cookies require synthetic-auth or manual verification.",
            remediation="Verify Secure, HttpOnly, and SameSite flags on authenticated session cookies.",
            manual_verification_required=True,
        )

    insecure = [
        c
        for c in all_cookies
        if not c.secure or not c.http_only or c.same_site.lower() in {"unspecified", "none"}
    ]
    if insecure:
        sample = "; ".join(c.raw_flags_redacted for c in insecure[:3])
        return CheckOutcome(
            control_id="HIPAA-CHK-003",
            status="FAIL",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="HTTP Set-Cookie & Synthetic Session Inspection",
            expected_result="Secure, HttpOnly, and SameSite=Lax/Strict on all session cookies.",
            actual_result=f"{len(insecure)} cookie(s) missing Secure, HttpOnly, or strict SameSite.",
            evidence_summary=f"{len(insecure)} cookie(s) missing Secure, HttpOnly, or SameSite=Lax/Strict: {sample}",
            remediation="Set Secure, HttpOnly, and SameSite=Lax/Strict on all session and authentication cookies.",
            manual_verification_required=False,
        )

    return CheckOutcome(
        control_id="HIPAA-CHK-003",
        status="PASS",
        confidence="High",
        affected_url=ctx.target_url,
        methodology="HTTP Set-Cookie & Synthetic Session Inspection",
        expected_result="Secure, HttpOnly, and SameSite attributes enforced.",
        actual_result=f"All {len(all_cookies)} observed cookies properly hardened.",
        evidence_summary=f"All {len(all_cookies)} observed Set-Cookie header(s) include Secure, HttpOnly, and SameSite attributes.",
        remediation="No action required.",
        manual_verification_required=False,
    )


def _check_phi_url_form_exposure(ctx: ScanCrawlContext) -> CheckOutcome:
    risky_forms: list[str] = []
    for disc in ctx.discoveries:
        for form in disc.forms:
            if form.method == "GET" and (form.sensitive_phi_fields or form.is_login_form):
                risky_forms.append(
                    f"{form.page_url} (GET form fields: {', '.join(form.sensitive_phi_fields or form.input_names[:4])})"
                )

    if risky_forms:
        return CheckOutcome(
            control_id="HIPAA-CHK-004",
            status="FAIL",
            confidence="High",
            affected_url=risky_forms[0].split(" ", 1)[0],
            methodology="HTML Form & Query Parameter Exposure Analysis",
            expected_result="Sensitive/PHI forms use POST over HTTPS; zero sensitive parameters in URLs.",
            actual_result=f"Detected {len(risky_forms)} GET form(s) transmitting sensitive fields.",
            evidence_summary=f"Detected {len(risky_forms)} form(s) submitting sensitive or login fields via HTTP GET: {'; '.join(risky_forms[:3])}",
            remediation="Convert sensitive forms to HTTP POST over HTTPS and set Referrer-Policy: no-referrer.",
            manual_verification_required=False,
        )

    phi_forms = [
        f"{f.page_url} ({', '.join(f.sensitive_phi_fields)})"
        for d in ctx.discoveries
        for f in d.forms
        if f.sensitive_phi_fields
    ]
    if phi_forms:
        return CheckOutcome(
            control_id="HIPAA-CHK-004",
            status="WARNING",
            confidence="Medium",
            affected_url=phi_forms[0].split(" ", 1)[0],
            methodology="HTML Form & Query Parameter Exposure Analysis",
            expected_result="Protected ePHI intake forms backed by encryption & BAA.",
            actual_result=f"Observed {len(phi_forms)} POST intake form(s) collecting potential health fields.",
            evidence_summary=f"Observed {len(phi_forms)} POST form(s) collecting potential health/identity fields: {'; '.join(phi_forms[:3])}. Verify server-side encryption and BAA.",
            remediation="Confirm end-to-end TLS, server-side encryption at rest, and authorized data handling.",
            manual_verification_required=True,
        )

    return CheckOutcome(
        control_id="HIPAA-CHK-004",
        status="PASS",
        confidence="Medium",
        affected_url=ctx.target_url,
        methodology="HTML Form & Query Parameter Exposure Analysis",
        expected_result="No GET-method sensitive/PHI form submissions.",
        actual_result="No GET-method sensitive/PHI forms observed.",
        evidence_summary="No GET-method sensitive/PHI form submissions detected in crawled pages.",
        remediation="Continue avoiding sensitive parameters in URLs.",
        manual_verification_required=False,
    )


def _check_auth_and_session_indicators(ctx: ScanCrawlContext) -> CheckOutcome:
    auth_res = ctx.synthetic_auth_result
    if auth_res and auth_res.executed:
        if auth_res.error:
            return CheckOutcome(
                control_id="HIPAA-CHK-005",
                status="WARNING",
                confidence="Medium",
                affected_url=ctx.target_url,
                methodology="Ephemeral Synthetic Authentication Workflow",
                expected_result="Synthetic login succeeds, rotates session, and invalidates on logout.",
                actual_result=f"Synthetic auth error: {auth_res.error}",
                evidence_summary=f"Synthetic authentication workflow encountered error: {auth_res.error}",
                remediation="Verify synthetic login endpoint URL and credentials, and review MFA/idle timeout manually.",
                manual_verification_required=True,
            )
        issues: list[str] = []
        if auth_res.session_rotated_on_login is False:
            issues.append("Session token did not rotate on login")
        if auth_res.logout_invalidated_session is False:
            issues.append("Protected profile remained accessible after logout")
        if auth_res.cross_account_isolation_passed is False:
            issues.append("Cross-account resource was accessible (potential IDOR/BOLA)")

        if issues:
            return CheckOutcome(
                control_id="HIPAA-CHK-005",
                status="FAIL",
                confidence="High",
                affected_url=ctx.target_url,
                methodology="Ephemeral Synthetic Authentication Workflow",
                expected_result="Session rotation on login, logout invalidation, and strict cross-account isolation.",
                actual_result="; ".join(issues),
                evidence_summary="; ".join(issues) + ". " + " ".join(auth_res.notes),
                remediation="Rotate session IDs on login, revoke server sessions on logout, and enforce object-level authorization.",
                manual_verification_required=True,
            )
        return CheckOutcome(
            control_id="HIPAA-CHK-005",
            status="PASS" if auth_res.login_succeeded else "MANUAL_REVIEW",
            confidence="High" if auth_res.login_succeeded else "Medium",
            affected_url=ctx.target_url,
            methodology="Ephemeral Synthetic Authentication Workflow",
            expected_result="Synthetic login, rotation, logout invalidation, and isolation verified.",
            actual_result=" ".join(auth_res.notes) or "Synthetic auth checks passed.",
            evidence_summary=" ".join(auth_res.notes) or "Synthetic authentication executed without session/isolation failures.",
            remediation="Also verify server-side idle logoff timeout and MFA policy manually.",
            manual_verification_required=True,
        )

    login_forms = [f for d in ctx.discoveries for f in d.forms if f.is_login_form]
    if not login_forms:
        return CheckOutcome(
            control_id="HIPAA-CHK-005",
            status="MANUAL_REVIEW",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="Static Login Detection",
            expected_result="HTTPS login with MFA, unique IDs, and automatic idle logoff.",
            actual_result="No public login form detected; synthetic auth not configured.",
            evidence_summary="No public HTML login form discovered during bounded crawl; authentication, MFA, and idle logoff require synthetic test accounts or manual verification.",
            remediation="Run with synthetic test accounts or verify MFA, unique user IDs, and automatic logoff manually.",
            manual_verification_required=True,
        )

    insecure_login = [
        f.page_url
        for f in login_forms
        if not f.action_url.lower().startswith("https://") or not f.page_url.lower().startswith("https://")
    ]
    if insecure_login:
        return CheckOutcome(
            control_id="HIPAA-CHK-005",
            status="FAIL",
            confidence="High",
            affected_url=insecure_login[0],
            methodology="Static Login Detection",
            expected_result="All login forms served and submitted over HTTPS.",
            actual_result=f"Insecure login form at {insecure_login[0]}.",
            evidence_summary=f"Authentication form at {insecure_login[0]} is served or submitted over non-HTTPS.",
            remediation="Serve all authentication pages and form actions exclusively over HTTPS.",
            manual_verification_required=False,
        )

    return CheckOutcome(
        control_id="HIPAA-CHK-005",
        status="MANUAL_REVIEW",
        confidence="Medium",
        affected_url=login_forms[0].page_url,
        methodology="Static Login Detection",
        expected_result="HTTPS login with MFA, unique IDs, and idle logoff.",
        actual_result=f"Detected {len(login_forms)} HTTPS login form(s); runtime auth requires synthetic credentials.",
        evidence_summary=f"Detected {len(login_forms)} HTTPS login form(s). MFA enforcement, unique user IDs, and automatic idle logoff require synthetic auth or manual review.",
        remediation="Verify MFA enforcement, unique user IDs, emergency access, and automatic logoff configuration.",
        manual_verification_required=True,
    )


def _check_cache_control_sensitive(ctx: ScanCrawlContext) -> CheckOutcome:
    sensitive_pages = {
        f.page_url
        for d in ctx.discoveries
        for f in d.forms
        if f.is_login_form or f.sensitive_phi_fields
    }
    if not sensitive_pages:
        return CheckOutcome(
            control_id="HIPAA-CHK-006",
            status="NOT_APPLICABLE",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="HTTP Cache-Control Inspection",
            expected_result="Cache-Control: no-store on login/PHI pages.",
            actual_result="No login or PHI intake pages discovered.",
            evidence_summary="No login or sensitive health intake pages identified in crawled HTML.",
            remediation="Ensure Cache-Control: no-store is set on authenticated ePHI routes.",
            manual_verification_required=False,
        )

    missing_no_store: list[str] = []
    for p in ctx.http_pages:
        if p.final_url in sensitive_pages:
            cc = p.headers.get("cache-control", "").lower()
            if "no-store" not in cc:
                missing_no_store.append(p.final_url)

    if missing_no_store:
        return CheckOutcome(
            control_id="HIPAA-CHK-006",
            status="WARNING",
            confidence="High",
            affected_url=missing_no_store[0],
            methodology="HTTP Cache-Control Inspection",
            expected_result="Cache-Control: no-store present on sensitive pages.",
            actual_result=f"{len(missing_no_store)} sensitive page(s) missing no-store.",
            evidence_summary=f"{len(missing_no_store)} login/intake page(s) lack 'Cache-Control: no-store' header.",
            remediation="Set Cache-Control: no-store, private and Pragma: no-cache on authenticated and intake views.",
            manual_verification_required=False,
        )

    return CheckOutcome(
        control_id="HIPAA-CHK-006",
        status="PASS",
        confidence="High",
        affected_url=next(iter(sensitive_pages)),
        methodology="HTTP Cache-Control Inspection",
        expected_result="Cache-Control: no-store present on sensitive pages.",
        actual_result="Cache-Control: no-store observed.",
        evidence_summary="Observed Cache-Control: no-store on login/intake pages.",
        remediation="No action required.",
        manual_verification_required=False,
    )


def _check_third_party_sri_and_mixed_content(ctx: ScanCrawlContext) -> CheckOutcome:
    mixed = [u for d in ctx.discoveries for u in d.mixed_content_urls]
    missing_sri = [
        s for d in ctx.discoveries for s in d.scripts if s.is_external and not s.has_integrity
    ]
    if mixed:
        return CheckOutcome(
            control_id="HIPAA-CHK-007",
            status="FAIL",
            confidence="High",
            affected_url=mixed[0],
            methodology="HTML Subresource & Integrity Inspection",
            expected_result="Zero HTTP mixed content; SRI on external scripts.",
            actual_result=f"{len(mixed)} mixed-content HTTP resource(s) detected.",
            evidence_summary=f"Detected {len(mixed)} mixed-content HTTP subresource(s) on HTTPS pages (e.g. {mixed[0]}).",
            remediation="Serve all scripts, stylesheets, images, and iframes over HTTPS.",
            manual_verification_required=False,
        )
    if missing_sri:
        return CheckOutcome(
            control_id="HIPAA-CHK-007",
            status="WARNING",
            confidence="High",
            affected_url=missing_sri[0].page_url,
            methodology="HTML Subresource & Integrity Inspection",
            expected_result="External scripts protected with SRI hashes.",
            actual_result=f"{len(missing_sri)} external script(s) missing SRI.",
            evidence_summary=f"{len(missing_sri)} external script(s) loaded without Subresource Integrity (SRI), e.g. {redact_url(missing_sri[0].src)}.",
            remediation="Self-host external scripts or apply SRI integrity attributes and verify vendor BAA.",
            manual_verification_required=True,
        )
    return CheckOutcome(
        control_id="HIPAA-CHK-007",
        status="PASS",
        confidence="High",
        affected_url=ctx.target_url,
        methodology="HTML Subresource & Integrity Inspection",
        expected_result="No mixed content or unverified external scripts.",
        actual_result="Clean subresource integrity.",
        evidence_summary="No mixed content or external scripts without SRI detected.",
        remediation="No action required.",
        manual_verification_required=False,
    )


def _check_api_auth_spec(ctx: ScanCrawlContext) -> CheckOutcome:
    if ctx.openapi_result is None:
        exposed_docs = [u for d in ctx.discoveries for u in d.api_doc_links]
        if exposed_docs:
            return CheckOutcome(
                control_id="HIPAA-CHK-008",
                status="WARNING",
                confidence="Medium",
                affected_url=exposed_docs[0],
                methodology="OpenAPI Spec & Exposed Docs Discovery",
                expected_result="API endpoints declare authentication; internal docs restricted.",
                actual_result=f"Public API doc links discovered: {', '.join(exposed_docs[:2])}.",
                evidence_summary=f"Public API documentation link(s) discovered ({', '.join(exposed_docs[:2])}). Review access controls.",
                remediation="Restrict internal API documentation to authorized users and enforce authentication on all ePHI endpoints.",
                manual_verification_required=True,
            )
        return CheckOutcome(
            control_id="HIPAA-CHK-008",
            status="NOT_APPLICABLE",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="OpenAPI Spec & Exposed Docs Discovery",
            expected_result="OpenAPI spec inspected when provided.",
            actual_result="No OpenAPI spec provided and no public API doc links observed.",
            evidence_summary="No OpenAPI specification provided and no public API doc links observed.",
            remediation="Provide an OpenAPI spec during scan configuration to audit API authentication declarations.",
            manual_verification_required=False,
        )

    if not ctx.openapi_result.parsed:
        return CheckOutcome(
            control_id="HIPAA-CHK-008",
            status="ERROR",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="OpenAPI Spec Inspection",
            expected_result="Valid OpenAPI JSON/YAML parsed.",
            actual_result=ctx.openapi_result.error or "Parse error.",
            evidence_summary=ctx.openapi_result.error or "Failed to parse OpenAPI specification.",
            remediation="Provide valid OpenAPI JSON or YAML.",
            manual_verification_required=True,
        )

    if ctx.openapi_result.unauthenticated_endpoints:
        return CheckOutcome(
            control_id="HIPAA-CHK-008",
            status="WARNING",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="OpenAPI Spec Inspection",
            expected_result="All sensitive API operations declare security schemes.",
            actual_result=f"{len(ctx.openapi_result.unauthenticated_endpoints)} endpoints lack security declarations.",
            evidence_summary=(
                f"OpenAPI spec '{ctx.openapi_result.title}' lists {len(ctx.openapi_result.unauthenticated_endpoints)} "
                f"endpoint(s) without security declarations: {', '.join(ctx.openapi_result.unauthenticated_endpoints[:5])}"
            ),
            remediation="Verify whether unauthenticated endpoints handle sensitive data and apply OAuth2/JWT security schemes.",
            manual_verification_required=True,
        )

    return CheckOutcome(
        control_id="HIPAA-CHK-008",
        status="PASS",
        confidence="High",
        affected_url=ctx.target_url,
        methodology="OpenAPI Spec Inspection",
        expected_result="All API endpoints declare security schemes.",
        actual_result=f"All {len(ctx.openapi_result.endpoints)} endpoints declare security schemes.",
        evidence_summary=f"All {len(ctx.openapi_result.endpoints)} OpenAPI endpoint(s) declare security schemes ({', '.join(ctx.openapi_result.security_scheme_names)}).",
        remediation="Verify runtime token enforcement in integration tests.",
        manual_verification_required=False,
    )


def _check_tls_certificate_and_ciphers(ctx: ScanCrawlContext) -> CheckOutcome:
    tls = ctx.tls_result
    if tls is None:
        return CheckOutcome(
            control_id="HIPAA-CHK-011",
            status="NOT_TESTED",
            confidence="Low",
            affected_url=ctx.target_url,
            methodology="TLS Socket & X.509 Certificate Inspection",
            expected_result="Valid trusted X.509 certificate, TLS 1.2/1.3, strong cipher.",
            actual_result="TLS socket check skipped (HTTP target or mock transport).",
            evidence_summary="TLS socket inspection was not executed for this target.",
            remediation="Verify TLS 1.2/1.3 and certificate validity directly against HTTPS endpoint.",
            manual_verification_required=True,
        )

    if tls.error or not tls.chain_valid or not tls.hostname_valid or tls.is_expired:
        return CheckOutcome(
            control_id="HIPAA-CHK-011",
            status="FAIL",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="TLS Socket & X.509 Certificate Inspection",
            expected_result="Valid trusted certificate matching hostname, not expired, TLS >= 1.2.",
            actual_result=tls.error or f"Expired={tls.is_expired}, ChainValid={tls.chain_valid}, HostValid={tls.hostname_valid}",
            evidence_summary=tls.error or f"Certificate validation issue: expired={tls.is_expired}, chain_valid={tls.chain_valid}, hostname_valid={tls.hostname_valid}.",
            remediation="Renew or install a valid CA-trusted certificate matching the domain and enforce TLS 1.2/1.3.",
            manual_verification_required=False,
        )

    if tls.weak_protocol_supported or tls.weak_cipher_detected:
        return CheckOutcome(
            control_id="HIPAA-CHK-011",
            status="FAIL",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="TLS Socket & X.509 Certificate Inspection",
            expected_result="TLS 1.2/1.3 with >=128-bit AEAD ciphers.",
            actual_result=f"Protocol={tls.protocol_version}, Cipher={tls.cipher_name} ({tls.cipher_bits} bits)",
            evidence_summary=f"Weak TLS configuration detected: protocol={tls.protocol_version}, cipher={tls.cipher_name} ({tls.cipher_bits} bits).",
            remediation="Disable TLS 1.0/1.1 and weak ciphers; enforce TLS 1.2+ with modern AEAD suites.",
            manual_verification_required=False,
        )

    if tls.days_until_expiry is not None and tls.days_until_expiry < 30:
        return CheckOutcome(
            control_id="HIPAA-CHK-011",
            status="WARNING",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="TLS Socket & X.509 Certificate Inspection",
            expected_result="Certificate valid with >=30 days remaining.",
            actual_result=f"Expires in {tls.days_until_expiry} days ({tls.cert_not_after}).",
            evidence_summary=f"TLS certificate expires soon ({tls.days_until_expiry} days remaining, {tls.cert_not_after}).",
            remediation="Renew TLS certificate before expiration.",
            manual_verification_required=False,
        )

    return CheckOutcome(
        control_id="HIPAA-CHK-011",
        status="PASS",
        confidence="High",
        affected_url=ctx.target_url,
        methodology="TLS Socket & X.509 Certificate Inspection",
        expected_result="Valid trusted X.509 cert, TLS 1.2/1.3, >=128-bit cipher.",
        actual_result=f"{tls.protocol_version}, {tls.cipher_name} ({tls.cipher_bits} bits), expires {tls.cert_not_after}.",
        evidence_summary=f"TLS verified: {tls.protocol_version}, cipher {tls.cipher_name} ({tls.cipher_bits} bits), certificate expires {tls.cert_not_after}.",
        remediation="Maintain automated certificate renewal.",
        manual_verification_required=False,
    )


def _check_app_security_cors_csrf_leakage(ctx: ScanCrawlContext) -> CheckOutcome:
    sec = ctx.security_summary
    if sec is None:
        return CheckOutcome(
            control_id="HIPAA-CHK-012",
            status="NOT_TESTED",
            confidence="Low",
            affected_url=ctx.target_url,
            methodology="CORS, CSRF, Error Leakage & Secret Exposure Checks",
            expected_result="No CORS origin reflection, stack-trace leakage, exposed secrets, or missing CSRF.",
            actual_result="Security analyzer did not execute.",
            evidence_summary="Security analyzer summary unavailable.",
            remediation="Re-run scan with security analysis enabled.",
            manual_verification_required=True,
        )

    critical_issues: list[str] = []
    if sec.cors_misconfigurations:
        critical_issues.extend(sec.cors_misconfigurations)
    if sec.exposed_secrets_indicators:
        critical_issues.extend(sec.exposed_secrets_indicators)
    if sec.error_leakage_urls:
        critical_issues.extend(sec.error_leakage_urls)
    if sec.xss_reflection_indicators:
        critical_issues.extend(sec.xss_reflection_indicators)
    if sec.sqli_error_indicators:
        critical_issues.extend(sec.sqli_error_indicators)

    if critical_issues:
        return CheckOutcome(
            control_id="HIPAA-CHK-012",
            status="FAIL",
            confidence="High",
            affected_url=ctx.target_url,
            methodology="CORS, CSRF, Error Leakage & Secret Exposure Checks",
            expected_result="Zero CORS misconfigurations, secret leaks, stack traces, or injection/XSS indicators.",
            actual_result="; ".join(critical_issues[:4]),
            evidence_summary="; ".join(critical_issues[:5]),
            remediation="Fix CORS allowlist, strip debug traces in production, rotate exposed keys, and encode/parameterize inputs.",
            manual_verification_required=False,
        )

    warnings: list[str] = []
    if sec.csrf_missing_forms:
        warnings.append(f"POST forms without obvious CSRF field: {', '.join(sec.csrf_missing_forms[:3])}")
    if sec.open_redirect_indicators:
        warnings.append(f"Open redirect parameter indicator: {', '.join(sec.open_redirect_indicators[:2])}")
    if sec.insecure_file_uploads:
        warnings.append(f"File upload form detected: {', '.join(sec.insecure_file_uploads[:2])}")

    if warnings:
        return CheckOutcome(
            control_id="HIPAA-CHK-012",
            status="WARNING",
            confidence="Medium",
            affected_url=ctx.target_url,
            methodology="CORS, CSRF, Error Leakage & Secret Exposure Checks",
            expected_result="CSRF tokens on state-changing forms; validated redirects and file uploads.",
            actual_result="; ".join(warnings),
            evidence_summary="; ".join(warnings),
            remediation="Enforce server-side CSRF tokens, allowlisted redirect destinations, and strict file upload validation.",
            manual_verification_required=True,
        )

    return CheckOutcome(
        control_id="HIPAA-CHK-012",
        status="PASS",
        confidence="High",
        affected_url=ctx.target_url,
        methodology="CORS, CSRF, Error Leakage & Secret Exposure Checks",
        expected_result="No CORS, secret leakage, stack trace, or CSRF deficiencies detected.",
        actual_result="All bounded application security indicator checks passed.",
        evidence_summary="No CORS origin reflection, exposed secrets, debug stack traces, or unprotected POST forms detected.",
        remediation="Maintain secure SDLC and periodic penetration testing.",
        manual_verification_required=False,
    )


def _manual_eval(ctrl_id: str, summary: str, remediation: str, expected: str):
    return lambda ctx: _manual_hipaa_outcome(ctrl_id, ctx.target_url, summary, remediation, expected)


HIPAA_CONTROLS: list[RegisteredControl] = [
    # --- Technical Safeguards (§164.312) — Automated / Hybrid ---
    RegisteredControl(
        id="HIPAA-CHK-001",
        framework="HIPAA",
        category="Technical Safeguards — Transmission Security",
        safeguard_type="Technical Safeguards",
        title="Strict HTTPS Enforcement & HSTS Header",
        description="Verifies all scanned routes use HTTPS, HTTP redirects to HTTPS, and HSTS is enforced.",
        reference="45 CFR §164.312(e)(1)",
        specification_type="Required",
        applicability_conditions="Applies to all organizations transmitting ePHI over electronic networks.",
        default_severity="Critical",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="100% of scanned endpoints use HTTPS with Strict-Transport-Security.",
        evidence_requirements="HTTP scheme check, port 80 redirect check, and HSTS header.",
        remediation_guidance="Enforce HTTPS across all endpoints and set Strict-Transport-Security.",
        reviewer_requirements="None when automated check passes.",
        manual_review_required=False,
        evaluator=_check_https_enforcement,
    ),
    RegisteredControl(
        id="HIPAA-CHK-002",
        framework="HIPAA",
        category="Technical Safeguards — Transmission Security",
        safeguard_type="Technical Safeguards",
        title="Browser Defense-in-Depth Security Headers",
        description="Inspects CSP, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, and framing protections across pages.",
        reference="45 CFR §164.312(e)(1), §164.312(c)(1)",
        specification_type="Addressable",
        applicability_conditions="Applies to web portals handling ePHI or authentication.",
        default_severity="High",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="Strong CSP, nosniff, no-referrer, Permissions-Policy, and clickjacking protection.",
        evidence_requirements="Redacted HTTP security headers across crawled pages.",
        remediation_guidance="Configure strong CSP and security headers consistently across all routes.",
        reviewer_requirements="Verify exceptions if legacy embeds require specific CSP allowances.",
        manual_review_required=False,
        evaluator=_check_security_headers,
    ),
    RegisteredControl(
        id="HIPAA-CHK-003",
        framework="HIPAA",
        category="Technical Safeguards — Encryption & Session Protection",
        safeguard_type="Technical Safeguards",
        title="Secure, HttpOnly & SameSite Cookie Flags",
        description="Checks Set-Cookie headers for Secure, HttpOnly, and SameSite=Lax/Strict protections.",
        reference="45 CFR §164.312(a)(2)(iv), §164.312(e)(1)",
        specification_type="Addressable",
        applicability_conditions="Applies when cookies carry session or authentication state.",
        default_severity="High",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="All session cookies specify Secure, HttpOnly, and SameSite=Lax/Strict.",
        evidence_requirements="Redacted Set-Cookie attribute flags.",
        remediation_guidance="Add Secure, HttpOnly, and SameSite attributes to session cookies.",
        reviewer_requirements="Confirm authenticated session cookies via synthetic account if absent on public pages.",
        manual_review_required=False,
        evaluator=_check_cookie_security,
    ),
    RegisteredControl(
        id="HIPAA-CHK-004",
        framework="HIPAA",
        category="Privacy & Transmission — PHI Exposure",
        safeguard_type="Privacy & PHI Exposure",
        title="PHI & Sensitive Form Submission Method",
        description="Detects sensitive or login forms submitting fields via HTTP GET query parameters.",
        reference="45 CFR §164.312(e)(1), §164.530(c)",
        specification_type="Required",
        applicability_conditions="Applies to any web form collecting patient or login data.",
        default_severity="Critical",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="Zero sensitive/PHI forms use HTTP GET; POST over HTTPS used instead.",
        evidence_requirements="Form method, action URL, and input field names.",
        remediation_guidance="Use HTTP POST over HTTPS and avoid sensitive data in query strings.",
        reviewer_requirements="Review POST intake forms for BAA and backend encryption.",
        manual_review_required=False,
        evaluator=_check_phi_url_form_exposure,
    ),
    RegisteredControl(
        id="HIPAA-CHK-005",
        framework="HIPAA",
        category="Technical Safeguards — Authentication & Access Control",
        safeguard_type="Technical Safeguards",
        title="Authentication Transport, Session Rotation, Logout & Isolation",
        description="Inspects authentication pages and runs ephemeral synthetic login/logout/IDOR checks when provided.",
        reference="45 CFR §164.312(a)(1), §164.312(d)",
        specification_type="Required",
        applicability_conditions="Applies to portals requiring user or patient authentication.",
        default_severity="High",
        assessment_method="HYBRID",
        automation_level="SEMI_AUTOMATED",
        expected_result="HTTPS login, session rotation, logout invalidation, MFA, and cross-account isolation.",
        evidence_requirements="Login routes, synthetic auth outcomes, and MFA/timeout review.",
        remediation_guidance="Enforce HTTPS login, MFA, session rotation, logout revocation, and RBAC.",
        reviewer_requirements="Auditor verifies MFA and idle timeout policy manually.",
        manual_review_required=True,
        evaluator=_check_auth_and_session_indicators,
    ),
    RegisteredControl(
        id="HIPAA-CHK-006",
        framework="HIPAA",
        category="Technical Safeguards — Access Control",
        safeguard_type="Technical Safeguards",
        title="Cache-Control on Login & Sensitive Intake Pages",
        description="Checks Cache-Control: no-store on pages containing login or potential health intake forms.",
        reference="45 CFR §164.312(a)(1)",
        specification_type="Required",
        applicability_conditions="Applies to login and ePHI display/intake pages.",
        default_severity="Medium",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="Cache-Control: no-store present on sensitive pages.",
        evidence_requirements="Cache-Control response header on sensitive routes.",
        remediation_guidance="Set Cache-Control: no-store, private on sensitive pages.",
        reviewer_requirements="None when automated check passes.",
        manual_review_required=False,
        evaluator=_check_cache_control_sensitive,
    ),
    RegisteredControl(
        id="HIPAA-CHK-007",
        framework="HIPAA",
        category="Technical Safeguards — Integrity",
        safeguard_type="Technical Safeguards",
        title="Mixed Content & Third-Party Script Integrity (SRI)",
        description="Checks HTTPS pages for HTTP mixed-content resources and external scripts lacking SRI hashes.",
        reference="45 CFR §164.312(c)(1)",
        specification_type="Addressable",
        applicability_conditions="Applies to HTTPS web pages loading subresources.",
        default_severity="High",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="Zero mixed content; SRI hashes or self-hosting for external scripts.",
        evidence_requirements="Script src URLs, integrity attributes, and mixed-content references.",
        remediation_guidance="Remove HTTP subresources and add SRI hashes or self-host scripts.",
        reviewer_requirements="Verify vendor BAA coverage if external scripts process page context.",
        manual_review_required=True,
        evaluator=_check_third_party_sri_and_mixed_content,
    ),
    RegisteredControl(
        id="HIPAA-CHK-008",
        framework="HIPAA",
        category="Technical Safeguards — Access Control",
        safeguard_type="Technical Safeguards",
        title="API Authentication Declarations & Doc Exposure",
        description="Inspects OpenAPI specifications for security schemes and checks for exposed public API docs.",
        reference="45 CFR §164.312(a)(1)",
        specification_type="Required",
        applicability_conditions="Applies when API specifications or docs are present.",
        default_severity="Medium",
        assessment_method="HYBRID",
        automation_level="SEMI_AUTOMATED",
        expected_result="All sensitive API operations declare authentication schemes; internal docs restricted.",
        evidence_requirements="OpenAPI security schemes and discovered API doc URLs.",
        remediation_guidance="Require authentication on API endpoints and restrict internal API docs.",
        reviewer_requirements="Verify runtime API enforcement for unauthenticated routes.",
        manual_review_required=True,
        evaluator=_check_api_auth_spec,
    ),
    RegisteredControl(
        id="HIPAA-CHK-011",
        framework="HIPAA",
        category="Technical Safeguards — Transmission Security",
        safeguard_type="Technical Safeguards",
        title="TLS 1.2/1.3 Protocol, Cipher Strength & Certificate Validity",
        description="Validates X.509 certificate chain, hostname match, expiration, TLS 1.2/1.3, and cipher strength.",
        reference="45 CFR §164.312(e)(1)",
        specification_type="Addressable",
        applicability_conditions="Applies to all HTTPS ePHI endpoints.",
        default_severity="Critical",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="Trusted non-expired certificate, TLS 1.2/1.3, >=128-bit cipher.",
        evidence_requirements="TLS handshake metadata and certificate expiration details.",
        remediation_guidance="Renew certificates, disable TLS 1.0/1.1, and disable weak ciphers.",
        reviewer_requirements="Document TLS configuration rationale.",
        manual_review_required=False,
        evaluator=_check_tls_certificate_and_ciphers,
    ),
    RegisteredControl(
        id="HIPAA-CHK-012",
        framework="HIPAA",
        category="Technical Safeguards — Integrity & Application Security",
        safeguard_type="Technical Safeguards",
        title="CORS, CSRF, Error Leakage & Exposed Secret Indicators",
        description="Inspects CORS origin reflection, form CSRF tokens, debug stack traces, and exposed secrets.",
        reference="45 CFR §164.312(c)(1), §164.312(a)(1)",
        specification_type="Required",
        applicability_conditions="Applies to all public and portal web applications.",
        default_severity="High",
        assessment_method="AUTOMATED",
        automation_level="AUTOMATED",
        expected_result="Zero CORS credential reflection, stack traces, exposed secrets, or missing CSRF tokens.",
        evidence_requirements="CORS headers, 404 probe output, form CSRF inspection.",
        remediation_guidance="Restrict CORS allowlists, disable debug traces, rotate keys, and enforce CSRF tokens.",
        reviewer_requirements="Verify server-side validation for upload and state-changing endpoints.",
        manual_review_required=False,
        evaluator=_check_app_security_cors_csrf_leakage,
    ),

    # --- Technical Safeguards Manual Controls (§164.312) ---
    RegisteredControl(
        id="HIPAA-CHK-009",
        framework="HIPAA",
        category="Technical Safeguards — Audit Controls",
        safeguard_type="Technical Safeguards",
        title="Backend Audit Trail & Log Integrity",
        description="Requires manual evidence confirming server-side ePHI access logging, review, and tamper protection.",
        reference="45 CFR §164.312(b)",
        specification_type="Required",
        applicability_conditions="Applies to all information systems containing or using ePHI.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Centralized immutable ePHI audit logging with periodic review evidence.",
        evidence_requirements="Audit log policy, SIEM/logging sample, and review records.",
        remediation_guidance="Upload audit log architecture and periodic log review evidence.",
        reviewer_requirements="Security officer approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-009",
            "Backend audit trail recording ePHI access and modifications cannot be verified from public HTTP scanning.",
            "Upload audit log sample and log-review procedure under Manual Evidence.",
            "Centralized audit logging of ePHI activity enabled and reviewed.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-013",
        framework="HIPAA",
        category="Technical Safeguards — Access Control",
        safeguard_type="Technical Safeguards",
        title="Unique User Identification & Emergency Access Procedures",
        description="Requires documented unique user ID assignment and emergency ('break-glass') ePHI access procedures.",
        reference="45 CFR §164.312(a)(2)(i), §164.312(a)(2)(ii)",
        specification_type="Required",
        applicability_conditions="Applies to all systems handling ePHI.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Unique user IDs enforced with documented emergency access procedure.",
        evidence_requirements="Access control policy and emergency access SOP.",
        remediation_guidance="Attach IAM policy banning shared accounts and documenting emergency access.",
        reviewer_requirements="Reviewer approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-013",
            "Unique user ID provisioning and emergency break-glass procedures require organizational documentation.",
            "Upload access control policy and emergency access procedure.",
            "Unique user IDs and emergency access procedures documented.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-014",
        framework="HIPAA",
        category="Technical Safeguards — Access & Encryption",
        safeguard_type="Technical Safeguards",
        title="Automatic Logoff & Encryption at Rest",
        description="Addressable safeguards requiring documented automatic session logoff and ePHI encryption at rest.",
        reference="45 CFR §164.312(a)(2)(iii), §164.312(a)(2)(iv)",
        specification_type="Addressable",
        applicability_conditions="Addressable: implement or document equivalent alternative safeguard.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Idle session timeout and database/storage encryption at rest documented.",
        evidence_requirements="Session configuration screenshot/config and DB encryption evidence.",
        remediation_guidance="Document idle timeout threshold and AES-256 encryption-at-rest configuration.",
        reviewer_requirements="Security reviewer must verify addressable decision.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-014",
            "Addressable specification: server-side idle logoff and encryption at rest require manual verification.",
            "Upload session timeout config and database/volume encryption evidence.",
            "Automatic logoff and encryption at rest implemented or equivalent documented.",
        ),
    ),

    # --- Administrative Safeguards (§164.308) ---
    RegisteredControl(
        id="HIPAA-CHK-015",
        framework="HIPAA",
        category="Administrative Safeguards — §164.308",
        safeguard_type="Administrative Safeguards",
        title="Security Risk Analysis & Risk Management Plan",
        description="Evaluates documented enterprise security risk analysis and ongoing risk remediation management.",
        reference="45 CFR §164.308(a)(1)(ii)(A)-(B)",
        specification_type="Required",
        applicability_conditions="Required for all Covered Entities and Business Associates.",
        default_severity="Critical",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Current documented risk analysis and active risk management plan.",
        evidence_requirements="Signed security risk assessment report and remediation tracker.",
        remediation_guidance="Upload latest Risk Analysis and Risk Management Plan under Manual Evidence.",
        reviewer_requirements="Security Officer review and approval.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-015",
            "Accurate and thorough Risk Analysis & Risk Management Plan requires manual document review.",
            "Upload current Risk Analysis and Risk Management Plan.",
            "Documented Risk Analysis and Risk Management Plan approved.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-016",
        framework="HIPAA",
        category="Administrative Safeguards — §164.308",
        safeguard_type="Administrative Safeguards",
        title="Assigned Security Responsibility & Sanction Policy",
        description="Verifies formal designation of a Security Official and workforce sanction policy.",
        reference="45 CFR §164.308(a)(2), §164.308(a)(1)(ii)(C)",
        specification_type="Required",
        applicability_conditions="Required for all Covered Entities and Business Associates.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Designated Security Official and documented sanction policy.",
        evidence_requirements="Security officer appointment charter and HR sanction policy.",
        remediation_guidance="Upload Security Official designation and sanction policy.",
        reviewer_requirements="Compliance reviewer verification.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-016",
            "Assigned security responsibility and sanction policy require organizational documentation.",
            "Upload Security Official designation and workforce sanction policy.",
            "Security Official designated and sanction policy active.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-017",
        framework="HIPAA",
        category="Administrative Safeguards — §164.308",
        safeguard_type="Administrative Safeguards",
        title="Workforce Security & Information Access Management",
        description="Verifies authorization, supervision, clearance, termination, and periodic access review procedures.",
        reference="45 CFR §164.308(a)(3), §164.308(a)(4)",
        specification_type="Addressable",
        applicability_conditions="Applies to all workforce members accessing ePHI.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Onboarding/offboarding access procedures and periodic access reviews documented.",
        evidence_requirements="Access control policy, termination checklist, and access review logs.",
        remediation_guidance="Upload access management SOP and latest access review record.",
        reviewer_requirements="Reviewer approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-017",
            "Workforce authorization, termination, and access review workflows require manual evidence.",
            "Upload workforce clearance/termination procedures and access review logs.",
            "Workforce access authorization and periodic reviews documented.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-018",
        framework="HIPAA",
        category="Administrative Safeguards — §164.308",
        safeguard_type="Administrative Safeguards",
        title="Security Awareness & Training Program",
        description="Verifies periodic security reminders, malware protection, login monitoring, and password training.",
        reference="45 CFR §164.308(a)(5)",
        specification_type="Addressable",
        applicability_conditions="Applies to all workforce members.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Annual workforce security training completion logs and reminders.",
        evidence_requirements="Workforce training completion log and curriculum summary.",
        remediation_guidance="Upload workforce security awareness training records.",
        reviewer_requirements="Reviewer approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-018",
            "Workforce security training records require manual evidence verification.",
            "Upload workforce security training completion records.",
            "Security awareness training completed and tracked.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-019",
        framework="HIPAA",
        category="Administrative Safeguards — §164.308",
        safeguard_type="Administrative Safeguards",
        title="Security Incident Procedures & Periodic Evaluation",
        description="Verifies documented security incident response procedures and periodic technical/non-technical evaluation.",
        reference="45 CFR §164.308(a)(6), §164.308(a)(8)",
        specification_type="Required",
        applicability_conditions="Required for all Covered Entities and Business Associates.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Active Incident Response Plan and periodic security evaluation records.",
        evidence_requirements="Incident Response Plan and periodic evaluation report.",
        remediation_guidance="Upload Incident Response Plan and evaluation records.",
        reviewer_requirements="Security Officer approval.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-019",
            "Incident response procedures and periodic evaluation require manual evidence.",
            "Upload Incident Response Plan and evaluation summary.",
            "Incident response and periodic evaluation documented.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-020",
        framework="HIPAA",
        category="Administrative Safeguards — §164.308",
        safeguard_type="Administrative Safeguards",
        title="Contingency Plan, Data Backup & Disaster Recovery",
        description="Verifies data backup plan, disaster recovery plan, emergency mode operation, and testing.",
        reference="45 CFR §164.308(a)(7)",
        specification_type="Required",
        applicability_conditions="Required for systems holding ePHI.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Tested backup and disaster recovery plans.",
        evidence_requirements="Backup policy, DR plan, and restore test log.",
        remediation_guidance="Upload backup policy, DR plan, and recent restore test evidence.",
        reviewer_requirements="Reviewer approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-020",
            "Contingency planning, backup, and disaster recovery testing require manual evidence.",
            "Upload Backup & DR policies and restore test records.",
            "Backup and disaster recovery procedures documented and tested.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-010",
        framework="HIPAA",
        category="Administrative Safeguards — Business Associates",
        safeguard_type="Administrative Safeguards",
        title="Business Associate Agreements (BAAs)",
        description="Verifies executed written Business Associate Agreements with all vendors handling ePHI.",
        reference="45 CFR §164.308(b)(1), §164.314(a), §164.504(e)",
        specification_type="Required",
        applicability_conditions="Required whenever third-party vendors create, receive, maintain, or transmit PHI.",
        default_severity="Critical",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Executed BAAs on file for hosting, analytics, email, and support vendors touching PHI.",
        evidence_requirements="Vendor BAA inventory and executed agreement evidence.",
        remediation_guidance="Upload BAA inventory or executed BAA records under Manual Evidence.",
        reviewer_requirements="Compliance / Legal approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-010",
            "Business Associate Agreements with third-party vendors require manual document verification.",
            "Upload BAA inventory and executed BAA documentation.",
            "Executed BAAs verified for all in-scope PHI vendors.",
        ),
    ),

    # --- Physical Safeguards (§164.310) ---
    RegisteredControl(
        id="HIPAA-CHK-021",
        framework="HIPAA",
        category="Physical Safeguards — §164.310",
        safeguard_type="Physical Safeguards",
        title="Facility Access Controls",
        description="Verifies physical access controls, visitor logs, and facility security plans for hosting/office sites.",
        reference="45 CFR §164.310(a)(1)",
        specification_type="Required",
        applicability_conditions="Applies to facilities housing ePHI systems or workforce.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Physical access controls and cloud data-center SOC 2 / ISO attestations documented.",
        evidence_requirements="Facility security policy or hosting provider attestation.",
        remediation_guidance="Upload facility security policy or hosting SOC 2 report.",
        reviewer_requirements="Reviewer approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-021",
            "Facility access controls cannot be assessed via web scanning and require manual evidence.",
            "Upload facility access policy or cloud provider physical security attestation.",
            "Facility access controls documented and verified.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-022",
        framework="HIPAA",
        category="Physical Safeguards — §164.310",
        safeguard_type="Physical Safeguards",
        title="Workstation Use & Workstation Security",
        description="Verifies acceptable workstation use policies, screen locks, and physical safeguards.",
        reference="45 CFR §164.310(b), §164.310(c)",
        specification_type="Required",
        applicability_conditions="Applies to all workstations accessing ePHI.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Workstation security policy, MDM encryption, and auto-lock enforced.",
        evidence_requirements="Workstation security policy and MDM compliance summary.",
        remediation_guidance="Upload workstation security policy and endpoint compliance summary.",
        reviewer_requirements="Reviewer approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-022",
            "Workstation use and physical security controls require manual evidence.",
            "Upload workstation security policy and endpoint encryption attestation.",
            "Workstation use and security standards enforced.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-023",
        framework="HIPAA",
        category="Physical Safeguards — §164.310",
        safeguard_type="Physical Safeguards",
        title="Device & Media Controls, Disposal & Reuse",
        description="Verifies hardware/media disposal, cryptographic wiping, reuse, and backup media accountability.",
        reference="45 CFR §164.310(d)(1)",
        specification_type="Required",
        applicability_conditions="Applies to electronic media containing ePHI.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Media sanitization/disposal policy and destruction certificates.",
        evidence_requirements="Media disposal policy and destruction log sample.",
        remediation_guidance="Upload device and media disposal policy.",
        reviewer_requirements="Reviewer approval required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-023",
            "Device and media disposal/reuse controls require manual evidence.",
            "Upload media sanitization and disposal procedure.",
            "Media disposal and reuse safeguards documented.",
        ),
    ),

    # --- HIPAA Privacy Rule (45 CFR Part 164 Subpart E) ---
    RegisteredControl(
        id="HIPAA-CHK-024",
        framework="HIPAA",
        category="Privacy Rule — Notice & Transparency",
        safeguard_type="Privacy Rule",
        title="Notice of Privacy Practices (NPP) Availability & Content",
        description="Verifies Notice of Privacy Practices publication and required statutory disclosures.",
        reference="45 CFR §164.520",
        specification_type="Required",
        applicability_conditions="Required for Covered Entities; verify prominence on patient websites.",
        default_severity="High",
        assessment_method="HYBRID",
        automation_level="SEMI_AUTOMATED",
        expected_result="Prominent Notice of Privacy Practices link and compliant NPP content.",
        evidence_requirements="Discovered NPP/privacy URLs and uploaded NPP review.",
        remediation_guidance="Publish a prominent Notice of Privacy Practices link and verify statutory elements.",
        reviewer_requirements="Privacy Officer review required.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-024",
            "Notice of Privacy Practices content completeness requires Privacy Officer manual review.",
            "Upload or link approved Notice of Privacy Practices for review.",
            "Compliant Notice of Privacy Practices published and verified.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-025",
        framework="HIPAA",
        category="Privacy Rule — Uses, Disclosures & Minimum Necessary",
        safeguard_type="Privacy Rule",
        title="Permitted Uses, Minimum Necessary & Patient Authorizations",
        description="Verifies minimum necessary policies, permitted uses/disclosures, and HIPAA authorization forms.",
        reference="45 CFR §164.502(b), §164.508, §164.514(d)",
        specification_type="Required",
        applicability_conditions="Applies to all PHI uses, disclosures, and third-party sharing.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Minimum necessary policy and valid HIPAA authorization workflows documented.",
        evidence_requirements="Privacy policy, authorization template, and role-based minimum necessary matrix.",
        remediation_guidance="Upload minimum necessary policy and authorization form templates.",
        reviewer_requirements="Privacy Officer approval.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-025",
            "Permitted uses, minimum necessary enforcement, and authorization validity require manual review.",
            "Upload privacy policies and patient authorization templates.",
            "Minimum necessary and authorization procedures verified.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-026",
        framework="HIPAA",
        category="Privacy Rule — Individual Rights",
        safeguard_type="Privacy Rule",
        title="Individual Access, Amendment, Accounting & Restriction Rights",
        description="Verifies workflows for patient PHI access, amendment requests, disclosure accounting, restrictions, and confidential communications.",
        reference="45 CFR §164.522, §164.524, §164.526, §164.528",
        specification_type="Required",
        applicability_conditions="Required for Covered Entities.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Documented SLA-tracked patient access, amendment, and disclosure accounting workflows.",
        evidence_requirements="Patient rights SOP and request handling procedures.",
        remediation_guidance="Upload patient access, amendment, and accounting of disclosures SOP.",
        reviewer_requirements="Privacy Officer approval.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-026",
            "Patient access, amendment, restriction, and disclosure accounting workflows require manual verification.",
            "Upload patient rights handling SOP.",
            "Individual HIPAA privacy rights workflows documented.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-027",
        framework="HIPAA",
        category="Privacy Rule — Workforce Privacy",
        safeguard_type="Privacy Rule",
        title="Workforce Privacy Training & Administrative Safeguards",
        description="Verifies Privacy Officer designation, workforce privacy training, and complaint handling.",
        reference="45 CFR §164.530(a)-(d)",
        specification_type="Required",
        applicability_conditions="Required for Covered Entities.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Privacy Officer designated, workforce trained on PHI privacy, complaint process active.",
        evidence_requirements="Privacy Officer designation, training logs, and complaint log policy.",
        remediation_guidance="Upload privacy training records and Privacy Officer designation.",
        reviewer_requirements="Privacy Officer approval.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-027",
            "Workforce privacy training and Privacy Officer designation require manual evidence.",
            "Upload workforce privacy training logs and Privacy Officer designation.",
            "Privacy governance and training verified.",
        ),
    ),

    # --- Breach Notification Rule (45 CFR Part 164 Subpart D) ---
    RegisteredControl(
        id="HIPAA-CHK-028",
        framework="HIPAA",
        category="Breach Notification Rule — §164.400–414",
        safeguard_type="Breach Notification",
        title="Breach Risk Assessment & Incident Documentation",
        description="Verifies documented 4-factor breach risk assessment procedure and incident register.",
        reference="45 CFR §164.402, §164.414",
        specification_type="Required",
        applicability_conditions="Applies to impermissible PHI uses or disclosures.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="4-factor breach risk assessment template and incident log procedures.",
        evidence_requirements="Breach assessment SOP and incident template.",
        remediation_guidance="Upload breach assessment methodology and incident documentation procedure.",
        reviewer_requirements="Privacy & Security Officer approval.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-028",
            "Breach risk assessment methodology and incident register require manual review.",
            "Upload Breach Risk Assessment SOP.",
            "Breach assessment procedure documented.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-029",
        framework="HIPAA",
        category="Breach Notification Rule — §164.400–414",
        safeguard_type="Breach Notification",
        title="Individual, HHS & Media Notification Procedures",
        description="Verifies 60-day individual notification, HHS OCR reporting, media notice (>=500 individuals), and BA notice procedures.",
        reference="45 CFR §164.404, §164.406, §164.408, §164.410",
        specification_type="Required",
        applicability_conditions="Applies to Covered Entities and Business Associates.",
        default_severity="High",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="Notification timelines (<=60 days), HHS OCR workflow, and BA breach reporting clauses.",
        evidence_requirements="Breach notification plan and BAA notification clauses.",
        remediation_guidance="Upload breach notification workflow covering individual, HHS, media, and BA duties.",
        reviewer_requirements="Privacy & Legal approval.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-029",
            "Individual, HHS, media, and BA breach notification workflows require manual verification.",
            "Upload Breach Notification SOP.",
            "Statutory breach notification procedures documented.",
        ),
    ),
    RegisteredControl(
        id="HIPAA-CHK-030",
        framework="HIPAA",
        category="Enforcement & Accountability",
        safeguard_type="Accountability",
        title="Corrective Action Tracking & Compliance Review Sign-Off",
        description="Verifies documented corrective action plans, audit history, and formal reviewer approvals.",
        reference="45 CFR §164.316(b), §160.310",
        specification_type="Required",
        applicability_conditions="Applies to ongoing HIPAA compliance governance.",
        default_severity="Medium",
        assessment_method="MANUAL",
        automation_level="MANUAL",
        expected_result="6-year documentation retention, corrective action tracking, and signed reviews.",
        evidence_requirements="Documentation retention policy and signed review records.",
        remediation_guidance="Track remediation status on all open findings and record reviewer approvals.",
        reviewer_requirements="Compliance Officer sign-off.",
        manual_review_required=True,
        evaluator=_manual_eval(
            "HIPAA-CHK-030",
            "Corrective action tracking and 6-year compliance documentation retention require manual sign-off.",
            "Complete finding remediation tracking and reviewer approval records.",
            "Corrective actions and compliance reviews signed off.",
        ),
    ),
]
