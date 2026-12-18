from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urljoin

import httpx

from app.core.config import get_settings
from app.core.exceptions import ScopeViolationError
from app.privacy.network.egress_policy import NetworkEgressPolicy
from app.privacy.redaction.redactor import redact_headers, redact_text, redact_url
from app.scanner.scope_validator import ScopeValidator


@dataclass
class CookieObservation:
    name: str
    secure: bool
    http_only: bool
    same_site: str
    raw_flags_redacted: str


@dataclass
class HttpPageResult:
    requested_url: str
    final_url: str
    status_code: int
    redirect_chain: list[str] = field(default_factory=list)
    headers: dict[str, str] = field(default_factory=dict)
    redacted_headers: dict[str, str] = field(default_factory=dict)
    cookies: list[CookieObservation] = field(default_factory=list)
    content_type: str = ""
    html_text: str = ""
    is_https: bool = False
    http_redirects_to_https: Optional[bool] = None
    error: Optional[str] = None


def parse_set_cookie_headers(raw_values: list[str]) -> list[CookieObservation]:
    """Parse Set-Cookie headers while redacting cookie values."""
    observations: list[CookieObservation] = []
    for raw in raw_values:
        parts = [p.strip() for p in raw.split(";") if p.strip()]
        if not parts:
            continue
        name = parts[0].split("=", 1)[0].strip()
        flags_lower = {p.lower(): p for p in parts[1:]}
        secure = "secure" in flags_lower
        http_only = "httponly" in flags_lower
        same_site = "Unspecified"
        for k_low, orig in flags_lower.items():
            if k_low.startswith("samesite="):
                same_site = orig.split("=", 1)[1].strip()
                break
        flags_only = "; ".join(parts[1:])
        observations.append(
            CookieObservation(
                name=name,
                secure=secure,
                http_only=http_only,
                same_site=same_site,
                raw_flags_redacted=f"{name}=[REDACTED]; {flags_only}" if flags_only else f"{name}=[REDACTED]",
            )
        )
    return observations


async def fetch_with_scope(
    client: httpx.AsyncClient,
    url: str,
    validator: ScopeValidator,
    *,
    method: str = "GET",
    resolve_dns: bool = True,
    egress_policy: NetworkEgressPolicy | None = None,
) -> HttpPageResult:
    """Perform a bounded, scope-enforced HTTP request validating every redirect hop."""
    current_url = url
    redirect_chain: list[str] = []

    for _ in range(validator.policy.max_redirects + 1):
        if egress_policy is not None:
            egress_policy.assert_allowed(current_url, purpose="scan")
        validator.validate_url(current_url, resolve_dns=resolve_dns)
        max_bytes = max(250_000, int(get_settings().max_http_response_bytes))
        try:
            async with client.stream(
                method,
                current_url,
                follow_redirects=False,
                timeout=validator.policy.request_timeout_ms / 1000.0,
            ) as response:
                if response.is_redirect and "location" in response.headers:
                    next_url = urljoin(current_url, response.headers["location"])
                    redirect_chain.append(current_url)
                    try:
                        validator.validate_url(next_url, resolve_dns=resolve_dns)
                    except ScopeViolationError as exc:
                        return HttpPageResult(
                            requested_url=redact_url(url),
                            final_url=redact_url(next_url),
                            status_code=response.status_code,
                            redirect_chain=[redact_url(u) for u in redirect_chain],
                            is_https=next_url.lower().startswith("https://"),
                            error=f"Redirect blocked by scope policy: {exc.message}",
                        )
                    current_url = next_url
                    continue

                headers_lower = {k.lower(): v for k, v in response.headers.items()}
                set_cookie_list = response.headers.get_list("set-cookie")
                content_type = headers_lower.get("content-type", "")
                ct_lower = content_type.lower()
                is_text_like = (
                    not ct_lower
                    or "html" in ct_lower
                    or "text/" in ct_lower
                    or "json" in ct_lower
                    or "xml" in ct_lower
                )

                html_text = ""
                if is_text_like:
                    cl_header = headers_lower.get("content-length", "").strip()
                    if cl_header.isdigit() and int(cl_header) > max_bytes * 4:
                        return HttpPageResult(
                            requested_url=redact_url(url),
                            final_url=redact_url(current_url),
                            status_code=response.status_code,
                            redirect_chain=[redact_url(u) for u in redirect_chain],
                            headers=headers_lower,
                            redacted_headers=redact_headers(dict(response.headers.items())),
                            cookies=parse_set_cookie_headers(set_cookie_list),
                            content_type=content_type,
                            is_https=current_url.lower().startswith("https://"),
                            error=f"Response aborted: Content-Length exceeds {max_bytes * 4} bytes limit.",
                        )
                    buf = bytearray()
                    async for chunk in response.aiter_bytes():
                        remaining = min(250_000, max_bytes) - len(buf)
                        if remaining <= 0:
                            break
                        buf.extend(chunk[:remaining])
                        if len(buf) >= min(250_000, max_bytes):
                            break
                    encoding = response.encoding or "utf-8"
                    html_text = bytes(buf).decode(encoding, errors="replace")

                return HttpPageResult(
                    requested_url=redact_url(url),
                    final_url=redact_url(current_url),
                    status_code=response.status_code,
                    redirect_chain=[redact_url(u) for u in redirect_chain],
                    headers=headers_lower,
                    redacted_headers=redact_headers(dict(response.headers.items())),
                    cookies=parse_set_cookie_headers(set_cookie_list),
                    content_type=content_type,
                    html_text=html_text,
                    is_https=current_url.lower().startswith("https://"),
                )
        except httpx.HTTPError as exc:
            return HttpPageResult(
                requested_url=redact_url(url),
                final_url=redact_url(current_url),
                status_code=0,
                redirect_chain=[redact_url(u) for u in redirect_chain],
                is_https=current_url.lower().startswith("https://"),
                error=redact_text(str(exc)),
            )

    return HttpPageResult(
        requested_url=redact_url(url),
        final_url=redact_url(current_url),
        status_code=0,
        redirect_chain=[redact_url(u) for u in redirect_chain],
        is_https=current_url.lower().startswith("https://"),
        error=f"Exceeded maximum redirect limit ({validator.policy.max_redirects}).",
    )
