"""Comprehensive tests for two-role RBAC (Admin + Citizen), Admin bootstrap CLI, and User Management."""

import pytest

from app.core.security import verify_password
from app.models.models import AuditEvent, User
from app.scripts.create_admin import create_admin_user, verify_local_database_url


# ── Authentication & Registration ────────────────────────────────────────────


def test_public_registration_always_creates_citizen_and_rejects_escalation(client, db_session):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "name": "New Citizen",
            "email": "newcitizen@example.com",
            "password": "Password123!",
            "role": "admin",  # Attempted privilege escalation must be ignored
        },
    )
    assert res.status_code == 201
    data = res.json()
    assert data["user"]["role"] == "citizen"
    assert "password" not in data["user"]

    user = db_session.query(User).filter(User.email == "newcitizen@example.com").one()
    assert user.role == "citizen"
    assert verify_password("Password123!", user.password)


def test_login_invalid_credentials_and_inactive_user_rejected(client, db_session, citizen_user):
    # Wrong password -> 422
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": citizen_user.email, "password": "wrongpassword"},
    )
    assert bad.status_code == 422

    # Valid login -> 200 with role
    ok = client.post(
        "/api/v1/auth/login",
        json={"email": citizen_user.email, "password": "password123"},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "citizen"

    # Deactivate account -> 403
    citizen_user.is_active = False
    db_session.commit()
    inactive = client.post(
        "/api/v1/auth/login",
        json={"email": citizen_user.email, "password": "password123"},
    )
    assert inactive.status_code == 403


# ── Authorization (401 unauthenticated, 403 citizen, 200 admin) ───────────────


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/api/v1/auth/users"),
        ("GET", "/api/v1/auth/audit-logs"),
        ("GET", "/api/v1/dashboard/admin-summary"),
        ("GET", "/api/v1/analytics"),
        ("POST", "/api/v1/analytics/generate-ai"),
        ("POST", "/api/v1/analytics/clear-cache"),
        ("GET", "/api/v1/aishe/import/batches"),
        ("GET", "/api/v1/aishe/import/quality-issues"),
    ],
)
def test_admin_endpoints_enforce_401_and_403(client, citizen_headers, admin_headers, method, path):
    unauth = client.request(method, path)
    assert unauth.status_code == 401

    citizen_resp = client.request(method, path, headers=citizen_headers)
    assert citizen_resp.status_code == 403

    admin_resp = client.request(method, path, headers=admin_headers)
    assert admin_resp.status_code == 200


# ── Admin Bootstrap CLI ──────────────────────────────────────────────────────


def test_create_admin_cli_database_guard_and_user_creation(db_session, citizen_user):
    # Accepts valid local PostgreSQL URL
    assert (
        verify_local_database_url("postgresql+psycopg://fixora:secret@localhost:5432/fixora")
        == "postgresql+psycopg://fixora:secret@localhost:5432/fixora"
    )

    # Rejects Supabase / remote hosts / wrong driver / wrong db
    for bad_url in [
        "postgresql+psycopg://fixora:secret@db.abc.supabase.co:5432/postgres",
        "postgresql://fixora:secret@localhost:5432/fixora",
        "postgresql+psycopg://other:secret@localhost:5432/fixora",
        "postgresql+psycopg://fixora:secret@localhost:5432/otherdb",
    ]:
        with pytest.raises(RuntimeError):
            verify_local_database_url(bad_url)

    # Duplicate email on existing citizen -> raises ValueError and does NOT promote citizen
    with pytest.raises(ValueError, match="already exists"):
        create_admin_user(
            db_session,
            name="Should Fail",
            email=citizen_user.email,
            password="AdminPassword123!",
        )
    db_session.refresh(citizen_user)
    assert citizen_user.role == "citizen"

    # Creates active admin with hashed password
    admin = create_admin_user(
        db_session,
        name="Local Bootstrap Admin",
        email="bootstrap.admin@example.com",
        password="AdminPassword123!",
    )
    assert admin.role == "admin"
    assert admin.is_active is True
    assert admin.password != "AdminPassword123!"
    assert verify_password("AdminPassword123!", admin.password)


# ── Admin User Management ────────────────────────────────────────────────────


def test_admin_user_management_crud_self_lockout_and_audit_logs(
    client, db_session, citizen_user, admin_user, citizen_headers, admin_headers
):
    # List users with search & role filter (password never exposed)
    list_res = client.get("/api/v1/auth/users?search=citizen", headers=admin_headers)
    assert list_res.status_code == 200
    body = list_res.json()
    assert body["total"] == 1
    assert body["items"][0]["email"] == citizen_user.email
    assert "password" not in body["items"][0]

    # Detail endpoint
    detail = client.get(f"/api/v1/auth/users/{citizen_user.id}", headers=admin_headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == citizen_user.id

    # Invalid role rejected (future roles cannot be assigned yet)
    bad_role = client.patch(
        f"/api/v1/auth/users/{citizen_user.id}/role",
        headers=admin_headers,
        json={"role": "government_officer"},
    )
    assert bad_role.status_code == 422

    # Valid role change + audit log
    role_ok = client.patch(
        f"/api/v1/auth/users/{citizen_user.id}/role",
        headers=admin_headers,
        json={"role": "admin", "reason": "Promote for testing"},
    )
    assert role_ok.status_code == 200
    assert role_ok.json()["role"] == "admin"

    # Self-demotion prevented
    self_demote = client.patch(
        f"/api/v1/auth/users/{admin_user.id}/role",
        headers=admin_headers,
        json={"role": "citizen"},
    )
    assert self_demote.status_code == 400

    # Status toggle + self-deactivation prevented
    deactivate = client.patch(
        f"/api/v1/auth/users/{citizen_user.id}/status",
        headers=admin_headers,
        json={"is_active": False, "reason": "Suspend test user"},
    )
    assert deactivate.status_code == 200
    assert deactivate.json()["is_active"] is False

    self_deactivate = client.patch(
        f"/api/v1/auth/users/{admin_user.id}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert self_deactivate.status_code == 400

    # Audit logs recorded
    logs = client.get("/api/v1/auth/audit-logs?resource_type=User", headers=admin_headers)
    assert logs.status_code == 200
    actions = {e["action"] for e in logs.json()}
    assert {"USER_ROLE_UPDATED", "USER_STATUS_UPDATED"}.issubset(actions)


def test_production_security_startup_guard():
    import pytest
    from pydantic import ValidationError
    from app.core.config import Settings

    # 1. Valid local/test configuration
    local_cfg = Settings(_env_file=None, APP_ENV="local", AUTH_DISABLED=True)
    assert local_cfg.APP_ENV == "local"
    test_cfg = Settings(_env_file=None, APP_ENV="test")
    assert test_cfg.APP_ENV == "test"

    # 2. Valid production configuration
    strong_secret = "a-very-strong-random-production-secret-key-at-least-32-chars"
    prod_cfg = Settings(_env_file=None, APP_ENV="production", AUTH_DISABLED=False, SECRET_KEY=strong_secret)
    assert prod_cfg.APP_ENV == "production"

    # 3. Insecure production: AUTH_DISABLED=True
    with pytest.raises(ValidationError, match="AUTH_DISABLED"):
        Settings(_env_file=None, APP_ENV="production", AUTH_DISABLED=True, SECRET_KEY=strong_secret)

    # 4. Insecure production: default or short SECRET_KEY (secret value not leaked)
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(_env_file=None, APP_ENV="production", AUTH_DISABLED=False)

    short_secret = "short-secret-123"
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, APP_ENV="production", AUTH_DISABLED=False, SECRET_KEY=short_secret)
    assert short_secret not in str(exc_info.value)


def test_role_based_login_enforcement(client, citizen_user, admin_user):
    # 1. Citizen with expected_role=citizen -> 200
    r_cit_ok = client.post(
        "/api/v1/auth/login",
        json={"email": citizen_user.email, "password": "password123", "expected_role": "citizen"},
    )
    assert r_cit_ok.status_code == 200
    assert r_cit_ok.json()["user"]["role"] == "citizen"

    # 2. Admin with expected_role=admin -> 200
    r_adm_ok = client.post(
        "/api/v1/auth/login",
        json={"email": admin_user.email, "password": "password123", "expected_role": "admin"},
    )
    assert r_adm_ok.status_code == 200
    assert r_adm_ok.json()["user"]["role"] == "admin"

    # 3. Citizen trying Admin Login -> 403, no auth cookie set
    r_cit_adm = client.post(
        "/api/v1/auth/login",
        json={"email": citizen_user.email, "password": "password123", "expected_role": "admin"},
    )
    assert r_cit_adm.status_code == 403
    assert "fixora_token" not in r_cit_adm.cookies

    # 4. Admin trying Citizen Login -> 403, no auth cookie set
    r_adm_cit = client.post(
        "/api/v1/auth/login",
        json={"email": admin_user.email, "password": "password123", "expected_role": "citizen"},
    )
    assert r_adm_cit.status_code == 403
    assert "fixora_token" not in r_adm_cit.cookies
