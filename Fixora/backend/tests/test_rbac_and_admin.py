"""Comprehensive tests for two-role RBAC (Admin + Citizen), Admin bootstrap CLI, and User Management."""

import pytest

from app.core.security import verify_password
from app.models.models import AuditEvent, User
from app.scripts.create_admin import create_admin_user, validate_database_url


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
    # Accepts local PostgreSQL and Supabase-hosted PostgreSQL URLs, returning only host & dbname
    local_url, local_host, local_db = validate_database_url(
        "postgresql+psycopg://fixora:secret@localhost:5432/fixora"
    )
    assert local_host == "localhost"
    assert local_db == "fixora"

    supa_url, supa_host, supa_db = validate_database_url(
        "postgresql+psycopg://postgres.abc:supersecret@aws-1-ap-southeast-1.pooler.supabase.com:5432/postgres?sslmode=require"
    )
    assert supa_host == "aws-1-ap-southeast-1.pooler.supabase.com"
    assert supa_db == "postgres"
    assert "supersecret" not in supa_host and "supersecret" not in supa_db

    # Rejects empty, non-PostgreSQL, or incomplete URLs
    for bad_url in [
        "",
        "sqlite:///./fixora.db",
        "postgresql+psycopg://user:secret@/postgres",
        "postgresql+psycopg://user:secret@db.abc.supabase.com/",
    ]:
        with pytest.raises(RuntimeError):
            validate_database_url(bad_url)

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

    # Ordinary admin cannot promote a citizen to admin (owner-provisioned only)
    role_escalate = client.patch(
        f"/api/v1/auth/users/{citizen_user.id}/role",
        headers=admin_headers,
        json={"role": "admin", "reason": "Attempted promotion"},
    )
    assert role_escalate.status_code == 403
    db_session.refresh(citizen_user)
    assert citizen_user.role == "citizen"

    # Citizen cannot call role update endpoint
    citizen_self_escalate = client.patch(
        f"/api/v1/auth/users/{citizen_user.id}/role",
        headers=citizen_headers,
        json={"role": "admin"},
    )
    assert citizen_self_escalate.status_code == 403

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
    assert "USER_STATUS_UPDATED" in actions


def test_httponly_cookie_session_restoration_and_logout(client, citizen_user):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": citizen_user.email, "password": "password123"},
    )
    assert login_res.status_code == 200
    set_cookie = login_res.headers.get("set-cookie", "")
    assert "fixora_access_token=" in set_cookie
    assert "httponly" in set_cookie.lower()

    me_res = client.get("/api/v1/auth/me")
    assert me_res.status_code == 200
    assert me_res.json()["email"] == citizen_user.email
    assert me_res.json()["role"] == "citizen"

    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200

    after_logout = client.get("/api/v1/auth/me")
    assert after_logout.status_code == 401
