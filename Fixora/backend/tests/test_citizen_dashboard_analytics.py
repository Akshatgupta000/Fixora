"""Comprehensive accuracy & edge-case tests for Citizen Dashboard left-side analytics."""

from datetime import datetime, timedelta, timezone

from app.core.security import hash_password
from app.models.models import (
    AIAnalysis,
    Feedback,
    FeedbackComment,
    FeedbackStatus,
    FeedbackVote,
    User,
)


def test_dashboard_summary_unauthorized_rejected(client):
    res = client.get("/api/v1/dashboard/summary")
    assert res.status_code == 401


def test_dashboard_summary_empty_database(client, citizen_headers):
    res = client.get("/api/v1/dashboard/summary", headers=citizen_headers)
    assert res.status_code == 200
    body = res.json()

    assert body["community_response_rate"] == {
        "percentage": None,
        "resolved_count": 0,
        "eligible_report_count": 0,
    }
    assert body["community_activity"] == {
        "resolved": 0,
        "reports": 0,
        "citizens": 0,
    }
    assert body["feedback_by_type"] == []
    assert body["community_sentiment"] == {
        "positive": 0.0,
        "neutral": 0.0,
        "negative": 0.0,
        "analyzed_count": 0,
        "eligible_count": 0,
        "coverage_percentage": 0.0,
        "low_sample": False,
    }
    assert body["sentiment_distribution"] == []
    assert body["top_area"] == {"name": None, "report_count": 0}


def test_dashboard_summary_one_open_and_one_addressed_report(
    client, db_session, citizen_user, citizen_headers
):
    fb1 = Feedback(
        user_id=citizen_user.id,
        title="Broken streetlight",
        body="Streetlight near block A has been out for 4 days.",
        feedback_type="problem",
        status="under_review",
        is_public=True,
        location="Ward 4",
    )
    db_session.add(fb1)
    db_session.commit()

    res1 = client.get("/api/v1/dashboard/summary", headers=citizen_headers)
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["community_response_rate"]["percentage"] == 0.0
    assert d1["community_response_rate"]["resolved_count"] == 0
    assert d1["community_response_rate"]["eligible_report_count"] == 1
    assert d1["community_activity"] == {"resolved": 0, "reports": 1, "citizens": 1}

    fb1.status = "resolved"
    db_session.commit()

    res2 = client.get("/api/v1/dashboard/summary", headers=citizen_headers)
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["community_response_rate"]["percentage"] == 100.0
    assert d2["community_response_rate"]["resolved_count"] == 1
    assert d2["community_response_rate"]["eligible_report_count"] == 1


def test_dashboard_summary_excludes_private_rejected_admin_and_double_counts(
    client, db_session, citizen_user, admin_user, citizen_headers
):
    c2 = User(
        name="Citizen Two",
        email="c2@example.com",
        password=hash_password("password123"),
        role="citizen",
    )
    db_session.add(c2)
    db_session.commit()
    db_session.refresh(c2)

    # 1. Resolved public problem by citizen_user (with multiple votes/comments/statuses -> must count once)
    f_res = Feedback(
        user_id=citizen_user.id,
        title="Pothole repaired",
        body="Main road pothole fixed after community report.",
        feedback_type="problem",
        status="resolved",
        is_public=True,
        location="  Jalandhar , Punjab ",
    )
    # 2. Implemented public suggestion by citizen_user (same citizen -> citizens stays 1 for these two)
    f_imp = Feedback(
        user_id=citizen_user.id,
        title="Solar benches installed",
        body="Park solar charging benches implemented.",
        feedback_type="suggestion",
        status="implemented",
        is_public=True,
        location="jalandhar , punjab",
    )
    # 3. In-progress public complaint by c2 (counts as eligible, not resolved)
    f_prog = Feedback(
        user_id=c2.id,
        title="Drainage overflow",
        body="Stormwater drain clogged near market.",
        feedback_type="complaint",
        status="in_progress",
        is_public=True,
        location="Model Town",
    )
    # 4. Open public report by admin_user (counts as report, NOT counted as citizen!)
    f_admin = Feedback(
        user_id=admin_user.id,
        title="Notice board repair",
        body="Public notice board needs glass replacement.",
        feedback_type="problem",
        status="under_review",
        is_public=True,
        location=None,
    )
    # 5. Rejected report (excluded from eligible reports & response rate)
    f_rej = Feedback(
        user_id=c2.id,
        title="Invalid spam report",
        body="Rejected test entry that should not count.",
        feedback_type="complaint",
        status="rejected",
        is_public=True,
        location="Model Town",
    )
    # 6. Private report (excluded from all citizen dashboard metrics)
    f_priv = Feedback(
        user_id=c2.id,
        title="Private concern",
        body="Confidential report not public.",
        feedback_type="complaint",
        status="resolved",
        is_public=False,
        location="Secret Ward",
    )
    db_session.add_all([f_res, f_imp, f_prog, f_admin, f_rej, f_priv])
    db_session.commit()
    for f in (f_res, f_imp, f_prog, f_admin, f_rej, f_priv):
        db_session.refresh(f)

    # Add multiple votes, comments, and status history entries to f_res to ensure no double-counting
    db_session.add_all(
        [
            FeedbackVote(feedback_id=f_res.id, user_id=citizen_user.id, vote="upvote"),
            FeedbackVote(feedback_id=f_res.id, user_id=c2.id, vote="upvote"),
            FeedbackComment(feedback_id=f_res.id, user_id=c2.id, content="Confirmed fixed!"),
            FeedbackStatus(
                feedback_id=f_res.id,
                status="in_progress",
                admin_id=str(admin_user.id),
                comment="Crew dispatched",
                user_id=admin_user.id,
            ),
            FeedbackStatus(
                feedback_id=f_res.id,
                status="resolved",
                admin_id=str(admin_user.id),
                comment="Completed",
                user_id=admin_user.id,
            ),
        ]
    )
    db_session.commit()

    # Eligible public reports: f_res, f_imp, f_prog, f_admin = 4
    # Resolved: f_res, f_imp = 2 -> 50.0%
    # Distinct non-admin citizens with >=1 eligible public report: citizen_user, c2 = 2
    res = client.get("/api/v1/dashboard/summary", headers=citizen_headers)
    assert res.status_code == 200
    body = res.json()

    assert body["community_response_rate"] == {
        "percentage": 50.0,
        "resolved_count": 2,
        "eligible_report_count": 4,
    }
    assert body["community_activity"] == {
        "resolved": 2,
        "reports": 4,
        "citizens": 2,
    }
    assert body["top_area"] == {"name": "Jalandhar , Punjab", "report_count": 2}

    # Feedback by type sorted descending: Problem (2), Complaint (1), Suggestion (1)
    assert [(t["name"], t["value"]) for t in body["feedback_by_type"]] == [
        ("Problem", 2),
        ("Complaint", 1),
        ("Suggestion", 1),
    ]

    # Private report must NOT appear in recent_feedback
    recent_titles = [item["title"] for item in body["recent_feedback"]]
    assert "Private concern" not in recent_titles


def test_dashboard_summary_sentiment_coverage_filtering_and_null_handling(
    client, db_session, citizen_user, citizen_headers
):
    now = datetime.now(timezone.utc)
    f1 = Feedback(
        user_id=citizen_user.id,
        title="Clean park",
        body="Park cleanup went very well today.",
        feedback_type="",
        status=None,
        is_public=True,
        location="Sector 5",
        created_at=now - timedelta(days=2),
    )
    f2 = Feedback(
        user_id=citizen_user.id,
        title="Water timing",
        body="Water pressure is okay in the morning.",
        feedback_type="suggestion",
        status="under_review",
        is_public=True,
        location="Sector 5",
        created_at=now - timedelta(days=1),
    )
    f3 = Feedback(
        user_id=citizen_user.id,
        title="Garbage pileup",
        body="Overflowing bins at Sector 5 corner.",
        feedback_type="problem",
        status="resolved",
        is_public=True,
        location="Sector 5",
        created_at=now - timedelta(days=1),
    )
    f4_pending_ai = Feedback(
        user_id=citizen_user.id,
        title="Pending AI report",
        body="Report whose AI analysis is still pending.",
        feedback_type="problem",
        status="under_review",
        is_public=True,
        location="Sector 5",
        created_at=now - timedelta(days=1),
    )
    f5_old = Feedback(
        user_id=citizen_user.id,
        title="Old report",
        body="Older report from 30 days ago.",
        feedback_type="problem",
        status="resolved",
        is_public=True,
        location="Old Town",
        created_at=now - timedelta(days=30),
    )
    db_session.add_all([f1, f2, f3, f4_pending_ai, f5_old])
    db_session.commit()
    for f in (f1, f2, f3, f4_pending_ai, f5_old):
        db_session.refresh(f)

    db_session.add_all(
        [
            AIAnalysis(feedback_id=f1.id, sentiment="positive", processing_status="completed", is_spam=False),
            AIAnalysis(feedback_id=f2.id, sentiment="neutral", processing_status="completed", is_spam=False),
            AIAnalysis(feedback_id=f3.id, sentiment="negative", processing_status="completed", is_spam=False),
            # Pending analysis must NOT be counted
            AIAnalysis(feedback_id=f4_pending_ai.id, sentiment="negative", processing_status="pending", is_spam=False),
            # Old report has spam=True analysis -> excluded from sentiment
            AIAnalysis(feedback_id=f5_old.id, sentiment="negative", processing_status="completed", is_spam=True),
        ]
    )
    db_session.commit()

    # All-time scope: 5 eligible, 3 valid completed non-spam analyses -> 60.0% coverage, low_sample=True (<5)
    res_all = client.get("/api/v1/dashboard/summary", headers=citizen_headers)
    assert res_all.status_code == 200
    cs = res_all.json()["community_sentiment"]
    assert cs["analyzed_count"] == 3
    assert cs["eligible_count"] == 5
    assert cs["coverage_percentage"] == 60.0
    assert cs["low_sample"] is True
    assert cs["positive"] == 33.3
    assert cs["neutral"] == 33.3
    assert cs["negative"] == 33.3

    # Null feedback_type bucketed safely as "Other"
    type_names = {t["name"]: t["value"] for t in res_all.json()["feedback_by_type"]}
    assert type_names["Other"] == 1

    # Date filter (days=7) excludes f5_old consistently across all metrics
    res_7d = client.get("/api/v1/dashboard/summary?days=7", headers=citizen_headers)
    assert res_7d.status_code == 200
    d7 = res_7d.json()
    assert d7["community_response_rate"] == {
        "percentage": 25.0,
        "resolved_count": 1,
        "eligible_report_count": 4,
    }
    assert d7["community_activity"] == {"resolved": 1, "reports": 4, "citizens": 1}
    assert d7["top_area"] == {"name": "Sector 5", "report_count": 4}

    # Location filter for non-existent area -> clean zero denominator
    res_empty = client.get("/api/v1/dashboard/summary?location=NoSuchPlace", headers=citizen_headers)
    assert res_empty.status_code == 200
    assert res_empty.json()["community_response_rate"]["percentage"] is None
    assert res_empty.json()["community_activity"] == {"resolved": 0, "reports": 0, "citizens": 0}
