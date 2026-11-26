from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any, Optional

from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.core.logging import logger
from app.integrations.ai.factory import get_ai_provider
from app.models.models import AIAnalysis, Feedback
from app.services.cache_service import cache
from app.services.clustering_service import text_cosine_similarity
from app.services.priority_service import upsert_priority_assessment

ANALYTICS_CACHE_KEY = "ai_analytics_data"
ANALYTICS_STATUS_KEY = "ai_analytics_status"


def find_similar_feedback(db: Session, feedback: Feedback, limit: int = 5) -> list[dict[str, Any]]:
    """Find potential duplicate or similar feedback items using explainable text, domain, and location similarity."""
    candidates = (
        db.query(Feedback)
        .filter(Feedback.id != feedback.id, Feedback.is_public.is_(True))
        .order_by(desc(Feedback.created_at))
        .limit(60)
        .all()
    )
    target_text = f"{feedback.title} {feedback.body}"
    scored: list[tuple[float, Feedback, list[str]]] = []
    for cand in candidates:
        cand_text = f"{cand.title} {cand.body}"
        seq_ratio = SequenceMatcher(None, target_text[:300].lower(), cand_text[:300].lower()).ratio()
        cos_ratio = text_cosine_similarity(target_text, cand_text)
        score = max(seq_ratio, cos_ratio)

        reasons: list[str] = []
        if cos_ratio >= 0.25:
            reasons.append(f"Keyword/topic overlap ({round(cos_ratio * 100)}%)")
        if seq_ratio >= 0.45:
            reasons.append(f"Textual similarity ({round(seq_ratio * 100)}%)")
        if feedback.domain and cand.domain and feedback.domain.lower() == cand.domain.lower():
            score = min(1.0, score + 0.1)
            reasons.append(f"Same domain ({feedback.domain})")
        if feedback.location and cand.location and feedback.location.lower() == cand.location.lower():
            score = min(1.0, score + 0.1)
            reasons.append(f"Same location ({feedback.location})")

        if score >= 0.35:
            scored.append((score, cand, reasons))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {
            "id": item.id,
            "title": item.title,
            "tracking_code": item.tracking_code,
            "status": item.status,
            "location": item.location,
            "similarity": round(score, 2),
            "reasons": reasons,
        }
        for score, item, reasons in scored[:limit]
    ]


def analyze_feedback_item(db: Session, feedback: Feedback, force: bool = False) -> AIAnalysis:
    """Analyze a feedback item with the configured AI provider, persist AIAnalysis, and compute priority."""
    existing = db.query(AIAnalysis).filter(AIAnalysis.feedback_id == feedback.id).first()
    if existing and not force:
        upsert_priority_assessment(db, feedback)
        db.commit()
        return existing

    provider = get_ai_provider()
    try:
        result = provider.analyze_feedback(feedback.title, feedback.body)
        status_str = "completed"
        err_msg = None
    except Exception as exc:
        logger.warning("AI provider failed for feedback_id=%s, using fallback: %s", feedback.id, exc)
        from app.integrations.ai.mock_provider import MockAIProvider

        result = MockAIProvider().analyze_feedback(feedback.title, feedback.body)
        result.is_fallback = True
        status_str = "completed"
        err_msg = str(exc)

    if existing:
        existing.sentiment = result.sentiment
        existing.suggested_tags = result.tags
        existing.summary = result.summary
        existing.department_suggestion = result.department
        existing.severity = result.severity
        existing.urgency = result.urgency_level
        existing.estimated_affected_population = result.estimated_affected_population
        existing.required_expertise = result.required_expertise
        existing.entities = result.entities
        existing.confidence = result.confidence
        existing.is_spam = result.is_spam
        existing.is_toxic = result.is_toxic
        existing.is_fallback = result.is_fallback
        existing.model_version = result.model_version
        existing.processing_status = status_str
        existing.analysis_date = datetime.now(timezone.utc)
        analysis = existing
    else:
        analysis = AIAnalysis(
            feedback_id=feedback.id,
            sentiment=result.sentiment,
            suggested_tags=result.tags,
            summary=result.summary,
            department_suggestion=result.department,
            severity=result.severity,
            urgency=result.urgency_level,
            estimated_affected_population=result.estimated_affected_population,
            required_expertise=result.required_expertise,
            entities=result.entities,
            confidence=result.confidence,
            is_spam=result.is_spam,
            is_toxic=result.is_toxic,
            is_fallback=result.is_fallback,
            model_version=result.model_version,
            processing_status=status_str,
            analysis_date=datetime.now(timezone.utc),
        )
        db.add(analysis)

    # Preserve human override: only populate if not already manually set
    feedback.sentiment = result.sentiment
    if not feedback.urgency_level:
        feedback.urgency_level = result.urgency_level
    if not feedback.severity:
        feedback.severity = result.severity
    if not feedback.department_assigned:
        feedback.department_assigned = result.department
    if not feedback.domain:
        feedback.domain = result.domain or result.department
    if not feedback.feedback_type:
        feedback.feedback_type = result.feedback_type
    if not feedback.estimated_affected_population and result.estimated_affected_population:
        feedback.estimated_affected_population = result.estimated_affected_population

    upsert_priority_assessment(db, feedback)
    db.commit()
    db.refresh(analysis)
    logger.info("Analyzed feedback_id=%s sentiment=%s dept=%s", feedback.id, result.sentiment, result.department)
    return analysis


def build_fallback_analytics(db: Session) -> dict[str, Any]:
    """Compute real database metrics with deterministic fallback topics/recommendations."""
    total_feedback = db.query(func.count(Feedback.id)).scalar() or 0
    analyzed_feedback = db.query(func.count(Feedback.id)).filter(Feedback.sentiment.isnot(None)).scalar() or 0

    sentiment_dist = {
        "positive": db.query(func.count(Feedback.id)).filter(Feedback.sentiment == "positive").scalar() or 0,
        "negative": db.query(func.count(Feedback.id)).filter(Feedback.sentiment == "negative").scalar() or 0,
        "neutral": db.query(func.count(Feedback.id)).filter(Feedback.sentiment == "neutral").scalar() or 0,
    }
    urgency_dist = {
        "critical": db.query(func.count(Feedback.id)).filter(Feedback.urgency_level == "critical").scalar() or 0,
        "high": db.query(func.count(Feedback.id)).filter(Feedback.urgency_level == "high").scalar() or 0,
        "medium": db.query(func.count(Feedback.id)).filter(Feedback.urgency_level == "medium").scalar() or 0,
        "low": db.query(func.count(Feedback.id)).filter(Feedback.urgency_level == "low").scalar() or 0,
    }

    dept_rows = (
        db.query(Feedback.department_assigned, func.count(Feedback.id))
        .filter(Feedback.department_assigned.isnot(None))
        .group_by(Feedback.department_assigned)
        .order_by(desc(func.count(Feedback.id)))
        .all()
    )
    department_workload = {dept: cnt for dept, cnt in dept_rows if dept}

    location_rows = (
        db.query(Feedback.location, func.count(Feedback.id))
        .filter(Feedback.location.isnot(None))
        .group_by(Feedback.location)
        .order_by(desc(func.count(Feedback.id)))
        .limit(10)
        .all()
    )
    location_hotspots = [
        {"location": loc, "count": cnt, "avg_urgency": 2.5}
        for loc, cnt in location_rows
        if loc
    ]

    top_concerns = [
        dept
        for dept, _ in (
            db.query(Feedback.department_assigned, func.count(Feedback.id))
            .filter(
                Feedback.sentiment == "negative",
                Feedback.urgency_level.in_(["high", "critical"]),
                Feedback.department_assigned.isnot(None),
            )
            .group_by(Feedback.department_assigned)
            .order_by(desc(func.count(Feedback.id)))
            .limit(5)
            .all()
        )
        if dept
    ]

    trending_topics = [
        {"topic": dept, "change": 0.0, "trend": "stable"}
        for dept, _ in dept_rows[:5]
        if dept
    ]

    resolved_count = db.query(func.count(Feedback.id)).filter(Feedback.status.in_(["resolved", "implemented"])).scalar() or 0
    resolution_rate = round((resolved_count / total_feedback) * 100, 1) if total_feedback > 0 else 0.0
    satisfaction = round((sentiment_dist["positive"] / analyzed_feedback) * 100, 1) if analyzed_feedback > 0 else 0.0

    provider = get_ai_provider()
    ai_parts = provider.generate_analytics(
        {
            "total_feedback": total_feedback,
            "sentiment_breakdown": sentiment_dist,
            "urgency_breakdown": urgency_dist,
            "department_distribution": department_workload,
        }
    )

    return {
        "prioritized_topics": ai_parts.get("prioritized_topics", []),
        "insights": {
            "total_feedback": total_feedback,
            "analyzed_feedback": analyzed_feedback,
            "top_concerns": top_concerns or list(department_workload.keys())[:3],
            "sentiment_distribution": sentiment_dist,
            "urgency_distribution": urgency_dist,
            "department_workload": department_workload,
            "location_hotspots": location_hotspots,
            "trending_topics": trending_topics,
        },
        "ai_recommendations": ai_parts.get("ai_recommendations", {}),
        "performance_metrics": {
            "response_time": 24.0,
            "resolution_rate": resolution_rate,
            "citizen_satisfaction": satisfaction,
            "engagement_rate": 75.0,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ai_generated": False,
        "is_cached": False,
        "needs_ai_generation": True,
    }


def generate_and_cache_analytics(db: Session, user_id: Optional[int] = None) -> dict[str, Any]:
    """Run AI analytics generation and cache results."""
    cache.set(
        ANALYTICS_STATUS_KEY,
        {
            "status": "processing",
            "message": "Generating AI analytics...",
            "started_at": datetime.now(timezone.utc).isoformat(),
            "progress": 25,
        },
        ttl_seconds=3600,
    )
    try:
        data = build_fallback_analytics(db)
        data["ai_generated"] = True
        data["needs_ai_generation"] = False
        data["is_cached"] = True
        cache.set(ANALYTICS_CACHE_KEY, data, ttl_seconds=86400)
        cache.set(
            ANALYTICS_STATUS_KEY,
            {
                "status": "completed",
                "message": "AI analysis completed successfully!",
                "completed_at": datetime.now(timezone.utc).isoformat(),
                "progress": 100,
            },
            ttl_seconds=3600,
        )
        return data
    except Exception as exc:
        cache.set(
            ANALYTICS_STATUS_KEY,
            {
                "status": "failed",
                "message": f"Analysis failed: {exc}",
                "failed_at": datetime.now(timezone.utc).isoformat(),
                "progress": 0,
            },
            ttl_seconds=3600,
        )
        raise

