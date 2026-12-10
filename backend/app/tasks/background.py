from datetime import datetime, timezone

from app.core.logging import logger
from app.database.session import SessionLocal
from app.models.models import Feedback
from app.services.ai_service import (
    ANALYTICS_STATUS_KEY,
    ANALYTICS_TERMINAL_TTL_SECONDS,
    analyze_feedback_item,
    generate_and_cache_analytics,
    set_analytics_status,
)
from app.services.cache_service import cache


def run_feedback_analysis_sync(feedback_id: int, force: bool = False) -> None:
    """Run AI analysis on a feedback item in a background thread."""
    db = SessionLocal()
    try:
        feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
        if not feedback:
            return
        analyze_feedback_item(db, feedback, force=force)
    except Exception as exc:
        db.rollback()
        logger.error("Background feedback analysis failed for id=%s: %s", feedback_id, exc)
    finally:
        db.close()


def run_ai_analytics_sync(user_id: int | None = None) -> None:
    """Generate and cache AI analytics in a background thread."""
    db = SessionLocal()
    try:
        generate_and_cache_analytics(db, user_id=user_id)
    except Exception as exc:
        db.rollback()
        logger.error("Background AI analytics generation failed: %s", exc)
        existing = cache.get(ANALYTICS_STATUS_KEY)
        if not isinstance(existing, dict) or existing.get("status") != "failed":
            set_analytics_status(
                status="failed",
                message=f"Analysis failed: {type(exc).__name__}",
                progress=0,
                started_at=existing.get("started_at") if isinstance(existing, dict) else None,
                failed_at=datetime.now(timezone.utc).isoformat(),
                ttl_seconds=ANALYTICS_TERMINAL_TTL_SECONDS,
            )
    finally:
        db.close()


# Optional Celery tasks — only registered when celery is installed
try:
    from app.tasks.celery_app import celery_app

    if celery_app is not None:
        @celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
        def run_feedback_analysis_task(self, feedback_id: int, force: bool = False) -> None:
            try:
                run_feedback_analysis_sync(feedback_id, force=force)
            except Exception as exc:
                raise self.retry(exc=exc)

        @celery_app.task(bind=True, max_retries=2, default_retry_delay=30)
        def run_ai_analytics_task(self, user_id: int | None = None) -> None:
            try:
                run_ai_analytics_sync(user_id=user_id)
            except Exception as exc:
                raise self.retry(exc=exc)

except ImportError:
    pass
