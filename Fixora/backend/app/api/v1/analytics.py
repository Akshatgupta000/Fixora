from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy import desc, func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_admin, require_officer_or_admin
from app.database.session import get_db
from app.models.models import (
    AIAnalysis,
    Feedback,
    FeedbackComment,
    FeedbackVote,
    InnovationChallenge,
    Organization,
    Project,
    User,
)
from app.schemas.analytics import JobProgressOut
from app.services.ai_service import (
    ANALYTICS_CACHE_KEY,
    ANALYTICS_PROCESSING_TTL_SECONDS,
    ANALYTICS_STATUS_KEY,
    build_fallback_analytics,
    invalidate_analytics_cache,
    is_analytics_job_active,
    set_analytics_status,
)
from app.services.cache_service import cache
from app.tasks.background import run_ai_analytics_sync

router = APIRouter(tags=["Analytics & Dashboard"])


@router.get("/analytics")
def get_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> dict[str, Any]:
    live_total = db.query(func.count(Feedback.id)).scalar() or 0
    cached = cache.get(ANALYTICS_CACHE_KEY)
    if cached:
        cached_total = (cached.get("insights") or {}).get("total_feedback")
        if cached_total == live_total:
            cached["is_cached"] = True
            return cached
        invalidate_analytics_cache()
    return build_fallback_analytics(db)


@router.post("/analytics/generate-ai")
def generate_analytics(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_admin),
) -> dict[str, str]:
    status_data = cache.get(ANALYTICS_STATUS_KEY)
    if is_analytics_job_active(status_data):
        return {"message": "Analysis is already in progress."}

    set_analytics_status(
        status="processing",
        message="Job accepted, queuing AI analytics...",
        progress=10,
        started_at=datetime.now(timezone.utc).isoformat(),
        ttl_seconds=ANALYTICS_PROCESSING_TTL_SECONDS,
    )
    background_tasks.add_task(run_ai_analytics_sync, current_user.id)
    return {"message": "AI analysis started! Results will be available shortly."}


@router.post("/analytics/clear-cache")
def clear_analytics_cache(current_user: User = Depends(require_officer_or_admin)) -> dict[str, str]:
    invalidate_analytics_cache()
    return {"message": "Cache cleared successfully!"}


@router.get("/job-progress/{key}", response_model=JobProgressOut)
def get_job_progress(key: str) -> JobProgressOut:
    data = cache.get(key) or {
        "progress": 0,
        "message": "Job not started",
        "status": "pending",
    }
    return JobProgressOut(**data)


@router.get("/dashboard/summary")
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    total_feedback = db.query(func.count(Feedback.id)).scalar() or 0
    active_citizens = db.query(func.count(func.distinct(Feedback.user_id))).scalar() or 0
    resolved_count = db.query(func.count(Feedback.id)).filter(Feedback.status.in_(["resolved", "implemented"])).scalar() or 0
    response_rate = round((resolved_count / total_feedback) * 100, 1) if total_feedback > 0 else 0.0

    type_colors = {
        "suggestion": "#45ADF2",
        "problem": "#FB7185",
        "complaint": "#FB7185",
        "question": "#A78BFA",
        "praise": "#34D399",
        "compliment": "#34D399",
    }
    type_rows = db.query(Feedback.feedback_type, func.count(Feedback.id)).group_by(Feedback.feedback_type).all()
    feedback_by_type = [
        {
            "name": (ft or "other").capitalize(),
            "value": cnt,
            "color": type_colors.get((ft or "").lower(), "#94A3B8"),
        }
        for ft, cnt in type_rows
    ]

    sentiment_rows = (
        db.query(Feedback.sentiment, func.count(Feedback.id))
        .filter(Feedback.sentiment.isnot(None))
        .group_by(Feedback.sentiment)
        .all()
    )
    total_sent = sum(c for _, c in sentiment_rows) or 1
    sent_colors = {"positive": "#34D399", "neutral": "#A78BFA", "negative": "#FB7185"}
    sentiment_distribution = [
        {
            "name": (s or "neutral").capitalize(),
            "value": round((cnt / total_sent) * 100),
            "color": sent_colors.get((s or "").lower(), "#A78BFA"),
        }
        for s, cnt in sentiment_rows
    ]

    loc_rows = (
        db.query(Feedback.location, func.count(Feedback.id))
        .filter(Feedback.location.isnot(None))
        .group_by(Feedback.location)
        .order_by(desc(func.count(Feedback.id)))
        .limit(5)
        .all()
    )
    loc_palette = ["#45ADF2", "#A78BFA", "#FB7185", "#38BDF8", "#34D399"]
    location_distribution = [
        {"name": loc, "value": cnt, "color": loc_palette[i % len(loc_palette)]}
        for i, (loc, cnt) in enumerate(loc_rows)
        if loc
    ]

    recent_items = (
        db.query(Feedback)
        .options(joinedload(Feedback.user), joinedload(Feedback.comments), joinedload(Feedback.votes))
        .order_by(desc(Feedback.created_at))
        .limit(5)
        .all()
    )
    recent_feedback = [
        {
            "id": fb.id,
            "title": fb.title,
            "type": fb.feedback_type or "suggestion",
            "created_at": fb.created_at.isoformat() if fb.created_at else "",
            "user": {"name": fb.user.name if fb.user else "Anonymous", "avatar": None},
            "votes": len(fb.votes or []),
            "comments": len(fb.comments or []),
            "status": (fb.status or "under_review").replace("_", " ").title(),
            "department": fb.department_assigned or "General Services",
        }
        for fb in recent_items
    ]

    return {
        "stats": {
            "total_feedback": total_feedback,
            "active_citizens": active_citizens,
            "response_rate": f"{response_rate}%",
            "resolved_count": resolved_count,
        },
        "feedback_by_type": feedback_by_type,
        "sentiment_distribution": sentiment_distribution,
        "location_distribution": location_distribution,
        "recent_feedback": recent_feedback,
    }


@router.get("/dashboard/admin-summary")
def get_admin_dashboard_summary(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> dict[str, Any]:
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_citizens = db.query(func.count(User.id)).filter(User.role == "citizen").scalar() or 0
    total_admins = db.query(func.count(User.id)).filter(User.role == "admin").scalar() or 0

    total_feedback = db.query(func.count(Feedback.id)).scalar() or 0
    analyzed_feedback = (
        db.query(func.count(Feedback.id)).filter(Feedback.sentiment.isnot(None)).scalar() or 0
    )
    resolved_feedback = (
        db.query(func.count(Feedback.id))
        .filter(Feedback.status.in_(["resolved", "implemented"]))
        .scalar()
        or 0
    )
    pending_feedback = max(0, total_feedback - resolved_feedback)
    high_critical_feedback = (
        db.query(func.count(Feedback.id))
        .filter(Feedback.urgency_level.in_(["high", "critical"]))
        .scalar()
        or 0
    )

    active_organizations = db.query(func.count(Organization.id)).scalar() or 0
    active_challenges = (
        db.query(func.count(InnovationChallenge.id))
        .filter(InnovationChallenge.status.notin_(["closed", "archived"]))
        .scalar()
        or 0
    )
    active_projects = (
        db.query(func.count(Project.id))
        .filter(Project.status.notin_(["archived", "cancelled"]))
        .scalar()
        or 0
    )

    return {
        "total_users": total_users,
        "total_citizens": total_citizens,
        "total_admins": total_admins,
        "total_feedback": total_feedback,
        "analyzed_feedback": analyzed_feedback,
        "pending_feedback": pending_feedback,
        "resolved_feedback": resolved_feedback,
        "high_critical_feedback": high_critical_feedback,
        "active_organizations": active_organizations,
        "active_challenges": active_challenges,
        "active_projects": active_projects,
    }


@router.get("/dashboard/feedback-stats")
def get_feedback_stats(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, Any]:
    total = db.query(func.count(Feedback.id)).scalar() or 0
    analyzed = db.query(func.count(Feedback.id)).filter(Feedback.sentiment.isnot(None)).scalar() or 0
    pending = total - analyzed

    by_status = {
        s: cnt
        for s, cnt in db.query(Feedback.status, func.count(Feedback.id)).group_by(Feedback.status).all()
        if s
    }
    by_type = {
        t: cnt
        for t, cnt in db.query(Feedback.feedback_type, func.count(Feedback.id)).group_by(Feedback.feedback_type).all()
        if t
    }
    by_sentiment = {
        s: cnt
        for s, cnt in db.query(Feedback.sentiment, func.count(Feedback.id))
        .filter(Feedback.sentiment.isnot(None))
        .group_by(Feedback.sentiment)
        .all()
        if s
    }
    top_departments = {
        d: cnt
        for d, cnt in db.query(Feedback.department_assigned, func.count(Feedback.id))
        .filter(Feedback.department_assigned.isnot(None))
        .group_by(Feedback.department_assigned)
        .order_by(desc(func.count(Feedback.id)))
        .limit(5)
        .all()
        if d
    }

    cutoff = datetime.now(timezone.utc) - timedelta(days=30)
    recent_rows = db.query(Feedback.created_at).filter(Feedback.created_at >= cutoff).all()
    trends: dict[str, int] = {}
    for (dt,) in recent_rows:
        if dt:
            key = dt.strftime("%Y-%m-%d")
            trends[key] = trends.get(key, 0) + 1

    tag_counts: dict[str, int] = {}
    for (tags,) in db.query(AIAnalysis.suggested_tags).all():
        if isinstance(tags, list):
            for tag in tags:
                tag_counts[str(tag)] = tag_counts.get(str(tag), 0) + 1
    top_tags = dict(sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:10])

    return {
        "counts": {"total": total, "analyzed": analyzed, "pending": pending},
        "byStatus": by_status,
        "byType": by_type,
        "bySentiment": by_sentiment,
        "topDepartments": top_departments,
        "trends": trends,
        "topTags": top_tags,
    }


@router.get("/dashboard/recent-activity")
def get_recent_activity(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, Any]:
    recent = (
        db.query(Feedback)
        .options(joinedload(Feedback.ai_analysis), joinedload(Feedback.user))
        .order_by(desc(Feedback.created_at))
        .limit(10)
        .all()
    )
    critical = (
        db.query(Feedback)
        .options(joinedload(Feedback.user))
        .filter(Feedback.urgency_level == "critical")
        .order_by(desc(Feedback.created_at))
        .limit(5)
        .all()
    )

    today = datetime.now(timezone.utc).date()
    today_items = db.query(Feedback).filter(Feedback.created_at >= datetime(today.year, today.month, today.day, tzinfo=timezone.utc)).all()

    return {
        "recentFeedback": [
            {
                "id": fb.id,
                "title": fb.title,
                "body": fb.body,
                "tracking_code": fb.tracking_code,
                "created_at": fb.created_at.strftime("%Y-%m-%d %H:%M:%S") if fb.created_at else "",
                "status": {
                    "value": fb.status or "under_review",
                    "label": (fb.status or "under_review").replace("_", " ").title(),
                },
                "user_name": fb.user.name if fb.user else "Anonymous",
                "sentiment": {"value": fb.sentiment, "label": fb.sentiment.capitalize()} if fb.sentiment else None,
                "summary": fb.ai_analysis.summary if fb.ai_analysis else None,
            }
            for fb in recent
        ],
        "criticalFeedback": [
            {
                "id": fb.id,
                "title": fb.title,
                "body": fb.body,
                "tracking_code": fb.tracking_code,
                "created_at": fb.created_at.strftime("%Y-%m-%d %H:%M:%S") if fb.created_at else "",
                "department_assigned": fb.department_assigned,
                "user_name": fb.user.name if fb.user else "Anonymous",
            }
            for fb in critical
        ],
        "counts": {
            "today": len(today_items),
            "positive_today": sum(1 for fb in today_items if fb.sentiment == "positive"),
            "negative_today": sum(1 for fb in today_items if fb.sentiment == "negative"),
            "suggestions": db.query(func.count(Feedback.id)).filter(Feedback.feedback_type == "suggestion").scalar() or 0,
        },
    }

