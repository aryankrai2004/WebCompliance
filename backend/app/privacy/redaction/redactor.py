from __future__ import annotations

import re
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# Patterns for secrets, tokens, emails, phones, SSNs, and common sensitive query keys
_BEARER_RE = re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9\-._~+/]+=*")
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")
_SET_COOKIE_VAL_RE = re.compile(r"(?i)(set-cookie\s*:\s*[^=;\s]+=)([^;\r\n]+)")
_COOKIE_PAIR_RE = re.compile(r"(?i)\b(session|sid|token|auth|jwt|csrf|xsrf|api_key|apikey|secret|password)=([^;\s&]+)")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_PHONE_RE = re.compile(r"(?<!\d)(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}(?!\d)")
_SENSITIVE_QUERY_KEYS = {
    "token",
    "access_token",
    "id_token",
    "auth",
    "password",
    "passwd",
    "secret",
    "api_key",
    "apikey",
    "session",
    "sessionid",
    "ssn",
    "dob",
    "birth_date",
    "birthdate",
    "patient",
    "patient_id",
    "patient_ref",
    "mrn",
    "diagnosis",
    "email",
    "phone",
}


def redact_url(url: str) -> str:
    """Redact sensitive query parameter values from a URL before persistence or logging."""
    try:
        parts = urlsplit(url)
        if not parts.query:
            return url
        pairs = parse_qsl(parts.query, keep_blank_values=True)
        redacted_pairs = [
            (k, "[REDACTED]" if k.lower() in _SENSITIVE_QUERY_KEYS else v)
            for k, v in pairs
        ]
        new_query = urlencode(redacted_pairs)
        return urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))
    except Exception:
        return url


def redact_text(value: str, max_length: int = 2000) -> str:
    """Scrub credentials, JWTs, cookies, emails, SSNs, and phone numbers from text."""
    if not value:
        return ""
    scrubbed = _BEARER_RE.sub(r"\1[REDACTED_TOKEN]", value)
    scrubbed = _JWT_RE.sub("[REDACTED_JWT]", scrubbed)
    scrubbed = _SET_COOKIE_VAL_RE.sub(r"\1[REDACTED]", scrubbed)
    scrubbed = _COOKIE_PAIR_RE.sub(r"\1=[REDACTED]", scrubbed)
    scrubbed = _SSN_RE.sub("[REDACTED_SSN]", scrubbed)
    scrubbed = _EMAIL_RE.sub("[REDACTED_EMAIL]", scrubbed)
    scrubbed = _PHONE_RE.sub("[REDACTED_PHONE]", scrubbed)
    if len(scrubbed) > max_length:
        return scrubbed[:max_length] + "... [TRUNCATED]"
    return scrubbed


def redact_headers(headers: dict[str, Any]) -> dict[str, str]:
    """Return a copy of HTTP headers with sensitive header values masked."""
    sensitive_headers = {"authorization", "cookie", "set-cookie", "x-api-key", "proxy-authorization"}
    cleaned: dict[str, str] = {}
    for k, v in headers.items():
        key_lower = str(k).lower()
        val_str = str(v)
        if key_lower in sensitive_headers:
            if key_lower == "set-cookie":
                # Preserve cookie attribute flags (Secure, HttpOnly, SameSite) while redacting value
                parts = val_str.split(";")
                if parts and "=" in parts[0]:
                    cname = parts[0].split("=", 1)[0].strip()
                    flags = ";".join(parts[1:])
                    cleaned[str(k)] = f"{cname}=[REDACTED];{flags}" if flags else f"{cname}=[REDACTED]"
                    continue
            cleaned[str(k)] = "[REDACTED]"
        else:
            cleaned[str(k)] = redact_text(val_str, max_length=512)
    return cleaned
