from datetime import datetime, timezone
import re
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user, require_admin
from app.database.session import get_db
from app.models.community import Group, GroupMembership, GroupVerificationRequest
from app.models.models import Notification, Project, User
from app.schemas.community import (
    GroupCreate,
    GroupMemberOut,
    GroupMemberRoleUpdate,
    GroupMembershipReview,
    GroupOut,
    GroupUpdate,
    GroupVerificationCreate,
    GroupVerificationOut,
    GroupVerificationReview,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/groups", tags=["Communities & Groups"])


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")
    return slug or "community-group"


def _unique_slug(db: Session, base: str) -> str:
    candidate = _slugify(base)
    idx = 1
    while db.query(Group).filter(Group.slug == candidate).first() is not None:
        idx += 1
        candidate = f"{_slugify(base)}-{idx}"
    return candidate


def _get_active_membership(db: Session, group_id: int, user_id: int) -> Optional[GroupMembership]:
    return (
        db.query(GroupMembership)
        .filter(
            GroupMembership.group_id == group_id,
            GroupMembership.user_id == user_id,
            GroupMembership.status == "active",
        )
        .first()
    )


def _require_group_roles(
    db: Session,
    group_id: int,
    user: User,
    allowed_roles: set[str],
) -> Optional[GroupMembership]:
    if user.role == "admin":
        return _get_active_membership(db, group_id, user.id)
    membership = _get_active_membership(db, group_id, user.id)
    if not membership or membership.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient group permissions for this action.",
        )
    return membership


def _sync_member_count(db: Session, group: Group) -> None:
    count = (
        db.query(GroupMembership)
        .filter(GroupMembership.group_id == group.id, GroupMembership.status == "active")
        .count()
    )
    group.member_count = count


def _notify(
    db: Session,
    user_id: int,
    ntype: str,
    title: str,
    message: str,
    resource_type: str = "Group",
    resource_id: Optional[int | str] = None,
) -> None:
    db.add(
        Notification(
            user_id=user_id,
            type=ntype,
            title=title,
            message=message,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id is not None else None,
            is_read=False,
        )
    )


@router.get("", response_model=list[GroupOut])
def list_groups(
    category: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    search: Optional[str] = Query(None, max_length=120),
    verification_status: Optional[str] = Query(None),
    mine: bool = Query(False),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> list[GroupOut]:
    q = db.query(Group)
    if mine:
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")
        q = q.join(GroupMembership, GroupMembership.group_id == Group.id).filter(
            GroupMembership.user_id == current_user.id,
            GroupMembership.status == "active",
        )
    elif current_user and current_user.role == "admin":
        pass
    elif current_user:
        my_group_ids = [
            m.group_id
            for m in db.query(GroupMembership.group_id)
            .filter(GroupMembership.user_id == current_user.id, GroupMembership.status == "active")
            .all()
        ]
        if my_group_ids:
            q = q.filter(or_(func.lower(Group.visibility) == "public", Group.id.in_(my_group_ids)))
        else:
            q = q.filter(func.lower(Group.visibility) == "public")
    else:
        q = q.filter(func.lower(Group.visibility) == "public")

    if category:
        q = q.filter(Group.category == category.strip().lower())
    if location and location.strip():
        q = q.filter(Group.location.ilike(f"%{location.strip()}%"))
    if verification_status:
        q = q.filter(Group.verification_status == verification_status.strip().lower())
    if search and search.strip():
        pat = f"%{search.strip()}%"
        q = q.filter(or_(Group.name.ilike(pat), Group.description.ilike(pat)))

    groups = (
        q.order_by(desc(Group.member_count), desc(Group.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return [GroupOut.model_validate(g) for g in groups]


@router.post("", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupOut:
    slug = _unique_slug(db, payload.slug or payload.name)
    group = Group(
        name=payload.name.strip(),
        slug=slug,
        description=payload.description,
        logo_url=payload.logo_url,
        cover_image_url=payload.cover_image_url,
        category=payload.category,
        location=payload.location,
        visibility=payload.visibility,
        creator_id=current_user.id,
        verification_status="unverified",
        rules=payload.rules,
        social_links=payload.social_links or {},
        member_count=1,
    )
    db.add(group)
    db.flush()

    membership = GroupMembership(
        group_id=group.id,
        user_id=current_user.id,
        role="owner",
        status="active",
    )
    db.add(membership)
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="GROUP_CREATED",
        resource_type="Group",
        resource_id=group.id,
        after_state={"name": group.name, "slug": group.slug, "category": group.category},
    )
    db.commit()
    db.refresh(group)
    return GroupOut.model_validate(group)


@router.get("/admin/verification-requests")
def list_verification_requests(
    status_filter: Optional[str] = Query("pending"),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
) -> list[dict[str, Any]]:
    q = (
        db.query(GroupVerificationRequest, Group.name, Group.category, Group.location, User.name)
        .join(Group, Group.id == GroupVerificationRequest.group_id)
        .join(User, User.id == GroupVerificationRequest.requested_by_id)
    )
    if status_filter and status_filter != "all":
        q = q.filter(GroupVerificationRequest.status == status_filter)
    rows = q.order_by(desc(GroupVerificationRequest.created_at)).all()
    return [
        {
            **GroupVerificationOut.model_validate(v).model_dump(),
            "group_name": gname,
            "group_category": gcat,
            "group_location": gloc,
            "requester_name": rname,
        }
        for v, gname, gcat, gloc, rname in rows
    ]


@router.post("/admin/verification-requests/{req_id}/review", response_model=GroupVerificationOut)
def review_verification_request(
    req_id: int,
    payload: GroupVerificationReview,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> GroupVerificationOut:
    req = db.query(GroupVerificationRequest).filter(GroupVerificationRequest.id == req_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Verification request not found")
    group = db.query(Group).filter(Group.id == req.group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    req.status = "approved" if payload.decision == "approve" else "rejected"
    req.reviewed_by_id = admin.id
    req.review_notes = payload.review_notes
    req.reviewed_at = datetime.now(timezone.utc)

    group.verification_status = "verified" if payload.decision == "approve" else "rejected"
    if payload.decision == "approve":
        group.verification_type = req.verification_type

    _notify(
        db,
        req.requested_by_id,
        "group_verification",
        f"Group verification {req.status}",
        f"Verification for '{group.name}' was {req.status}.",
        "Group",
        group.id,
    )
    record_audit_event(
        db,
        actor_id=admin.id,
        actor_role=admin.role,
        action="GROUP_VERIFICATION_REVIEWED",
        resource_type="Group",
        resource_id=group.id,
        after_state={"status": group.verification_status, "verification_type": group.verification_type},
        reason=payload.review_notes,
    )
    db.commit()
    db.refresh(req)
    return GroupVerificationOut.model_validate(req)


@router.get("/{group_id}")
def get_group_detail(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> dict[str, Any]:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    my_membership = (
        db.query(GroupMembership)
        .filter(GroupMembership.group_id == group.id, GroupMembership.user_id == current_user.id)
        .first()
        if current_user
        else None
    )

    is_member = my_membership is not None and my_membership.status == "active"
    is_platform_admin = current_user is not None and current_user.role == "admin"

    if group.visibility == "private" and not (is_member or is_platform_admin):
        raise HTTPException(status_code=403, detail="This group is private.")

    creator_row = db.query(User.name).filter(User.id == group.creator_id).first()
    creator_name = creator_row[0] if creator_row else "Community Member"

    memberships = (
        db.query(GroupMembership, User.name)
        .join(User, User.id == GroupMembership.user_id)
        .filter(GroupMembership.group_id == group.id, GroupMembership.status.in_(["active", "pending"]))
        .all()
    )

    members = [
        GroupMemberOut(
            id=m.id,
            group_id=m.group_id,
            user_id=m.user_id,
            user_name=uname,
            role=m.role,
            status=m.status,
            created_at=m.created_at,
        )
        for m, uname in memberships
        if m.status == "active"
    ]
    pending_requests = (
        [
            GroupMemberOut(
                id=m.id,
                group_id=m.group_id,
                user_id=m.user_id,
                user_name=uname,
                role=m.role,
                status=m.status,
                created_at=m.created_at,
            )
            for m, uname in memberships
            if m.status == "pending"
        ]
        if (
            current_user
            and (
                current_user.role == "admin"
                or (my_membership and my_membership.status == "active" and my_membership.role in {"owner", "admin"})
            )
        )
        else []
    )

    projects_q = db.query(Project).filter(Project.owner_group_id == group.id)
    if not (is_member or is_platform_admin):
        projects_q = projects_q.filter(Project.visibility == "public")
    projects = projects_q.order_by(desc(Project.created_at)).all()

    return {
        "group": {**GroupOut.model_validate(group).model_dump(), "creator_name": creator_name},
        "my_membership": (
            {"role": my_membership.role, "status": my_membership.status} if my_membership else None
        ),
        "members": [m.model_dump() for m in members],
        "pending_requests": [p.model_dump() for p in pending_requests],
        "projects": [
            {
                "id": p.id,
                "title": p.title,
                "status": p.status,
                "category": p.category,
                "location": p.location,
                "progress_pct": p.progress_pct,
                "required_volunteers": p.required_volunteers,
            }
            for p in projects
        ],
    }


@router.patch("/{group_id}", response_model=GroupOut)
def update_group(
    group_id: int,
    payload: GroupUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupOut:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _require_group_roles(db, group_id, current_user, {"owner", "admin"})

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(group, field, value)
    db.commit()
    db.refresh(group)
    return GroupOut.model_validate(group)


@router.delete("/{group_id}")
def delete_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _require_group_roles(db, group_id, current_user, {"owner"})

    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="GROUP_DELETED",
        resource_type="Group",
        resource_id=group.id,
        before_state={"name": group.name},
    )
    db.delete(group)
    db.commit()
    return {"deleted": True}


@router.post("/{group_id}/join")
def join_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")

    existing = (
        db.query(GroupMembership)
        .filter(GroupMembership.group_id == group_id, GroupMembership.user_id == current_user.id)
        .first()
    )
    if existing and existing.status == "active":
        raise HTTPException(status_code=409, detail="Already a member of this group.")
    if existing and existing.status == "pending":
        raise HTTPException(status_code=409, detail="Membership request already pending.")

    target_status = "active" if group.visibility == "public" else "pending"
    if existing:
        existing.status = target_status
        existing.role = "member"
    else:
        db.add(
            GroupMembership(
                group_id=group_id,
                user_id=current_user.id,
                role="member",
                status=target_status,
            )
        )

    db.flush()
    _sync_member_count(db, group)
    if target_status == "pending":
        _notify(
            db,
            group.creator_id,
            "group_join_request",
            "New group join request",
            f"{current_user.name} requested to join {group.name}.",
            "Group",
            group.id,
        )
    db.commit()
    return {"status": target_status}


@router.post("/{group_id}/leave")
def leave_group(
    group_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    membership = _get_active_membership(db, group_id, current_user.id)
    if not membership:
        raise HTTPException(status_code=404, detail="Not an active member of this group")
    if membership.role == "owner":
        raise HTTPException(
            status_code=400,
            detail="Group owner cannot leave without transferring ownership first.",
        )
    membership.status = "left"
    db.flush()
    _sync_member_count(db, group)
    db.commit()
    return {"left": True}


@router.post("/{group_id}/members/{user_id}/review")
def review_membership_request(
    group_id: int,
    user_id: int,
    payload: GroupMembershipReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _require_group_roles(db, group_id, current_user, {"owner", "admin"})

    membership = (
        db.query(GroupMembership)
        .filter(GroupMembership.group_id == group_id, GroupMembership.user_id == user_id)
        .first()
    )
    if not membership or membership.status != "pending":
        raise HTTPException(status_code=404, detail="Pending membership request not found")

    membership.status = "active" if payload.decision == "approve" else "rejected"
    db.flush()
    _sync_member_count(db, group)
    _notify(
        db,
        user_id,
        "group_membership",
        f"Group request {membership.status}",
        f"Your request to join {group.name} was {membership.status}.",
        "Group",
        group.id,
    )
    db.commit()
    return {"status": membership.status}


@router.patch("/{group_id}/members/{user_id}/role")
def update_member_role(
    group_id: int,
    user_id: int,
    payload: GroupMemberRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    actor_membership = _require_group_roles(db, group_id, current_user, {"owner", "admin"})

    target = _get_active_membership(db, group_id, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Active group member not found")

    if payload.role == "owner":
        if current_user.role != "admin" and (not actor_membership or actor_membership.role != "owner"):
            raise HTTPException(status_code=403, detail="Only the group owner can transfer ownership.")
        if actor_membership and actor_membership.user_id != user_id:
            actor_membership.role = "admin"
    elif target.role == "owner":
        raise HTTPException(status_code=400, detail="Cannot demote the owner directly; transfer ownership instead.")

    target.role = payload.role
    db.commit()
    return {"role": target.role}


@router.delete("/{group_id}/members/{user_id}")
def remove_member(
    group_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _require_group_roles(db, group_id, current_user, {"owner", "admin"})

    target = _get_active_membership(db, group_id, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Active group member not found")
    if target.role == "owner":
        raise HTTPException(status_code=400, detail="Cannot remove the group owner.")

    target.status = "left"
    db.flush()
    _sync_member_count(db, group)
    db.commit()
    return {"removed": True}


@router.post("/{group_id}/verification-request", response_model=GroupVerificationOut, status_code=201)
def submit_verification_request(
    group_id: int,
    payload: GroupVerificationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GroupVerificationOut:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    _require_group_roles(db, group_id, current_user, {"owner", "admin"})

    pending = (
        db.query(GroupVerificationRequest)
        .filter(GroupVerificationRequest.group_id == group_id, GroupVerificationRequest.status == "pending")
        .first()
    )
    if pending:
        raise HTTPException(status_code=409, detail="A verification request is already pending for this group.")

    req = GroupVerificationRequest(
        group_id=group_id,
        requested_by_id=current_user.id,
        verification_type=payload.verification_type,
        supporting_info=payload.supporting_info,
        legal_registration_ref=payload.legal_registration_ref,
        status="pending",
    )
    group.verification_status = "pending"
    db.add(req)
    db.commit()
    db.refresh(req)
    return GroupVerificationOut.model_validate(req)
