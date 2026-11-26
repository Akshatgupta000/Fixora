from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.models import AuditEvent, Notification


def record_audit_event(
    db: Session,
    *,
    actor_id: Optional[int],
    actor_role: str,
    action: str,
    resource_type: str,
    resource_id: str | int,
    before_state: Optional[dict[str, Any]] = None,
    after_state: Optional[dict[str, Any]] = None,
    reason: Optional[str] = None,
) -> AuditEvent:
    event = AuditEvent(
        actor_id=actor_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id),
        before_state=before_state,
        after_state=after_state,
        reason=reason,
    )
    db.add(event)
    return event


def create_notification(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    notif_type: str = "INFO",
    resource_type: Optional[str] = None,
    resource_id: Optional[str | int] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        type=notif_type,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
    )
    db.add(notif)
    return notif

