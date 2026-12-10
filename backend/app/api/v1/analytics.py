from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from sqlalchemy import desc, func, or_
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
    location: Optional[str] = Query(default=None, max_length=255),
    days: Optional[int] = Query(default=None, ge=1, le=3650),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    excluded_statuses = ("rejected", "invalid", "duplicate")
    resolved_statuses = ("resolved", "implemented", "addressed")

    base_q = db.query(Feedback).filter(
        Feedback.is_public.is_(True),
        or_(Feedback.status.is_(None), func.lower(Feedback.status).notin_(excluded_statuses)),
    )

    location_filter = location.strip() if location and location.strip() else None
    if location_filter:
        base_q = base_q.filter(
            Feedback.location.isnot(None),
            func.lower(func.trim(Feedback.location)).like(f"%{location_filter.lower()}%"),
        )

    if days is not None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        base_q = base_q.filter(Feedback.created_at >= cutoff)

    eligible_report_count = (
        base_q.with_entities(func.count(func.distinct(Feedback.id))).scalar() or 0
    )
    resolved_count = (
        base_q.filter(Feedback.status.isnot(None), func.lower(Feedback.status).in_(resolved_statuses))
        .with_entities(func.count(func.distinct(Feedback.id)))
        .scalar()
        or 0
    )
    response_rate_pct: Optional[float] = (
        round((resolved_count / eligible_report_count) * 100, 1)
        if eligible_report_count > 0
        else None
    )
    active_citizens = (
        base_q.join(User, User.id == Feedback.user_id)
        .filter(func.lower(User.role) != "admin")
        .with_entities(func.count(func.distinct(Feedback.user_id)))
        .scalar()
        or 0
    )

    type_colors = {
        "suggestion": "#45ADF2",
        "problem": "#FB7185",
        "complaint": "#F59E0B",
        "question": "#A78BFA",
        "praise": "#34D399",
        "compliment": "#34D399",
        "other": "#94A3B8",
    }
    type_rows = (
        base_q.with_entities(Feedback.feedback_type, func.count(func.distinct(Feedback.id)))
        .group_by(Feedback.feedback_type)
        .all()
    )
    merged_types: dict[str, int] = {}
    for ft, cnt in type_rows:
        key = (ft or "").strip().lower() or "other"
        merged_types[key] = merged_types.get(key, 0) + int(cnt or 0)
    feedback_by_type = [
        {
            "name": key.replace("_", " ").capitalize(),
            "value": cnt,
            "color": type_colors.get(key, "#94A3B8"),
        }
        for key, cnt in sorted(merged_types.items(), key=lambda item: (-item[1], item[0]))
    ]

    # Sentiment strictly from valid, completed, non-spam AIAnalysis records (latest per issue)
    analysis_rows = (
        base_q.join(AIAnalysis, AIAnalysis.feedback_id == Feedback.id)
        .filter(
            AIAnalysis.processing_status == "completed",
            AIAnalysis.is_spam.is_(False),
            AIAnalysis.sentiment.isnot(None),
        )
        .with_entities(
            Feedback.id,
            AIAnalysis.sentiment,
            AIAnalysis.analysis_date,
            AIAnalysis.id,
        )
        .order_by(Feedback.id.asc(), desc(AIAnalysis.analysis_date), desc(AIAnalysis.id))
        .all()
    )
    latest_sentiment_by_issue: dict[int, str] = {}
    for fb_id, sent, _adate, _aid in analysis_rows:
        if fb_id in latest_sentiment_by_issue:
            continue
        norm_sent = (sent or "").strip().lower()
        if norm_sent in {"positive", "neutral", "negative"}:
            latest_sentiment_by_issue[fb_id] = norm_sent

    analyzed_count = len(latest_sentiment_by_issue)
    sentiment_counts = {"positive": 0, "neutral": 0, "negative": 0}
    for norm_sent in latest_sentiment_by_issue.values():
        sentiment_counts[norm_sent] += 1

    sent_colors = {"positive": "#34D399", "neutral": "#A78BFA", "negative": "#FB7185"}
    if analyzed_count > 0:
        pos_pct = round((sentiment_counts["positive"] / analyzed_count) * 100, 1)
        neu_pct = round((sentiment_counts["neutral"] / analyzed_count) * 100, 1)
        neg_pct = round((sentiment_counts["negative"] / analyzed_count) * 100, 1)
        sentiment_distribution = [
            {"name": label.capitalize(), "value": pct, "color": sent_colors[label]}
            for label, pct in (
                ("positive", pos_pct),
                ("neutral", neu_pct),
                ("negative", neg_pct),
            )
            if sentiment_counts[label] > 0
        ]
    else:
        pos_pct = 0.0
        neu_pct = 0.0
        neg_pct = 0.0
        sentiment_distribution = []

    coverage_pct = (
        round((analyzed_count / eligible_report_count) * 100, 1)
        if eligible_report_count > 0
        else 0.0
    )
    low_sample = 0 < analyzed_count < 5

    # Top area from normalized non-empty Feedback.location values
    loc_raw_rows = (
        base_q.filter(Feedback.location.isnot(None))
        .with_entities(Feedback.id, Feedback.location)
        .all()
    )
    loc_groups: dict[str, dict[str, Any]] = {}
    seen_fb_locs: set[int] = set()
    for fb_id, raw_loc in loc_raw_rows:
        if fb_id in seen_fb_locs:
            continue
        cleaned = " ".join((raw_loc or "").strip().split())
        if not cleaned:
            continue
        seen_fb_locs.add(fb_id)
        norm_key = cleaned.lower()
        if norm_key not in loc_groups:
            loc_groups[norm_key] = {"name": cleaned, "count": 0}
        loc_groups[norm_key]["count"] += 1

    sorted_locs = sorted(
        loc_groups.values(),
        key=lambda item: (-item["count"], item["name"].lower()),
    )
    loc_palette = ["#45ADF2", "#A78BFA", "#FB7185", "#38BDF8", "#34D399"]
    location_distribution = [
        {"name": item["name"], "value": item["count"], "color": loc_palette[i % len(loc_palette)]}
        for i, item in enumerate(sorted_locs[:5])
    ]
    top_area = (
        {"name": sorted_locs[0]["name"], "report_count": sorted_locs[0]["count"]}
        if sorted_locs
        else {"name": None, "report_count": 0}
    )

    recent_items = (
        base_q.options(joinedload(Feedback.user), joinedload(Feedback.comments), joinedload(Feedback.votes))
        .order_by(desc(Feedback.created_at), desc(Feedback.id))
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
            "total_feedback": eligible_report_count,
            "active_citizens": active_citizens,
            "response_rate": f"{response_rate_pct}%" if response_rate_pct is not None else "0.0%",
            "resolved_count": resolved_count,
        },
        "community_response_rate": {
            "percentage": response_rate_pct,
            "resolved_count": resolved_count,
            "eligible_report_count": eligible_report_count,
        },
        "community_activity": {
            "resolved": resolved_count,
            "reports": eligible_report_count,
            "citizens": active_citizens,
        },
        "feedback_by_type": feedback_by_type,
        "sentiment_distribution": sentiment_distribution,
        "community_sentiment": {
            "positive": pos_pct,
            "neutral": neu_pct,
            "negative": neg_pct,
            "analyzed_count": analyzed_count,
            "eligible_count": eligible_report_count,
            "coverage_percentage": coverage_pct,
            "low_sample": low_sample,
        },
        "location_distribution": location_distribution,
        "top_area": top_area,
        "recent_feedback": recent_feedback,
        "scope": {
            "visibility": "public",
            "excluded_statuses": list(excluded_statuses),
            "location": location_filter,
            "days": days,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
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

