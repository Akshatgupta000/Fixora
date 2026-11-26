from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_officer_or_admin
from app.database.session import get_db
from app.models.models import AuditEvent, Notification, User
from app.schemas.civic import AuditEventOut, NotificationOut

router = APIRouter(tags=["Notifications & Audit"])


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[NotificationOut]:
    q = db.query(Notification).filter(Notification.user_id == current_user.id)
    if unread_only:
        q = q.filter(Notification.is_read.is_(False))
    items = q.order_by(desc(Notification.created_at)).limit(50).all()
    return [NotificationOut.model_validate(n) for n in items]


@router.get("/notifications/unread-count")
def unread_notification_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, int]:
    cnt = (
        db.query(func.count(Notification.id))
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .scalar()
        or 0
    )
    return {"unread_count": cnt}


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    notif = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.user_id == current_user.id)
        .first()
    )
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found")
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.commit()
    return {"success": True}


@router.post("/notifications/read-all")
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    db.query(Notification).filter(
        Notification.user_id == current_user.id, Notification.is_read.is_(False)
    ).update({"is_read": True, "read_at": datetime.now(timezone.utc)})
    db.commit()
    return {"success": True}


@router.get("/audit", response_model=list[AuditEventOut])
def list_audit_events(
    resource_type: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> list[AuditEventOut]:
    q = db.query(AuditEvent)
    if resource_type:
        q = q.filter(AuditEvent.resource_type == resource_type)
    events = q.order_by(desc(AuditEvent.created_at)).limit(limit).all()
    return [AuditEventOut.model_validate(e) for e in events]

