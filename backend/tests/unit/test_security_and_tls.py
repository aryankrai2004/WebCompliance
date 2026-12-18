from __future__ import annotations

import httpx
import pytest

from app.compliance.applicability import ApplicabilityInput, evaluate_applicability
from app.privacy.network.egress_policy import NetworkEgressPolicy
from app.scanner.crawler.html_parser import parse_html_page
from app.scanner.http.http_analyzer import HttpPageResult
from app.scanner.http.security_analyzer import run_security_checks
from app.scanner.http.tls_inspector import inspect_tls_endpoint
from app.scanner.scope_validator import ScopePolicy, ScopeValidator


@pytest.mark.asyncio
async def test_security_analyzer_detects_cors_leakage_csrf_and_active_probes() -> None:
    aws_sample_pattern = "AKIA" + "1234567890ABCDEF"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/__wcs_not_found_probe__":
            return httpx.Response(500, text="Traceback (most recent call last): sqlite3.OperationalError")
        if request.url.path == "/" and "q" in request.url.params:
            return httpx.Response(200, text=f"Search results for {request.url.params['q']}")
        if request.url.path == "/" and "id" in request.url.params:
            return httpx.Response(500, text="SQLSyntaxError near quote")
        return httpx.Response(
            200,
            headers={
                "Access-Control-Allow-Origin": request.headers.get("Origin", ""),
                "Access-Control-Allow-Credentials": "true",
                "Content-Security-Policy": "default-src 'self' 'unsafe-inline'",
            },
            text=f"""
            <html><body>
              <form method="post" action="/update-profile"><input name="email" /></form>
              <script>const k = "{aws_sample_pattern}";</script>
            </body></html>
            """,
        )

    url = "https://vuln.example.test/"
    page = HttpPageResult(
        requested_url=url,
        final_url=url,
        status_code=200,
        headers={"content-security-policy": "default-src 'self' 'unsafe-inline'"},
        is_https=True,
        html_text=f"""
        <html><body>
          <form method="post" action="/update-profile"><input name="email" /></form>
          <script>const k = "{aws_sample_pattern}";</script>
        </body></html>
        """,
    )
    disc = parse_html_page(url, page.html_text, "vuln.example.test")
    policy = ScopePolicy(target_url=url, authorization_confirmed=True)
    validator = ScopeValidator(policy)
    egress = NetworkEgressPolicy(authorized_domains={"vuln.example.test"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        summary = await run_security_checks(
            client,
            url,
            [page],
            [disc],
            validator,
            egress,
            active_probing_enabled=True,
            resolve_dns=False,
        )

    assert len(summary.cors_misconfigurations) == 1
    assert len(summary.weak_csp_directives) >= 1
    assert summary.missing_permissions_policy is True
    assert len(summary.error_leakage_urls) >= 1
    assert len(summary.exposed_secrets_indicators) >= 1
    assert len(summary.csrf_missing_forms) == 1
    assert len(summary.xss_reflection_indicators) == 1
    assert len(summary.sqli_error_indicators) == 1


def test_tls_inspector_rejects_http_scheme() -> None:
    res = inspect_tls_endpoint("http://plain.example.test")
    assert res.inspected is False
    assert res.error is not None


def test_applicability_engine_hipaa_and_gdpr() -> None:
    eval_both = evaluate_applicability(
        ApplicabilityInput(
            hipaa_covered_entity=True,
            hipaa_handles_ephi=True,
            gdpr_targets_eu_individuals=True,
            gdpr_special_category_data=True,
        )
    )
    assert eval_both.hipaa_applicable == "APPLICABLE"
    assert eval_both.gdpr_applicable == "APPLICABLE"
    assert eval_both.recommended_framework_mode == "both"

    eval_none = evaluate_applicability(ApplicabilityInput(gdpr_processes_personal_data=False))
    assert eval_none.hipaa_applicable == "NOT_APPLICABLE"
    assert eval_none.gdpr_applicable == "NOT_APPLICABLE"
