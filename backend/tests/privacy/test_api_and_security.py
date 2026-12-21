from __future__ import annotations


def test_health_and_empty_dashboard_metrics(api_client) -> None:
    health_res = api_client.get("/api/v1/health")
    assert health_res.status_code == 200
    assert health_res.json()["backendReachable"] is True

    dash_res = api_client.get("/api/v1/dashboard/summary")
    assert dash_res.status_code == 200
    data = dash_res.json()
    assert data["totalScans"] == 0
    assert data["openFindings"] == 0
    assert data["hipaa"]["passed"] == 0


def test_local_jwt_auth_register_login_and_me(api_client) -> None:
    reg = api_client.post(
        "/api/v1/auth/register",
        json={
            "username": "auditor1",
            "email": "auditor1@local.test",
            "full_name": "Sample Auditor",
            "password": "StrongLocalPassword!2026",
            "confirm_password": "StrongLocalPassword!2026",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    me = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["username"] == "auditor1"
    assert me.json()["is_verified"] is False

    api_client.cookies.clear()
    unauth = api_client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    logout_res = api_client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout_res.status_code == 200

    api_client.cookies.clear()
    revoked_me = api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert revoked_me.status_code == 401


def test_security_headers_and_production_jwt_guard(api_client) -> None:
    import pytest

    from app.core.config import Settings

    health_res = api_client.get("/api/v1/health")
    assert health_res.headers.get("X-Content-Type-Options") == "nosniff"
    assert health_res.headers.get("X-Frame-Options") == "DENY"
    assert health_res.headers.get("Cache-Control") == "no-store"

    with pytest.raises(ValueError, match="JWT_SECRET_KEY"):
        Settings(app_env="production", jwt_secret_key="replace-with-local-random-secret")

    prod_ok = Settings(app_env="production", jwt_secret_key="a" * 40)
    assert prod_ok.app_env == "production"


def test_project_crud_and_scope_validation(api_client) -> None:
    create_res = api_client.post(
        "/api/v1/projects",
        json={
            "name": "Portal Audit",
            "description": "Authorized healthcare portal",
            "target_url": "https://portal.example.org",
            "scope": {
                "authorization_confirmed": True,
                "authorized_domains": ["portal.example.org"],
                "excluded_paths": ["/logout"],
                "max_pages": 50,
                "max_depth": 3,
            },
        },
    )
    assert create_res.status_code == 201
    pid = create_res.json()["id"]

    list_res = api_client.get("/api/v1/projects")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    upd_res = api_client.put(f"/api/v1/projects/{pid}", json={"name": "Portal Audit Updated"})
    assert upd_res.status_code == 200
    assert upd_res.json()["name"] == "Portal Audit Updated"

    del_res = api_client.delete(f"/api/v1/projects/{pid}")
    assert del_res.status_code == 204


def test_api_rejects_unconfirmed_authorization_and_ssrf_targets(api_client) -> None:
    unauth_scan = api_client.post(
        "/api/v1/scans",
        json={
            "targetUrl": "https://example.org",
            "authorizationConfirmed": False,
        },
    )
    assert unauth_scan.status_code == 400
    assert unauth_scan.json()["code"] == "AUTHORIZATION_REQUIRED"

    ssrf_scan = api_client.post(
        "/api/v1/scans",
        json={
            "targetUrl": "http://169.254.169.254/latest/meta-data/",
            "authorizationConfirmed": True,
        },
    )
    assert ssrf_scan.status_code == 403
    assert ssrf_scan.json()["code"] == "SCOPE_VIOLATION"


def test_settings_persistence_roundtrip(api_client) -> None:
    get_res = api_client.get("/api/v1/settings")
    assert get_res.status_code == 200
    payload = get_res.json()
    payload["organizationName"] = "Updated Compliance Office"
    payload["retentionDays"] = 180

    put_res = api_client.put("/api/v1/settings", json=payload)
    assert put_res.status_code == 200
    assert put_res.json()["organizationName"] == "Updated Compliance Office"

    get_after = api_client.get("/api/v1/settings")
    assert get_after.json()["retentionDays"] == 180
