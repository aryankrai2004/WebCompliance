from __future__ import annotations

from app.compliance.gdpr.controls import GDPR_CONTROLS
from app.scanner.browser.playwright_inspector import BrowserCookieInfo, BrowserInspectionResult
from app.scanner.crawler.html_parser import parse_html_page
from app.scanner.http.http_analyzer import HttpPageResult
from app.scanner.orchestrator import ScanCrawlContext


def _run_gdpr_control(ctrl_id: str, ctx: ScanCrawlContext):
    ctrl = next(c for c in GDPR_CONTROLS if c.id == ctrl_id)
    return ctrl.evaluator(ctx)


def test_gdpr_flags_missing_privacy_policy_and_pre_consent_trackers() -> None:
    html = """
    <html><body>
      <h1>Welcome</h1>
      <script src="https://collect.analytics.example/tag.js"></script>
      <form method="post" action="/contact">
        <input name="email" /><input name="phone" /><input name="address" />
        <input name="first_name" /><input name="last_name" /><input name="notes" />
      </form>
    </body></html>
    """
    page = HttpPageResult(
        requested_url="https://shop.example.eu/",
        final_url="https://shop.example.eu/",
        status_code=200,
        headers={"content-type": "text/html"},
        is_https=True,
        html_text=html,
    )
    disc = parse_html_page("https://shop.example.eu/", html, "shop.example.eu")
    browser = BrowserInspectionResult(
        executed=True,
        page_url="https://shop.example.eu/",
        pre_consent_cookies=[
            BrowserCookieInfo(
                name="_ga",
                domain=".shop.example.eu",
                secure=True,
                http_only=False,
                same_site="Lax",
            )
        ],
        third_party_request_domains=["collect.analytics.example"],
        cookie_banner_visible=False,
        reject_button_visible=False,
    )
    ctx = ScanCrawlContext(
        target_url="https://shop.example.eu/",
        root_host="shop.example.eu",
        http_pages=[page],
        discoveries=[disc],
        browser_result=browser,
    )

    assert _run_gdpr_control("GDPR-CHK-001", ctx).status == "FAIL"
    assert _run_gdpr_control("GDPR-CHK-002", ctx).status == "FAIL"
    assert _run_gdpr_control("GDPR-CHK-003", ctx).status == "FAIL"
    assert _run_gdpr_control("GDPR-CHK-004", ctx).status == "WARNING"


def test_gdpr_passes_privacy_policy_and_rights_disclosures_when_present() -> None:
    html = """
    <html><body>
      <footer><a href="/privacy-policy">Privacy Policy</a></footer>
      <div class="cookie-banner">We use cookies. <button>Accept All</button><button>Reject All</button></div>
      <p>Legal basis: legitimate interest. Retention period: 12 months. DPO@clinic.eu. Last updated 2026.</p>
      <p>You have the right of access, rectification, right to erasure, data portability, and can withdraw consent.</p>
    </body></html>
    """
    page = HttpPageResult(
        requested_url="https://clinic.example.eu/",
        final_url="https://clinic.example.eu/",
        status_code=200,
        headers={"content-type": "text/html"},
        is_https=True,
        html_text=html,
    )
    disc = parse_html_page("https://clinic.example.eu/", html, "clinic.example.eu")
    ctx = ScanCrawlContext(
        target_url="https://clinic.example.eu/",
        root_host="clinic.example.eu",
        http_pages=[page],
        discoveries=[disc],
    )

    assert _run_gdpr_control("GDPR-CHK-001", ctx).status == "PASS"
    assert _run_gdpr_control("GDPR-CHK-002", ctx).status == "PASS"
    assert _run_gdpr_control("GDPR-CHK-005", ctx).status == "PASS"
    assert _run_gdpr_control("GDPR-CHK-006", ctx).status == "PASS"
