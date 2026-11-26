"""
Optional Celery application for background workers.

This module is only used when the [workers] optional dependencies are installed:
    pip install -e ".[workers]"

The FastAPI backend uses BackgroundTasks by default and does not require Celery.
"""
try:
    from celery import Celery

    from app.core.config import get_settings

    settings = get_settings()

    celery_app = Celery(
        "fixora",
        broker=settings.CELERY_BROKER_URL,
        backend=settings.CELERY_RESULT_BACKEND,
    )
    celery_app.conf.task_routes = {
        "app.tasks.background.run_feedback_analysis_task": {"queue": "default"},
        "app.tasks.background.run_ai_analytics_task": {"queue": "analytics"},
    }
except ImportError:
    celery_app = None  # type: ignore[assignment]
