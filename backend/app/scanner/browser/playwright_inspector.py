from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlsplit

from app.privacy.redaction.redactor import redact_text, redact_url
from app.scanner.scope_validator import ScopeValidator


@dataclass
class BrowserCookieInfo:
    name: str
    domain: str
    secure: bool
    http_only: bool
    same_site: str


@dataclass
class BrowserInspectionResult:
    executed: bool
    page_url: str
    rendered_title: str = ""
    pre_consent_cookies: list[BrowserCookieInfo] = field(default_factory=list)
    third_party_request_domains: list[str] = field(default_factory=list)
    cookie_banner_visible: bool = False
    reject_button_visible: bool = False
    accept_button_visible: bool = False
    withdrawal_control_visible: bool = False
    local_storage_keys: list[str] = field(default_factory=list)
    session_storage_keys: list[str] = field(default_factory=list)
    post_reject_cookies_count: Optional[int] = None
    post_reject_third_party_domains: list[str] = field(default_factory=list)
    post_accept_cookies_count: Optional[int] = None
    post_accept_third_party_domains: list[str] = field(default_factory=list)
    post_withdraw_cookies_count: Optional[int] = None
    persisted_after_reload: Optional[bool] = None
    error: Optional[str] = None


_REJECT_SELECTORS = [
    "button:has-text('Reject All')",
    "button:has-text('Reject all')",
    "button:has-text('Decline All')",
    "button:has-text('Necessary Only')",
    "button:has-text('Reject non-essential')",
    "[data-testid='cookie-reject']",
    "#reject-cookies",
]

_ACCEPT_SELECTORS = [
    "button:has-text('Accept All')",
    "button:has-text('Accept all')",
    "button:has-text('Allow All')",
    "button:has-text('I Accept')",
    "[data-testid='cookie-accept']",
    "#accept-cookies",
]

_WITHDRAW_SELECTORS = [
    "button:has-text('Withdraw Consent')",
    "a:has-text('Withdraw Consent')",
    "button:has-text('Cookie Settings')",
    "a:has-text('Cookie Preferences')",
    "[data-testid='cookie-withdraw']",
]


async def _try_click_any(page, selectors: list[str]) -> bool:
    for sel in selectors:
        try:
            loc = page.locator(sel).first
            if await loc.is_visible(timeout=500):
                await loc.click(timeout=1500)
                return True
        except Exception:
            continue
    return False


async def inspect_with_playwright(
    url: str,
    validator: ScopeValidator,
    *,
    timeout_ms: int = 8000,
    run_consent_state_machine: bool = True,
) -> BrowserInspectionResult:
    """
    Execute headless Chromium consent state-machine & storage inspection:
    1. Fresh context -> capture initial cookies, localStorage, sessionStorage, pre-consent 3rd-party requests.
    2. Identify Reject All / Accept All / Withdrawal controls.
    3. Test Reject All -> check optional trackers remain blocked -> reload & verify persistence.
    4. Fresh context -> test Accept All -> verify consent-dependent behavior & withdrawal control.
    """
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        return BrowserInspectionResult(
            executed=False,
            page_url=redact_url(url),
            error="Playwright package is not installed.",
        )

    parsed_root = urlsplit(url)
    root_host = (parsed_root.hostname or "").lower()
    pre_third_party: set[str] = set()

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)

            # Step 1: Fresh context before any consent interaction
            ctx1 = await browser.new_context(ignore_https_errors=False)
            page = await ctx1.new_page()

            async def _route_ctx1(route) -> None:
                req_url = route.request.url
                parsed_req = urlsplit(req_url)
                if parsed_req.scheme in {"data", "blob"}:
                    await route.continue_()
                    return
                req_host = (parsed_req.hostname or "").lower()
                if req_host and req_host != root_host and not req_host.endswith(f".{root_host}"):
                    pre_third_party.add(req_host)
                try:
                    validator.validate_url(
                        req_url,
                        allow_third_party=True,
                        resolve_dns=not validator.policy.allow_private_ips,
                    )
                    await route.continue_()
                except Exception:
                    await route.abort()

            await page.route("**/*", _route_ctx1)
            await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            await page.wait_for_timeout(400)

            rendered_title = await page.title()
            body_text = (await page.locator("body").inner_text(timeout=2000)).lower()

            banner_visible = any(
                k in body_text for k in ("cookie", "consent", "accept all", "manage cookies")
            )
            reject_visible = any(
                k in body_text for k in ("reject all", "decline all", "necessary only", "reject non-essential")
            )
            accept_visible = any(
                k in body_text for k in ("accept all", "allow all", "i accept")
            )
            withdraw_visible = any(
                k in body_text for k in ("withdraw consent", "cookie settings", "cookie preferences")
            )

            raw_cookies = await ctx1.cookies()
            cookies = [
                BrowserCookieInfo(
                    name=str(c.get("name", "")),
                    domain=str(c.get("domain", "")),
                    secure=bool(c.get("secure", False)),
                    http_only=bool(c.get("httpOnly", False)),
                    same_site=str(c.get("sameSite", "None")),
                )
                for c in raw_cookies
            ]

            ls_keys = await page.evaluate("() => Object.keys(window.localStorage || {})")
            ss_keys = await page.evaluate("() => Object.keys(window.sessionStorage || {})")

            post_reject_cookies_count: Optional[int] = None
            post_reject_domains: set[str] = set()
            persisted_after_reload: Optional[bool] = None

            # Step 2: Test Reject All + reload persistence
            if run_consent_state_machine and reject_visible:
                reject_track: set[str] = set()
                await page.unroute("**/*")

                async def _route_reject(route) -> None:
                    req_url = route.request.url
                    parsed_req = urlsplit(req_url)
                    if parsed_req.scheme in {"data", "blob"}:
                        await route.continue_()
                        return
                    req_host = (parsed_req.hostname or "").lower()
                    if req_host and req_host != root_host and not req_host.endswith(f".{root_host}"):
                        reject_track.add(req_host)
                    try:
                        validator.validate_url(
                            req_url,
                            allow_third_party=True,
                            resolve_dns=not validator.policy.allow_private_ips,
                        )
                        await route.continue_()
                    except Exception:
                        await route.abort()

                await page.route("**/*", _route_reject)
                if await _try_click_any(page, _REJECT_SELECTORS):
                    await page.wait_for_timeout(300)
                    post_reject_cookies_count = len(await ctx1.cookies())
                    await page.reload(wait_until="domcontentloaded", timeout=timeout_ms)
                    await page.wait_for_timeout(300)
                    post_reject_domains = set(reject_track)
                    post_reload_text = (await page.locator("body").inner_text(timeout=1500)).lower()
                    persisted_after_reload = "accept all" not in post_reload_text

            await ctx1.close()

            # Step 3: Fresh context to test Accept All + Withdrawal
            post_accept_cookies_count: Optional[int] = None
            post_accept_domains: set[str] = set()
            post_withdraw_cookies_count: Optional[int] = None

            if run_consent_state_machine and accept_visible:
                ctx2 = await browser.new_context(ignore_https_errors=False)
                page2 = await ctx2.new_page()

                async def _route_accept(route) -> None:
                    req_url = route.request.url
                    parsed_req = urlsplit(req_url)
                    if parsed_req.scheme in {"data", "blob"}:
                        await route.continue_()
                        return
                    req_host = (parsed_req.hostname or "").lower()
                    if req_host and req_host != root_host and not req_host.endswith(f".{root_host}"):
                        post_accept_domains.add(req_host)
                    try:
                        validator.validate_url(
                            req_url,
                            allow_third_party=True,
                            resolve_dns=not validator.policy.allow_private_ips,
                        )
                        await route.continue_()
                    except Exception:
                        await route.abort()

                await page2.route("**/*", _route_accept)
                await page2.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
                await page2.wait_for_timeout(300)
                if await _try_click_any(page2, _ACCEPT_SELECTORS):
                    await page2.wait_for_timeout(300)
                    post_accept_cookies_count = len(await ctx2.cookies())
                    if await _try_click_any(page2, _WITHDRAW_SELECTORS):
                        await page2.wait_for_timeout(200)
                        await _try_click_any(page2, _REJECT_SELECTORS)
                        post_withdraw_cookies_count = len(await ctx2.cookies())
                await ctx2.close()

            await browser.close()

            return BrowserInspectionResult(
                executed=True,
                page_url=redact_url(url),
                rendered_title=redact_text(rendered_title, max_length=200),
                pre_consent_cookies=cookies,
                third_party_request_domains=sorted(pre_third_party),
                cookie_banner_visible=banner_visible,
                reject_button_visible=reject_visible,
                accept_button_visible=accept_visible,
                withdrawal_control_visible=withdraw_visible,
                local_storage_keys=[str(k) for k in (ls_keys or [])][:50],
                session_storage_keys=[str(k) for k in (ss_keys or [])][:50],
                post_reject_cookies_count=post_reject_cookies_count,
                post_reject_third_party_domains=sorted(post_reject_domains),
                post_accept_cookies_count=post_accept_cookies_count,
                post_accept_third_party_domains=sorted(post_accept_domains),
                post_withdraw_cookies_count=post_withdraw_cookies_count,
                persisted_after_reload=persisted_after_reload,
            )
    except Exception as exc:
        return BrowserInspectionResult(
            executed=False,
            page_url=redact_url(url),
            third_party_request_domains=sorted(pre_third_party),
            error=redact_text(str(exc), max_length=400),
        )
