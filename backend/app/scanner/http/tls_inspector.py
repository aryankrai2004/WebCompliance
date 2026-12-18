from __future__ import annotations

import socket
import ssl
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlsplit


@dataclass
class TlsInspectionResult:
    inspected: bool
    hostname: str
    port: int
    protocol_version: str = ""
    cipher_name: str = ""
    cipher_bits: int = 0
    cert_subject: str = ""
    cert_issuer: str = ""
    cert_not_after: str = ""
    days_until_expiry: Optional[int] = None
    is_expired: bool = False
    hostname_valid: bool = True
    chain_valid: bool = True
    weak_protocol_supported: list[str] = field(default_factory=list)
    weak_cipher_detected: bool = False
    error: Optional[str] = None


_WEAK_CIPHER_TOKENS = ("RC4", "DES", "3DES", "MD5", "NULL", "EXP", "ANON")


def inspect_tls_endpoint(url: str, timeout_seconds: float = 5.0) -> TlsInspectionResult:
    """Inspect TLS protocol, cipher strength, certificate validity, and expiry for an HTTPS URL."""
    parts = urlsplit(url.strip())
    hostname = (parts.hostname or "").lower()
    port = parts.port or 443

    if parts.scheme.lower() != "https" or not hostname:
        return TlsInspectionResult(
            inspected=False,
            hostname=hostname,
            port=port,
            chain_valid=False,
            hostname_valid=False,
            error="Target URL is not HTTPS.",
        )

    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, port), timeout=timeout_seconds) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as tls_sock:
                proto = tls_sock.version() or ""
                cipher_tuple = tls_sock.cipher()
                cipher_name = cipher_tuple[0] if cipher_tuple else ""
                cipher_bits = int(cipher_tuple[2]) if cipher_tuple and cipher_tuple[2] else 0
                cert = tls_sock.getpeercert() or {}

                not_after_raw = str(cert.get("notAfter", ""))
                days_left: Optional[int] = None
                is_expired = False
                if not_after_raw:
                    try:
                        exp_dt = datetime.strptime(not_after_raw, "%b %d %H:%M:%S %Y %Z").replace(
                            tzinfo=timezone.utc
                        )
                        days_left = (exp_dt - datetime.now(timezone.utc)).days
                        is_expired = days_left < 0
                    except ValueError:
                        pass

                subject_items = cert.get("subject", ())
                subject_str = ", ".join(
                    f"{k}={v}" for rdn in subject_items for k, v in rdn
                )
                issuer_items = cert.get("issuer", ())
                issuer_str = ", ".join(
                    f"{k}={v}" for rdn in issuer_items for k, v in rdn
                )

                weak_cipher = any(tok in cipher_name.upper() for tok in _WEAK_CIPHER_TOKENS) or (
                    0 < cipher_bits < 128
                )

                return TlsInspectionResult(
                    inspected=True,
                    hostname=hostname,
                    port=port,
                    protocol_version=proto,
                    cipher_name=cipher_name,
                    cipher_bits=cipher_bits,
                    cert_subject=subject_str,
                    cert_issuer=issuer_str,
                    cert_not_after=not_after_raw,
                    days_until_expiry=days_left,
                    is_expired=is_expired,
                    hostname_valid=True,
                    chain_valid=True,
                    weak_protocol_supported=["TLSv1.0/1.1"] if proto in {"TLSv1", "TLSv1.1", "SSLv3"} else [],
                    weak_cipher_detected=weak_cipher,
                )
    except ssl.SSLCertVerificationError as exc:
        return TlsInspectionResult(
            inspected=True,
            hostname=hostname,
            port=port,
            hostname_valid="hostname" not in str(exc).lower(),
            chain_valid=False,
            error=f"Certificate verification failed: {exc}",
        )
    except Exception as exc:
        return TlsInspectionResult(
            inspected=False,
            hostname=hostname,
            port=port,
            error=f"TLS inspection failed: {exc}",
        )
