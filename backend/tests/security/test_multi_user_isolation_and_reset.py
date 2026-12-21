from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.compliance.engine import evaluate_and_persist_scan
from app.core.config import get_settings
from app.database.models import (
    ComplianceControl,
    Finding,
    Project,
    ProjectScope,
    Report,
    Scan,
    User,
)
from app.scanner.http.http_analyzer import HttpPageResult
from app.scanner.orchestrator import ScanCrawlContext
from app.services import alert_service


def _register_and_headers(api_client, email: str, full_name: str) -> tuple[str, dict[str, str]]:
    res = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "StrongLocalPass!2026",
            "confirm_password": "StrongLocalPass!2026",
            "terms_accepted": True,
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    return body["user"]["id"], {"Authorization": f"Bearer {body['access_token']}"}


def test_unauthenticated_access_rejected_when_auth_required(api_client):
    settings = get_settings()
    prev = settings.auth_required
    settings.auth_required = True
    try:
        for ep in (
            "/api/v1/dashboard/summary",
            "/api/v1/projects",
            "/api/v1/scans",
            "/api/v1/findings",
            "/api/v1/evidence",
            "/api/v1/reports",
            "/api/v1/alerts",
            "/api/v1/notifications",
            "/api/v1/settings",
        ):
            assert api_client.get(ep).status_code == 401, f"Expected 401 on {ep}"
    finally:
        settings.auth_required = prev


def test_multi_user_isolation_and_idor_and_legacy_records(api_client, test_db_session):
    db, _ = test_db_session
    settings = get_settings()
    prev = settings.auth_required
    settings.auth_required = True
    try:
        # Insert pre-isolation legacy unassigned records that must stay invisible to normal users
        legacy_scan = Scan(
            id="SCN-LEGACY-1",
            user_id=None,
            is_legacy_unassigned=True,
            target_url="https://legacy.example.org",
            domain="legacy.example.org",
            frameworks="BOTH",
            status="COMPLETED",
            findings_count=1,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(legacy_scan)
        db.flush()
        ctrl = db.query(ComplianceControl).first()
        assert ctrl is not None
        db.add(
            Finding(
                id="FND-LEGACY-1",
                user_id=None,
                is_legacy_unassigned=True,
                scan_id="SCN-LEGACY-1",
                control_id=ctrl.id,
                framework=ctrl.framework,
                title="Legacy finding",
                description="Legacy",
                affected_url="https://legacy.example.org",
                control_reference=ctrl.reference,
                severity="Critical",
                assessment_status="FAIL",
                lifecycle_status="Open",
            )
        )
        db.add(
            Report(
                id="RPT-LEGACY-1",
                user_id=None,
                is_legacy_unassigned=True,
                scan_id="SCN-LEGACY-1",
                title="Legacy Report",
                target_url="https://legacy.example.org",
                framework="BOTH",
                total_findings=1,
                critical_count=1,
            )
        )
        db.commit()

        alice_id, alice_headers = _register_and_headers(api_client, "alice@clinic.example", "Alice Auditor")
        bob_id, bob_headers = _register_and_headers(api_client, "bob@clinic.example", "Bob Reviewer")

        # Alice creates a project
        p_res = api_client.post(
            "/api/v1/projects",
            json={
                "name": "Alice Patient Portal",
                "description": "Owned by Alice",
                "target_url": "https://alice-portal.example.org",
                "scope": {
                    "authorization_confirmed": True,
                    "authorized_domains": ["alice-portal.example.org"],
                    "approved_third_party_domains": [],
                    "allowed_paths": ["/"],
                    "excluded_paths": [],
                    "max_pages": 10,
                    "max_depth": 2,
                    "request_timeout_ms": 5000,
                },
            },
            headers=alice_headers,
        )
        assert p_res.status_code == 201, p_res.text
        alice_project_id = p_res.json()["id"]

        # Create a scan owned by Alice and run evaluate_and_persist_scan -> creates findings, evidence, alerts, notifications
        alice_scan = Scan(
            id="SCN-ALICE-001",
            user_id=alice_id,
            project_id=alice_project_id,
            target_url="http://alice-portal.example.org",
            domain="alice-portal.example.org",
            frameworks="BOTH",
            status="COMPLETED",
            completed_at=datetime.now(timezone.utc),
        )
        db.add(alice_scan)
        db.commit()

        ctx = ScanCrawlContext(
            target_url="http://alice-portal.example.org",
            root_host="alice-portal.example.org",
            http_pages=[
                HttpPageResult(
                    requested_url="http://alice-portal.example.org",
                    final_url="http://alice-portal.example.org",
                    status_code=200,
                    headers={},
                    html_text="<html><body><form method='post'><input name='patient_ssn' /></form></body></html>",
                    is_https=False,
                )
            ],
            http_redirects_to_https=False,
        )
        evaluate_and_persist_scan(db, alice_scan, ctx, "both")

        # Alice generates a report and records search history
        rpt_res = api_client.post(
            "/api/v1/reports",
            json={"scanId": alice_scan.id, "framework": "BOTH", "title": "Alice HIPAA & GDPR Report"},
            headers=alice_headers,
        )
        assert rpt_res.status_code == 201, rpt_res.text
        alice_report_id = rpt_res.json()["id"]

        api_client.post(
            "/api/v1/search-history",
            json={"query": "alice-portal.example.org", "category": "scan_history", "project_id": alice_project_id},
            headers=alice_headers,
        )

        # Verify Alice sees her own data
        alice_dash = api_client.get("/api/v1/dashboard/summary", headers=alice_headers).json()
        assert alice_dash["totalProjects"] == 1
        assert alice_dash["totalScans"] == 1
        assert alice_dash["totalFindings"] > 0
        assert alice_dash["openAlerts"] > 0

        alice_findings = api_client.get("/api/v1/findings", headers=alice_headers).json()
        alice_alerts = api_client.get("/api/v1/alerts", headers=alice_headers).json()["items"]
        alice_evidence = api_client.get("/api/v1/evidence", headers=alice_headers).json()
        alice_notifs = api_client.get("/api/v1/notifications", headers=alice_headers).json()["items"]
        assert len(alice_findings) > 0
        assert len(alice_alerts) > 0
        assert len(alice_evidence) > 0
        assert len(alice_notifs) > 0
        assert all(f["scanId"] != "SCN-LEGACY-1" for f in alice_findings)

        # Verify Bob sees ZERO projects, scans, findings, evidence, reports, alerts, notifications, search history & empty dashboard
        bob_dash = api_client.get("/api/v1/dashboard/summary", headers=bob_headers).json()
        assert bob_dash["totalProjects"] == 0
        assert bob_dash["totalScans"] == 0
        assert bob_dash["totalFindings"] == 0
        assert bob_dash["openAlerts"] == 0
        assert bob_dash["unreadNotifications"] == 0
        assert api_client.get("/api/v1/projects", headers=bob_headers).json() == []
        assert api_client.get("/api/v1/scans", headers=bob_headers).json() == []
        assert api_client.get("/api/v1/findings", headers=bob_headers).json() == []
        assert api_client.get("/api/v1/evidence", headers=bob_headers).json() == []
        assert api_client.get("/api/v1/reports", headers=bob_headers).json() == []
        assert api_client.get("/api/v1/alerts", headers=bob_headers).json()["items"] == []
        assert api_client.get("/api/v1/notifications", headers=bob_headers).json()["items"] == []
        assert api_client.get("/api/v1/search-history", headers=bob_headers).json()["items"] == []

        # IDOR protection checks: Bob must receive 404 on every direct ID owned by Alice or legacy
        f_id = alice_findings[0]["id"]
        a_id = alice_alerts[0]["id"]
        e_id = alice_evidence[0]["id"]
        n_id = alice_notifs[0]["id"]

        for forbidden_get in (
            f"/api/v1/projects/{alice_project_id}",
            f"/api/v1/scans/{alice_scan.id}",
            f"/api/v1/findings/{f_id}",
            f"/api/v1/evidence/{e_id}",
            f"/api/v1/reports/{alice_report_id}",
            f"/api/v1/reports/{alice_report_id}/download?format=pdf",
            f"/api/v1/alerts/{a_id}",
            f"/api/v1/alerts/{a_id}/history",
            "/api/v1/scans/SCN-LEGACY-1",
            "/api/v1/findings/FND-LEGACY-1",
            "/api/v1/reports/RPT-LEGACY-1",
        ):
            assert api_client.get(forbidden_get, headers=bob_headers).status_code == 404, forbidden_get

        assert api_client.delete(f"/api/v1/scans/{alice_scan.id}", headers=bob_headers).status_code == 404
        assert api_client.delete(f"/api/v1/reports/{alice_report_id}", headers=bob_headers).status_code == 404
        assert api_client.post(f"/api/v1/alerts/{a_id}/acknowledge", json={}, headers=bob_headers).status_code == 404
        assert api_client.post(f"/api/v1/notifications/{n_id}/read", headers=bob_headers).status_code == 404

        # Non-admin (Bob) cannot view or claim legacy records
        assert api_client.get("/api/v1/admin/legacy-records", headers=bob_headers).status_code == 403

        # Admin (first user Alice) can inspect legacy unassigned records safely
        leg_resp = api_client.get("/api/v1/admin/legacy-records", headers=alice_headers)
        assert leg_resp.status_code == 200
        assert leg_resp.json()["counts"]["scans"] == 1
        assert "SCN-LEGACY-1" in leg_resp.json()["scanIds"]

        # Verify admin can explicitly reconcile legacy records to an account (and confirm User exists)
        bob_row = db.query(User).filter(User.id == bob_id).first()
        assert bob_row is not None
        claim_res = api_client.post(
            "/api/v1/admin/legacy-records/claim",
            json={"target_user_id": alice_id},
            headers=alice_headers,
        )
        assert claim_res.status_code == 200
        assert claim_res.json()["updated"]["scans"] == 1
        # Even after Alice claims the legacy scan, Bob still cannot access it
        assert api_client.get("/api/v1/scans/SCN-LEGACY-1", headers=bob_headers).status_code == 404
    finally:
        settings.auth_required = prev


def test_alert_lifecycle_dedup_resolution_and_reset_data(api_client, test_db_session):
    db, _ = test_db_session
    settings = get_settings()
    prev = settings.auth_required
    settings.auth_required = True
    try:
        alice_id, alice_headers = _register_and_headers(api_client, "alice2@clinic.example", "Alice Two")
        bob_id, bob_headers = _register_and_headers(api_client, "bob2@clinic.example", "Bob Two")

        # Create project + scan for Bob that must remain untouched by Alice's reset
        bob_proj = Project(
            id="PRJ-BOB-KEEP",
            owner_id=bob_id,
            name="Bob Project",
            target_url="https://bob.example.org",
            domain="bob.example.org",
        )
        db.add(bob_proj)
        db.flush()
        db.add(ProjectScope(project_id=bob_proj.id, authorization_confirmed=True, authorized_domains="bob.example.org"))
        bob_scan = Scan(
            id="SCN-BOB-KEEP",
            user_id=bob_id,
            project_id=bob_proj.id,
            target_url="https://bob.example.org",
            domain="bob.example.org",
            frameworks="HIPAA",
            status="COMPLETED",
            completed_at=datetime.now(timezone.utc),
        )
        db.add(bob_scan)
        db.commit()

        # Alice creates project and runs two scans on the same domain -> deduplication increments occurrence_count
        p_res = api_client.post(
            "/api/v1/projects",
            json={
                "name": "Alice Reset Target",
                "description": "Scoped test",
                "target_url": "http://reset-test.example.org",
                "scope": {
                    "authorization_confirmed": True,
                    "authorized_domains": ["reset-test.example.org"],
                    "approved_third_party_domains": [],
                    "allowed_paths": ["/"],
                    "excluded_paths": [],
                    "max_pages": 10,
                    "max_depth": 2,
                    "request_timeout_ms": 5000,
                },
            },
            headers=alice_headers,
        )
        assert p_res.status_code == 201
        alice_proj_id = p_res.json()["id"]

        ctx = ScanCrawlContext(
            target_url="http://reset-test.example.org",
            root_host="reset-test.example.org",
            http_pages=[
                HttpPageResult(
                    requested_url="http://reset-test.example.org",
                    final_url="http://reset-test.example.org",
                    status_code=200,
                    headers={},
                    html_text="<html><body>Hello</body></html>",
                    is_https=False,
                )
            ],
            http_redirects_to_https=False,
        )

        scan1 = Scan(
            id="SCN-ALICE-R1",
            user_id=alice_id,
            project_id=alice_proj_id,
            target_url="http://reset-test.example.org",
            domain="reset-test.example.org",
            frameworks="HIPAA",
            status="COMPLETED",
            completed_at=datetime.now(timezone.utc),
        )
        db.add(scan1)
        db.commit()
        evaluate_and_persist_scan(db, scan1, ctx, "hipaa")

        alerts_before = api_client.get("/api/v1/alerts", headers=alice_headers).json()["items"]
        assert len(alerts_before) > 0
        count_after_first = len(alerts_before)

        # Second scan on same target deduplicates active alerts instead of multiplying rows
        scan2 = Scan(
            id="SCN-ALICE-R2",
            user_id=alice_id,
            project_id=alice_proj_id,
            target_url="http://reset-test.example.org",
            domain="reset-test.example.org",
            frameworks="HIPAA",
            status="COMPLETED",
            completed_at=datetime.now(timezone.utc),
        )
        db.add(scan2)
        db.commit()
        evaluate_and_persist_scan(db, scan2, ctx, "hipaa")

        alerts_after = api_client.get("/api/v1/alerts", headers=alice_headers).json()["items"]
        assert len(alerts_after) == count_after_first
        assert any((a["occurrenceCount"] or 1) >= 2 for a in alerts_after)

        # Test alert summary, IN_PROGRESS, DISMISSED, and finding->alert auto-resolution
        summary_res = api_client.get("/api/v1/alerts/summary", headers=alice_headers)
        assert summary_res.status_code == 200
        assert summary_res.json()["open"] > 0

        target_alert = alerts_after[0]
        patch_res = api_client.patch(
            f"/api/v1/alerts/{target_alert['id']}",
            json={"status": "IN_PROGRESS", "assignedTo": "Alice Two", "note": "Investigating"},
            headers=alice_headers,
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["status"] == "IN_PROGRESS"
        assert patch_res.json()["assignedTo"] == "Alice Two"

        # Resolving the linked finding automatically resolves the open alert
        if target_alert.get("findingId"):
            f_patch = api_client.patch(
                f"/api/v1/findings/{target_alert['findingId']}",
                json={"lifecycleStatus": "Resolved"},
                headers=alice_headers,
            )
            assert f_patch.status_code == 200
            refreshed_alert = api_client.get(f"/api/v1/alerts/{target_alert['id']}", headers=alice_headers).json()
            assert refreshed_alert["status"] == "RESOLVED"

        # Scan failure alert includes user_id isolation
        failed_scan = Scan(
            id="SCN-ALICE-FAIL",
            user_id=alice_id,
            project_id=alice_proj_id,
            target_url="http://reset-test.example.org",
            domain="reset-test.example.org",
            frameworks="HIPAA",
            status="FAILED",
        )
        db.add(failed_scan)
        db.commit()
        fail_alert = alert_service.generate_scan_failure_alert(db, failed_scan, "Simulated timeout")
        db.commit()
        assert fail_alert.user_id == alice_id

        # Generate report and verify local file exists before reset
        rpt_res = api_client.post(
            "/api/v1/reports",
            json={"scanId": scan2.id, "framework": "HIPAA", "title": "To Be Reset"},
            headers=alice_headers,
        )
        assert rpt_res.status_code == 201
        rpt_id = rpt_res.json()["id"]
        rpt_row = db.query(Report).filter(Report.id == rpt_id).first()
        assert rpt_row is not None
        pdf_path = Path(rpt_row.pdf_path)
        assert pdf_path.exists()

        # Full reset MUST reject missing/wrong RESET confirmation text
        bad_reset = api_client.post(
            "/api/v1/users/me/reset-data",
            json={"confirmText": "nope", "includeProjects": True, "includeScans": True, "includeReports": True, "includeAlerts": True},
            headers=alice_headers,
        )
        assert bad_reset.status_code == 422

        # Delete single scan (scan1) works without touching scan2
        del_scan1 = api_client.delete(f"/api/v1/scans/{scan1.id}", headers=alice_headers)
        assert del_scan1.status_code == 204
        assert api_client.get(f"/api/v1/scans/{scan1.id}", headers=alice_headers).status_code == 404
        assert api_client.get(f"/api/v1/scans/{scan2.id}", headers=alice_headers).status_code == 200

        # Execute full Fresh Start reset for Alice with RESET confirmation
        full_reset = api_client.post(
            "/api/v1/users/me/reset-data",
            json={
                "confirmText": "RESET",
                "includeProjects": True,
                "includeScans": True,
                "includeReports": True,
                "includeAlerts": True,
                "includeNotifications": True,
                "includeSchedules": True,
                "includeManualEvidence": True,
                "includeDsar": True,
                "includeApplicability": True,
                "includeSearchHistory": True,
            },
            headers=alice_headers,
        )
        assert full_reset.status_code == 200, full_reset.text
        body = full_reset.json()
        assert body["resetCompleted"] is True
        assert body["projectsDeleted"] == 1
        assert body["scansDeleted"] >= 2
        assert body["reportsDeleted"] == 1
        assert body["filesRemoved"] >= 1
        assert not pdf_path.exists()

        # Alice dashboard is genuinely fresh (0/0/0/0) while credentials remain valid
        fresh_dash = api_client.get("/api/v1/dashboard/summary", headers=alice_headers).json()
        assert fresh_dash["totalProjects"] == 0
        assert fresh_dash["totalScans"] == 0
        assert fresh_dash["totalFindings"] == 0
        assert fresh_dash["openAlerts"] == 0
        assert api_client.get("/api/v1/auth/me", headers=alice_headers).status_code == 200

        # Bob's project and scan were NOT touched
        bob_scans = api_client.get("/api/v1/scans", headers=bob_headers).json()
        assert len(bob_scans) == 1
        assert bob_scans[0]["id"] == "SCN-BOB-KEEP"
    finally:
        settings.auth_required = prev
