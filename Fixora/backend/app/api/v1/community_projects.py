from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.database.session import get_db
from app.models.community import (
    Group,
    GroupMembership,
    GroupProjectCollaboration,
    ProjectComment,
    ProjectIssueLink,
    ProjectMember,
    ProjectTask,
    ProjectUpdate,
    ResourceContribution,
    ResourceRequirement,
    VolunteerApplication,
)
from app.models.models import (
    Feedback,
    ImpactAssessment,
    Notification,
    Project,
    ProjectMilestone,
    User,
)
from app.schemas.community import (
    CommunityProjectCreate,
    CommunityProjectUpdate,
    GroupCollaborationRequestCreate,
    GroupCollaborationRespond,
    ProjectTaskCreate,
    ProjectTaskUpdate,
    ProjectUpdateCreate,
    ResourceContributionCreate,
    ResourceContributionStatusUpdate,
    ResourceRequirementCreate,
    VolunteerApplyRequest,
    VolunteerReviewRequest,
)
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/projects", tags=["Community Projects, Volunteers & Resources"])


def _notify(
    db: Session,
    user_id: int,
    ntype: str,
    title: str,
    message: str,
    resource_type: str = "Project",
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


def _is_project_manager(db: Session, project: Project, user: User) -> bool:
    if user.role == "admin":
        return True
    if project.owner_user_id == user.id:
        return True
    pm = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == user.id)
        .first()
    )
    if pm and pm.role in {"owner", "lead", "coordinator"}:
        return True
    if project.owner_group_id:
        gm = (
            db.query(GroupMembership)
            .filter(
                GroupMembership.group_id == project.owner_group_id,
                GroupMembership.user_id == user.id,
                GroupMembership.status == "active",
            )
            .first()
        )
        if gm and gm.role in {"owner", "admin", "project_lead", "coordinator"}:
            return True
    return False


def _is_project_owner(db: Session, project: Project, user: User) -> bool:
    if user.role == "admin":
        return True
    if project.owner_user_id == user.id:
        return True
    if project.owner_group_id:
        gm = (
            db.query(GroupMembership)
            .filter(
                GroupMembership.group_id == project.owner_group_id,
                GroupMembership.user_id == user.id,
                GroupMembership.status == "active",
            )
            .first()
        )
        if gm and gm.role in {"owner", "admin"}:
            return True
    return False


def _serialize_project(p: Project, db: Session) -> dict[str, Any]:
    owner_name: Optional[str] = None
    if p.owner_user_id:
        u = db.query(User.name).filter(User.id == p.owner_user_id).first()
        owner_name = u[0] if u else None
    group_name: Optional[str] = None
    if p.owner_group_id:
        g = db.query(Group.name).filter(Group.id == p.owner_group_id).first()
        group_name = g[0] if g else None

    volunteers_count = db.query(ProjectMember).filter(ProjectMember.project_id == p.id).count()
    return {
        "id": p.id,
        "title": p.title,
        "description": p.description,
        "objectives": p.objectives,
        "category": p.category,
        "location": p.location,
        "department": p.department,
        "status": p.status,
        "current_irl": p.current_irl,
        "visibility": p.visibility,
        "requires_approval": p.requires_approval,
        "progress_pct": p.progress_pct,
        "cover_image_url": p.cover_image_url,
        "required_volunteers": p.required_volunteers,
        "required_skills": p.required_skills or [],
        "owner_user_id": p.owner_user_id,
        "owner_name": owner_name,
        "owner_group_id": p.owner_group_id,
        "owner_group_name": group_name,
        "volunteers_count": volunteers_count,
        "start_date": p.start_date.isoformat() if p.start_date else None,
        "target_completion_date": p.target_completion_date.isoformat() if p.target_completion_date else None,
        "completed_at": p.completed_at.isoformat() if p.completed_at else None,
        "created_at": p.created_at.isoformat() if p.created_at else None,
    }


@router.get("/discover")
def discover_community_projects(
    category: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None),
    search: Optional[str] = Query(None, max_length=120),
    open_for_volunteers: bool = Query(False),
    scope: str = Query("discover"),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> list[dict[str, Any]]:
    q = db.query(Project)
    normalized_scope = (scope or "discover").strip().lower()

    if normalized_scope == "mine":
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")
        q = q.filter(Project.owner_user_id == current_user.id)
    elif normalized_scope == "joined":
        if not current_user:
            raise HTTPException(status_code=401, detail="Authentication required")
        q = q.join(ProjectMember, ProjectMember.project_id == Project.id).filter(
            ProjectMember.user_id == current_user.id
        )
    elif not (current_user and current_user.role == "admin"):
        if current_user:
            member_proj_ids = [
                pm.project_id
                for pm in db.query(ProjectMember.project_id)
                .filter(ProjectMember.user_id == current_user.id)
                .all()
            ]
            if member_proj_ids:
                q = q.filter(
                    or_(
                        func.lower(Project.visibility) == "public",
                        Project.owner_user_id == current_user.id,
                        Project.id.in_(member_proj_ids),
                    )
                )
            else:
                q = q.filter(
                    or_(
                        func.lower(Project.visibility) == "public",
                        Project.owner_user_id == current_user.id,
                    )
                )
        else:
            q = q.filter(func.lower(Project.visibility) == "public")

    if category:
        q = q.filter(Project.category == category.strip())
    if location and location.strip():
        q = q.filter(Project.location.ilike(f"%{location.strip()}%"))
    if status_filter:
        q = q.filter(Project.status == status_filter.strip())
    if open_for_volunteers:
        q = q.filter(Project.status.in_(["open_for_volunteers", "in_progress", "planning", "active"]))
    if search and search.strip():
        pat = f"%{search.strip()}%"
        q = q.filter(or_(Project.title.ilike(pat), Project.description.ilike(pat)))

    projects = (
        q.order_by(desc(Project.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return [_serialize_project(p, db) for p in projects]


@router.post("/community", status_code=status.HTTP_201_CREATED)
def create_community_project(
    payload: CommunityProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    if payload.owner_group_id is not None:
        group = db.query(Group).filter(Group.id == payload.owner_group_id).first()
        if not group:
            raise HTTPException(status_code=404, detail="Owner group not found")
        gm = (
            db.query(GroupMembership)
            .filter(
                GroupMembership.group_id == payload.owner_group_id,
                GroupMembership.user_id == current_user.id,
                GroupMembership.status == "active",
            )
            .first()
        )
        if current_user.role != "admin" and (not gm or gm.role not in {"owner", "admin", "project_lead"}):
            raise HTTPException(
                status_code=403,
                detail="Only group owners, admins, or project leads can start group-owned projects.",
            )

    project = Project(
        title=payload.title.strip(),
        description=payload.description,
        objectives=payload.objectives,
        category=payload.category,
        location=payload.location,
        visibility=payload.visibility,
        requires_approval=payload.requires_approval,
        required_volunteers=payload.required_volunteers,
        required_skills=payload.required_skills,
        cover_image_url=payload.cover_image_url,
        owner_user_id=current_user.id,
        owner_group_id=payload.owner_group_id,
        target_completion_date=payload.target_completion_date,
        status="open_for_volunteers",
        current_irl="IRL_1",
        progress_pct=0,
    )
    db.add(project)
    db.flush()

    db.add(
        ProjectMember(
            project_id=project.id,
            user_id=current_user.id,
            role="owner",
            assigned_responsibility="Project Creator & Owner",
        )
    )

    for fb_id in set(payload.issue_ids):
        if db.query(Feedback.id).filter(Feedback.id == fb_id).first():
            db.add(ProjectIssueLink(project_id=project.id, feedback_id=fb_id, linked_by_id=current_user.id))

    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="COMMUNITY_PROJECT_CREATED",
        resource_type="Project",
        resource_id=project.id,
        after_state={
            "title": project.title,
            "owner_user_id": project.owner_user_id,
            "owner_group_id": project.owner_group_id,
        },
    )
    db.commit()
    db.refresh(project)
    return _serialize_project(project, db)


@router.get("/{project_id}/workspace")
def get_project_workspace(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    is_manager = bool(current_user and _is_project_manager(db, project, current_user))
    is_owner = bool(current_user and _is_project_owner(db, project, current_user))
    my_member = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == current_user.id)
        .first()
        if current_user
        else None
    )
    my_app = (
        db.query(VolunteerApplication)
        .filter(VolunteerApplication.project_id == project.id, VolunteerApplication.user_id == current_user.id)
        .first()
        if current_user
        else None
    )

    if project.visibility == "private" and not (is_manager or my_member):
        raise HTTPException(status_code=403, detail="This project is private.")

    linked_issues_q = (
        db.query(Feedback)
        .join(ProjectIssueLink, ProjectIssueLink.feedback_id == Feedback.id)
        .filter(ProjectIssueLink.project_id == project.id)
    )
    if not is_manager:
        linked_issues_q = linked_issues_q.filter(Feedback.is_public.is_(True))
    linked_issues = linked_issues_q.all()
    members = (
        db.query(ProjectMember, User.name)
        .join(User, User.id == ProjectMember.user_id)
        .filter(ProjectMember.project_id == project.id)
        .all()
    )
    applications = (
        db.query(VolunteerApplication, User.name)
        .join(User, User.id == VolunteerApplication.user_id)
        .filter(VolunteerApplication.project_id == project.id)
        .order_by(desc(VolunteerApplication.created_at))
        .all()
        if is_manager
        else []
    )
    tasks = (
        db.query(ProjectTask)
        .filter(ProjectTask.project_id == project.id)
        .order_by(ProjectTask.id.asc())
        .all()
    )
    updates = (
        db.query(ProjectUpdate, User.name)
        .join(User, User.id == ProjectUpdate.author_id)
        .filter(ProjectUpdate.project_id == project.id)
        .order_by(desc(ProjectUpdate.created_at))
        .all()
    )
    requirements = db.query(ResourceRequirement).filter(ResourceRequirement.project_id == project.id).all()
    contributions = (
        db.query(ResourceContribution, User.name)
        .join(User, User.id == ResourceContribution.contributor_user_id)
        .filter(ResourceContribution.project_id == project.id)
        .order_by(desc(ResourceContribution.created_at))
        .all()
    )
    pledged_by_req: dict[int, int] = {}
    for c, _ in contributions:
        if c.status == "pledged":
            pledged_by_req[c.requirement_id] = pledged_by_req.get(c.requirement_id, 0) + c.quantity
    group_collabs = (
        db.query(GroupProjectCollaboration, Group.name)
        .join(Group, Group.id == GroupProjectCollaboration.group_id)
        .filter(GroupProjectCollaboration.project_id == project.id)
        .all()
    )
    respondable_group_ids: set[int] = set()
    if current_user:
        if current_user.role == "admin":
            respondable_group_ids = {gc.group_id for gc, _ in group_collabs}
        else:
            respondable_group_ids = {
                gm.group_id
                for gm in db.query(GroupMembership)
                .filter(
                    GroupMembership.user_id == current_user.id,
                    GroupMembership.status == "active",
                    GroupMembership.role.in_(["owner", "admin", "project_lead"]),
                )
                .all()
            }
    milestones = db.query(ProjectMilestone).filter(ProjectMilestone.project_id == project.id).all()
    impacts = db.query(ImpactAssessment).filter(ImpactAssessment.project_id == project.id).all()

    return {
        "project": _serialize_project(project, db),
        "permissions": {"is_manager": is_manager, "is_owner": is_owner},
        "my_membership": (
            {"role": my_member.role, "assigned_responsibility": my_member.assigned_responsibility}
            if my_member
            else None
        ),
        "my_application": (
            {"id": my_app.id, "status": my_app.status} if my_app else None
        ),
        "linked_issues": [
            {
                "id": fb.id,
                "title": fb.title,
                "status": fb.status,
                "location": fb.location,
                "severity": fb.severity,
            }
            for fb in linked_issues
        ],
        "members": [
            {
                "id": pm.id,
                "user_id": pm.user_id,
                "user_name": uname,
                "role": pm.role,
                "assigned_responsibility": pm.assigned_responsibility,
            }
            for pm, uname in members
        ],
        "volunteer_applications": [
            {
                "id": va.id,
                "user_id": va.user_id,
                "user_name": uname,
                "message": va.message,
                "skills_offered": va.skills_offered or [],
                "availability": va.availability,
                "status": va.status,
                "created_at": va.created_at.isoformat() if va.created_at else None,
            }
            for va, uname in applications
        ],
        "tasks": [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description,
                "status": t.status,
                "assigned_to_user_id": t.assigned_to_user_id,
            }
            for t in tasks
        ],
        "updates": [
            {
                "id": u.id,
                "title": u.title,
                "body": u.body,
                "author_name": uname,
                "before_image_url": u.before_image_url,
                "after_image_url": u.after_image_url,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u, uname in updates
        ],
        "resources": [
            {
                "id": r.id,
                "resource_type": r.resource_type,
                "name": r.name,
                "quantity_needed": r.quantity_needed,
                "quantity_pledged": pledged_by_req.get(r.id, 0),
                "quantity_fulfilled": r.quantity_fulfilled,
                "remaining": max(0, r.quantity_needed - r.quantity_fulfilled),
                "unit": r.unit,
                "notes": r.notes,
            }
            for r in requirements
        ],
        "resource_contributions": [
            {
                "id": c.id,
                "requirement_id": c.requirement_id,
                "contributor_name": uname,
                "quantity": c.quantity,
                "status": c.status,
                "notes": c.notes,
            }
            for c, uname in contributions
        ],
        "group_collaborations": [
            {
                "id": gc.id,
                "group_id": gc.group_id,
                "group_name": gname,
                "role_description": gc.role_description,
                "status": gc.status,
                "can_respond": gc.status == "pending" and gc.group_id in respondable_group_ids,
            }
            for gc, gname in group_collabs
        ],
        "milestones": [
            {"id": m.id, "title": m.title, "target_irl": m.target_irl, "status": m.status}
            for m in milestones
        ],
        "impact_assessments": [
            {
                "id": ia.id,
                "total_impact_score": ia.total_impact_score,
                "status": ia.status,
                "measurement_stage": ia.measurement_stage,
                "methodology_notes": ia.methodology_notes,
                "reduction_percentage": ia.reduction_percentage,
            }
            for ia in impacts
        ],
    }


@router.patch("/{project_id}/community")
def update_community_project(
    project_id: int,
    payload: CommunityProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project owners or leads can update this project.")

    updates = payload.model_dump(exclude_unset=True)
    transfer_group_id = updates.pop("transfer_to_group_id", None)
    if transfer_group_id is not None:
        if not _is_project_owner(db, project, current_user):
            raise HTTPException(status_code=403, detail="Only the project owner can transfer ownership.")
        target_group = db.query(Group).filter(Group.id == transfer_group_id).first()
        if not target_group:
            raise HTTPException(status_code=404, detail="Target group not found")
        prev_group = project.owner_group_id
        project.owner_group_id = transfer_group_id
        record_audit_event(
            db,
            actor_id=current_user.id,
            actor_role=current_user.role,
            action="PROJECT_OWNERSHIP_TRANSFERRED",
            resource_type="Project",
            resource_id=project.id,
            before_state={"owner_group_id": prev_group},
            after_state={"owner_group_id": transfer_group_id},
        )

    for k, v in updates.items():
        setattr(project, k, v)
    if payload.status == "completed" and project.completed_at is None:
        project.completed_at = datetime.now(timezone.utc)
        project.progress_pct = 100

    db.commit()
    db.refresh(project)
    return _serialize_project(project, db)


@router.post("/{project_id}/issues/{feedback_id}", status_code=201)
def link_issue_to_project(
    project_id: int,
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project managers can link issues.")
    if not db.query(Feedback.id).filter(Feedback.id == feedback_id).first():
        raise HTTPException(status_code=404, detail="Issue not found")
    existing = (
        db.query(ProjectIssueLink)
        .filter(ProjectIssueLink.project_id == project_id, ProjectIssueLink.feedback_id == feedback_id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Issue already linked to this project.")
    db.add(ProjectIssueLink(project_id=project_id, feedback_id=feedback_id, linked_by_id=current_user.id))
    db.commit()
    return {"linked": True}


@router.post("/{project_id}/volunteer")
def apply_to_volunteer(
    project_id: int,
    payload: VolunteerApplyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id, ProjectMember.user_id == current_user.id
    ).first():
        raise HTTPException(status_code=409, detail="You are already a member of this project.")

    existing = (
        db.query(VolunteerApplication)
        .filter(VolunteerApplication.project_id == project_id, VolunteerApplication.user_id == current_user.id)
        .first()
    )
    if existing and existing.status == "pending":
        raise HTTPException(status_code=409, detail="You already have a pending volunteer application.")

    app_status = "accepted" if not project.requires_approval else "pending"
    if existing:
        existing.message = payload.message
        existing.skills_offered = payload.skills_offered
        existing.availability = payload.availability
        existing.status = app_status
        app = existing
    else:
        app = VolunteerApplication(
            project_id=project_id,
            user_id=current_user.id,
            message=payload.message,
            skills_offered=payload.skills_offered,
            availability=payload.availability,
            status=app_status,
        )
        db.add(app)

    if app_status == "accepted":
        db.add(
            ProjectMember(
                project_id=project_id,
                user_id=current_user.id,
                role="volunteer",
                assigned_responsibility="Community Volunteer",
            )
        )
    elif project.owner_user_id:
        _notify(
            db,
            project.owner_user_id,
            "volunteer_application",
            "New volunteer application",
            f"{current_user.name} applied to volunteer on '{project.title}'.",
            "Project",
            project.id,
        )

    db.commit()
    db.refresh(app)
    return {"id": app.id, "status": app.status}


@router.post("/{project_id}/volunteer/withdraw")
def withdraw_volunteer_application(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    app = (
        db.query(VolunteerApplication)
        .filter(VolunteerApplication.project_id == project_id, VolunteerApplication.user_id == current_user.id)
        .first()
    )
    if not app or app.status != "pending":
        raise HTTPException(status_code=404, detail="Pending volunteer application not found")
    app.status = "withdrawn"
    db.commit()
    return {"status": app.status}


@router.post("/{project_id}/volunteer/{app_id}/review")
def review_volunteer_application(
    project_id: int,
    app_id: int,
    payload: VolunteerReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project managers can review volunteer applications.")

    app = (
        db.query(VolunteerApplication)
        .filter(VolunteerApplication.id == app_id, VolunteerApplication.project_id == project_id)
        .first()
    )
    if not app or app.status != "pending":
        raise HTTPException(status_code=404, detail="Pending volunteer application not found")

    app.status = "accepted" if payload.decision == "accept" else "rejected"
    app.reviewed_by_id = current_user.id
    app.review_notes = payload.review_notes
    app.reviewed_at = datetime.now(timezone.utc)

    if payload.decision == "accept":
        if not db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id, ProjectMember.user_id == app.user_id
        ).first():
            db.add(
                ProjectMember(
                    project_id=project_id,
                    user_id=app.user_id,
                    role="volunteer",
                    assigned_responsibility=payload.assigned_responsibility or "Community Volunteer",
                )
            )

    _notify(
        db,
        app.user_id,
        "volunteer_review",
        f"Volunteer application {app.status}",
        f"Your volunteer application for '{project.title}' was {app.status}.",
        "Project",
        project.id,
    )
    db.commit()
    return {"status": app.status}


@router.post("/{project_id}/tasks", status_code=201)
def create_project_task(
    project_id: int,
    payload: ProjectTaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project managers can create tasks.")

    task = ProjectTask(
        project_id=project_id,
        title=payload.title.strip(),
        description=payload.description,
        assigned_to_user_id=payload.assigned_to_user_id,
        due_date=payload.due_date,
        created_by_id=current_user.id,
        status="todo",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"id": task.id, "title": task.title, "status": task.status}


@router.patch("/tasks/{task_id}")
def update_project_task(
    task_id: int,
    payload: ProjectTaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    task = db.query(ProjectTask).filter(ProjectTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    project = db.query(Project).filter(Project.id == task.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    is_assignee = task.assigned_to_user_id == current_user.id
    if not (_is_project_manager(db, project, current_user) or is_assignee):
        raise HTTPException(status_code=403, detail="Insufficient permissions to update this task.")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(task, k, v)
    db.commit()
    return {"id": task.id, "title": task.title, "status": task.status}


@router.post("/{project_id}/updates", status_code=201)
def create_project_update(
    project_id: int,
    payload: ProjectUpdateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project managers can publish updates.")

    upd = ProjectUpdate(
        project_id=project_id,
        author_id=current_user.id,
        title=payload.title.strip(),
        body=payload.body.strip(),
        before_image_url=payload.before_image_url,
        after_image_url=payload.after_image_url,
    )
    db.add(upd)
    for pm in db.query(ProjectMember).filter(ProjectMember.project_id == project_id).all():
        if pm.user_id != current_user.id:
            _notify(
                db,
                pm.user_id,
                "project_update",
                f"Update on {project.title}",
                upd.title,
                "Project",
                project.id,
            )
    db.commit()
    db.refresh(upd)
    return {"id": upd.id, "title": upd.title}


@router.post("/{project_id}/resources", status_code=201)
def add_resource_requirement(
    project_id: int,
    payload: ResourceRequirementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project managers can define resource requirements.")

    req = ResourceRequirement(
        project_id=project_id,
        resource_type=payload.resource_type,
        name=payload.name.strip(),
        quantity_needed=payload.quantity_needed,
        quantity_fulfilled=0,
        unit=payload.unit,
        notes=payload.notes,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return {
        "id": req.id,
        "name": req.name,
        "resource_type": req.resource_type,
        "quantity_needed": req.quantity_needed,
        "quantity_fulfilled": req.quantity_fulfilled,
    }


@router.post("/{project_id}/resources/{req_id}/contribute", status_code=201)
def contribute_resource(
    project_id: int,
    req_id: int,
    payload: ResourceContributionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    req = (
        db.query(ResourceRequirement)
        .filter(ResourceRequirement.id == req_id, ResourceRequirement.project_id == project_id)
        .first()
    )
    if not req:
        raise HTTPException(status_code=404, detail="Resource requirement not found")

    contrib = ResourceContribution(
        requirement_id=req_id,
        project_id=project_id,
        contributor_user_id=current_user.id,
        contributor_group_id=payload.contributor_group_id,
        quantity=payload.quantity,
        notes=payload.notes,
        status="pledged",
    )
    db.add(contrib)
    project = db.query(Project).filter(Project.id == project_id).first()
    if project and project.owner_user_id and project.owner_user_id != current_user.id:
        _notify(
            db,
            project.owner_user_id,
            "resource_pledged",
            "New resource pledge",
            f"{current_user.name} pledged {payload.quantity} x {req.name} for '{project.title}'.",
            "Project",
            project.id,
        )
    db.commit()
    db.refresh(contrib)
    return {"id": contrib.id, "status": contrib.status, "quantity": contrib.quantity}


@router.patch("/resources/contributions/{contrib_id}")
def update_contribution_status(
    contrib_id: int,
    payload: ResourceContributionStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    contrib = db.query(ResourceContribution).filter(ResourceContribution.id == contrib_id).first()
    if not contrib:
        raise HTTPException(status_code=404, detail="Contribution not found")
    project = db.query(Project).filter(Project.id == contrib.project_id).first()
    if not project or not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project managers can confirm or cancel contributions.")

    req = db.query(ResourceRequirement).filter(ResourceRequirement.id == contrib.requirement_id).first()
    was_counted = contrib.status in {"confirmed", "delivered"}
    will_count = payload.status in {"confirmed", "delivered"}

    contrib.status = payload.status
    if req:
        if not was_counted and will_count:
            req.quantity_fulfilled += contrib.quantity
        elif was_counted and not will_count:
            req.quantity_fulfilled = max(0, req.quantity_fulfilled - contrib.quantity)

    if contrib.contributor_user_id != current_user.id:
        _notify(
            db,
            contrib.contributor_user_id,
            "resource_status",
            f"Resource contribution {contrib.status}",
            f"Your contribution for '{project.title}' was marked {contrib.status}.",
            "Project",
            project.id,
        )
    db.commit()
    return {"id": contrib.id, "status": contrib.status}


@router.post("/{project_id}/group-collaborations", status_code=201)
def invite_group_collaboration(
    project_id: int,
    payload: GroupCollaborationRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project managers can invite collaborating groups.")
    group = db.query(Group).filter(Group.id == payload.group_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    if db.query(GroupProjectCollaboration).filter(
        GroupProjectCollaboration.project_id == project_id, GroupProjectCollaboration.group_id == payload.group_id
    ).first():
        raise HTTPException(status_code=409, detail="Collaboration request already exists for this group.")

    gc = GroupProjectCollaboration(
        project_id=project_id,
        group_id=payload.group_id,
        requested_by_id=current_user.id,
        role_description=payload.role_description,
        status="pending",
    )
    db.add(gc)
    _notify(
        db,
        group.creator_id,
        "project_collaboration",
        "Project collaboration invitation",
        f"{group.name} was invited to collaborate on '{project.title}'.",
        "Project",
        project.id,
    )
    db.commit()
    db.refresh(gc)
    return {"id": gc.id, "status": gc.status}


@router.post("/group-collaborations/{collab_id}/respond")
def respond_group_collaboration(
    collab_id: int,
    payload: GroupCollaborationRespond,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    gc = db.query(GroupProjectCollaboration).filter(GroupProjectCollaboration.id == collab_id).first()
    if not gc:
        raise HTTPException(status_code=404, detail="Collaboration request not found")

    gm = (
        db.query(GroupMembership)
        .filter(
            GroupMembership.group_id == gc.group_id,
            GroupMembership.user_id == current_user.id,
            GroupMembership.status == "active",
        )
        .first()
    )
    if current_user.role != "admin" and (not gm or gm.role not in {"owner", "admin", "project_lead"}):
        raise HTTPException(status_code=403, detail="Only group leaders can respond to collaboration requests.")

    gc.status = "accepted" if payload.decision == "accept" else "rejected"
    gc.responded_by_id = current_user.id
    db.commit()
    return {"status": gc.status}


@router.post("/{project_id}/impact-report", status_code=201)
def publish_impact_report(
    project_id: int,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Publish a transparent project completion & impact report using ImpactAssessment."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not _is_project_manager(db, project, current_user):
        raise HTTPException(status_code=403, detail="Only project managers can publish impact reports.")

    beneficiaries = max(0, int(payload.get("beneficiaries") or 0))
    volunteer_hours = max(0, int(payload.get("volunteer_hours") or 0))
    activities = str(payload.get("activities_performed") or "").strip()
    lessons = str(payload.get("lessons_learned") or "").strip()
    evidence = [str(u).strip() for u in (payload.get("evidence_links") or []) if str(u).strip()]
    requested_stage = str(payload.get("measurement_stage") or "SELF_REPORTED").upper()
    if requested_stage not in {"ESTIMATED", "SELF_REPORTED"}:
        requested_stage = "SELF_REPORTED"

    volunteers_count = db.query(ProjectMember).filter(ProjectMember.project_id == project_id).count()
    milestones_done = (
        db.query(ProjectMilestone)
        .filter(ProjectMilestone.project_id == project_id, ProjectMilestone.status == "approved")
        .count()
    )
    pop_score = round(min(100.0, (min(beneficiaries, 500) / 500) * 100), 1)
    hours_score = round(min(100.0, (min(volunteer_hours, 200) / 200) * 100), 1)
    score = round((pop_score + hours_score) / 2, 1)

    notes_parts = [p for p in [activities, f"Lessons learned: {lessons}" if lessons else ""] if p]
    assessment = ImpactAssessment(
        project_id=project_id,
        population_benefited_score=pop_score,
        problem_reduction_score=hours_score,
        citizen_satisfaction_score=0.0,
        sustainability_score=100.0 if milestones_done > 0 else 0.0,
        deployment_success_score=100.0 if payload.get("mark_completed") else float(project.progress_pct),
        total_impact_score=score,
        raw_beneficiaries_count=beneficiaries,
        verified_beneficiaries_count=0,
        factor_breakdown=[
            {"factor": "volunteers", "count": volunteers_count, "volunteer_hours": volunteer_hours},
            {"factor": "completed_milestones", "count": milestones_done},
        ],
        measurement_stage=requested_stage,
        methodology_notes="\n".join(notes_parts) or None,
        evidence_links=evidence,
        status="submitted",
    )
    db.add(assessment)
    if activities:
        project.completion_report = "\n".join(notes_parts)
    if payload.get("mark_completed") and project.completed_at is None:
        project.status = "completed"
        project.progress_pct = 100
        project.completed_at = datetime.now(timezone.utc)

    for pm in db.query(ProjectMember).filter(ProjectMember.project_id == project_id).all():
        if pm.user_id != current_user.id:
            _notify(
                db,
                pm.user_id,
                "project_impact",
                f"Impact report published for {project.title}",
                f"Measurement stage: {requested_stage}.",
                "Project",
                project.id,
            )

    db.commit()
    db.refresh(assessment)
    return {
        "id": assessment.id,
        "total_impact_score": assessment.total_impact_score,
        "measurement_stage": assessment.measurement_stage,
        "status": assessment.status,
    }


@router.get("/{project_id}/comments")
def list_project_comments(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> list[dict[str, Any]]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.visibility == "private":
        if not current_user:
            raise HTTPException(status_code=403, detail="Private project discussion requires membership.")
        is_member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == current_user.id)
            .first()
            is not None
        )
        if not (is_member or _is_project_manager(db, project, current_user)):
            raise HTTPException(status_code=403, detail="Private project discussion requires membership.")

    rows = (
        db.query(ProjectComment, User.name)
        .join(User, User.id == ProjectComment.user_id)
        .filter(ProjectComment.project_id == project_id)
        .order_by(ProjectComment.created_at.asc(), ProjectComment.id.asc())
        .all()
    )
    return [
        {
            "id": c.id,
            "project_id": c.project_id,
            "user_id": c.user_id,
            "author_name": uname,
            "parent_id": c.parent_id,
            "content": c.content,
            "is_flagged": c.is_flagged,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        }
        for c, uname in rows
    ]


@router.post("/{project_id}/comments", status_code=201)
def create_project_comment(
    project_id: int,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if project.visibility == "private":
        is_member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == current_user.id)
            .first()
            is not None
        )
        if not (is_member or _is_project_manager(db, project, current_user)):
            raise HTTPException(status_code=403, detail="Private project discussion requires membership.")

    content = str(payload.get("content") or "").strip()
    if not content:
        raise HTTPException(status_code=422, detail="Comment content is required.")
    parent_id = payload.get("parent_id")
    if parent_id is not None:
        parent = (
            db.query(ProjectComment)
            .filter(ProjectComment.id == int(parent_id), ProjectComment.project_id == project_id)
            .first()
        )
        if not parent:
            raise HTTPException(status_code=404, detail="Parent comment not found")

    comment = ProjectComment(
        project_id=project_id,
        user_id=current_user.id,
        parent_id=int(parent_id) if parent_id is not None else None,
        content=content,
    )
    db.add(comment)
    if project.owner_user_id and project.owner_user_id != current_user.id:
        _notify(
            db,
            project.owner_user_id,
            "project_comment",
            f"New comment on {project.title}",
            f"{current_user.name}: {content[:80]}",
            "Project",
            project.id,
        )
    db.commit()
    db.refresh(comment)
    return {
        "id": comment.id,
        "project_id": comment.project_id,
        "user_id": comment.user_id,
        "author_name": current_user.name,
        "parent_id": comment.parent_id,
        "content": comment.content,
        "is_flagged": comment.is_flagged,
        "created_at": comment.created_at.isoformat() if comment.created_at else None,
    }


@router.patch("/comments/{comment_id}")
def edit_project_comment(
    comment_id: int,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    comment = db.query(ProjectComment).filter(ProjectComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    if comment.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only edit your own comments.")
    content = str(payload.get("content") or "").strip()
    if not content:
        raise HTTPException(status_code=422, detail="Comment content cannot be empty.")
    comment.content = content
    db.commit()
    return {"id": comment.id, "content": comment.content}


@router.delete("/comments/{comment_id}")
def delete_project_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    comment = db.query(ProjectComment).filter(ProjectComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    project = db.query(Project).filter(Project.id == comment.project_id).first()
    if comment.user_id != current_user.id and not (project and _is_project_manager(db, project, current_user)):
        raise HTTPException(status_code=403, detail="Not authorized to delete this comment.")
    db.delete(comment)
    db.commit()
    return {"deleted": True}


@router.post("/comments/{comment_id}/report")
def report_project_comment(
    comment_id: int,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    comment = db.query(ProjectComment).filter(ProjectComment.id == comment_id).first()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")
    reason = str(payload.get("reason") or "Reported as inappropriate").strip()[:500]
    comment.is_flagged = True
    comment.flag_reason = reason
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="PROJECT_COMMENT_REPORTED",
        resource_type="ProjectComment",
        resource_id=comment.id,
        reason=reason,
    )
    db.commit()
    return {"reported": True}
