from __future__ import annotations

import httpx
import pytest
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from app.database.models import Scan
from app.jobs.worker import execute_scan_job
from app.scanner.browser.synthetic_auth_runner import (
    EphemeralSyntheticAccount,
    run_synthetic_auth_workflow,
)
from app.scanner.scope_validator import ScopePolicy, ScopeValidator
from app.schemas.scan import ScanCreateRequest
from app.services import scan_service


def _build_synthetic_target_app() -> FastAPI:
    """Local synthetic healthcare portal fixture for testing auth, IDOR, and DSAR flows."""
    target = FastAPI()
    active_sessions: set[str] = set()

    @target.post("/login")
    async def login(request: Request, response: Response):
        form = await request.form()
        if form.get("username") == "synth_alice" and form.get("password") == "SynthPass!123":
            token = "sess_rotated_987"
            active_sessions.add(token)
            resp = JSONResponse({"status": "ok"})
            resp.set_cookie("sid", token, httponly=True, secure=True, samesite="lax")
            return resp
        return JSONResponse({"error": "invalid"}, status_code=401)

    @target.post("/logout")
    async def logout(request: Request):
        sid = request.cookies.get("sid")
        if sid in active_sessions:
            active_sessions.remove(sid)
        return JSONResponse({"status": "logged_out"})

    @target.get("/profile")
    async def profile(request: Request):
        if request.cookies.get("sid") not in active_sessions:
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return JSONResponse({"user": "synth_alice"})

    @target.get("/records/user-b")
    async def other_user_record(request: Request):
        if request.cookies.get("sid") not in active_sessions:
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return JSONResponse({"error": "forbidden"}, status_code=403)

    @target.get("/dsar/export")
    async def dsar_export(request: Request):
        if request.cookies.get("sid") not in active_sessions:
            return JSONResponse({"error": "unauthorized"}, status_code=401)
        return JSONResponse({"export": {"username": "synth_alice"}})

    return target


@pytest.mark.asyncio
async def test_synthetic_auth_workflow_and_isolation() -> None:
    target_app = _build_synthetic_target_app()
    transport = httpx.ASGITransport(app=target_app)
    policy = ScopePolicy(
        target_url="https://synth-portal.test",
        authorization_confirmed=True,
        authorized_domains={"synth-portal.test"},
    )
    validator = ScopeValidator(policy)
    account = EphemeralSyntheticAccount(
        login_url="https://synth-portal.test/login",
        username="synth_alice",
        password="SynthPass!123",
        logout_url="https://synth-portal.test/logout",
        profile_url="https://synth-portal.test/profile",
        cross_account_resource_url="https://synth-portal.test/records/user-b",
        dsar_export_url="https://synth-portal.test/dsar/export",
    )

    res = await run_synthetic_auth_workflow(
        account, validator, transport=transport, resolve_dns=False
    )
    assert res.executed is True
    assert res.login_succeeded is True
    assert res.session_rotated_on_login is True
    assert res.profile_accessible is True
    assert res.cross_account_isolation_passed is True
    assert res.dsar_export_accessible is True
    assert res.logout_invalidated_session is True


@pytest.mark.asyncio
async def test_retest_and_scan_comparison_detects_resolved_finding(test_db_session) -> None:
    db, SessionFactory = test_db_session
    fixed_mode = {"fixed": False}

    def handler(request: httpx.Request) -> httpx.Response:
        if fixed_mode["fixed"]:
            return httpx.Response(
                200,
                headers={
                    "Content-Type": "text/html",
                    "Strict-Transport-Security": "max-age=31536000",
                    "Content-Security-Policy": "default-src 'self'",
                    "X-Content-Type-Options": "nosniff",
                    "Referrer-Policy": "no-referrer",
                    "Permissions-Policy": "geolocation=()",
                    "X-Frame-Options": "DENY",
                    "Set-Cookie": "sid=ok; Secure; HttpOnly; SameSite=Lax",
                },
                text="<html><body><a href='/privacy'>Privacy Policy</a></body></html>",
            )
        return httpx.Response(
            200,
            headers={"Content-Type": "text/html"},
            text="<html><body><form method='get' action='/search'><input name='patient_id' /></form></body></html>",
        )

    base = scan_service.create_scan(
        db,
        ScanCreateRequest(
            targetUrl="https://retest.clinic.test/",
            authorizationConfirmed=True,
            authorizedTargetDomains="retest.clinic.test",
            frameworkMode="hipaa",
        ),
        resolve_dns=False,
    )
    await execute_scan_job(
        base.id, session_factory=SessionFactory, transport=httpx.MockTransport(handler), resolve_dns=False
    )

    fixed_mode["fixed"] = True
    retest = scan_service.create_retest_scan(db, base.id, resolve_dns=False)
    await execute_scan_job(
        retest.id, session_factory=SessionFactory, transport=httpx.MockTransport(handler), resolve_dns=False
    )

    db.expire_all()
    retest_row = db.query(Scan).filter(Scan.id == retest.id).first()
    assert retest_row is not None
    assert retest_row.parent_scan_id == base.id

    comp = scan_service.compare_scans(db, base.id, retest.id)
    assert comp["resolvedCount"] >= 1
    assert any(item["controlId"] == "HIPAA-CHK-004" for item in comp["resolved"])
