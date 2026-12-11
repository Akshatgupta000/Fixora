from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any, Optional

from sqlalchemy import desc, func
from sqlalchemy.orm import Session, joinedload

from app.core.logging import logger
from app.integrations.ai.factory import get_ai_provider
from app.integrations.ai.mock_provider import MockAIProvider
from app.models.models import AIAnalysis, Feedback, ProblemCluster
from app.services.cache_service import cache
from app.services.clustering_service import text_cosine_similarity
from app.services.priority_service import upsert_priority_assessment

ANALYTICS_CACHE_KEY = "ai_analytics_data"
ANALYTICS_STATUS_KEY = "ai_analytics_status"
ANALYTICS_PROCESSING_TTL_SECONDS = 180
ANALYTICS_TERMINAL_TTL_SECONDS = 3600
ANALYTICS_STALE_SECONDS = 120

_URGENCY_SCORE_MAP = {"critical": 95.0, "high": 75.0, "medium": 50.0, "low": 25.0}
_URGENCY_LEVEL_NUM = {"critical": 4.0, "high": 3.0, "medium": 2.0, "low": 1.0}


def set_analytics_status(
    *,
    status: str,
    message: str,
    progress: int,
    started_at: Optional[str] = None,
    completed_at: Optional[str] = None,
    failed_at: Optional[str] = None,
    ttl_seconds: int = ANALYTICS_PROCESSING_TTL_SECONDS,
) -> dict[str, Any]:
    """Persist analytics background job status with consistent schema and TTL."""
    payload: dict[str, Any] = {
        "status": status,
        "message": message,
        "progress": progress,
    }
    if started_at is not None:
        payload["started_at"] = started_at
    if completed_at is not None:
        payload["completed_at"] = completed_at
    if failed_at is not None:
        payload["failed_at"] = failed_at
    cache.set(ANALYTICS_STATUS_KEY, payload, ttl_seconds=ttl_seconds)
    return payload


def is_analytics_job_active(status_data: Optional[dict[str, Any]]) -> bool:
    """Return True only when a processing job exists and is not stale."""
    if not isinstance(status_data, dict):
        return False
    if status_data.get("status") not in ("pending", "processing", "running"):
        return False
    started_raw = status_data.get("started_at")
    if not isinstance(started_raw, str) or not started_raw.strip():
        return False
    try:
        started_dt = datetime.fromisoformat(started_raw)
        if started_dt.tzinfo is None:
            started_dt = started_dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return False
    age_seconds = (datetime.now(timezone.utc) - started_dt).total_seconds()
    return age_seconds < ANALYTICS_STALE_SECONDS


def invalidate_analytics_cache() -> None:
    """Clear cached analytics and generation status when underlying feedback/analysis changes."""
    cache.delete(ANALYTICS_CACHE_KEY)
    cache.delete(ANALYTICS_STATUS_KEY)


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
    invalidate_analytics_cache()
    logger.info("Analyzed feedback_id=%s sentiment=%s dept=%s", feedback.id, result.sentiment, result.department)
    return analysis


def _empty_recommendations() -> dict[str, list[str]]:
    return {
        "immediate_actions": [],
        "long_term_strategies": [],
        "resource_allocation": [],
        "communication_strategies": [],
    }


def _build_topic_record(
    topic_id: str,
    topic_name: str,
    category: str,
    department: str,
    items: list[Feedback],
    description: Optional[str] = None,
    cluster_summary: Optional[str] = None,
) -> dict[str, Any]:
    count = len(items)
    priority_scores: list[float] = []
    urgency_scores: list[float] = []
    locations: list[str] = []
    seen_locs: set[str] = set()
    tag_counter: Counter[str] = Counter()
    pos = neg = neu = 0
    urgent_count = 0
    resolved_count = 0
    summaries: list[str] = []

    for fb in items:
        urg = (fb.urgency_level or (fb.ai_analysis.urgency if fb.ai_analysis else None) or "medium").lower()
        if urg in ("high", "critical"):
            urgent_count += 1
        if (fb.status or "") in ("resolved", "implemented"):
            resolved_count += 1

        if fb.priority_assessment is not None:
            priority_scores.append(float(fb.priority_assessment.priority_score))
            urgency_scores.append(float(fb.priority_assessment.urgency_score))
        else:
            fallback_score = _URGENCY_SCORE_MAP.get(urg, 50.0)
            priority_scores.append(fallback_score)
            urgency_scores.append(fallback_score)

        sent = (fb.sentiment or (fb.ai_analysis.sentiment if fb.ai_analysis else None) or "neutral").lower()
        if sent == "positive":
            pos += 1
        elif sent == "negative":
            neg += 1
        else:
            neu += 1

        loc = (fb.location or fb.district or "").strip()
        if loc and loc not in seen_locs:
            seen_locs.add(loc)
            locations.append(loc)

        if fb.ai_analysis:
            if fb.ai_analysis.summary:
                summaries.append(fb.ai_analysis.summary)
            if isinstance(fb.ai_analysis.suggested_tags, list):
                for t in fb.ai_analysis.suggested_tags:
                    ts = str(t).strip()
                    if ts:
                        tag_counter[ts] += 1

    avg_priority = round(sum(priority_scores) / count, 1) if count else 0.0
    avg_urgency = round(sum(urgency_scores) / count, 1) if count else 0.0
    sentiment_score = round(((pos * 100.0 + neu * 50.0) / count), 1) if count else 0.0

    if count > 0 and (urgent_count / count) >= 0.5:
        trend = "up"
    elif count > 0 and (resolved_count / count) >= 0.5:
        trend = "down"
    else:
        trend = "stable"

    ai_summary = cluster_summary or (summaries[0] if summaries else f"{count} citizen submission(s) under {topic_name}.")

    return {
        "id": topic_id,
        "topic": topic_name,
        "category": category,
        "description": description or f"Citizen feedback grouped under {topic_name}",
        "urgency_score": avg_urgency,
        "sentiment_score": sentiment_score,
        "frequency": count,
        "impact_score": avg_priority,
        "priority_score": avg_priority,
        "department": department,
        "feedback_count": count,
        "locations": locations[:5],
        "timeframe": "All recorded feedback",
        "trend": trend,
        "recommended_action": f"Review and triage {count} submission(s) for {department}",
        "ai_summary": ai_summary,
        "related_keywords": [tag for tag, _ in tag_counter.most_common(6)],
        "citizen_voices": {"positive": pos, "negative": neg, "neutral": neu},
    }


def _compute_analytics_snapshot(
    db: Session,
    use_ai_provider: bool = False,
    on_ai_stage: Optional[Any] = None,
) -> dict[str, Any]:
    """Compute real database metrics, topics, and grounded recommendations."""
    feedbacks = (
        db.query(Feedback)
        .options(
            joinedload(Feedback.ai_analysis),
            joinedload(Feedback.priority_assessment),
            joinedload(Feedback.feedback_statuses),
            joinedload(Feedback.comments),
            joinedload(Feedback.votes),
        )
        .order_by(desc(Feedback.created_at))
        .all()
    )
    total_feedback = len(feedbacks)

    if total_feedback == 0:
        return {
            "prioritized_topics": [],
            "insights": {
                "total_feedback": 0,
                "analyzed_feedback": 0,
                "top_concerns": [],
                "sentiment_distribution": {"positive": 0, "negative": 0, "neutral": 0},
                "sentiment_percentages": {"positive": 0.0, "negative": 0.0, "neutral": 0.0},
                "urgency_distribution": {"critical": 0, "high": 0, "medium": 0, "low": 0},
                "department_workload": {},
                "location_hotspots": [],
                "trending_topics": [],
            },
            "ai_recommendations": _empty_recommendations(),
            "performance_metrics": {
                "response_time": 0.0,
                "resolution_rate": 0.0,
                "citizen_satisfaction": 0.0,
                "engagement_rate": 0.0,
            },
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "ai_generated": False,
            "is_cached": False,
            "needs_ai_generation": False,
        }

    sentiment_dist = {"positive": 0, "negative": 0, "neutral": 0}
    urgency_dist = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    department_workload: dict[str, int] = {}
    neg_urgent_depts: Counter[str] = Counter()
    loc_groups: dict[str, list[float]] = {}

    analyzed_feedback = 0
    resolved_count = 0
    engaged_count = 0
    response_hours: list[float] = []

    fb_by_id: dict[int, Feedback] = {}

    for fb in feedbacks:
        fb_by_id[fb.id] = fb

        if fb.sentiment is not None or fb.ai_analysis is not None:
            analyzed_feedback += 1
            sent = (fb.sentiment or (fb.ai_analysis.sentiment if fb.ai_analysis else None) or "neutral").lower()
            if sent in sentiment_dist:
                sentiment_dist[sent] += 1
            else:
                sentiment_dist["neutral"] += 1

        urg = (fb.urgency_level or (fb.ai_analysis.urgency if fb.ai_analysis else None) or "").lower()
        if urg in urgency_dist:
            urgency_dist[urg] += 1

        dept = (fb.department_assigned or (fb.ai_analysis.department_suggestion if fb.ai_analysis else None) or "").strip()
        if dept:
            department_workload[dept] = department_workload.get(dept, 0) + 1
            if (fb.sentiment or "").lower() == "negative" and urg in ("high", "critical"):
                neg_urgent_depts[dept] += 1

        loc = (fb.location or "").strip()
        if loc:
            urg_num = _URGENCY_LEVEL_NUM.get(urg, 2.0)
            loc_groups.setdefault(loc, []).append(urg_num)

        if (fb.status or "") in ("resolved", "implemented"):
            resolved_count += 1

        if (fb.comments and len(fb.comments) > 0) or (fb.votes and len(fb.votes) > 0):
            engaged_count += 1

        if fb.created_at:
            earliest_status_dt = None
            for st in fb.feedback_statuses or []:
                if st.created_at and (earliest_status_dt is None or st.created_at < earliest_status_dt):
                    earliest_status_dt = st.created_at
            target_dt = earliest_status_dt or (
                fb.updated_at if fb.updated_at and (fb.status or "under_review") != "under_review" else None
            )
            if target_dt is not None:
                c_dt = fb.created_at if fb.created_at.tzinfo else fb.created_at.replace(tzinfo=timezone.utc)
                t_dt = target_dt if target_dt.tzinfo else target_dt.replace(tzinfo=timezone.utc)
                diff_hours = max(0.0, (t_dt - c_dt).total_seconds() / 3600.0)
                response_hours.append(diff_hours)

    sentiment_percentages = {
        k: round((v / analyzed_feedback) * 100, 1) if analyzed_feedback > 0 else 0.0
        for k, v in sentiment_dist.items()
    }

    department_workload = dict(sorted(department_workload.items(), key=lambda x: x[1], reverse=True))
    location_hotspots = sorted(
        [
            {
                "location": loc,
                "count": len(scores),
                "avg_urgency": round(sum(scores) / len(scores), 2),
            }
            for loc, scores in loc_groups.items()
        ],
        key=lambda x: (x["count"], x["avg_urgency"]),
        reverse=True,
    )[:10]

    top_concerns = [dept for dept, _ in neg_urgent_depts.most_common(5)] or list(department_workload.keys())[:3]
    trending_topics = [
        {"topic": dept, "change": 0.0, "trend": "stable"}
        for dept in list(department_workload.keys())[:5]
    ]

    resolution_rate = round((resolved_count / total_feedback) * 100, 1)
    satisfaction = sentiment_percentages["positive"]
    avg_response_time = round(sum(response_hours) / len(response_hours), 1) if response_hours else 0.0
    engagement_rate = round((engaged_count / total_feedback) * 100, 1)

    # Build prioritized topics from actual ProblemCluster + unclustered Feedback
    clusters = (
        db.query(ProblemCluster)
        .options(joinedload(ProblemCluster.members))
        .filter(ProblemCluster.status != "archived")
        .all()
    )
    clustered_fb_ids: set[int] = set()
    prioritized_topics: list[dict[str, Any]] = []

    for cluster in clusters:
        member_fbs = [fb_by_id[m.feedback_id] for m in cluster.members if m.feedback_id in fb_by_id]
        if not member_fbs:
            continue
        for fb in member_fbs:
            clustered_fb_ids.add(fb.id)
        dept_name = cluster.department_assigned or cluster.domain or "General Services"
        prioritized_topics.append(
            _build_topic_record(
                topic_id=f"cluster_{cluster.id}",
                topic_name=cluster.name,
                category=cluster.domain,
                department=dept_name,
                items=member_fbs,
                description=cluster.summary,
                cluster_summary=cluster.summary,
            )
        )

    unclustered_by_group: dict[str, list[Feedback]] = {}
    for fb in feedbacks:
        if fb.id in clustered_fb_ids:
            continue
        group_key = (
            fb.department_assigned
            or fb.domain
            or (fb.ai_analysis.department_suggestion if fb.ai_analysis else None)
            or "General Services"
        ).strip()
        unclustered_by_group.setdefault(group_key, []).append(fb)

    for idx, (group_name, group_items) in enumerate(unclustered_by_group.items()):
        prioritized_topics.append(
            _build_topic_record(
                topic_id=f"dept_{idx + 1}",
                topic_name=group_name,
                category=group_name,
                department=group_name,
                items=group_items,
            )
        )

    prioritized_topics.sort(key=lambda t: (t["priority_score"], t["feedback_count"]), reverse=True)
    prioritized_topics = prioritized_topics[:10]

    provider_context = {
        "total_feedback": total_feedback,
        "analyzed_feedback": analyzed_feedback,
        "sentiment_breakdown": sentiment_dist,
        "urgency_breakdown": urgency_dist,
        "department_distribution": department_workload,
        "location_hotspots": location_hotspots[:5],
        "topics": prioritized_topics,
    }

    if on_ai_stage is not None:
        on_ai_stage()
    provider = get_ai_provider() if use_ai_provider else MockAIProvider()
    ai_parts = provider.generate_analytics(provider_context)

    # Preserve real DB-computed scores/counts/locations; allow AI to enrich summaries/actions if matching
    ai_topics_by_id = {
        str(t.get("id")): t
        for t in (ai_parts.get("prioritized_topics") or [])
        if isinstance(t, dict) and t.get("id") is not None
    }
    if use_ai_provider and ai_topics_by_id:
        for topic in prioritized_topics:
            enriched = ai_topics_by_id.get(topic["id"])
            if enriched:
                if enriched.get("ai_summary"):
                    topic["ai_summary"] = str(enriched["ai_summary"])
                if enriched.get("recommended_action"):
                    topic["recommended_action"] = str(enriched["recommended_action"])

    raw_recs = ai_parts.get("ai_recommendations") or _empty_recommendations()
    ai_recs: dict[str, list[str]] = {}
    for rec_key in ("immediate_actions", "long_term_strategies", "resource_allocation", "communication_strategies"):
        vals = raw_recs.get(rec_key) if isinstance(raw_recs, dict) else []
        if not isinstance(vals, list):
            vals = [vals] if vals else []
        ai_recs[rec_key] = [
            v.get("action") or v.get("description") or v.get("summary") or str(v)
            if isinstance(v, dict)
            else str(v)
            for v in vals
            if v is not None and str(v).strip()
        ]

    return {
        "prioritized_topics": prioritized_topics,
        "insights": {
            "total_feedback": total_feedback,
            "analyzed_feedback": analyzed_feedback,
            "top_concerns": top_concerns,
            "sentiment_distribution": sentiment_dist,
            "sentiment_percentages": sentiment_percentages,
            "urgency_distribution": urgency_dist,
            "department_workload": department_workload,
            "location_hotspots": location_hotspots,
            "trending_topics": trending_topics,
        },
        "ai_recommendations": ai_recs,
        "performance_metrics": {
            "response_time": avg_response_time,
            "resolution_rate": resolution_rate,
            "citizen_satisfaction": satisfaction,
            "engagement_rate": engagement_rate,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ai_generated": use_ai_provider,
        "is_cached": False,
        "needs_ai_generation": not use_ai_provider,
    }


def build_fallback_analytics(db: Session) -> dict[str, Any]:
    """Compute real database metrics with grounded deterministic topics and recommendations."""
    return _compute_analytics_snapshot(db, use_ai_provider=False)


def generate_and_cache_analytics(db: Session, user_id: Optional[int] = None) -> dict[str, Any]:
    """Run AI analytics generation grounded in real DB records and cache results."""
    existing_status = cache.get(ANALYTICS_STATUS_KEY)
    started_at = (
        existing_status.get("started_at")
        if isinstance(existing_status, dict) and existing_status.get("started_at")
        else datetime.now(timezone.utc).isoformat()
    )
    set_analytics_status(
        status="processing",
        message="Preparing database analytics...",
        progress=25,
        started_at=started_at,
        ttl_seconds=ANALYTICS_PROCESSING_TTL_SECONDS,
    )
    try:
        def _mark_ai_stage() -> None:
            set_analytics_status(
                status="processing",
                message="Generating AI insights...",
                progress=60,
                started_at=started_at,
                ttl_seconds=ANALYTICS_PROCESSING_TTL_SECONDS,
            )

        data = _compute_analytics_snapshot(db, use_ai_provider=True, on_ai_stage=_mark_ai_stage)
        set_analytics_status(
            status="processing",
            message="Saving analytics results...",
            progress=90,
            started_at=started_at,
            ttl_seconds=ANALYTICS_PROCESSING_TTL_SECONDS,
        )
        data["is_cached"] = True
        cache.set(ANALYTICS_CACHE_KEY, data, ttl_seconds=86400)
        set_analytics_status(
            status="completed",
            message="AI analysis completed successfully!",
            progress=100,
            started_at=started_at,
            completed_at=datetime.now(timezone.utc).isoformat(),
            ttl_seconds=ANALYTICS_TERMINAL_TTL_SECONDS,
        )
        return data
    except Exception as exc:
        set_analytics_status(
            status="failed",
            message=f"Analysis failed: {type(exc).__name__}",
            progress=0,
            started_at=started_at,
            failed_at=datetime.now(timezone.utc).isoformat(),
            ttl_seconds=ANALYTICS_TERMINAL_TTL_SECONDS,
        )
        raise

