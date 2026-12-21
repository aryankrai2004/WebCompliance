from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.core.security import hash_token
from app.database.models import Project, ProjectScope, SearchHistory, User, UserSession
from app.main import app
from app.services.auth_service import reset_login_throttles


def _register_user(
    client: TestClient,
    *,
    email: str,
    full_name: str = "Compliance Officer",
    username: str | None = None,
    password: str = "StrongLocalPass!2026",
):
    payload: dict[str, object] = {
        "full_name": full_name,
        "email": email,
        "password": password,
        "confirm_password": password,
        "terms_accepted": True,
    }
    if username is not None:
        payload["username"] = username
    return client.post("/api/v1/auth/register", json=payload)


def test_registration_validation_and_verification_workflow(api_client) -> None:
    reset_login_throttles()

    # Rejects missing terms acceptance
    bad_terms = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jane Doe",
            "email": "jane@example.org",
            "password": "StrongLocalPass!2026",
            "confirm_password": "StrongLocalPass!2026",
            "terms_accepted": False,
        },
    )
    assert bad_terms.status_code == 422

    # Rejects password mismatch
    mismatch = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jane Doe",
            "email": "jane@example.org",
            "password": "StrongLocalPass!2026",
            "confirm_password": "DifferentPassword!2026",
            "terms_accepted": True,
        },
    )
    assert mismatch.status_code == 422

    # Rejects weak password
    weak = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jane Doe",
            "email": "jane@example.org",
            "password": "weak",
            "confirm_password": "weak",
            "terms_accepted": True,
        },
    )
    assert weak.status_code == 422

    # Rejects invalid email
    bad_email = api_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Jane Doe",
            "email": "not-an-email",
            "password": "StrongLocalPass!2026",
            "confirm_password": "StrongLocalPass!2026",
            "terms_accepted": True,
        },
    )
    assert bad_email.status_code == 422

    # Successful registration sets HttpOnly + CSRF cookies and hides password hash
    ok = _register_user(api_client, email="jane.doe@clinic.example", username="janedoe")
    assert ok.status_code == 201
    body = ok.json()
    assert "password_hash" not in body["user"]
    assert body["user"]["is_verified"] is False
    assert body["verification_status"] == "PENDING_VERIFICATION"
    assert body["dev_verification_token"]

    # Rejects duplicate email (case-insensitive)
    dup_email = _register_user(api_client, email="JANE.DOE@CLINIC.EXAMPLE", username="jane2")
    assert dup_email.status_code == 409

    # Rejects duplicate username
    dup_user = _register_user(api_client, email="other@clinic.example", username="janedoe")
    assert dup_user.status_code == 409

    # Complete email verification
    verify_res = api_client.post(
        "/api/v1/auth/verify-email",
        json={"token": body["dev_verification_token"]},
    )
    assert verify_res.status_code == 200
    assert verify_res.json()["is_verified"] is True


def test_login_enumeration_protection_and_brute_force_throttling(api_client) -> None:
    reset_login_throttles()
    _register_user(api_client, email="locktest@clinic.example", username="locktest")
    api_client.cookies.clear()

    # Unknown account vs wrong password must return identical generic error message
    unknown_res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@clinic.example", "password": "WrongPassword!2026"},
    )
    wrong_pw_res = api_client.post(
        "/api/v1/auth/login",
        json={"email": "locktest@clinic.example", "password": "WrongPassword!2026"},
    )
    assert unknown_res.status_code == 401
    assert wrong_pw_res.status_code == 401
    assert unknown_res.json()["message"] == wrong_pw_res.json()["message"]

    # Exceed failed attempts limit (default 5) -> 429 lockout
    for _ in range(4):
        api_client.post(
            "/api/v1/auth/login",
            json={"email": "locktest@clinic.example", "password": "WrongPassword!2026"},
        )
    throttled = api_client.post(
        "/api/v1/auth/login",
        json={"email": "locktest@clinic.example", "password": "StrongLocalPass!2026"},
    )
    assert throttled.status_code == 429
    assert throttled.json()["code"] == "RATE_LIMITED"
    reset_login_throttles()


def test_cookie_csrf_refresh_rotation_replay_and_multidevice_sessions(test_db_session) -> None:
    reset_login_throttles()
    session_db, _ = test_db_session

    from app.database.database import get_db

    def _override_db():
        try:
            yield session_db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_db
    try:
        with TestClient(app) as client1, TestClient(app) as client2:
            reg = _register_user(client1, email="multi@clinic.example", username="multiuser")
            assert reg.status_code == 201
            old_access = reg.json()["access_token"]
            csrf1 = client1.cookies.get("wc_csrf_token")
            old_refresh1 = client1.cookies.get("wc_refresh_token")
            assert csrf1 and old_refresh1

            # Verify DB does not store raw refresh token
            db_sess = session_db.query(UserSession).filter(UserSession.id == reg.json()["session_id"]).first()
            assert db_sess is not None
            assert db_sess.session_identifier_hash != old_refresh1
            assert db_sess.session_identifier_hash == hash_token(old_refresh1)

            # Cookie-authenticated state change WITHOUT X-CSRF-Token must be blocked (403)
            no_csrf = client1.put("/api/v1/users/me", json={"full_name": "Should Fail"})
            assert no_csrf.status_code == 403

            # Cookie-authenticated state change WITH X-CSRF-Token succeeds
            with_csrf = client1.put(
                "/api/v1/users/me",
                json={"full_name": "Updated Officer"},
                headers={"X-CSRF-Token": csrf1},
            )
            assert with_csrf.status_code == 200
            assert with_csrf.json()["user"]["full_name"] == "Updated Officer"

            # Refresh rotation issues new access + refresh and invalidates old access JWT
            ref_res = client1.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf1})
            assert ref_res.status_code == 200
            new_access = ref_res.json()["access_token"]
            assert new_access != old_access

            old_token_check = client1.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {old_access}"},
            )
            assert old_token_check.status_code == 401

            # Second device logs in cleanly
            login2 = client2.post(
                "/api/v1/auth/login",
                json={"email": "multi@clinic.example", "password": "StrongLocalPass!2026", "device_name": "Laptop"},
            )
            assert login2.status_code == 200
            sid2 = login2.json()["session_id"]
            token2 = login2.json()["access_token"]

            sessions_list = client1.get("/api/v1/auth/sessions").json()
            assert sessions_list["active_count"] == 2

            # Revoke device 2 from device 1
            csrf_after_refresh = client1.cookies.get("wc_csrf_token") or ""
            rev_res = client1.delete(
                f"/api/v1/auth/sessions/{sid2}",
                headers={"X-CSRF-Token": csrf_after_refresh},
            )
            assert rev_res.status_code == 200
            assert rev_res.json()["revoked"] is True

            # Device 2 token is immediately rejected
            dev2_me = client2.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token2}"})
            assert dev2_me.status_code == 401

            # Replaying old rotated refresh token triggers replay protection or rejection
            replay = client2.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh1})
            assert replay.status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_expired_session_and_password_change_and_account_deletion_preserves_evidence(api_client, test_db_session) -> None:
    reset_login_throttles()
    session_db, _ = test_db_session

    reg = _register_user(api_client, email="owner@clinic.example", username="owneruser")
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    user_id = reg.json()["user"]["id"]
    sid = reg.json()["session_id"]

    # Create a compliance project & search history owned by this user
    proj = Project(
        name="Retained Audit Project",
        description="Must survive user deletion",
        target_url="https://example.org",
        domain="example.org",
        owner_id=user_id,
    )
    session_db.add(proj)
    session_db.flush()
    session_db.add(ProjectScope(project_id=proj.id, authorization_confirmed=True, authorized_domains="example.org"))
    session_db.add(SearchHistory(user_id=user_id, query="https://example.org", category="website_lookup", project_id=proj.id))
    session_db.commit()

    # Password change rejects wrong current password, succeeds on valid password and rotates session
    bad_pw = api_client.put(
        "/api/v1/users/me/password",
        json={
            "current_password": "WrongPassword!2026",
            "new_password": "NewStrongPass!2026",
            "confirm_new_password": "NewStrongPass!2026",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert bad_pw.status_code == 401

    good_pw = api_client.put(
        "/api/v1/users/me/password",
        json={
            "current_password": "StrongLocalPass!2026",
            "new_password": "NewStrongPass!2026",
            "confirm_new_password": "NewStrongPass!2026",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert good_pw.status_code == 200
    rotated_token = good_pw.json()["access_token"]
    rotated_sid = good_pw.json()["session_id"]
    assert rotated_sid != sid

    # Old token is immediately invalid after password change
    assert api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401

    # Expired session is rejected
    sess_row = session_db.query(UserSession).filter(UserSession.id == rotated_sid).first()
    assert sess_row is not None
    sess_row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    session_db.commit()
    assert api_client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {rotated_token}"}).status_code == 401

    # Sign back in with new password and delete account safely
    relogin = api_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@clinic.example", "password": "NewStrongPass!2026"},
    )
    assert relogin.status_code == 200
    fresh_token = relogin.json()["access_token"]

    del_res = api_client.request(
        "DELETE",
        "/api/v1/users/me",
        json={"password": "NewStrongPass!2026", "confirmation_text": "DELETE"},
        headers={"Authorization": f"Bearer {fresh_token}"},
    )
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True
    assert del_res.json()["retained_compliance_records"] is True

    # User & personal search history deleted, but compliance Project preserved
    session_db.expire_all()
    assert session_db.query(User).filter(User.id == user_id).first() is None
    assert session_db.query(SearchHistory).filter(SearchHistory.user_id == user_id).count() == 0
    retained_proj = session_db.query(Project).filter(Project.id == proj.id).first()
    assert retained_proj is not None
    assert retained_proj.owner_id is None


def test_search_history_crud_isolation_redaction_date_clear_and_retention(api_client, test_db_session) -> None:
    reset_login_throttles()
    session_db, _ = test_db_session

    reg_a = _register_user(api_client, email="usera@clinic.example", username="usera")
    token_a = reg_a.json()["access_token"]
    user_a_id = reg_a.json()["user"]["id"]

    api_client.cookies.clear()
    reg_b = _register_user(api_client, email="userb@clinic.example", username="userb")
    token_b = reg_b.json()["access_token"]
    user_b_id = reg_b.json()["user"]["id"]

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Unauthenticated access is blocked
    api_client.cookies.clear()
    assert api_client.get("/api/v1/search-history").status_code == 401

    # Record search with secret/token query param -> scrubbed before DB persistence
    rec = api_client.post(
        "/api/v1/search-history",
        json={
            "query": "https://portal.example.org/login?token=supersecret123&q=hipaa",
            "category": "website_lookup",
        },
        headers=headers_a,
    )
    assert rec.status_code == 201
    hist_a_id = rec.json()["id"]
    assert "supersecret123" not in rec.json()["query"]

    # Record B entry
    rec_b = api_client.post(
        "/api/v1/search-history",
        json={"query": "HSTS header missing", "category": "findings"},
        headers=headers_b,
    )
    assert rec_b.status_code == 201
    hist_b_id = rec_b.json()["id"]

    # Cross-user access and deletion blocked (404)
    assert api_client.get(f"/api/v1/search-history/{hist_a_id}", headers=headers_b).status_code == 404
    assert api_client.delete(f"/api/v1/search-history/{hist_a_id}", headers=headers_b).status_code == 404

    # Add dated historical rows for User A (today and 15 days ago)
    old_entry = SearchHistory(
        user_id=user_a_id,
        query="old-gdpr-audit",
        category="gdpr_controls",
        created_at=datetime.now(timezone.utc) - timedelta(days=15),
    )
    very_old_entry = SearchHistory(
        user_id=user_a_id,
        query="archive-retention-check",
        category="scan_history",
        created_at=datetime.now(timezone.utc) - timedelta(days=45),
    )
    session_db.add_all([old_entry, very_old_entry])
    session_db.commit()

    # Retention setting: 30 days -> listing prunes 45-day-old entry automatically
    ret_upd = api_client.put(
        "/api/v1/users/me",
        json={"search_history_retention_days": 30},
        headers=headers_a,
    )
    assert ret_upd.status_code == 200

    list_a = api_client.get("/api/v1/search-history?sort=newest", headers=headers_a)
    assert list_a.status_code == 200
    queries_a = [item["query"] for item in list_a.json()["items"]]
    assert "archive-retention-check" not in queries_a
    assert "old-gdpr-audit" in queries_a

    # Clear last 7 days keeps the 15-day-old entry, removes today's entry
    clr_7 = api_client.delete("/api/v1/search-history?last_days=7", headers=headers_a)
    assert clr_7.status_code == 200
    assert clr_7.json()["deleted_count"] == 1

    remaining_a = api_client.get("/api/v1/search-history", headers=headers_a).json()["items"]
    assert len(remaining_a) == 1
    assert remaining_a[0]["query"] == "old-gdpr-audit"

    # Clear all for User A leaves User B untouched
    clr_all = api_client.delete("/api/v1/search-history", headers=headers_a)
    assert clr_all.status_code == 200
    assert api_client.get("/api/v1/search-history", headers=headers_a).json()["total"] == 0
    assert session_db.query(SearchHistory).filter(SearchHistory.user_id == user_b_id).count() == 1
    assert api_client.get(f"/api/v1/search-history/{hist_b_id}", headers=headers_b).status_code == 200
