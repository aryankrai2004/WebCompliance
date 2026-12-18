from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable
from urllib.parse import urlparse

from app.core.exceptions import PrivacyPolicyError


@dataclass(frozen=True)
class EgressDecision:
    allowed: bool
    reason: str
    hostname: str


@dataclass
class NetworkEgressPolicy:
    """
    Distinguishes authorized target scanning requests from unapproved external requests.

    Note: Application-level egress controls cannot guarantee OS-level isolation on their own;
    host firewall rules should also be enforced for air-gapped audits.
    """

    authorized_domains: set[str] = field(default_factory=set)
    approved_third_party_domains: set[str] = field(default_factory=set)
    local_privacy_mode: bool = True
    allow_ollama_loopback: bool = False
    ollama_host: str = "127.0.0.1"

    def normalize_domains(self, domains: Iterable[str]) -> set[str]:
        return {d.strip().lower().lstrip("*.") for d in domains if d and d.strip()}

    def check_outbound_url(self, url: str, purpose: str = "scan") -> EgressDecision:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if not host:
            return EgressDecision(allowed=False, reason="Missing hostname in outbound URL.", hostname="")

        if purpose == "ollama":
            if self.allow_ollama_loopback and host in {"127.0.0.1", "localhost"}:
                return EgressDecision(allowed=True, reason="Explicitly enabled local Ollama endpoint.", hostname=host)
            return EgressDecision(allowed=False, reason="External or disabled AI endpoint blocked.", hostname=host)

        if purpose != "scan":
            return EgressDecision(
                allowed=False,
                reason=f"Outbound request for purpose '{purpose}' blocked by local-first policy.",
                hostname=host,
            )

        if self._matches_any(host, self.authorized_domains):
            return EgressDecision(allowed=True, reason="Host matches authorized target scope.", hostname=host)

        if self._matches_any(host, self.approved_third_party_domains):
            return EgressDecision(allowed=True, reason="Host matches approved third-party scope.", hostname=host)

        return EgressDecision(
            allowed=False,
            reason=f"Host '{host}' is outside authorized target and approved third-party scope.",
            hostname=host,
        )

    def assert_allowed(self, url: str, purpose: str = "scan") -> None:
        decision = self.check_outbound_url(url, purpose=purpose)
        if not decision.allowed:
            raise PrivacyPolicyError(decision.reason)

    @staticmethod
    def _matches_any(host: str, domain_set: set[str]) -> bool:
        for allowed in domain_set:
            if host == allowed or host.endswith(f".{allowed}"):
                return True
        return False
