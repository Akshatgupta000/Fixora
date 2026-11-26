from typing import Any, Optional

from pydantic import BaseModel


class JobProgressOut(BaseModel):
    progress: int
    message: str
    status: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    failed_at: Optional[str] = None


class DashboardSummaryResponse(BaseModel):
    stats: dict[str, Any]
    feedback_by_type: list[dict[str, Any]]
    sentiment_distribution: list[dict[str, Any]]
    location_distribution: list[dict[str, Any]]
    monthly_trends: list[dict[str, Any]]
    recent_feedback: list[dict[str, Any]]

