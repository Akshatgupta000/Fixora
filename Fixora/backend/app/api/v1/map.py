from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.models import Feedback, User
from app.schemas.feedback import MapFeedbackOut
from app.services.geocoding_service import reverse_geocode_india, search_india_locations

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
            location=fb.location or fb.address,
            latitude=float(fb.latitude),  # type: ignore[arg-type]
            longitude=float(fb.longitude),  # type: ignore[arg-type]
            sentiment=fb.sentiment,
            urgency_level=fb.urgency_level,
            department_assigned=fb.department_assigned,
            status=fb.status,
            image_url=fb.image_url,
            created_at=fb.created_at.strftime("%Y-%m-%d %H:%M:%S") if fb.created_at else "",
            user={"name": fb.user.name if fb.user else "Anonymous"},
            analysis={
                "summary": fb.ai_analysis.summary if fb.ai_analysis else None,
                "keywords": fb.ai_analysis.suggested_tags if fb.ai_analysis else [],
            },
        )
        for fb in items
    ]


@router.get("/geocode")
async def geocode_search(
    q: str = Query(..., min_length=2, max_length=200),
    limit: int = Query(6, ge=1, le=10),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    """Search Indian locations via the configured geocoding provider."""
    try:
        results = await search_india_locations(q, limit=limit)
        return {"results": results}
    except Exception:
        raise HTTPException(status_code=502, detail="Location search service is temporarily unavailable.")


@router.get("/reverse-geocode")
async def reverse_geocode(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    """Reverse-geocode coordinates into a readable address."""
    try:
        result = await reverse_geocode_india(lat, lon)
        if not result:
            raise HTTPException(status_code=404, detail="No address found for these coordinates.")
        return result
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=502, detail="Reverse geocoding service is temporarily unavailable.")

