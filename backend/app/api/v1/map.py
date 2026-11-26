from fastapi import APIRouter, Depends
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.models import Feedback, User
from app.schemas.feedback import MapFeedbackOut

router = APIRouter(prefix="/map", tags=["Map"])


@router.get("/feedback", response_model=list[MapFeedbackOut])
def get_map_feedback(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[MapFeedbackOut]:
    items = (
        db.query(Feedback)
        .options(joinedload(Feedback.user), joinedload(Feedback.ai_analysis))
        .filter(Feedback.latitude.isnot(None), Feedback.longitude.isnot(None))
        .order_by(desc(Feedback.created_at))
        .all()
    )
    return [
        MapFeedbackOut(
            id=fb.id,
            title=fb.title,
            body=fb.body,
            location=fb.location,
            latitude=float(fb.latitude),  # type: ignore[arg-type]
            longitude=float(fb.longitude),  # type: ignore[arg-type]
            sentiment=fb.sentiment,
            urgency_level=fb.urgency_level,
            department_assigned=fb.department_assigned,
            status=fb.status,
            image_url="/images/markers/default-marker.png",
            created_at=fb.created_at.strftime("%Y-%m-%d %H:%M:%S") if fb.created_at else "",
            user={"name": fb.user.name if fb.user else "Anonymous"},
            analysis={
                "summary": fb.ai_analysis.summary if fb.ai_analysis else None,
                "keywords": fb.ai_analysis.suggested_tags if fb.ai_analysis else [],
            },
        )
        for fb in items
    ]

