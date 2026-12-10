"""Tests for Fixora AI Analytics: empty DB, real DB grounding, metrics, cache invalidation, and RBAC."""

from datetime import datetime, timedelta, timezone

import pytest

from app.core.security import create_access_token, hash_password
from app.integrations.ai.mock_provider import MockAIProvider
from app.models.models import (
    AIAnalysis,
    ClusterMember,
    Feedback,
    FeedbackStatus,
    FeedbackVote,
    PriorityAssessment,
    ProblemCluster,
    User,
)
from app.services.ai_service import ANALYTICS_CACHE_KEY, invalidate_analytics_cache
from app.services.cache_service import cache


def _make_officer_headers(db_session):
    officer = User(
        name="Officer Test",
        email="officer_analytics@example.com",
        password=hash_password("password123"),
        role="government_officer",
    )
    db_session.add(officer)
    db_session.commit()
    db_session.refresh(officer)
    token = create_access_token(officer.id, {"role": officer.role})
    return {"Authorization": f"Bearer {token}"}


def _seed_analytics_dataset(db_session, citizen_user):
    now = datetime.now(timezone.utc)

    fb1 = Feedback(
        user_id=citizen_user.id,
        title="Burst water main near Sector 4",
        body="Major water pipe burst flooding the road.",
        location="Sector 4",
        district="North District",
        feedback_type="problem",
        sentiment="negative",
        urgency_level="critical",
        severity="critical",
        department_assigned="Water Supply",
        domain="Water Supply",
        status="resolved",
        is_public=True,
        created_at=now - timedelta(hours=10),
    )
    fb2 = Feedback(
        user_id=citizen_user.id,
        title="Low water pressure in Sector 4",
        body="Water pressure dropped across Sector 4 apartments.",
        location="Sector 4",
        district="North District",
        feedback_type="problem",
        sentiment="negative",
        urgency_level="high",
        severity="high",
        department_assigned="Water Supply",
        domain="Water Supply",
        status="under_review",
        is_public=True,
        created_at=now - timedelta(hours=6),
    )
    fb3 = Feedback(
        user_id=citizen_user.id,
        title="New LED streetlights working great",
        body="Thank you for installing bright LED lights in Green Park.",
        location="Green Park",
        district="South District",
        feedback_type="praise",
        sentiment="positive",
        urgency_level="low",
        severity="low",
        department_assigned="Parks and Recreation",
        domain="Parks and Recreation",
        status="under_review",
        is_public=True,
        created_at=now - timedelta(hours=2),
    )
    db_session.add_all([fb1, fb2, fb3])
    db_session.flush()

    db_session.add_all([
        AIAnalysis(
            feedback_id=fb1.id,
            sentiment="negative",
            suggested_tags=["water-pipe", "flooding"],
            summary="Burst water main in Sector 4.",
            department_suggestion="Water Supply",
            severity="critical",
            urgency="critical",
        ),
        AIAnalysis(
            feedback_id=fb2.id,
            sentiment="negative",
            suggested_tags=["water-pressure", "sector-4"],
            summary="Low water pressure reported in Sector 4.",
            department_suggestion="Water Supply",
            severity="high",
            urgency="high",
        ),
        AIAnalysis(
            feedback_id=fb3.id,
            sentiment="positive",
            suggested_tags=["streetlights", "green-park"],
            summary="Positive feedback on Green Park LED lights.",
            department_suggestion="Parks and Recreation",
            severity="low",
            urgency="low",
        ),
    ])

    db_session.add_all([
        PriorityAssessment(
            feedback_id=fb1.id,
            priority_score=92.0,
            urgency_score=95.0,
            severity_score=95.0,
            recommended_priority="critical",
        ),
        PriorityAssessment(
            feedback_id=fb2.id,
            priority_score=78.0,
            urgency_score=75.0,
            severity_score=75.0,
            recommended_priority="high",
        ),
        PriorityAssessment(
            feedback_id=fb3.id,
            priority_score=22.0,
            urgency_score=20.0,
            severity_score=20.0,
            recommended_priority="low",
        ),
    ])

    cluster = ProblemCluster(
        name="Sector 4 Water Distribution Disruption",
        summary="Repeated water main and pressure issues in Sector 4.",
        domain="Water Supply",
        district="North District",
        department_assigned="Water Supply",
        priority="critical",
        status="active",
    )
    db_session.add(cluster)
    db_session.flush()
    db_session.add_all([
        ClusterMember(cluster_id=cluster.id, feedback_id=fb1.id, similarity_score=0.91),
        ClusterMember(cluster_id=cluster.id, feedback_id=fb2.id, similarity_score=0.88),
    ])

    # Status history on fb1 after 4 hours -> response_time = 4.0h
    db_session.add(
        FeedbackStatus(
            feedback_id=fb1.id,
            status="resolved",
            admin_id="1",
            user_id=citizen_user.id,
            comment="Repaired main valve",
            changed_at=now - timedelta(hours=6),
            created_at=now - timedelta(hours=6),
        )
    )
    # 1 of 3 feedback items has a vote -> engagement_rate = 33.3%
    db_session.add(FeedbackVote(feedback_id=fb1.id, user_id=citizen_user.id))
    db_session.commit()


def test_empty_database_returns_no_fake_topics_or_metrics(client, admin_headers):
    invalidate_analytics_cache()

    res = client.get("/api/v1/analytics", headers=admin_headers)
    assert res.status_code == 200
    body = res.json()

    assert body["insights"]["total_feedback"] == 0
    assert body["insights"]["analyzed_feedback"] == 0
    assert body["insights"]["sentiment_distribution"] == {"positive": 0, "negative": 0, "neutral": 0}
    assert body["insights"]["sentiment_percentages"] == {"positive": 0.0, "negative": 0.0, "neutral": 0.0}
    assert body["prioritized_topics"] == []
    assert body["ai_recommendations"] == {
        "immediate_actions": [],
        "long_term_strategies": [],
        "resource_allocation": [],
        "communication_strategies": [],
    }
    assert body["performance_metrics"] == {
        "response_time": 0.0,
        "resolution_rate": 0.0,
        "citizen_satisfaction": 0.0,
        "engagement_rate": 0.0,
    }
    assert body["needs_ai_generation"] is False

    # Direct provider check
    mock_res = MockAIProvider().generate_analytics({"total_feedback": 0, "department_distribution": {}})
    assert mock_res["prioritized_topics"] == []


def test_populated_analytics_grounded_in_real_db_records(client, db_session, citizen_user, admin_headers):
    invalidate_analytics_cache()
    _seed_analytics_dataset(db_session, citizen_user)

    res = client.get("/api/v1/analytics", headers=admin_headers)
    assert res.status_code == 200
    body = res.json()

    ins = body["insights"]
    assert ins["total_feedback"] == 3
    assert ins["analyzed_feedback"] == 3
    assert ins["sentiment_distribution"] == {"positive": 1, "negative": 2, "neutral": 0}
    assert ins["sentiment_percentages"] == {"positive": 33.3, "negative": 66.7, "neutral": 0.0}
    assert ins["urgency_distribution"] == {"critical": 1, "high": 1, "medium": 0, "low": 1}

    topics = body["prioritized_topics"]
    assert len(topics) == 2
    # Highest priority topic must be the Water Supply cluster: (92 + 78) / 2 = 85.0
    assert topics[0]["topic"] == "Sector 4 Water Distribution Disruption"
    assert topics[0]["priority_score"] == 85.0
    assert topics[0]["urgency_score"] == 85.0
    assert topics[0]["feedback_count"] == 2
    assert topics[0]["locations"] == ["Sector 4"]
    assert "water-pipe" in topics[0]["related_keywords"]

    # Second topic is Parks and Recreation with priority 22.0
    assert topics[1]["topic"] == "Parks and Recreation"
    assert topics[1]["priority_score"] == 22.0

    # Performance metrics computed from real data (no 24.0 / 75.0 constants)
    perf = body["performance_metrics"]
    assert perf["resolution_rate"] == 33.3
    assert perf["citizen_satisfaction"] == 33.3
    assert perf["engagement_rate"] == 33.3
    assert perf["response_time"] == 4.0

    # Location hotspots have real avg_urgency (Sector 4: (4+3)/2 = 3.5; Green Park: 1.0)
    hotspots = {h["location"]: h for h in ins["location_hotspots"]}
    assert hotspots["Sector 4"]["avg_urgency"] == 3.5
    assert hotspots["Green Park"]["avg_urgency"] == 1.0

    # Recommendations reference real topic/department/location
    recs_text = " ".join(body["ai_recommendations"]["immediate_actions"])
    assert "Water Supply" in recs_text
    assert "Sector 4" in recs_text


def test_analytics_cache_invalidation_and_rbac(client, db_session, citizen_user, citizen_headers, admin_headers):
    invalidate_analytics_cache()
    officer_headers = _make_officer_headers(db_session)

    # Unauthenticated -> 401
    assert client.get("/api/v1/analytics").status_code == 401
    assert client.post("/api/v1/analytics/generate-ai").status_code == 401
    assert client.post("/api/v1/analytics/clear-cache").status_code == 401

    # Citizen & deferred government_officer -> 403 on admin-only analytics endpoints
    assert client.get("/api/v1/analytics", headers=citizen_headers).status_code == 403
    assert client.post("/api/v1/analytics/generate-ai", headers=citizen_headers).status_code == 403
    assert client.post("/api/v1/analytics/clear-cache", headers=citizen_headers).status_code == 403
    assert client.post("/api/v1/analytics/generate-ai", headers=officer_headers).status_code == 403
    assert client.post("/api/v1/analytics/clear-cache", headers=officer_headers).status_code == 403

    # Admin -> 200
    assert client.post("/api/v1/analytics/generate-ai", headers=admin_headers).status_code == 200
    assert client.post("/api/v1/analytics/clear-cache", headers=admin_headers).status_code == 200

    # Stale cache detection when DB total_feedback changes
    cache.set(
        ANALYTICS_CACHE_KEY,
        {"insights": {"total_feedback": 99}, "prioritized_topics": []},
        ttl_seconds=3600,
    )
    res = client.get("/api/v1/analytics", headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["insights"]["total_feedback"] == 0
    assert res.json()["is_cached"] is False
    assert cache.get(ANALYTICS_CACHE_KEY) is None

    # Creating feedback invalidates cache
    cache.set(
        ANALYTICS_CACHE_KEY,
        {"insights": {"total_feedback": 0}, "prioritized_topics": []},
        ttl_seconds=3600,
    )
    create_res = client.post(
        "/api/v1/feedback",
        headers=citizen_headers,
        json={"title": "Broken streetlight on Elm St", "body": "The streetlight has been out for 3 nights.", "location": "Elm St"},
    )
    assert create_res.status_code == 201
    assert cache.get(ANALYTICS_CACHE_KEY) is None


# ── Gemini Timeout, 503 Fallback, Job Lifecycle & Stale Recovery ─────────────


def test_gemini_client_uses_millisecond_timeout_and_falls_back_on_timeout_and_503(monkeypatch):
    from unittest.mock import MagicMock
    from app.integrations.ai.gemini_provider import GeminiProvider

    provider = GeminiProvider()
    monkeypatch.setattr(provider.settings, "GEMINI_API_KEY", "fake-test-key")
    monkeypatch.setattr(provider.settings, "AI_REQUEST_TIMEOUT", 25)

    # Verify HttpOptions timeout is configured in milliseconds (25 * 1000 = 25000 ms)
    client_obj = provider._get_client()
    assert client_obj._api_client._http_options.timeout == 25000

    summary = {
        "total_feedback": 2,
        "department_distribution": {"Public Works": 2},
        "topics": [{"id": "dept_1", "topic": "Public Works", "department": "Public Works", "feedback_count": 2}],
    }

    # 1. Timeout exception -> falls back cleanly to MockAIProvider
    timeout_client = MagicMock()
    timeout_client.models.generate_content.side_effect = TimeoutError("Read timed out")
    monkeypatch.setattr(provider, "_get_client", lambda: timeout_client)
    res_timeout = provider.generate_analytics(summary)
    assert len(res_timeout["prioritized_topics"]) == 1
    assert res_timeout["prioritized_topics"][0]["department"] == "Public Works"

    # 2. 503 UNAVAILABLE exception -> falls back cleanly to MockAIProvider
    unavailable_client = MagicMock()
    unavailable_client.models.generate_content.side_effect = RuntimeError("503 UNAVAILABLE")
    monkeypatch.setattr(provider, "_get_client", lambda: unavailable_client)
    res_503 = provider.generate_analytics(summary)
    assert len(res_503["prioritized_topics"]) == 1
    assert len(res_503["ai_recommendations"]["immediate_actions"]) > 0


def test_analytics_job_progress_completion_and_failure_transition(
    db_session, citizen_user, monkeypatch
):
    from app.services import ai_service
    from app.services.ai_service import ANALYTICS_STATUS_KEY, generate_and_cache_analytics

    invalidate_analytics_cache()
    _seed_analytics_dataset(db_session, citizen_user)

    recorded_progress: list[tuple[str, int]] = []
    orig_set = ai_service.set_analytics_status

    def _spy_set(**kwargs):
        recorded_progress.append((kwargs["status"], kwargs["progress"]))
        return orig_set(**kwargs)

    monkeypatch.setattr(ai_service, "set_analytics_status", _spy_set)

    # Successful run reaches 100% completed through 25 -> 60 -> 90 -> 100
    generate_and_cache_analytics(db_session, user_id=citizen_user.id)
    assert recorded_progress == [
        ("processing", 25),
        ("processing", 60),
        ("processing", 90),
        ("completed", 100),
    ]
    assert cache.get(ANALYTICS_STATUS_KEY)["status"] == "completed"
    assert cache.get(ANALYTICS_STATUS_KEY)["progress"] == 100

    # Unexpected exception transitions job to failed (never stuck at 25% or completed)
    monkeypatch.setattr(
        ai_service,
        "_compute_analytics_snapshot",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("Simulated failure")),
    )
    with pytest.raises(RuntimeError):
        generate_and_cache_analytics(db_session, user_id=citizen_user.id)

    failed_status = cache.get(ANALYTICS_STATUS_KEY)
    assert failed_status["status"] == "failed"
    assert failed_status["progress"] == 0
    assert "RuntimeError" in failed_status["message"]


def test_stale_processing_job_recovered_and_active_job_not_duplicated(
    client, admin_headers, monkeypatch
):
    from app.services.ai_service import ANALYTICS_STATUS_KEY, set_analytics_status

    invalidate_analytics_cache()
    # Prevent actual background task from overwriting status during endpoint test
    monkeypatch.setattr("app.api.v1.analytics.run_ai_analytics_sync", lambda *args, **kwargs: None)

    # 1. Active job (< 120s old) is NOT duplicated
    fresh_started = (datetime.now(timezone.utc) - timedelta(seconds=15)).isoformat()
    set_analytics_status(
        status="processing",
        message="Generating AI insights...",
        progress=60,
        started_at=fresh_started,
    )
    dup_res = client.post("/api/v1/analytics/generate-ai", headers=admin_headers)
    assert dup_res.status_code == 200
    assert dup_res.json()["message"] == "Analysis is already in progress."
    assert cache.get(ANALYTICS_STATUS_KEY)["progress"] == 60

    # 2. Stale job (> 120s old) IS recovered and starts fresh at 10%
    stale_started = (datetime.now(timezone.utc) - timedelta(seconds=180)).isoformat()
    set_analytics_status(
        status="processing",
        message="Preparing database analytics...",
        progress=25,
        started_at=stale_started,
    )
    rec_res = client.post("/api/v1/analytics/generate-ai", headers=admin_headers)
    assert rec_res.status_code == 200
    assert "started" in rec_res.json()["message"].lower()
    new_status = cache.get(ANALYTICS_STATUS_KEY)
    assert new_status["status"] == "processing"
    assert new_status["progress"] == 10
    assert new_status["started_at"] != stale_started

