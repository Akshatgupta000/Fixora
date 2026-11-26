import math
import secrets
import string
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, func
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, get_optional_user, require_admin
from app.database.session import get_db
from app.models.models import Feedback, FeedbackComment, FeedbackStatus, FeedbackVote, User
from app.schemas.feedback import (
    FeedbackCommentOut,
    FeedbackCreate,
    FeedbackOut,
    FeedbackStatusCreate,
    FeedbackStatusOut,
    FeedbackUpdate,
    PaginatedFeedbackResponse,
    PaginationMeta,
)
from app.services.ai_service import find_similar_feedback
from app.tasks.background import run_feedback_analysis_sync

router = APIRouter(prefix="/feedback", tags=["Feedback"])


def _generate_tracking_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(10))


def _serialize_comment_tree(comment: FeedbackComment) -> FeedbackCommentOut:
    return FeedbackCommentOut(
        id=comment.id,
        feedback_id=comment.feedback_id,
        user_id=comment.user_id,
        parent_id=comment.parent_id,
        content=comment.content,
        is_pinned=comment.is_pinned,
        created_at=comment.created_at,
        updated_at=comment.updated_at,
        user=comment.user,  # type: ignore[arg-type]
        replies=[_serialize_comment_tree(r) for r in (comment.replies or [])],
    )


def _serialize_feedback(fb: Feedback, include_details: bool = False) -> FeedbackOut:
    upvotes = sum(1 for v in (fb.votes or []) if v.vote == "upvote")
    downvotes = sum(1 for v in (fb.votes or []) if v.vote == "downvote")
    top_comments = [c for c in (fb.comments or []) if c.parent_id is None]
    return FeedbackOut(
        id=fb.id,
        user_id=fb.user_id,
        title=fb.title,
        body=fb.body,
        location=fb.location,
        tracking_code=fb.tracking_code,
        service=fb.service,
        is_public=fb.is_public,
        sentiment=fb.sentiment,
        status=fb.status,
        feedback_type=fb.feedback_type,
        urgency_level=fb.urgency_level,
        intent=fb.intent,
        topic_cluster=fb.topic_cluster,
        department_assigned=fb.department_assigned,
        latitude=fb.latitude,
        longitude=fb.longitude,
        address=fb.address,
        created_at=fb.created_at,
        updated_at=fb.updated_at,
        user=fb.user,  # type: ignore[arg-type]
        ai_analysis=fb.ai_analysis,  # type: ignore[arg-type]
        comments_count=len(fb.comments or []),
        upvotes_count=upvotes,
        downvotes_count=downvotes,
        comments=[_serialize_comment_tree(c) for c in top_comments] if include_details else [],
        feedback_statuses=(
            [FeedbackStatusOut.model_validate(s) for s in (fb.feedback_statuses or [])]
            if include_details
            else []
        ),
    )


@router.get("", response_model=PaginatedFeedbackResponse)
def list_feedback(
    page: int = Query(1, ge=1),
    per_page: int = Query(15, ge=1, le=100),
    feedback_type: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    urgency_level: Optional[str] = None,
    department: Optional[str] = None,
    sort: str = "latest",
    mine: bool = False,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> PaginatedFeedbackResponse:
    query = db.query(Feedback).options(
        joinedload(Feedback.user),
        joinedload(Feedback.comments),
        joinedload(Feedback.votes),
        joinedload(Feedback.ai_analysis),
    )

    if mine and current_user:
        query = query.filter(Feedback.user_id == current_user.id)
    elif not (current_user and current_user.role == "admin"):
        query = query.filter(Feedback.is_public.is_(True))

    if feedback_type and feedback_type != "all":
        query = query.filter(Feedback.feedback_type == feedback_type)
    if status_filter and status_filter != "all":
        query = query.filter(Feedback.status == status_filter)
    if urgency_level:
        query = query.filter(Feedback.urgency_level == urgency_level)
    if department:
        query = query.filter(Feedback.department_assigned == department)

    total = query.count()
    if sort == "oldest":
        query = query.order_by(asc(Feedback.created_at))
    else:
        query = query.order_by(desc(Feedback.created_at))

    items = query.offset((page - 1) * per_page).limit(per_page).all()
    last_page = max(1, math.ceil(total / per_page))

    return PaginatedFeedbackResponse(
        data=[_serialize_feedback(item) for item in items],
        meta=PaginationMeta(
            current_page=page,
            last_page=last_page,
            per_page=per_page,
            total=total,
        ),
    )


@router.post("", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
def create_feedback(
    payload: FeedbackCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FeedbackOut:
    fb = Feedback(
        user_id=current_user.id,
        title=payload.title,
        body=payload.body,
        location=payload.location,
        service=payload.service,
        feedback_type=payload.feedback_type,
        is_public=payload.is_public,
        status="under_review",
        tracking_code=_generate_tracking_code(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        address=payload.address,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)

    background_tasks.add_task(run_feedback_analysis_sync, fb.id, False)
    return _serialize_feedback(fb, include_details=True)


@router.get("/{feedback_id}", response_model=FeedbackOut)
def get_feedback(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> FeedbackOut:
    fb = (
        db.query(Feedback)
        .options(
            joinedload(Feedback.user),
            joinedload(Feedback.ai_analysis),
            joinedload(Feedback.votes),
            joinedload(Feedback.feedback_statuses),
            joinedload(Feedback.comments).joinedload(FeedbackComment.user),
            joinedload(Feedback.comments).joinedload(FeedbackComment.replies).joinedload(FeedbackComment.user),
        )
        .filter(Feedback.id == feedback_id)
        .first()
    )
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    if not fb.is_public and (not current_user or (current_user.role != "admin" and current_user.id != fb.user_id)):
        raise HTTPException(status_code=403, detail="You are not authorized to view this feedback")

    return _serialize_feedback(fb, include_details=True)


@router.put("/{feedback_id}", response_model=FeedbackOut)
def update_feedback(
    feedback_id: int,
    payload: FeedbackUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FeedbackOut:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    if current_user.role != "admin" and current_user.id != fb.user_id:
        raise HTTPException(status_code=403, detail="You are not authorized to update this feedback")

    data = payload.model_dump(exclude_unset=True)
    if current_user.role != "admin":
        allowed = {"title", "body", "location", "service", "is_public", "latitude", "longitude", "address"}
        data = {k: v for k, v in data.items() if k in allowed}

    for k, v in data.items():
        setattr(fb, k, v)

    db.commit()
    db.refresh(fb)
    return _serialize_feedback(fb, include_details=True)


@router.delete("/{feedback_id}")
def delete_feedback(
    feedback_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, str]:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    db.delete(fb)
    db.commit()
    return {"message": "Feedback deleted successfully"}


@router.post("/{feedback_id}/analyze")
def analyze_feedback(
    feedback_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> dict[str, str]:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    background_tasks.add_task(run_feedback_analysis_sync, fb.id, True)
    return {"message": "Feedback analysis has been queued"}


@router.get("/{feedback_id}/similar")
def get_similar_feedback(
    feedback_id: int,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    return {"similar": find_similar_feedback(db, fb)}


@router.post("/status", response_model=FeedbackStatusOut, status_code=status.HTTP_201_CREATED)
def update_feedback_status(
    payload: FeedbackStatusCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> FeedbackStatusOut:
    fb = db.query(Feedback).filter(Feedback.id == payload.feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")

    status_entry = FeedbackStatus(
        feedback_id=fb.id,
        status=payload.status,
        admin_id=str(admin.id),
        user_id=admin.id,
        comment=payload.comment,
        changed_at=datetime.now(timezone.utc),
    )
    fb.status = payload.status
    db.add(status_entry)
    db.commit()
    db.refresh(status_entry)
    return FeedbackStatusOut.model_validate(status_entry)

