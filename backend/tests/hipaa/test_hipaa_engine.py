from __future__ import annotations

from app.compliance.hipaa.controls import HIPAA_CONTROLS
from app.scanner.crawler.html_parser import parse_html_page
from app.scanner.http.http_analyzer import HttpPageResult, parse_set_cookie_headers
from app.scanner.orchestrator import ScanCrawlContext


def _run_hipaa_control(ctrl_id: str, ctx: ScanCrawlContext):
    ctrl = next(c for c in HIPAA_CONTROLS if c.id == ctrl_id)
    return ctrl.evaluator(ctx)


def test_hipaa_detects_missing_hsts_insecure_cookies_and_get_phi_form() -> None:
    html = """
    <html><body>
      <form method="get" action="/intake-summary">
        <input type="text" name="patient_id" />
        <input type="text" name="dob" />
      </form>
      <form method="post" action="http://clinic.example.org/login">
        <input type="password" name="password" />
      </form>
    </body></html>
    """
    page = HttpPageResult(
        requested_url="https://clinic.example.org/",
        final_url="https://clinic.example.org/",
        status_code=200,
        headers={"content-type": "text/html"},
        cookies=parse_set_cookie_headers(["sessionid=secret123; Path=/"]),
        is_https=True,
        html_text=html,
    )
    disc = parse_html_page("https://clinic.example.org/", html, "clinic.example.org")
    ctx = ScanCrawlContext(
        target_url="https://clinic.example.org/",
        root_host="clinic.example.org",
        http_pages=[page],
        discoveries=[disc],
    )

    https_res = _run_hipaa_control("HIPAA-CHK-001", ctx)
    assert https_res.status == "WARNING"  # HTTPS on, HSTS missing

    cookie_res = _run_hipaa_control("HIPAA-CHK-003", ctx)
    assert cookie_res.status == "FAIL"

    phi_res = _run_hipaa_control("HIPAA-CHK-004", ctx)
    assert phi_res.status == "FAIL"

    # Manual controls must NEVER automatically return PASS
    audit_res = _run_hipaa_control("HIPAA-CHK-009", ctx)
    baa_res = _run_hipaa_control("HIPAA-CHK-010", ctx)
    assert audit_res.status == "MANUAL_REVIEW"
    assert baa_res.status == "MANUAL_REVIEW"
