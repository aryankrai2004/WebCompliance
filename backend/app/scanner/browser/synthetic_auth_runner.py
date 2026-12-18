from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

import httpx

from app.privacy.redaction.redactor import redact_text, redact_url
from app.scanner.http.http_analyzer import CookieObservation, parse_set_cookie_headers
from app.scanner.scope_validator import ScopeValidator


@dataclass
class EphemeralSyntheticAccount:
    """
    Volatile in-memory synthetic credentials.
    NEVER persisted to SQLite, logs, localStorage, or reports.
    """

    login_url: str
    username_field: str = "username"
    password_field: str = "password"
    username: str = ""
    password: str = ""
    logout_url: Optional[str] = None
    profile_url: Optional[str] = None
    protected_resource_url: Optional[str] = None
    cross_account_resource_url: Optional[str] = None
    dsar_export_url: Optional[str] = None


@dataclass
class SyntheticAuthResult:
    executed: bool
    login_succeeded: bool = False
    session_cookies: list[CookieObservation] = field(default_factory=list)
    session_rotated_on_login: Optional[bool] = None
    logout_invalidated_session: Optional[bool] = None
    profile_accessible: Optional[bool] = None
    cross_account_isolation_passed: Optional[bool] = None
    dsar_export_accessible: Optional[bool] = None
    notes: list[str] = field(default_factory=list)
    error: Optional[str] = None


async def run_synthetic_auth_workflow(
    account: EphemeralSyntheticAccount,
    validator: ScopeValidator,
    *,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    resolve_dns: bool = True,
) -> SyntheticAuthResult:
    """
    Execute bounded, non-destructive authenticated checks with ephemeral synthetic credentials.
    Credentials are kept solely in volatile memory during execution.
    """
    if not account.login_url or not account.username or not account.password:
        return SyntheticAuthResult(
            executed=False,
            error="Incomplete synthetic account configuration.",
        )

    validator.require_authorization()
    validator.validate_url(account.login_url, resolve_dns=resolve_dns)

    client_kwargs: dict[str, object] = {"verify": True}
    if transport is not None:
        client_kwargs["transport"] = transport

    result = SyntheticAuthResult(executed=True)

    try:
        async with httpx.AsyncClient(**client_kwargs) as client:  # type: ignore[arg-type]
            # Capture any pre-login session cookie
            pre_resp = await client.get(
                account.login_url,
                follow_redirects=False,
                timeout=validator.policy.request_timeout_ms / 1000.0,
            )
            pre_cookies = dict(client.cookies)

            # Submit synthetic login
            login_resp = await client.post(
                account.login_url,
                data={
                    account.username_field: account.username,
                    account.password_field: account.password,
                },
                follow_redirects=False,
                timeout=validator.policy.request_timeout_ms / 1000.0,
            )

            set_cookies = parse_set_cookie_headers(login_resp.headers.get_list("set-cookie"))
            result.session_cookies = set_cookies
            post_cookies = dict(client.cookies)
            result.login_succeeded = login_resp.status_code in {200, 201, 204, 302, 303} and (
                bool(post_cookies) or bool(set_cookies)
            )
            if pre_cookies and post_cookies:
                result.session_rotated_on_login = pre_cookies != post_cookies
            elif post_cookies:
                result.session_rotated_on_login = True

            # Check authenticated profile endpoint
            if account.profile_url:
                validator.validate_url(account.profile_url, resolve_dns=resolve_dns)
                prof_resp = await client.get(
                    account.profile_url,
                    follow_redirects=False,
                    timeout=validator.policy.request_timeout_ms / 1000.0,
                )
                result.profile_accessible = prof_resp.status_code == 200
                result.notes.append(
                    f"Authenticated profile endpoint {redact_url(account.profile_url)} returned HTTP {prof_resp.status_code}."
                )

            # Check cross-account isolation (IDOR / BOLA)
            if account.cross_account_resource_url:
                validator.validate_url(account.cross_account_resource_url, resolve_dns=resolve_dns)
                idor_resp = await client.get(
                    account.cross_account_resource_url,
                    follow_redirects=False,
                    timeout=validator.policy.request_timeout_ms / 1000.0,
                )
                # Isolated if server rejects with 401/403/404
                result.cross_account_isolation_passed = idor_resp.status_code in {401, 403, 404}
                result.notes.append(
                    f"Cross-account isolation check at {redact_url(account.cross_account_resource_url)} returned HTTP {idor_resp.status_code}."
                )

            # Check DSAR export endpoint (read-only)
            if account.dsar_export_url:
                validator.validate_url(account.dsar_export_url, resolve_dns=resolve_dns)
                dsar_resp = await client.get(
                    account.dsar_export_url,
                    follow_redirects=False,
                    timeout=validator.policy.request_timeout_ms / 1000.0,
                )
                result.dsar_export_accessible = dsar_resp.status_code == 200
                result.notes.append(
                    f"DSAR export endpoint {redact_url(account.dsar_export_url)} returned HTTP {dsar_resp.status_code}."
                )

            # Logout & verify session invalidation
            if account.logout_url and account.profile_url:
                validator.validate_url(account.logout_url, resolve_dns=resolve_dns)
                await client.post(
                    account.logout_url,
                    follow_redirects=False,
                    timeout=validator.policy.request_timeout_ms / 1000.0,
                )
                after_logout = await client.get(
                    account.profile_url,
                    follow_redirects=False,
                    timeout=validator.policy.request_timeout_ms / 1000.0,
                )
                result.logout_invalidated_session = after_logout.status_code in {401, 403, 302}
                result.notes.append(
                    f"Post-logout profile check returned HTTP {after_logout.status_code}."
                )

            _ = pre_resp
            return result
    except Exception as exc:
        result.error = redact_text(str(exc), 300)
        return result
