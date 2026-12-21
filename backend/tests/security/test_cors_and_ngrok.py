from __future__ import annotations

import logging

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.database.database import get_db
from app.main import create_app


def _make_client_for_settings(test_db_session, custom_settings: Settings) -> TestClient:
    session, _ = test_db_session
    custom_app = create_app(custom_settings=custom_settings)

    def _override_get_db():
        try:
            yield session
        finally:
            pass

    custom_app.dependency_overrides[get_db] = _override_get_db
    return TestClient(custom_app, client=("127.0.0.1", 50000))


def test_cors_settings_validation_rejects_wildcard_and_invalid_origins() -> None:
    with pytest.raises(ValueError, match="Wildcard"):
        Settings(cors_origins="*")
    with pytest.raises(ValueError, match="Invalid origin"):
        Settings(cors_origins="ftp://bad.example.org")
    with pytest.raises(ValueError, match="path, query, or fragment"):
        Settings(cors_origins="https://bad.example.org/api")

    cfg = Settings(
        app_env="development",
        frontend_url="https://customs-jolliness-encroach.ngrok-free.dev/",
        cors_origins="http://localhost:5173,https://customs-jolliness-encroach.ngrok-free.dev/",
        allow_dynamic_ngrok_origins=True,
    )
    assert "http://localhost:5173" in cfg.cors_origin_list
    assert "http://127.0.0.1:5173" in cfg.cors_origin_list
    assert "https://customs-jolliness-encroach.ngrok-free.dev" in cfg.cors_origin_list
    assert cfg.cors_origin_regex is not None

    prod_cfg = Settings(
        app_env="production",
        jwt_secret_key="P" * 40,
        cors_origins="https://customs-jolliness-encroach.ngrok-free.dev",
        frontend_url="https://customs-jolliness-encroach.ngrok-free.dev",
        allow_dynamic_ngrok_origins=True,
    )
    assert prod_cfg.cors_origin_regex is None
    assert prod_cfg.is_cors_diagnostics_active is False


def test_local_and_ngrok_preflight_methods_and_auth_me(test_db_session) -> None:
    ngrok_origin = "https://customs-jolliness-encroach.ngrok-free.dev"
    cfg = Settings(
        app_env="test",
        auth_required=True,
        frontend_url=ngrok_origin,
        cors_origins=f"http://localhost:5173,http://127.0.0.1:5173,{ngrok_origin}",
    )
    with _make_client_for_settings(test_db_session, cfg) as client:
        # 1. Localhost, 127.0.0.1, and explicit ngrok HTTPS origins succeed without auth
        for origin in ("http://localhost:5173", "http://127.0.0.1:5173", ngrok_origin):
            for method in ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"):
                opt = client.options(
                    "/api/v1/auth/me",
                    headers={
                        "Origin": origin,
                        "Access-Control-Request-Method": method,
                        "Access-Control-Request-Headers": "Authorization, Content-Type, X-CSRF-Token",
                    },
                )
                assert opt.status_code == 200, f"{origin} {method} -> {opt.text}"
                assert opt.headers.get("access-control-allow-origin") == origin
                assert opt.headers.get("access-control-allow-credentials") == "true"

        # 2. Protected GET without auth returns 401 AND includes CORS header for allowed origin
        unauth_me = client.get("/api/v1/auth/me", headers={"Origin": ngrok_origin})
        assert unauth_me.status_code == 401
        assert unauth_me.headers.get("access-control-allow-origin") == ngrok_origin

        # 3. Invalid origin rejected on OPTIONS with 400 and no permissive CORS header
        evil_opt = client.options(
            "/api/v1/auth/me",
            headers={
                "Origin": "https://unauthorized.attacker.example",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Authorization, Content-Type",
            },
        )
        assert evil_opt.status_code == 400
        assert "access-control-allow-origin" not in evil_opt.headers

        # 4. Register, verify Bearer + cookie auth on /auth/me from ngrok origin, and check regression endpoints
        reg = client.post(
            "/api/v1/auth/register",
            headers={"Origin": ngrok_origin},
            json={
                "full_name": "Ngrok Tester",
                "email": "ngrok@clinic.example",
                "password": "StrongLocalPass!2026",
                "confirm_password": "StrongLocalPass!2026",
                "terms_accepted": True,
            },
        )
        assert reg.status_code == 201
        assert reg.headers.get("access-control-allow-origin") == ngrok_origin
        token = reg.json()["access_token"]

        me_bearer = client.get(
            "/api/v1/auth/me",
            headers={"Origin": ngrok_origin, "Authorization": f"Bearer {token}"},
        )
        assert me_bearer.status_code == 200
        assert me_bearer.json()["email"] == "ngrok@clinic.example"
        assert me_bearer.headers.get("access-control-allow-origin") == ngrok_origin

        bad_bearer = client.get(
            "/api/v1/auth/me",
            headers={"Origin": ngrok_origin, "Authorization": "Bearer invalid.jwt.token"},
        )
        assert bad_bearer.status_code == 401

        assert client.get("/api/v1/health", headers={"Origin": ngrok_origin}).status_code == 200
        assert (
            client.get(
                "/api/v1/scans",
                headers={"Origin": ngrok_origin, "Authorization": f"Bearer {token}"},
            ).status_code
            == 200
        )
        sh_res = client.post(
            "/api/v1/search-history",
            headers={"Origin": ngrok_origin, "Authorization": f"Bearer {token}"},
            json={"query": "https://clinic.example.org", "category": "website_lookup"},
        )
        assert sh_res.status_code == 201


def test_dynamic_ngrok_regex_cookie_policy_and_safe_diagnostics(test_db_session) -> None:
    cfg = Settings(
        app_env="development",
        auth_required=True,
        cors_origins="http://localhost:5173",
        allow_dynamic_ngrok_origins=True,
        cors_diagnostics_enabled=True,
        cookie_secure=False,
    )
    settings_global = get_settings()
    prev_auth = settings_global.auth_required
    settings_global.auth_required = True
    try:
        with _make_client_for_settings(test_db_session, cfg) as client:
            # Valid dynamic HTTPS ngrok domain passes
            ok_opt = client.options(
                "/api/v1/auth/me",
                headers={
                    "Origin": "https://fresh-demo-123.ngrok-free.dev",
                    "Access-Control-Request-Method": "GET",
                    "Access-Control-Request-Headers": "Authorization, Content-Type",
                },
            )
            assert ok_opt.status_code == 200
            assert (
                ok_opt.headers.get("access-control-allow-origin")
                == "https://fresh-demo-123.ngrok-free.dev"
            )

            # Plain HTTP ngrok and multi-label spoof domains MUST be rejected and logged safely
            captured_logs: list[str] = []

            class _CaptureHandler(logging.Handler):
                def emit(self, record: logging.LogRecord) -> None:
                    captured_logs.append(record.getMessage())

            wc_logger = logging.getLogger("webcompliance")
            capture_handler = _CaptureHandler(level=logging.WARNING)
            wc_logger.addHandler(capture_handler)
            try:
                for bad_origin in (
                    "http://fresh-demo-123.ngrok-free.dev",
                    "https://fresh-demo-123.ngrok-free.dev.attacker.example",
                ):
                    bad_opt = client.options(
                        "/api/v1/auth/me",
                        headers={
                            "Origin": bad_origin,
                            "Access-Control-Request-Method": "GET",
                            "Access-Control-Request-Headers": "Authorization",
                            "X-Forwarded-Proto": "https",
                        },
                    )
                    assert bad_opt.status_code == 400
                    assert "access-control-allow-origin" not in bad_opt.headers
            finally:
                wc_logger.removeHandler(capture_handler)

            joined_logs = "\n".join(captured_logs)
            assert "CORS preflight rejected (status=400)" in joined_logs
            assert "https://fresh-demo-123.ngrok-free.dev.attacker.example" in joined_logs

            # Cross-origin HTTPS proxy login upgrades cookies to Secure + SameSite=None automatically
            reg = client.post(
                "/api/v1/auth/register",
                headers={
                    "Origin": "https://fresh-demo-123.ngrok-free.dev",
                    "Host": "backend-demo.ngrok-free.dev",
                    "X-Forwarded-Proto": "https",
                },
                json={
                    "full_name": "Proxy User",
                    "email": "proxy@clinic.example",
                    "password": "StrongLocalPass!2026",
                    "confirm_password": "StrongLocalPass!2026",
                    "terms_accepted": True,
                },
            )
            assert reg.status_code == 201
            set_cookies = reg.headers.get_list("set-cookie")
            assert any("secure" in c.lower() and "samesite=none" in c.lower() for c in set_cookies)
    finally:
        settings_global.auth_required = prev_auth
