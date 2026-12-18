from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

import httpx

from app.core.config import get_settings


@dataclass
class ZapAlertSummary:
    alert: str
    risk: str
    url: str
    cweid: str = ""


@dataclass
class ZapScanResult:
    enabled: bool
    executed: bool
    mode: str = "disabled"
    alerts: list[ZapAlertSummary] = field(default_factory=list)
    error: Optional[str] = None


async def run_local_zap_scan(
    target_url: str,
    *,
    allow_active: bool = False,
) -> ZapScanResult:
    """
    Optional local OWASP ZAP daemon connector.
    Connects strictly to local loopback ZAP_BASE_URL when ZAP_ENABLED=true.
    Passive alerts run by default when enabled; active scan requires explicit allow_active=True.
    """
    settings = get_settings()
    if not settings.zap_enabled:
        return ZapScanResult(
            enabled=False,
            executed=False,
            mode="disabled",
            error="OWASP ZAP integration is disabled (ZAP_ENABLED=false).",
        )

    parsed_zap = urlparse(settings.zap_base_url)
    if (parsed_zap.hostname or "").lower() not in {"127.0.0.1", "localhost"}:
        return ZapScanResult(
            enabled=True,
            executed=False,
            mode="blocked",
            error="ZAP_BASE_URL must point to local loopback (127.0.0.1 or localhost).",
        )

    params_base = {"apikey": settings.zap_api_key} if settings.zap_api_key else {}
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            # Trigger passive spider/access via ZAP core API
            await client.get(
                f"{settings.zap_base_url.rstrip('/')}/JSON/core/action/accessUrl/",
                params={**params_base, "url": target_url, "followRedirects": "true"},
            )
            if allow_active:
                await client.get(
                    f"{settings.zap_base_url.rstrip('/')}/JSON/ascan/action/scan/",
                    params={**params_base, "url": target_url, "recurse": "true"},
                )

            alerts_resp = await client.get(
                f"{settings.zap_base_url.rstrip('/')}/JSON/core/view/alerts/",
                params={**params_base, "baseurl": target_url, "start": "0", "count": "50"},
            )
            data = alerts_resp.json()
            raw_alerts = data.get("alerts", []) if isinstance(data, dict) else []
            alerts = [
                ZapAlertSummary(
                    alert=str(a.get("alert", "")),
                    risk=str(a.get("risk", "")),
                    url=str(a.get("url", "")),
                    cweid=str(a.get("cweid", "")),
                )
                for a in raw_alerts
            ]
            return ZapScanResult(
                enabled=True,
                executed=True,
                mode="active+passive" if allow_active else "passive",
                alerts=alerts,
            )
    except Exception as exc:
        return ZapScanResult(
            enabled=True,
            executed=False,
            mode="unavailable",
            error=f"Local OWASP ZAP daemon unavailable: {exc}",
        )
