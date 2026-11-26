from app.core.logging import logger
from app.database.session import SessionLocal
from app.models.models import Feedback
from app.services.ai_service import analyze_feedback_item, generate_and_cache_analytics
from app.tasks.celery_app import celery_app


def run_feedback_analysis_sync(feedback_id: int, force: bool = False) -> None:
    db = SessionLocal()
    try:
        feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
        if not feedback:
            return
        analyze_feedback_item(db, feedback, force=force)
    except Exception as exc:
        logger.error("Background feedback analysis failed for id=%s: %s", feedback_id, exc)
    finally:
        db.close()


def run_ai_analytics_sync(user_id: int | None = None) -> None:
    db = SessionLocal()
    try:
        generate_and_cache_analytics(db, user_id=user_id)
    except Exception as exc:
        logger.error("Background AI analytics generation failed: %s", exc)
    finally:
        db.close()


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

