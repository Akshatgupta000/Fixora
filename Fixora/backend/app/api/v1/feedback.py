import math
import secrets
import string
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, UploadFile, status
from fastapi.encoders import jsonable_encoder
from pydantic import ValidationError
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.api.deps import OFFICER_ROLES, get_current_user, get_optional_user, require_admin, require_officer_or_admin
from app.core.logging import logger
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
    PriorityAssessmentOut,
    PriorityDecisionOut,
    PriorityOverrideRequest,
)
from app.services.ai_service import find_similar_feedback, invalidate_analytics_cache
from app.services.audit_service import create_notification, record_audit_event
from app.services.priority_service import override_priority, upsert_priority_assessment
from app.services.storage_service import save_feedback_image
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
        is_public=bool(fb.is_public),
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
        image_url=fb.image_url,
        domain=fb.domain,
        subdomain=fb.subdomain,
        district=fb.district,
        severity=fb.severity,
        estimated_affected_population=fb.estimated_affected_population or 0,
        public_safety_concern=bool(fb.public_safety_concern),
        recurrence=fb.recurrence,
        assigned_officer_id=fb.assigned_officer_id,
        created_at=fb.created_at,
        updated_at=fb.updated_at,
        user=fb.user,  # type: ignore[arg-type]
        ai_analysis=fb.ai_analysis,  # type: ignore[arg-type]
        priority_assessment=fb.priority_assessment if include_details else None,  # type: ignore[arg-type]
        priority_decisions=(
            [PriorityDecisionOut.model_validate(d) for d in (fb.priority_decisions or [])]
            if include_details
            else []
        ),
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
    search: Optional[str] = None,
    sort: str = "latest",
    mine: bool = False,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> PaginatedFeedbackResponse:
    query = db.query(Feedback)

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
    if search and search.strip():
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Feedback.title.ilike(like),
                Feedback.body.ilike(like),
                Feedback.location.ilike(like),
                Feedback.address.ilike(like),
                Feedback.tracking_code.ilike(like),
            )
        )

    total = query.count()
    if sort == "oldest":
        query = query.order_by(asc(Feedback.created_at))
    else:
        query = query.order_by(desc(Feedback.created_at))

    items = (
        query.options(
            joinedload(Feedback.user),
            joinedload(Feedback.comments),
            joinedload(Feedback.votes),
            joinedload(Feedback.ai_analysis),
        )
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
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


def _parse_optional_float(val: object) -> Optional[float]:
    if val is None or val == "":
        return None
    try:
        return float(val)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="Coordinates must be valid numbers.")


def _parse_bool(val: object, default: bool = False) -> bool:
    if val is None or val == "":
        return default
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def _parse_optional_int(val: object, default: int = 0) -> int:
    if val is None or val == "":
        return default
    try:
        return int(val)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="Numeric field must be an integer.")


@router.post("", response_model=FeedbackOut, status_code=status.HTTP_201_CREATED)
async def create_feedback(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FeedbackOut:
    content_type = request.headers.get("content-type", "").lower()
    image_url: Optional[str] = None

    if "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        raw_address = str(form.get("address") or "").strip() or None
        raw_location = str(form.get("location") or "").strip() or None
        raw_data = {
            "title": str(form.get("title") or "").strip(),
            "body": str(form.get("body") or "").strip(),
            "location": raw_location[:255] if raw_location else None,
            "service": str(form.get("service") or "").strip() or None,
            "feedback_type": str(form.get("feedback_type") or "suggestion").strip(),
            "is_public": _parse_bool(form.get("is_public"), default=False),
            "latitude": _parse_optional_float(form.get("latitude")),
            "longitude": _parse_optional_float(form.get("longitude")),
            "address": raw_address[:255] if raw_address else None,
            "domain": str(form.get("domain") or "").strip() or None,
            "subdomain": str(form.get("subdomain") or "").strip() or None,
            "district": str(form.get("district") or "").strip() or None,
            "severity": str(form.get("severity") or "medium").strip(),
            "urgency_level": (str(form.get("urgency_level") or "").strip().lower() or None),
            "estimated_affected_population": _parse_optional_int(form.get("estimated_affected_population"), default=0),
            "public_safety_concern": _parse_bool(form.get("public_safety_concern"), default=False),
            "recurrence": str(form.get("recurrence") or "once").strip(),
        }
        try:
            payload = FeedbackCreate.model_validate(raw_data)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=jsonable_encoder(exc.errors()))

        image_field = form.get("image")
        if image_field is not None and hasattr(image_field, "read") and getattr(image_field, "filename", ""):
            image_url = await save_feedback_image(image_field)  # type: ignore[arg-type]
    else:
        try:
            body_json = await request.json()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON request body.")
        if isinstance(body_json, dict):
            if body_json.get("address"):
                body_json["address"] = str(body_json["address"])[:255]
            if body_json.get("location"):
                body_json["location"] = str(body_json["location"])[:255]
            if isinstance(body_json.get("urgency_level"), str):
                body_json["urgency_level"] = body_json["urgency_level"].strip().lower() or None
        try:
            payload = FeedbackCreate.model_validate(body_json)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=jsonable_encoder(exc.errors()))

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
        image_url=image_url,
        domain=payload.domain,
        subdomain=payload.subdomain,
        district=payload.district or payload.location,
        severity=payload.severity or "medium",
        urgency_level=payload.urgency_level,
        estimated_affected_population=payload.estimated_affected_population,
        public_safety_concern=payload.public_safety_concern,
        recurrence=payload.recurrence or "once",
    )
    try:
        db.add(fb)
        db.flush()
        upsert_priority_assessment(db, fb)
        db.commit()
        db.refresh(fb)
        invalidate_analytics_cache()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Database error while creating feedback for user_id=%s: %s", current_user.id, exc)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save feedback due to a database error.",
        )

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
            joinedload(Feedback.priority_assessment),
            joinedload(Feedback.priority_decisions),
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
    if not fb.is_public and (not current_user or (current_user.role not in OFFICER_ROLES and current_user.id != fb.user_id)):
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
    invalidate_analytics_cache()
    return _serialize_feedback(fb, include_details=True)


@router.delete("/{feedback_id}")
def delete_feedback(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    if fb.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this feedback")
    db.delete(fb)
    db.commit()
    invalidate_analytics_cache()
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
    officer: User = Depends(require_officer_or_admin),
) -> FeedbackStatusOut:
    fb = db.query(Feedback).filter(Feedback.id == payload.feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")

    prev_status = fb.status
    status_entry = FeedbackStatus(
        feedback_id=fb.id,
        status=payload.status,
        admin_id=str(officer.id),
        user_id=officer.id,
        comment=payload.comment,
        changed_at=datetime.now(timezone.utc),
    )
    fb.status = payload.status
    if payload.department_assigned:
        fb.department_assigned = payload.department_assigned
    if payload.assigned_officer_id:
        fb.assigned_officer_id = payload.assigned_officer_id

    db.add(status_entry)
    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="FEEDBACK_STATUS_UPDATED",
        resource_type="Feedback",
        resource_id=fb.id,
        before_state={"status": prev_status},
        after_state={"status": payload.status, "department": fb.department_assigned},
        reason=payload.comment,
    )
    create_notification(
        db,
        user_id=fb.user_id,
        title="Feedback Status Updated",
        message=f"Your report '{fb.title}' is now {payload.status.replace('_', ' ').title()}.",
        notif_type="STATUS",
        resource_type="Feedback",
        resource_id=fb.id,
    )
    db.commit()
    db.refresh(status_entry)
    invalidate_analytics_cache()
    return FeedbackStatusOut.model_validate(status_entry)


@router.post("/{feedback_id}/reopen", response_model=FeedbackStatusOut)
def reopen_feedback(
    feedback_id: int,
    reason: str = Query(..., min_length=3, max_length=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> FeedbackStatusOut:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    if current_user.id != fb.user_id and current_user.role not in OFFICER_ROLES:
        raise HTTPException(status_code=403, detail="Not authorized to reopen this feedback")

    prev_status = fb.status
    fb.status = "reopened"
    status_entry = FeedbackStatus(
        feedback_id=fb.id,
        status="reopened",
        admin_id=str(current_user.id),
        user_id=current_user.id,
        comment=f"Reopened: {reason}",
        changed_at=datetime.now(timezone.utc),
    )
    db.add(status_entry)
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="FEEDBACK_REOPENED",
        resource_type="Feedback",
        resource_id=fb.id,
        before_state={"status": prev_status},
        after_state={"status": "reopened"},
        reason=reason,
    )
    db.commit()
    db.refresh(status_entry)
    invalidate_analytics_cache()
    return FeedbackStatusOut.model_validate(status_entry)


@router.post("/{feedback_id}/priority", response_model=PriorityAssessmentOut)
def calculate_feedback_priority(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PriorityAssessmentOut:
    fb = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    assessment = upsert_priority_assessment(db, fb)
    db.commit()
    db.refresh(assessment)
    invalidate_analytics_cache()
    return PriorityAssessmentOut.model_validate(assessment)


@router.post("/{feedback_id}/priority/override", response_model=PriorityDecisionOut)
def override_feedback_priority(
    feedback_id: int,
    payload: PriorityOverrideRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> PriorityDecisionOut:
    fb = (
        db.query(Feedback)
        .options(joinedload(Feedback.priority_assessment))
        .filter(Feedback.id == feedback_id)
        .first()
    )
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found")
    decision = override_priority(
        db,
        feedback=fb,
        officer=officer,
        final_priority=payload.final_priority,
        reason=payload.reason,
        notes=payload.notes,
    )
    return PriorityDecisionOut.model_validate(decision)

