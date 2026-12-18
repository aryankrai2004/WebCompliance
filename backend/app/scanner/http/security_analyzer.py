from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

from app.privacy.network.egress_policy import NetworkEgressPolicy
from app.privacy.redaction.redactor import redact_text, redact_url
from app.scanner.crawler.html_parser import PageDiscovery
from app.scanner.http.http_analyzer import HttpPageResult, fetch_with_scope
from app.scanner.scope_validator import ScopeValidator

_STACK_TRACE_PATTERNS = (
    re.compile(r"(?i)traceback \(most recent call last\)"),
    re.compile(r"(?i)(sqlsyntaxerror|sqlite3\.operationalerror|pg_query|mysql_fetch|odbc driver)"),
    re.compile(r"(?i)(at java\.|system\.nullreferenceexception|django\.core\.exceptions|werkzeug debugger)"),
)

_EXPOSED_SECRET_PATTERNS = (
    ("AWS Access Key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC )?PRIVATE KEY-----")),
    ("JWT Token in Body", re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\b")),
)

_OPEN_REDIRECT_PARAM_NAMES = {"next", "redirect", "redirect_uri", "return", "return_to", "url", "goto", "dest"}


@dataclass
class SecurityFindingsSummary:
    cors_misconfigurations: list[str] = field(default_factory=list)
    weak_csp_directives: list[str] = field(default_factory=list)
    header_inconsistencies: list[str] = field(default_factory=list)
    missing_permissions_policy: bool = False
    error_leakage_urls: list[str] = field(default_factory=list)
    exposed_secrets_indicators: list[str] = field(default_factory=list)
    csrf_missing_forms: list[str] = field(default_factory=list)
    insecure_file_uploads: list[str] = field(default_factory=list)
    open_redirect_indicators: list[str] = field(default_factory=list)
    xss_reflection_indicators: list[str] = field(default_factory=list)
    sqli_error_indicators: list[str] = field(default_factory=list)
    api_unauthenticated_live: list[str] = field(default_factory=list)
    api_rate_limit_headers_present: Optional[bool] = None
    active_probes_executed: bool = False


async def run_security_checks(
    client: httpx.AsyncClient,
    root_url: str,
    http_pages: list[HttpPageResult],
    discoveries: list[PageDiscovery],
    validator: ScopeValidator,
    egress_policy: NetworkEgressPolicy,
    *,
    active_probing_enabled: bool = False,
    resolve_dns: bool = True,
) -> SecurityFindingsSummary:
    """Execute bounded, non-destructive HTTP/application security checks within scope."""
    summary = SecurityFindingsSummary(active_probes_executed=active_probing_enabled)

    # 1. Header inconsistencies, Permissions-Policy, and weak CSP across all pages
    csp_present_pages = 0
    for page in http_pages:
        if page.status_code <= 0:
            continue
        csp = page.headers.get("content-security-policy", "")
        if csp:
            csp_present_pages += 1
            low_csp = csp.lower()
            for directive in ("'unsafe-inline'", "'unsafe-eval'", "default-src *", "script-src *"):
                if directive in low_csp and directive not in summary.weak_csp_directives:
                    summary.weak_csp_directives.append(f"{page.final_url}: {directive}")
        if "permissions-policy" not in page.headers:
            summary.missing_permissions_policy = True

        # Inspect HTML/JS response body for stack traces or exposed secrets (redacted immediately)
        body = page.html_text or ""
        for pat in _STACK_TRACE_PATTERNS:
            if pat.search(body):
                summary.error_leakage_urls.append(f"{page.final_url} (matched stack trace/SQL error)")
                break
        for label, sec_pat in _EXPOSED_SECRET_PATTERNS:
            if sec_pat.search(body):
                summary.exposed_secrets_indicators.append(f"{page.final_url} ({label})")

    if len(http_pages) > 1 and 0 < csp_present_pages < len([p for p in http_pages if p.status_code == 200]):
        summary.header_inconsistencies.append(
            f"Content-Security-Policy present on {csp_present_pages} of {len(http_pages)} scanned pages."
        )

    # 2. Form CSRF, File Upload, and Open Redirect query parameter indicators
    for disc in discoveries:
        for form in disc.forms:
            if form.method == "POST":
                has_csrf = any(
                    any(k in inp.lower() for k in ("csrf", "xsrf", "token", "nonce", "__requestverification"))
                    for inp in form.input_names
                )
                if not has_csrf and not form.is_login_form:
                    summary.csrf_missing_forms.append(form.page_url)
            if any("file" in n.lower() or "upload" in n.lower() or "attachment" in n.lower() for n in form.input_names):
                summary.insecure_file_uploads.append(f"{form.page_url} (upload form requires server validation review)")

        for link in disc.internal_links:
            q_pairs = parse_qsl(urlsplit(link).query)
            for k, v in q_pairs:
                if k.lower() in _OPEN_REDIRECT_PARAM_NAMES and (v.startswith("http://") or v.startswith("https://") or v.startswith("//")):
                    summary.open_redirect_indicators.append(redact_url(link))

    # 3. CORS Misconfiguration probe on root URL
    egress_policy.assert_allowed(root_url, purpose="scan")
    validator.validate_url(root_url, resolve_dns=resolve_dns)
    try:
        cors_resp = await client.get(
            root_url,
            headers={"Origin": "https://untrusted-audit-origin.invalid"},
            follow_redirects=False,
            timeout=validator.policy.request_timeout_ms / 1000.0,
        )
        acao = cors_resp.headers.get("access-control-allow-origin", "")
        acac = cors_resp.headers.get("access-control-allow-credentials", "").lower()
        if acao == "https://untrusted-audit-origin.invalid":
            summary.cors_misconfigurations.append(
                f"Reflected arbitrary Origin header (ACAO={acao}, ACAC={acac or 'false'})."
            )
        elif acao == "*" and acac == "true":
            summary.cors_misconfigurations.append(
                "Wildcard Access-Control-Allow-Origin: * combined with Allow-Credentials: true."
            )
    except httpx.HTTPError:
        pass

    # 4. Safe 404 Error Leakage probe
    parsed_root = urlsplit(root_url)
    probe_404_url = urlunsplit((parsed_root.scheme, parsed_root.netloc, "/__wcs_not_found_probe__", "", ""))
    probe_404 = await fetch_with_scope(client, probe_404_url, validator, resolve_dns=resolve_dns)
    if probe_404.html_text:
        for pat in _STACK_TRACE_PATTERNS:
            if pat.search(probe_404.html_text):
                summary.error_leakage_urls.append(f"{probe_404.final_url} (debug trace on 404)")
                break

    # 5. Optional Safe Non-Destructive Active Probes (only when explicitly enabled & authorized)
    if active_probing_enabled and validator.policy.authorization_confirmed:
        canary = "wcs_probe_9a7b"
        xss_url = urlunsplit((parsed_root.scheme, parsed_root.netloc, parsed_root.path or "/", urlencode({"q": f"<{canary}>"}), ""))
        xss_res = await fetch_with_scope(client, xss_url, validator, resolve_dns=resolve_dns)
        if xss_res.html_text and f"<{canary}>" in xss_res.html_text:
            summary.xss_reflection_indicators.append(
                f"Unescaped reflection of query parameter on {redact_url(xss_url)}"
            )

        sqli_url = urlunsplit((parsed_root.scheme, parsed_root.netloc, parsed_root.path or "/", urlencode({"id": "1'"}), ""))
        sqli_res = await fetch_with_scope(client, sqli_url, validator, resolve_dns=resolve_dns)
        if sqli_res.html_text:
            for pat in _STACK_TRACE_PATTERNS:
                if pat.search(sqli_res.html_text):
                    summary.sqli_error_indicators.append(
                        f"Database/error pattern triggered by quote probe at {redact_text(sqli_res.final_url, 150)}"
                    )
                    break

    return summary
