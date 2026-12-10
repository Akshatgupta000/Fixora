"""Regression tests for private feedback isolation on Map and AI Chat."""

from app.core.security import create_access_token, hash_password
from app.models.models import Feedback, User
from app.services.chat_service import ChatService


def _seed_two_citizens_and_feedback(db_session, citizen_a):
    citizen_b = User(
        name="Citizen B",
        email="citizen_b@example.com",
        password=hash_password("password123"),
        role="citizen",
    )
    db_session.add(citizen_b)
    db_session.commit()
    db_session.refresh(citizen_b)

    headers_a = {
        "Authorization": f"Bearer {create_access_token(citizen_a.id, {'role': citizen_a.role})}"
    }
    headers_b = {
        "Authorization": f"Bearer {create_access_token(citizen_b.id, {'role': citizen_b.role})}"
    }

    fb_public = Feedback(
        user_id=citizen_b.id,
        title="Public Park Broken Fountain",
        body="The public fountain in City Park is leaking water.",
        location="City Park",
        latitude=28.6139,
        longitude=77.2090,
        urgency_level="medium",
        is_public=True,
    )
    fb_a_private = Feedback(
        user_id=citizen_a.id,
        title="Citizen A Private Alley Light",
        body="Private report by Citizen A about alley lighting.",
        location="Sector 12",
        latitude=28.6200,
        longitude=77.2150,
        urgency_level="high",
        is_public=False,
    )
    fb_b_private = Feedback(
        user_id=citizen_b.id,
        title="Citizen B Confidential Drain Issue",
        body="Confidential report by Citizen B that must never leak.",
        location="Private Lane 99",
        latitude=28.6300,
        longitude=77.2250,
        urgency_level="critical",
        is_public=False,
    )
    db_session.add_all([fb_public, fb_a_private, fb_b_private])
    db_session.commit()
    return citizen_b, headers_a, headers_b, fb_public, fb_a_private, fb_b_private


def test_map_feedback_privacy_for_citizens_and_admin(
    client, db_session, citizen_user, admin_headers
):
    _, headers_a, _, fb_pub, fb_a_priv, fb_b_priv = _seed_two_citizens_and_feedback(
        db_session, citizen_user
    )

    # Citizen A sees public + own private, NEVER Citizen B's private
    res_a = client.get("/api/v1/map/feedback", headers=headers_a)
    assert res_a.status_code == 200
    ids_a = {item["id"] for item in res_a.json()}
    assert fb_pub.id in ids_a
    assert fb_a_priv.id in ids_a
    assert fb_b_priv.id not in ids_a

    # Admin sees all feedback including both private items
    res_admin = client.get("/api/v1/map/feedback", headers=admin_headers)
    assert res_admin.status_code == 200
    ids_admin = {item["id"] for item in res_admin.json()}
    assert {fb_pub.id, fb_a_priv.id, fb_b_priv.id}.issubset(ids_admin)


def test_chat_feedback_context_privacy_for_citizens_and_admin(
    client, db_session, citizen_user, admin_user, admin_headers
):
    _, headers_a, _, fb_pub, fb_a_priv, fb_b_priv = _seed_two_citizens_and_feedback(
        db_session, citizen_user
    )

    service = ChatService()

    # Citizen A context excludes Citizen B's private feedback (samples & totals)
    ctx_a = service._get_feedback_context(db_session, "Confidential Drain Issue", current_user=citizen_user)
    sample_ids_a = {fb.id for fb in ctx_a["samples"]}
    assert fb_b_priv.id not in sample_ids_a
    assert fb_pub.id in sample_ids_a
    assert fb_a_priv.id in sample_ids_a
    assert ctx_a["statistics"]["total_feedback"] == 2
    assert ctx_a["statistics"]["urgency_distribution"]["critical"] == 0

    # End-to-end Citizen A chat prompt/response must not contain Citizen B's private title
    conv_a = client.post("/api/v1/chat/conversations", headers=headers_a).json()["conversation"]
    msg_a = client.post(
        f"/api/v1/chat/conversations/{conv_a['id']}/messages",
        headers=headers_a,
        json={"message": "Tell me about Confidential Drain Issue or Private Alley Light"},
    )
    assert msg_a.status_code == 200
    reply_a = msg_a.json()["assistant_message"]["content"]
    assert "Citizen B Confidential Drain Issue" not in reply_a
    assert "Total Feedback Reports: 2" in reply_a

    # Admin context includes all feedback (and keyword search finds Citizen B's private report)
    ctx_admin_all = service._get_feedback_context(db_session, "", current_user=admin_user)
    sample_ids_admin = {fb.id for fb in ctx_admin_all["samples"]}
    assert {fb_pub.id, fb_a_priv.id, fb_b_priv.id}.issubset(sample_ids_admin)
    assert ctx_admin_all["statistics"]["total_feedback"] == 3

    ctx_admin_kw = service._get_feedback_context(db_session, "Confidential Drain Issue", current_user=admin_user)
    assert fb_b_priv.id in {fb.id for fb in ctx_admin_kw["samples"]}

    conv_admin = client.post("/api/v1/chat/conversations", headers=admin_headers).json()["conversation"]
    msg_admin = client.post(
        f"/api/v1/chat/conversations/{conv_admin['id']}/messages",
        headers=admin_headers,
        json={"message": "What are the critical issues?"},
    )
    assert msg_admin.status_code == 200
    assert "Total Feedback Reports: 3" in msg_admin.json()["assistant_message"]["content"]
