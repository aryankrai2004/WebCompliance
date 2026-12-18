from __future__ import annotations

import httpx
import pytest

from app.jobs.worker import execute_scan_job
from app.schemas.scan import ScanCreateRequest
from app.services import scan_service


@pytest.mark.asyncio
async def test_evidence_manual_route_not_shadowed_by_evidence_id(api_client) -> None:
    res = api_client.get("/api/v1/evidence/manual")
    assert res.status_code == 200
    assert res.json() == []


@pytest.mark.asyncio
async def test_scan_alerts_notifications_history_and_dashboard(api_client, test_db_session) -> None:
    session, SessionFactory = test_db_session

    # 1. Create a project
    proj_res = api_client.post(
        "/api/v1/projects",
        json={
            "name": "Clinic Assessment Project",
            "description": "Scope for alerts & history test",
            "target_url": "https://clinic.example.org",
            "scope": {
                "authorization_confirmed": True,
                "authorized_domains": ["clinic.example.org"],
                "excluded_paths": ["/logout"],
                "max_pages": 5,
                "max_depth": 1,
            },
        },
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    # 2. Create and run a scan against a controlled fixture producing findings
    def mock_site(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={
                "Content-Type": "text/html",
                "Set-Cookie": "sid=abc123",  # Missing Secure/HttpOnly/SameSite -> triggers High alert
            },
            text="<html><body><form method='GET'><input name='patient_dob' /></form></body></html>",
        )

    payload = ScanCreateRequest(
        projectId=project_id,
        targetUrl="https://clinic.example.org",
        authorizationConfirmed=True,
        authorizedTargetDomains="clinic.example.org",
        frameworkMode="both",
        modules={"browserInspection": False, "cookieAndTrackerInspection": False},  # type: ignore[arg-type]
    )
    scan = scan_service.create_scan(session, payload, resolve_dns=False, actor="tester")
    await execute_scan_job(
        scan.id,
        session_factory=SessionFactory,
        transport=httpx.MockTransport(mock_site),
        resolve_dns=False,
    )
    session.expire_all()

    # 3. Verify Scan History persisted counts
    history_res = api_client.get(f"/api/v1/scans?project_id={project_id}")
    assert history_res.status_code == 200
    scans_list = history_res.json()
    assert len(scans_list) == 1
    assert scans_list[0]["status"] == "completed"
    assert scans_list[0]["totalChecks"] > 0
    assert scans_list[0]["failedChecks"] >= 1
    assert scans_list[0]["findingsCount"] >= 1

    # 4. Verify Alerts were generated and can be acknowledged / resolved / reopened
    alerts_res = api_client.get("/api/v1/alerts")
    assert alerts_res.status_code == 200
    alert_payload = alerts_res.json()
    assert alert_payload["total"] >= 1
    assert alert_payload["openCount"] >= 1
    first_alert_id = alert_payload["items"][0]["id"]

    # Idempotency check: running a retest with same failure should not create duplicate active alerts
    before_total = alert_payload["total"]
    retest = scan_service.create_retest_scan(session, scan.id, resolve_dns=False, actor="tester")
    await execute_scan_job(
        retest.id,
        session_factory=SessionFactory,
        transport=httpx.MockTransport(mock_site),
        resolve_dns=False,
    )
    session.expire_all()
    alerts_after_retest = api_client.get("/api/v1/alerts").json()
    assert alerts_after_retest["total"] == before_total
    # Retest must preserve separate historical scan row!
    assert len(api_client.get("/api/v1/scans").json()) == 2

    ack_res = api_client.post(f"/api/v1/alerts/{first_alert_id}/acknowledge", json={"note": "Investigating"})
    assert ack_res.status_code == 200
    assert ack_res.json()["status"] == "ACKNOWLEDGED"

    res_res = api_client.post(f"/api/v1/alerts/{first_alert_id}/resolve", json={"note": "Patched"})
    assert res_res.status_code == 200
    assert res_res.json()["status"] == "RESOLVED"

    reopen_res = api_client.post(f"/api/v1/alerts/{first_alert_id}/reopen", json={"note": "Needs verification"})
    assert reopen_res.status_code == 200
    assert reopen_res.json()["status"] == "OPEN"

    # 5. Verify persistent Notifications
    notif_res = api_client.get("/api/v1/notifications")
    assert notif_res.status_code == 200
    notif_data = notif_res.json()
    assert notif_data["total"] >= 3  # SCAN_STARTED, SCAN_COMPLETED, ALERT_CREATED, ALERT_STATUS_CHANGED...
    assert notif_data["unreadCount"] >= 3
    first_notif_id = notif_data["items"][0]["id"]

    mark_one = api_client.post(f"/api/v1/notifications/{first_notif_id}/read")
    assert mark_one.status_code == 200
    assert mark_one.json()["read"] is True

    mark_all = api_client.post("/api/v1/notifications/read-all")
    assert mark_all.status_code == 200
    assert api_client.get("/api/v1/notifications").json()["unreadCount"] == 0

    del_notif = api_client.delete(f"/api/v1/notifications/{first_notif_id}")
    assert del_notif.status_code == 204

    # 6. Verify Dashboard Aggregation reflects real DB state
    dash = api_client.get("/api/v1/dashboard/summary").json()
    assert dash["totalProjects"] == 1
    assert dash["totalScans"] == 2
    assert dash["completedScans"] == 2
    assert dash["openAlerts"] >= 1
    assert len(dash["recentAlerts"]) >= 1
    assert len(dash["projectActivity"]) == 1
    assert dash["projectActivity"][0]["scansCount"] == 2
