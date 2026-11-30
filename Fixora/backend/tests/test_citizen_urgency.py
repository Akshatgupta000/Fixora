"""Tests for citizen-reported urgency preservation across submission, AI analysis, priority, and analytics."""

import pytest

from app.models.models import AIAnalysis, Feedback, PriorityAssessment
from app.services.ai_service import analyze_feedback_item, invalidate_analytics_cache


def test_multipart_submission_with_high_urgency_and_ai_preservation(
    client, db_session, citizen_headers, admin_headers
):
    invalidate_analytics_cache()

    res = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        data={
            "title": "Streetlight not working",
            "body": "Multiple streetlights on Main Road are not working after dark.",
            "feedback_type": "problem",
            "urgency_level": "high",
            "is_public": "true",
            "location": "Main Road",
        },
    )
    assert res.status_code == 201
    fb_id = res.json()["id"]
    assert res.json()["urgency_level"] == "high"

    fb = db_session.query(Feedback).filter(Feedback.id == fb_id).one()
    assert fb.urgency_level == "high"

    pa = db_session.query(PriorityAssessment).filter(PriorityAssessment.feedback_id == fb_id).one()
    assert pa.urgency_score == 75.0

    # Run AI analysis (MockAIProvider classifies "Streetlight not working" without urgent keywords as medium)
    analysis = analyze_feedback_item(db_session, fb, force=True)
    db_session.refresh(fb)
    db_session.refresh(pa)

    assert analysis.urgency == "medium"
    assert fb.urgency_level == "high"
    assert pa.urgency_score == 75.0

    # Analytics must report High: 1 and topic urgency_score: 75.0
    analytics_res = client.get("/api/v1/analytics", headers=admin_headers)
    assert analytics_res.status_code == 200
    body = analytics_res.json()
    assert body["insights"]["urgency_distribution"]["high"] == 1
    assert body["insights"]["urgency_distribution"]["medium"] == 0
    assert body["prioritized_topics"][0]["urgency_score"] == 75.0


@pytest.mark.parametrize(
    ("level", "expected_score"),
    [
        ("low", 25.0),
        ("medium", 50.0),
        ("high", 75.0),
        ("critical", 100.0),
    ],
)
def test_all_allowed_urgency_levels(client, db_session, citizen_headers, level, expected_score):
    res = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        data={
            "title": f"Test {level} urgency report",
            "body": "Testing citizen-reported urgency level persistence and scoring.",
            "feedback_type": "problem",
            "urgency_level": level,
        },
    )
    assert res.status_code == 201
    fb_id = res.json()["id"]
    assert res.json()["urgency_level"] == level

    pa = db_session.query(PriorityAssessment).filter(PriorityAssessment.feedback_id == fb_id).one()
    assert pa.urgency_score == expected_score


def test_missing_urgency_backward_compatible_and_invalid_rejected(
    client, db_session, citizen_headers
):
    # Missing urgency_level -> backward compatible (None persisted, priority defaults urgency to 50.0)
    res_missing = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        data={
            "title": "Legacy client submission",
            "body": "Submitted without urgency_level field for backward compatibility.",
            "feedback_type": "suggestion",
        },
    )
    assert res_missing.status_code == 201
    fb_id = res_missing.json()["id"]
    assert res_missing.json()["urgency_level"] is None
    pa = db_session.query(PriorityAssessment).filter(PriorityAssessment.feedback_id == fb_id).one()
    assert pa.urgency_score == 50.0

    # Invalid urgency_level in multipart -> 422
    res_bad_form = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        data={
            "title": "Invalid urgency multipart",
            "body": "Submitting an unsupported urgency value should fail validation.",
            "urgency_level": "extreme",
        },
    )
    assert res_bad_form.status_code == 422

    # Invalid urgency_level in JSON -> 422
    res_bad_json = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        json={
            "title": "Invalid urgency json",
            "body": "Submitting an unsupported urgency value in JSON should fail.",
            "urgency_level": "super_high",
        },
    )
    assert res_bad_json.status_code == 422
