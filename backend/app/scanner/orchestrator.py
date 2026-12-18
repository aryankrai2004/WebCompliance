from __future__ import annotations

import asyncio
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Optional
from urllib.parse import urlsplit

import httpx

from app.core.config import get_settings
from app.privacy.network.egress_policy import NetworkEgressPolicy
from app.privacy.redaction.redactor import redact_text, redact_url
from app.scanner.browser.playwright_inspector import (
    BrowserInspectionResult,
    inspect_with_playwright,
)
from app.scanner.browser.synthetic_auth_runner import (
    EphemeralSyntheticAccount,
    SyntheticAuthResult,
    run_synthetic_auth_workflow,
)
from app.scanner.crawler.html_parser import PageDiscovery, parse_html_page
from app.scanner.discovery.openapi_inspector import (
    OpenApiInspectionResult,
    inspect_openapi_spec,
)
from app.scanner.http.http_analyzer import HttpPageResult, fetch_with_scope
from app.scanner.http.security_analyzer import SecurityFindingsSummary, run_security_checks
from app.scanner.http.tls_inspector import TlsInspectionResult, inspect_tls_endpoint
from app.scanner.integrations.zap_client import ZapScanResult, run_local_zap_scan
from app.scanner.scope_validator import ScopePolicy, ScopeValidator


@dataclass
class ScanCrawlContext:
    target_url: str
    root_host: str
    http_pages: list[HttpPageResult] = field(default_factory=list)
    discoveries: list[PageDiscovery] = field(default_factory=list)
    tls_result: Optional[TlsInspectionResult] = None
    security_summary: Optional[SecurityFindingsSummary] = None
    browser_result: Optional[BrowserInspectionResult] = None
    synthetic_auth_result: Optional[SyntheticAuthResult] = None
    openapi_result: Optional[OpenApiInspectionResult] = None
    zap_result: Optional[ZapScanResult] = None
    http_redirects_to_https: Optional[bool] = None
    cancelled: bool = False


ProgressCallback = Callable[[str, int, int, str, str], None]


async def _wait_if_paused(
    should_pause: Optional[Callable[[], bool]],
    should_cancel: Optional[Callable[[], bool]],
) -> bool:
    """Cooperatively pause until resumed or cancelled. Returns True if cancelled."""
    if not should_pause:
        return bool(should_cancel and should_cancel())
    while should_pause():
        if should_cancel and should_cancel():
            return True
        await asyncio.sleep(0.5)
    return bool(should_cancel and should_cancel())


async def run_scan_pipeline(
    policy: ScopePolicy,
    *,
    use_browser: bool = True,
    run_consent_state_machine: bool = True,
    active_security_probing: bool = False,
    allow_zap_active: bool = False,
    openapi_spec_raw: Optional[str] = None,
    synthetic_account: Optional[EphemeralSyntheticAccount] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    resolve_dns: bool = True,
    should_pause: Optional[Callable[[], bool]] = None,
    should_cancel: Optional[Callable[[], bool]] = None,
    on_progress: Optional[ProgressCallback] = None,
) -> ScanCrawlContext:
    """
    Execute the full multi-stage website assessment pipeline:
    1. Target, scope, egress policy & TLS inspection
    2. Bounded HTTP + HTML discovery crawl
    3. Application/API security checks + optional local OWASP ZAP
    4. Playwright browser consent state-machine & storage inspection
    5. Ephemeral synthetic authentication & cross-account checks (when provided)
    6. OpenAPI specification inspection
    """
    settings = get_settings()
    validator = ScopeValidator(policy)
    validator.require_authorization()

    validated_root = validator.validate_url(policy.target_url, resolve_dns=resolve_dns)
    egress_policy = NetworkEgressPolicy(
        authorized_domains=set(validator.authorized_domains),
        approved_third_party_domains=set(validator.approved_third_party),
        local_privacy_mode=settings.local_privacy_mode_enabled,
        allow_ollama_loopback=settings.ollama_enabled,
    )
    egress_policy.assert_allowed(validated_root.url, purpose="scan")

    ctx = ScanCrawlContext(target_url=validated_root.url, root_host=validated_root.hostname)

    # TLS inspection (skip live socket when using mock HTTP transport)
    if transport is None and validated_root.scheme == "https":
        ctx.tls_result = inspect_tls_endpoint(
            validated_root.url,
            timeout_seconds=min(5.0, policy.request_timeout_ms / 1000.0),
        )

    if on_progress:
        on_progress(
            "Target Validation",
            15,
            0,
            "PASS",
            f"Validated authorized scope and egress policy for {ctx.root_host}.",
        )

    client_kwargs: dict[str, object] = {
        "headers": {"User-Agent": "WebComplianceScanner/2.0 (Local Assessment)"},
        "verify": True,
    }
    if transport is not None:
        client_kwargs["transport"] = transport

    async with httpx.AsyncClient(**client_kwargs) as client:  # type: ignore[arg-type]
        if validated_root.scheme == "https" and 80 in policy.allowed_ports:
            http_probe_url = f"http://{validated_root.hostname}{urlsplit(validated_root.url).path or '/'}"
            try:
                egress_policy.assert_allowed(http_probe_url, purpose="scan")
                probe_resp = await client.get(
                    http_probe_url,
                    follow_redirects=False,
                    timeout=min(5.0, policy.request_timeout_ms / 1000.0),
                )
                loc = probe_resp.headers.get("location", "")
                ctx.http_redirects_to_https = (
                    probe_resp.is_redirect and loc.lower().startswith("https://")
                )
            except Exception:
                ctx.http_redirects_to_https = None

        queue: deque[tuple[str, int]] = deque([(validated_root.url, 0)])
        visited: set[str] = set()
        rate_delay = 1.0 / max(1.0, settings.scanner_rate_limit_rps)

        while queue and len(ctx.http_pages) < policy.max_pages:
            if await _wait_if_paused(should_pause, should_cancel):
                ctx.cancelled = True
                if on_progress:
                    on_progress("Cancelled", 100, len(ctx.http_pages), "WARN", "Scan cancelled by operator.")
                return ctx

            url, depth = queue.popleft()
            normalized_key = url.split("#", 1)[0].rstrip("/") or url
            if normalized_key in visited or depth > policy.max_depth:
                continue
            visited.add(normalized_key)

            try:
                egress_policy.assert_allowed(url, purpose="scan")
                validator.validate_url(url, resolve_dns=resolve_dns)
            except Exception as exc:
                if on_progress:
                    on_progress(
                        "HTTP & Discovery",
                        min(55, 20 + len(ctx.http_pages)),
                        len(ctx.http_pages),
                        "WARN",
                        f"Skipped out-of-scope URL {redact_url(url)}: {redact_text(str(exc), 120)}",
                    )
                continue

            page_res = await fetch_with_scope(
                client,
                url,
                validator,
                resolve_dns=resolve_dns,
                egress_policy=egress_policy,
            )
            ctx.http_pages.append(page_res)

            if page_res.html_text:
                disc = parse_html_page(page_res.final_url or url, page_res.html_text, ctx.root_host)
                ctx.discoveries.append(disc)
                if depth < policy.max_depth:
                    for link in disc.internal_links:
                        link_key = link.rstrip("/") or link
                        if link_key not in visited and len(visited) + len(queue) < policy.max_pages * 2:
                            queue.append((link, depth + 1))

            if on_progress:
                pct = min(55, 20 + int((len(ctx.http_pages) / max(1, policy.max_pages)) * 35))
                on_progress(
                    "HTTP & Discovery",
                    pct,
                    len(ctx.http_pages),
                    "INFO",
                    f"Inspected {redact_url(url)} (HTTP {page_res.status_code}).",
                )

            if queue and transport is None:
                await asyncio.sleep(rate_delay)

        # Stage 3: Security checks (CORS, headers, CSRF, error leakage, secrets, optional probes)
        if await _wait_if_paused(should_pause, should_cancel):
            ctx.cancelled = True
            return ctx
        if on_progress:
            on_progress("Security Analysis", 65, len(ctx.http_pages), "INFO", "Running CORS, headers, CSRF, and leakage checks.")

        ctx.security_summary = await run_security_checks(
            client,
            validated_root.url,
            ctx.http_pages,
            ctx.discoveries,
            validator,
            egress_policy,
            active_probing_enabled=active_security_probing,
            resolve_dns=resolve_dns,
        )

    # Optional Local OWASP ZAP integration
    if settings.zap_enabled and transport is None:
        ctx.zap_result = await run_local_zap_scan(validated_root.url, allow_active=allow_zap_active)

    # Stage 4: Playwright browser consent state-machine & storage inspection
    if use_browser and transport is None:
        if await _wait_if_paused(should_pause, should_cancel):
            ctx.cancelled = True
            return ctx
        if on_progress:
            on_progress(
                "Browser Inspection",
                75,
                len(ctx.http_pages),
                "INFO",
                "Running Playwright consent state machine & storage inspection.",
            )
        ctx.browser_result = await inspect_with_playwright(
            validated_root.url,
            validator,
            timeout_ms=policy.request_timeout_ms,
            run_consent_state_machine=run_consent_state_machine,
        )
    elif use_browser and transport is not None:
        ctx.browser_result = BrowserInspectionResult(
            executed=False,
            page_url=validated_root.url,
            error="Skipped browser launch in mock HTTP transport test mode.",
        )

    # Stage 5: Ephemeral synthetic auth testing
    if synthetic_account is not None:
        if await _wait_if_paused(should_pause, should_cancel):
            ctx.cancelled = True
            return ctx
        if on_progress:
            on_progress(
                "Synthetic Auth",
                82,
                len(ctx.http_pages),
                "INFO",
                "Running ephemeral synthetic authentication & isolation checks.",
            )
        ctx.synthetic_auth_result = await run_synthetic_auth_workflow(
            synthetic_account,
            validator,
            transport=transport,
            resolve_dns=resolve_dns,
        )

    # Stage 6: OpenAPI specification inspection
    if openapi_spec_raw:
        if on_progress:
            on_progress("API Discovery", 86, len(ctx.http_pages), "INFO", "Inspecting OpenAPI specification.")
        ctx.openapi_result = inspect_openapi_spec(openapi_spec_raw)

    return ctx
