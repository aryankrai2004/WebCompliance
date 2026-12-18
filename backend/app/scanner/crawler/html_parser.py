from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from app.privacy.redaction.redactor import redact_url

_SENSITIVE_FIELD_KEYWORDS = {
    "ssn",
    "social",
    "dob",
    "birth",
    "patient",
    "mrn",
    "diagnosis",
    "medical",
    "insurance",
    "health",
    "prescription",
    "credit",
    "card",
    "passport",
}

_PERSONAL_FIELD_KEYWORDS = {
    "email",
    "phone",
    "mobile",
    "address",
    "street",
    "zip",
    "postal",
    "first_name",
    "last_name",
    "fullname",
    "name",
}


@dataclass
class DiscoveredForm:
    page_url: str
    action_url: str
    method: str
    is_login_form: bool
    is_registration_form: bool
    is_contact_form: bool
    input_names: list[str] = field(default_factory=list)
    sensitive_phi_fields: list[str] = field(default_factory=list)
    personal_data_fields: list[str] = field(default_factory=list)


@dataclass
class DiscoveredScript:
    page_url: str
    src: str
    domain: str
    is_external: bool
    has_integrity: bool


@dataclass
class PageDiscovery:
    page_url: str
    title: str = ""
    internal_links: list[str] = field(default_factory=list)
    external_domains: set[str] = field(default_factory=set)
    forms: list[DiscoveredForm] = field(default_factory=list)
    scripts: list[DiscoveredScript] = field(default_factory=list)
    mixed_content_urls: list[str] = field(default_factory=list)
    privacy_policy_links: list[str] = field(default_factory=list)
    terms_links: list[str] = field(default_factory=list)
    api_doc_links: list[str] = field(default_factory=list)
    cookie_banner_detected: bool = False
    cookie_reject_option_detected: bool = False
    data_rights_keywords_found: list[str] = field(default_factory=list)
    gdpr_disclosure_signals: dict[str, bool] = field(default_factory=dict)


def parse_html_page(page_url: str, html: str, root_host: str) -> PageDiscovery:
    """Extract structural, security, and privacy signals from an HTML document."""
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    is_https_page = page_url.lower().startswith("https://")

    discovery = PageDiscovery(page_url=redact_url(page_url), title=title)

    # Links
    seen_links: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = str(a["href"]).strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        abs_url = urljoin(page_url, href)
        parts = urlsplit(abs_url)
        if parts.scheme.lower() not in {"http", "https"} or not parts.hostname:
            continue

        link_text = a.get_text(" ", strip=True).lower()
        href_lower = abs_url.lower()

        if "privacy" in link_text or "privacy-policy" in href_lower or "privacy" in parts.path.lower():
            discovery.privacy_policy_links.append(redact_url(abs_url))
        if "terms" in link_text or "terms" in parts.path.lower():
            discovery.terms_links.append(redact_url(abs_url))
        if any(k in href_lower for k in ("swagger", "openapi", "/docs", "/redoc", "api-docs")):
            discovery.api_doc_links.append(redact_url(abs_url))

        host_lower = parts.hostname.lower()
        if host_lower == root_host or host_lower.endswith(f".{root_host}"):
            clean_abs = redact_url(abs_url.split("#", 1)[0])
            if clean_abs not in seen_links:
                seen_links.add(clean_abs)
                discovery.internal_links.append(clean_abs)
        else:
            discovery.external_domains.add(host_lower)

    # Forms
    for form in soup.find_all("form"):
        method = str(form.get("method", "GET")).upper()
        action = urljoin(page_url, str(form.get("action") or page_url))
        inputs = form.find_all(["input", "select", "textarea"])
        input_names: list[str] = []
        input_types: list[str] = []
        sensitive_fields: list[str] = []
        personal_fields: list[str] = []

        for inp in inputs:
            name = str(inp.get("name") or inp.get("id") or "").strip()
            inp_type = str(inp.get("type") or inp.name or "text").lower()
            if name:
                input_names.append(name)
            input_types.append(inp_type)
            low_name = name.lower()
            if any(k in low_name for k in _SENSITIVE_FIELD_KEYWORDS):
                sensitive_fields.append(name)
            if any(k in low_name for k in _PERSONAL_FIELD_KEYWORDS):
                personal_fields.append(name)

        form_text = form.get_text(" ", strip=True).lower()
        is_login = "password" in input_types and ("sign in" in form_text or "log in" in form_text or "login" in action.lower())
        is_reg = "password" in input_types and ("register" in form_text or "sign up" in form_text or "create account" in form_text)
        is_contact = not is_login and not is_reg and any(k in form_text for k in ("contact", "message", "inquiry", "subscribe"))

        discovery.forms.append(
            DiscoveredForm(
                page_url=redact_url(page_url),
                action_url=redact_url(action),
                method=method,
                is_login_form=is_login,
                is_registration_form=is_reg,
                is_contact_form=is_contact,
                input_names=input_names,
                sensitive_phi_fields=sensitive_fields,
                personal_data_fields=personal_fields,
            )
        )

    # Scripts & Mixed Content
    for script in soup.find_all("script", src=True):
        src = urljoin(page_url, str(script["src"]).strip())
        parts = urlsplit(src)
        domain = (parts.hostname or "").lower()
        is_ext = bool(domain and domain != root_host and not domain.endswith(f".{root_host}"))
        if is_ext:
            discovery.external_domains.add(domain)
        if is_https_page and parts.scheme.lower() == "http":
            discovery.mixed_content_urls.append(redact_url(src))
        discovery.scripts.append(
            DiscoveredScript(
                page_url=redact_url(page_url),
                src=redact_url(src),
                domain=domain,
                is_external=is_ext,
                has_integrity=bool(script.get("integrity")),
            )
        )

    if is_https_page:
        for tag, attr in (("img", "src"), ("link", "href"), ("iframe", "src")):
            for el in soup.find_all(tag):
                val = el.get(attr)
                if val and str(val).strip().lower().startswith("http://"):
                    discovery.mixed_content_urls.append(redact_url(str(val).strip()))

    # Textual GDPR / Cookie indicators
    full_text = soup.get_text(" ", strip=True).lower()
    if any(k in full_text for k in ("cookie", "consent", "we use cookies", "cookie preferences")):
        discovery.cookie_banner_detected = True
    if any(k in full_text for k in ("reject all", "decline all", "reject non-essential", "necessary only")):
        discovery.cookie_reject_option_detected = True

    rights_map = {
        "access_rectification": ("right of access", "rectification", "correct your data"),
        "erasure_objection": ("right to erasure", "right to be forgotten", "right to object"),
        "portability": ("data portability",),
        "withdraw_consent": ("withdraw consent", "withdraw your consent"),
        "retention": ("retention period", "how long we keep", "retain your"),
        "legal_basis": ("legal basis", "lawful basis", "legitimate interest", "article 6"),
        "dpo_contact": ("data protection officer", "dpo@", "privacy officer"),
        "international_transfer": ("international transfer", "standard contractual clauses", "outside the eea"),
        "policy_updated": ("last updated", "effective date"),
    }
    for key, phrases in rights_map.items():
        found = any(p in full_text for p in phrases)
        discovery.gdpr_disclosure_signals[key] = found
        if found:
            discovery.data_rights_keywords_found.append(key)

    return discovery
