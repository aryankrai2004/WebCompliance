from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass, field
from typing import Iterable
from urllib.parse import urlsplit

from app.core.exceptions import AuthorizationRequiredError, ScopeViolationError


@dataclass
class ScopePolicy:
    target_url: str
    authorization_confirmed: bool
    authorized_domains: set[str] = field(default_factory=set)
    approved_third_party_domains: set[str] = field(default_factory=set)
    allowed_paths: list[str] = field(default_factory=list)
    excluded_paths: list[str] = field(default_factory=list)
    allowed_ports: set[int] = field(default_factory=lambda: {80, 443})
    allow_private_ips: bool = False
    max_pages: int = 150
    max_depth: int = 4
    max_redirects: int = 5
    request_timeout_ms: int = 8000


@dataclass(frozen=True)
class ValidatedTarget:
    url: str
    scheme: str
    hostname: str
    port: int
    resolved_ips: list[str]


def _normalize_domain_list(domains: Iterable[str]) -> set[str]:
    result: set[str] = set()
    for item in domains:
        cleaned = item.strip().lower().lstrip("*.")
        if cleaned:
            result.add(cleaned)
    return result


def parse_domain_csv(raw: str) -> set[str]:
    return _normalize_domain_list(raw.split(","))


def is_ip_restricted(ip_str: str) -> bool:
    """Return True if IP is loopback, private, link-local, multicast, reserved, or unspecified."""
    ip_obj = ipaddress.ip_address(ip_str)
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def resolve_and_validate_host(
    hostname: str,
    port: int,
    allow_private_ips: bool = False,
) -> list[str]:
    """Resolve DNS and block private/loopback/metadata IPs unless explicitly permitted."""
    try:
        ipaddress.ip_address(hostname)
        ips = [hostname]
    except ValueError:
        try:
            addr_info = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise ScopeViolationError(
                f"DNS resolution failed for '{hostname}'.",
                details={"hostname": hostname},
            ) from exc
        ips = sorted({info[4][0] for info in addr_info if info[4]})

    if not ips:
        raise ScopeViolationError(f"No IP addresses resolved for '{hostname}'.")

    if not allow_private_ips:
        for ip_str in ips:
            if is_ip_restricted(ip_str):
                raise ScopeViolationError(
                    f"Target host '{hostname}' resolved to restricted IP '{ip_str}' (SSRF protection).",
                    details={"hostname": hostname, "ip": ip_str},
                )

    return ips


class ScopeValidator:
    """Enforces authorization, SSRF protection, domain/path scope, and redirect safety."""

    def __init__(self, policy: ScopePolicy) -> None:
        self.policy = policy
        parsed = urlsplit(policy.target_url.strip())
        if not parsed.hostname:
            raise ScopeViolationError("Target URL must include a valid hostname.")
        self.root_host = parsed.hostname.lower()
        self.authorized_domains = set(policy.authorized_domains) | {self.root_host}
        self.approved_third_party = set(policy.approved_third_party_domains)
        self._dns_cache: dict[tuple[str, int], list[str]] = {}

    def require_authorization(self) -> None:
        if not self.policy.authorization_confirmed:
            raise AuthorizationRequiredError(
                "Explicit website testing authorization confirmation is required before scanning."
            )

    def validate_url(
        self,
        url: str,
        *,
        allow_third_party: bool = False,
        resolve_dns: bool = True,
    ) -> ValidatedTarget:
        parsed = urlsplit(url.strip())
        scheme = parsed.scheme.lower()
        if scheme not in {"http", "https"}:
            raise ScopeViolationError(f"Unsupported URL scheme '{scheme}'. Only http and https are allowed.")

        hostname = (parsed.hostname or "").lower()
        if not hostname:
            raise ScopeViolationError("URL is missing a hostname.")

        if parsed.username or parsed.password:
            raise ScopeViolationError("Embedded credentials in URLs are not permitted.")

        port = parsed.port or (443 if scheme == "https" else 80)
        if port not in self.policy.allowed_ports:
            raise ScopeViolationError(
                f"Port {port} is outside allowed ports {sorted(self.policy.allowed_ports)}."
            )

        in_authorized = self._host_matches(hostname, self.authorized_domains)
        in_third_party = allow_third_party and self._host_matches(hostname, self.approved_third_party)

        if not in_authorized and not in_third_party:
            raise ScopeViolationError(
                f"Host '{hostname}' is outside authorized target scope.",
                details={"hostname": hostname, "authorized": sorted(self.authorized_domains)},
            )

        path = parsed.path or "/"
        for excluded in self.policy.excluded_paths:
            if excluded and path.startswith(excluded):
                raise ScopeViolationError(f"Path '{path}' matches excluded path rule '{excluded}'.")

        if self.policy.allowed_paths:
            if not any(path.startswith(prefix) for prefix in self.policy.allowed_paths if prefix):
                raise ScopeViolationError(f"Path '{path}' is not in allowed path prefixes.")

        resolved_ips: list[str] = []
        if resolve_dns:
            cache_key = (hostname, port)
            cached = self._dns_cache.get(cache_key)
            if cached is not None:
                resolved_ips = cached
            else:
                resolved_ips = resolve_and_validate_host(
                    hostname, port, allow_private_ips=self.policy.allow_private_ips
                )
                self._dns_cache[cache_key] = resolved_ips

        return ValidatedTarget(
            url=url.strip(),
            scheme=scheme,
            hostname=hostname,
            port=port,
            resolved_ips=resolved_ips,
        )

    @staticmethod
    def _host_matches(host: str, allowed_set: set[str]) -> bool:
        for allowed in allowed_set:
            if host == allowed or host.endswith(f".{allowed}"):
                return True
        return False
