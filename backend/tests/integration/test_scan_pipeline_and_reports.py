from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from app.database.models import AssessmentResult, Evidence, Finding, Scan
from app.jobs.worker import execute_scan_job
from app.schemas.compliance import ReportGenerateRequest
from app.schemas.scan import ScanCreateRequest
from app.services import report_service, scan_service


@pytest.mark.asyncio
async def test_full_worker_scan_persistence_and_report_exports(
    test_db_session,
    tmp_path: Path,
) -> None:
    db, SessionFactory = test_db_session

    def mock_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/":
            return httpx.Response(
                200,
                headers={
                    "Content-Type": "text/html",
                    "Strict-Transport-Security": "max-age=31536000",
                    "Set-Cookie": "session=tok123; Secure; HttpOnly; SameSite=Lax",
                },
                text="""
                <html><head><title>Synthetic Clinic</title></head>
                <body>
                  <a href="/privacy">Privacy Policy</a>
                  <form method="get" action="/lookup"><input name="patient_id" /></form>
                </body></html>
                """,
            )
        return httpx.Response(
            200,
            headers={"Content-Type": "text/html"},
            text="<html><body><p>Privacy notice with right of access and withdraw consent.</p></body></html>",
        )

    payload = ScanCreateRequest(
        targetUrl="https://synthetic.clinic.test/",
        authorizationConfirmed=True,
        authorizedTargetDomains="synthetic.clinic.test",
        frameworkMode="both",
        maxPages=5,
        maxDepth=2,
    )
    scan = scan_service.create_scan(db, payload, resolve_dns=False)

    await execute_scan_job(
        scan.id,
        session_factory=SessionFactory,
        transport=httpx.MockTransport(mock_handler),
        resolve_dns=False,
    )

    db.expire_all()
    finished = db.query(Scan).filter(Scan.id == scan.id).first()
    assert finished is not None
    assert finished.status == "COMPLETED"
    assert finished.pages_crawled >= 1

    results = db.query(AssessmentResult).filter(AssessmentResult.scan_id == scan.id).all()
    assert len(results) > 0

    findings = db.query(Finding).filter(Finding.scan_id == scan.id).all()
    assert len(findings) > 0

    evidences = db.query(Evidence).filter(Evidence.scan_id == scan.id).all()
    assert len(evidences) > 0

    # Generate PDF, Excel, JSON, CSV reports
    rep = report_service.generate_report(
        db,
        ReportGenerateRequest(scanId=scan.id, framework="BOTH", title="Integration Test Report"),
    )
    assert rep.scan_id == scan.id

    for fmt in ("pdf", "xlsx", "json", "csv"):
        path = report_service.get_report_file_path(db, rep.id, fmt)  # type: ignore[arg-type]
        assert path.exists()
        assert path.stat().st_size > 0
