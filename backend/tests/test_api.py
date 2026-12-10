from app.core.security import verify_password
from app.models.models import Feedback


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_auth_register_login_me_and_laravel_hash(client, citizen_user):
    # Laravel $2y$ prefix compatibility
    assert verify_password("password123", citizen_user.password)
    laravel_style = "$2y$" + citizen_user.password[4:]
    assert verify_password("password123", laravel_style)

    # Register new user
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "New Citizen", "email": "new@example.com", "password": "secretpassword"},
    )
    assert reg.status_code == 201
    data = reg.json()
    assert data["user"]["email"] == "new@example.com"
    assert data["user"]["role"] == "citizen"
    token = data["access_token"]

    # Me endpoint
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "new@example.com"

    # Login
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "new@example.com", "password": "secretpassword"},
    )
    assert login.status_code == 200
    assert "access_token" in login.json()

    # Invalid login
    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "new@example.com", "password": "wrong"},
    )
    assert bad.status_code == 422


def test_feedback_crud_comments_votes_and_ai(client, citizen_headers, admin_headers, db_session, citizen_user):
    # Create public feedback
    create_resp = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        json={
            "title": "Broken streetlight on Main Street",
            "body": "The streetlight near 42 Main Street has been out for 5 days, creating a safety hazard.",
            "location": "Downtown",
            "service": "Street Lighting",
            "feedback_type": "complaint",
            "is_public": True,
            "latitude": 42.3833,
            "longitude": 20.4333,
        },
    )
    assert create_resp.status_code == 201
    fb = create_resp.json()
    fb_id = fb["id"]
    assert fb["tracking_code"]
    assert fb["status"] == "under_review"

    # Public list includes it
    list_resp = client.get("/api/v1/feedback")
    assert list_resp.status_code == 200
    assert list_resp.json()["meta"]["total"] == 1

    # Map endpoint includes geolocated item
    map_resp = client.get("/api/v1/map/feedback", headers=citizen_headers)
    assert map_resp.status_code == 200
    assert len(map_resp.json()) == 1
    assert map_resp.json()[0]["latitude"] == 42.3833

    # Add comment and nested reply
    c1 = client.post(
        f"/api/v1/feedback/{fb_id}/comments",
        headers=citizen_headers,
        json={"content": "I noticed this too!"},
    )
    assert c1.status_code == 201
    comment_id = c1.json()["comment"]["id"]

    c2 = client.post(
        f"/api/v1/feedback/{fb_id}/comments",
        headers=admin_headers,
        json={"content": "Crew dispatched.", "parent_id": comment_id},
    )
    assert c2.status_code == 201

    # Toggle pin
    pin = client.post(f"/api/v1/feedback/comments/{comment_id}/toggle-pin", headers=admin_headers)
    assert pin.status_code == 200
    assert pin.json()["is_pinned"] is True

    # Vote upvote, switch to downvote, toggle off
    v1 = client.post("/api/v1/feedback/vote", headers=citizen_headers, json={"feedback_id": fb_id, "vote": "upvote"})
    assert v1.status_code == 200
    assert v1.json()["voteStatus"] == "upvote"

    v_counts = client.get(f"/api/v1/feedback/{fb_id}/votes", headers=citizen_headers)
    assert v_counts.json()["upvotes"] == 1
    assert v_counts.json()["total"] == 1

    v2 = client.post("/api/v1/feedback/vote", headers=citizen_headers, json={"feedback_id": fb_id, "vote": "upvote"})
    assert v2.json()["voteStatus"] is None

    # Admin status update
    st = client.post(
        "/api/v1/feedback/status",
        headers=admin_headers,
        json={"feedback_id": fb_id, "status": "resolved", "comment": "Bulb replaced"},
    )
    assert st.status_code == 201
    assert st.json()["status"] == "resolved"

    # Admin AI analyze trigger
    an = client.post(f"/api/v1/feedback/{fb_id}/analyze", headers=admin_headers)
    assert an.status_code == 200

    # Citizen cannot delete
    del_citizen = client.delete(f"/api/v1/feedback/{fb_id}", headers=citizen_headers)
    assert del_citizen.status_code == 403

    # Admin can delete
    del_admin = client.delete(f"/api/v1/feedback/{fb_id}", headers=admin_headers)
    assert del_admin.status_code == 200


def test_analytics_dashboard_and_chat(client, citizen_headers, admin_headers, db_session, citizen_user):
    fb = Feedback(
        user_id=citizen_user.id,
        title="Park bench repair",
        body="Bench in Central Park is broken and needs repair soon.",
        location="Central Park",
        feedback_type="problem",
        sentiment="negative",
        urgency_level="high",
        department_assigned="Parks and Recreation",
        is_public=True,
    )
    db_session.add(fb)
    db_session.commit()

    # Dashboard summary
    summary = client.get("/api/v1/dashboard/summary", headers=citizen_headers)
    assert summary.status_code == 200
    assert summary.json()["stats"]["total_feedback"] == 1

    # Admin-only stats
    assert client.get("/api/v1/dashboard/feedback-stats", headers=citizen_headers).status_code == 403
    stats = client.get("/api/v1/dashboard/feedback-stats", headers=admin_headers)
    assert stats.status_code == 200
    assert stats.json()["counts"]["total"] == 1

    # Analytics
    analytics = client.get("/api/v1/analytics", headers=admin_headers)
    assert analytics.status_code == 200
    assert analytics.json()["insights"]["total_feedback"] == 1

    gen = client.post("/api/v1/analytics/generate-ai", headers=admin_headers)
    assert gen.status_code == 200

    # Chat workflow
    conv_resp = client.post("/api/v1/chat/conversations", headers=admin_headers)
    assert conv_resp.status_code == 201
    conv_id = conv_resp.json()["conversation"]["id"]

    msg_resp = client.post(
        f"/api/v1/chat/conversations/{conv_id}/messages",
        headers=admin_headers,
        json={"message": "What are the urgent park issues?"},
    )
    assert msg_resp.status_code == 200
    assert msg_resp.json()["success"] is True
    assert "assistant_message" in msg_resp.json()

    # Ownership check
    other_get = client.get(f"/api/v1/chat/conversations/{conv_id}", headers=citizen_headers)
    assert other_get.status_code == 403

    del_conv = client.delete(f"/api/v1/chat/conversations/{conv_id}", headers=admin_headers)
    assert del_conv.status_code == 200


def test_background_feedback_analysis_session_lifecycle(db_session, citizen_user):
    from unittest.mock import MagicMock, patch
    from app.models.models import Feedback
    from app.tasks.background import run_feedback_analysis_sync

    fb = Feedback(
        user_id=citizen_user.id,
        title="Broken streetlight on Main Rd",
        body="Streetlight near Main Rd junction has been out for 5 days.",
        location="Main Rd",
        status="submitted",
        is_public=True,
    )
    db_session.add(fb)
    db_session.commit()
    db_session.refresh(fb)

    # 1. Successful background analysis uses test SessionLocal and populates AI fields
    run_feedback_analysis_sync(fb.id, force=True)
    db_session.expire_all()
    refreshed = db_session.query(Feedback).filter(Feedback.id == fb.id).first()
    assert refreshed is not None
    assert refreshed.feedback_type is not None
    assert refreshed.sentiment is not None

    # 2. Exception during analysis rolls back and closes the background session reliably
    mock_session = MagicMock()
    mock_session.query.return_value.filter.return_value.first.return_value = refreshed
    with patch("app.tasks.background.SessionLocal", return_value=mock_session), patch(
        "app.tasks.background.analyze_feedback_item", side_effect=RuntimeError("AI failure")
    ):
        run_feedback_analysis_sync(fb.id, force=True)
    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()

