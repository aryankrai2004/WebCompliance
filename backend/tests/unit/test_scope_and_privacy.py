from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from app.core.exceptions import AuthorizationRequiredError, PrivacyPolicyError, ScopeViolationError
from app.privacy.network.egress_policy import NetworkEgressPolicy
from app.privacy.redaction.redactor import redact_headers, redact_text, redact_url
from app.privacy.storage.local_storage import resolve_safe_local_path
from app.scanner.discovery.openapi_inspector import inspect_openapi_spec
from app.scanner.http.http_analyzer import fetch_with_scope
from app.scanner.scope_validator import ScopePolicy, ScopeValidator


def test_authorization_required_blocks_unconfirmed_scan() -> None:
    policy = ScopePolicy(target_url="https://example.org", authorization_confirmed=False)
    validator = ScopeValidator(policy)
    with pytest.raises(AuthorizationRequiredError):
        validator.require_authorization()


def test_ssrf_blocks_loopback_private_and_metadata_ips() -> None:
    for blocked in (
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "http://192.168.1.10/",
    ):
        policy = ScopePolicy(
            target_url=blocked,
            authorization_confirmed=True,
            allow_private_ips=False,
        )
        validator = ScopeValidator(policy)
        with pytest.raises(ScopeViolationError):
            validator.validate_url(blocked, resolve_dns=True)


def test_scope_blocks_out_of_domain_and_excluded_paths() -> None:
    policy = ScopePolicy(
        target_url="https://portal.example.org",
        authorization_confirmed=True,
        authorized_domains={"portal.example.org"},
        excluded_paths=["/admin", "/logout"],
    )
    validator = ScopeValidator(policy)
    with pytest.raises(ScopeViolationError):
        validator.validate_url("https://evil.example.net/steal", resolve_dns=False)
    with pytest.raises(ScopeViolationError):
        validator.validate_url("https://portal.example.org/admin/users", resolve_dns=False)


@pytest.mark.asyncio
async def test_redirect_escape_to_out_of_scope_domain_is_blocked() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "portal.example.org":
            return httpx.Response(302, headers={"Location": "https://outside.attacker.example/trap"})
        return httpx.Response(200, text="should never reach")

    policy = ScopePolicy(
        target_url="https://portal.example.org",
        authorization_confirmed=True,
        authorized_domains={"portal.example.org"},
    )
    validator = ScopeValidator(policy)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        res = await fetch_with_scope(client, "https://portal.example.org", validator, resolve_dns=False)
    assert res.error is not None
    assert "scope policy" in res.error.lower()


def test_redaction_scrubs_secrets_tokens_and_phi_params() -> None:
    raw_url = "https://clinic.example.org/intake?patient_id=99812&dob=1980-05-01&page=2"
    cleaned_url = redact_url(raw_url)
    assert "99812" not in cleaned_url
    assert "1980-05-01" not in cleaned_url
    assert "page=2" in cleaned_url

    raw_text = "Authorization: Bearer supersecret123456 email alice@clinic.org ssn 123-45-6789"
    cleaned_text = redact_text(raw_text)
    assert "supersecret123456" not in cleaned_text
    assert "alice@clinic.org" not in cleaned_text
    assert "123-45-6789" not in cleaned_text

    hdrs = redact_headers({"Set-Cookie": "sid=abc123xyz; Secure; HttpOnly", "Server": "nginx"})
    assert "abc123xyz" not in hdrs["Set-Cookie"]
    assert "Secure" in hdrs["Set-Cookie"]


def test_path_traversal_blocked_in_local_storage(tmp_path: Path) -> None:
    safe = resolve_safe_local_path(tmp_path, "report-1.pdf")
    assert safe.parent == tmp_path.resolve()
    with pytest.raises(PrivacyPolicyError):
        resolve_safe_local_path(tmp_path, "..")


def test_network_egress_policy_blocks_unapproved_external_requests() -> None:
    guard = NetworkEgressPolicy(
        authorized_domains={"portal.example.org"},
        approved_third_party_domains={"cdn.example.org"},
        allow_ollama_loopback=False,
    )
    assert guard.check_outbound_url("https://portal.example.org/home", purpose="scan").allowed
    assert not guard.check_outbound_url("https://telemetry.vendor.io/collect", purpose="telemetry").allowed
    assert not guard.check_outbound_url("http://127.0.0.1:11434/api/generate", purpose="ollama").allowed


def test_openapi_inspector_flags_unauthenticated_endpoints() -> None:
    spec = """
    {
      "openapi": "3.0.0",
      "info": {"title": "Patient API", "version": "1.0"},
      "components": {"securitySchemes": {"bearerAuth": {"type": "http", "scheme": "bearer"}}},
      "paths": {
        "/patients": {
          "get": {"summary": "List patients", "responses": {"200": {"description": "ok"}}}
        },
        "/records": {
          "get": {"security": [{"bearerAuth": []}], "responses": {"200": {"description": "ok"}}}
        }
      }
    }
    """
    res = inspect_openapi_spec(spec)
    assert res.parsed is True
    assert "GET /patients" in res.unauthenticated_endpoints
    assert "GET /records" not in res.unauthenticated_endpoints


@pytest.mark.asyncio
async def test_streaming_response_size_limit_prevents_unbounded_body() -> None:
    def oversized_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, headers={"Content-Type": "text/html"}, text="A" * 400_000)

    policy = ScopePolicy(
        target_url="https://portal.example.org",
        authorization_confirmed=True,
        authorized_domains={"portal.example.org"},
    )
    validator = ScopeValidator(policy)
    async with httpx.AsyncClient(transport=httpx.MockTransport(oversized_handler)) as client:
        res = await fetch_with_scope(client, "https://portal.example.org", validator, resolve_dns=False)
    assert res.status_code == 200
    assert len(res.html_text) == 250_000
