from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_user
from app.database.session import get_db
from app.models.community import (
    FeedbackFollow,
    Group,
    GroupMembership,
    ProjectIssueLink,
    ProjectMember,
    ProjectUpdate,
    ResourceContribution,
    ResourceRequirement,
    VolunteerApplication,
)
from app.models.models import Feedback, FeedbackVote, Project, User
from app.schemas.community import CommunityProfileUpdate

router = APIRouter(tags=["Community Profile & Home Feed"])


@router.post("/feedback/{feedback_id}/follow", status_code=201)
def follow_issue(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    if not db.query(Feedback.id).filter(Feedback.id == feedback_id).first():
        raise HTTPException(status_code=404, detail="Issue not found")
    existing = (
        db.query(FeedbackFollow)
        .filter(FeedbackFollow.feedback_id == feedback_id, FeedbackFollow.user_id == current_user.id)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Already following this issue.")
    db.add(FeedbackFollow(feedback_id=feedback_id, user_id=current_user.id))
    db.commit()
    return {"following": True}


@router.delete("/feedback/{feedback_id}/follow")
def unfollow_issue(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, bool]:
    follow = (
        db.query(FeedbackFollow)
        .filter(FeedbackFollow.feedback_id == feedback_id, FeedbackFollow.user_id == current_user.id)
        .first()
    )
    if not follow:
        raise HTTPException(status_code=404, detail="Not following this issue.")
    db.delete(follow)
    db.commit()
    return {"following": False}


@router.get("/feedback/{feedback_id}/community")
def get_issue_community_context(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_user),
) -> dict[str, Any]:
    if not db.query(Feedback.id).filter(Feedback.id == feedback_id).first():
        raise HTTPException(status_code=404, detail="Issue not found")

    followers_count = (
        db.query(FeedbackFollow).filter(FeedbackFollow.feedback_id == feedback_id).count()
    )
    is_following = bool(
        current_user
        and db.query(FeedbackFollow)
        .filter(
            FeedbackFollow.feedback_id == feedback_id,
            FeedbackFollow.user_id == current_user.id,
        )
        .first()
    )
    related_projects = (
        db.query(Project)
        .join(ProjectIssueLink, ProjectIssueLink.project_id == Project.id)
        .filter(ProjectIssueLink.feedback_id == feedback_id, Project.visibility == "public")
        .order_by(desc(Project.created_at))
        .all()
    )

    return {
        "is_following": is_following,
        "followers_count": followers_count,
        "related_projects": [
            {
                "id": p.id,
                "title": p.title,
                "status": p.status,
                "progress_pct": p.progress_pct,
                "location": p.location,
            }
            for p in related_projects
        ],
    }


@router.get("/profile/community")
def get_my_community_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    groups = (
        db.query(Group, GroupMembership.role)
        .join(GroupMembership, GroupMembership.group_id == Group.id)
        .filter(GroupMembership.user_id == current_user.id, GroupMembership.status == "active")
        .all()
    )
    created_projects = (
        db.query(Project)
        .filter(Project.owner_user_id == current_user.id)
        .order_by(desc(Project.created_at))
        .all()
    )
    participated_projects = (
        db.query(Project, ProjectMember.role, ProjectMember.assigned_responsibility)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(ProjectMember.user_id == current_user.id)
        .all()
    )
    applications = (
        db.query(VolunteerApplication, Project.title)
        .join(Project, Project.id == VolunteerApplication.project_id)
        .filter(VolunteerApplication.user_id == current_user.id)
        .order_by(desc(VolunteerApplication.created_at))
        .all()
    )
    contributions = (
        db.query(ResourceContribution, ResourceRequirement.name, Project.title)
        .join(ResourceRequirement, ResourceRequirement.id == ResourceContribution.requirement_id)
        .join(Project, Project.id == ResourceContribution.project_id)
        .filter(ResourceContribution.contributor_user_id == current_user.id)
        .order_by(desc(ResourceContribution.created_at))
        .all()
    )

    return {
        "profile": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "role": current_user.role,
            "bio": current_user.bio,
            "location": current_user.location,
            "skills": current_user.skills or [],
            "interests": current_user.interests or [],
            "availability": current_user.availability,
        },
        "groups_joined": [
            {
                "id": g.id,
                "name": g.name,
                "category": g.category,
                "location": g.location,
                "verification_status": g.verification_status,
                "my_role": role,
            }
            for g, role in groups
        ],
        "projects_created": [
            {"id": p.id, "title": p.title, "status": p.status, "progress_pct": p.progress_pct}
            for p in created_projects
        ],
        "projects_participated": [
            {
                "id": p.id,
                "title": p.title,
                "status": p.status,
                "my_role": role,
                "assigned_responsibility": resp,
            }
            for p, role, resp in participated_projects
        ],
        "volunteer_applications": [
            {"id": a.id, "project_id": a.project_id, "project_title": ptitle, "status": a.status}
            for a, ptitle in applications
        ],
        "resource_contributions": [
            {
                "id": c.id,
                "resource_name": rname,
                "project_id": c.project_id,
                "project_title": ptitle,
                "quantity": c.quantity,
                "status": c.status,
            }
            for c, rname, ptitle in contributions
        ],
    }


@router.patch("/profile/community")
def update_my_community_profile(
    payload: CommunityProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(current_user, field, value)
    db.commit()
    db.refresh(current_user)
    return {
        "bio": current_user.bio,
        "location": current_user.location,
        "skills": current_user.skills or [],
        "interests": current_user.interests or [],
        "availability": current_user.availability,
    }


@router.get("/community/home")
def get_community_home(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    recent_issues = (
        db.query(Feedback)
        .filter(Feedback.is_public.is_(True) | (Feedback.user_id == current_user.id))
        .order_by(desc(Feedback.created_at))
        .limit(8)
        .all()
    )
    user_loc = (current_user.location or "").strip().lower()
    if user_loc:
        nearby_sorted = sorted(
            recent_issues,
            key=lambda fb: (0 if user_loc in (fb.location or "").lower() else 1),
        )[:4]
    else:
        nearby_sorted = recent_issues[:4]

    public_groups = (
        db.query(Group)
        .filter(Group.visibility == "public")
        .order_by(desc(Group.member_count), desc(Group.created_at))
        .limit(20)
        .all()
    )
    user_interests = {i.lower() for i in (current_user.interests or []) if isinstance(i, str)}
    user_skills = {s.lower() for s in (current_user.skills or []) if isinstance(s, str)}

    scored_groups: list[tuple[int, Group, str]] = []
    for g in public_groups:
        score = 0
        reasons: list[str] = []
        if user_loc and g.location and user_loc in g.location.lower():
            score += 3
            reasons.append(f"Near {g.location}")
        cat_label = g.category.replace("_", " ").lower()
        desc_text = f"{g.name} {g.description or ''} {cat_label}".lower()
        if any(term in desc_text for term in user_interests | user_skills):
            score += 2
            reasons.append("Matches your interests or skills")
        if not reasons:
            reasons.append("Active public community")
        scored_groups.append((score, g, " · ".join(reasons)))

    scored_groups.sort(key=lambda x: (-x[0], -x[1].member_count))
    recommended_groups = scored_groups[:4]

    active_projects = (
        db.query(Project)
        .filter(
            Project.visibility == "public",
            Project.status.in_(["open_for_volunteers", "in_progress", "planning", "active"]),
        )
        .order_by(desc(Project.created_at))
        .limit(4)
        .all()
    )

    resource_needs = (
        db.query(ResourceRequirement, Project.title)
        .join(Project, Project.id == ResourceRequirement.project_id)
        .filter(
            Project.visibility == "public",
            ResourceRequirement.quantity_fulfilled < ResourceRequirement.quantity_needed,
        )
        .order_by(desc(ResourceRequirement.created_at))
        .limit(4)
        .all()
    )

    recent_updates = (
        db.query(ProjectUpdate, Project.title, User.name)
        .join(Project, Project.id == ProjectUpdate.project_id)
        .join(User, User.id == ProjectUpdate.author_id)
        .filter(Project.visibility == "public")
        .order_by(desc(ProjectUpdate.created_at))
        .limit(4)
        .all()
    )

    my_groups = (
        db.query(Group, GroupMembership.role)
        .join(GroupMembership, GroupMembership.group_id == Group.id)
        .filter(GroupMembership.user_id == current_user.id, GroupMembership.status == "active")
        .order_by(desc(Group.member_count))
        .limit(6)
        .all()
    )

    my_projects = (
        db.query(Project, ProjectMember.role)
        .join(ProjectMember, ProjectMember.project_id == Project.id)
        .filter(ProjectMember.user_id == current_user.id)
        .order_by(desc(Project.created_at))
        .limit(4)
        .all()
    )
    issues_reported_count = (
        db.query(func.count(func.distinct(Feedback.id)))
        .filter(Feedback.user_id == current_user.id)
        .scalar()
        or 0
    )
    issues_supported_count = (
        db.query(func.count(func.distinct(FeedbackVote.feedback_id)))
        .filter(FeedbackVote.user_id == current_user.id, FeedbackVote.vote == "upvote")
        .scalar()
        or 0
    )
    projects_joined_count = (
        db.query(func.count(func.distinct(ProjectMember.project_id)))
        .filter(ProjectMember.user_id == current_user.id)
        .scalar()
        or 0
    )
    communities_joined_count = (
        db.query(func.count(func.distinct(GroupMembership.group_id)))
        .filter(GroupMembership.user_id == current_user.id, GroupMembership.status == "active")
        .scalar()
        or 0
    )
    contributions_count = (
        db.query(func.count(func.distinct(ResourceContribution.id)))
        .filter(ResourceContribution.contributor_user_id == current_user.id)
        .scalar()
        or 0
    )
    confirmed_contributions_count = (
        db.query(func.count(func.distinct(ResourceContribution.id)))
        .filter(
            ResourceContribution.contributor_user_id == current_user.id,
            ResourceContribution.status == "confirmed",
        )
        .scalar()
        or 0
    )
    volunteer_apps_count = (
        db.query(func.count(func.distinct(VolunteerApplication.id)))
        .filter(VolunteerApplication.user_id == current_user.id)
        .scalar()
        or 0
    )

    ai_suggestions: list[dict[str, Any]] = []
    for p in active_projects:
        req_skills = {s.lower() for s in (p.required_skills or []) if isinstance(s, str)}
        overlap = sorted(user_skills & req_skills)
        reason = (
            f"Matches your skills: {', '.join(overlap)}"
            if overlap
            else "Open for community volunteers"
        )
        ai_suggestions.append(
            {
                "kind": "project_match_suggestion",
                "is_ai_suggestion": True,
                "project_id": p.id,
                "title": p.title,
                "reason": reason,
            }
        )

    return {
        "recent_issues": [
            {
                "id": fb.id,
                "title": fb.title,
                "location": fb.location,
                "status": fb.status,
                "severity": fb.severity,
                "created_at": fb.created_at.isoformat() if fb.created_at else None,
            }
            for fb in nearby_sorted
        ],
        "recommended_groups": [
            {
                "id": g.id,
                "name": g.name,
                "category": g.category,
                "location": g.location,
                "member_count": g.member_count,
                "verification_status": g.verification_status,
                "match_reason": reason,
            }
            for _, g, reason in recommended_groups
        ],
        "active_projects": [
            {
                "id": p.id,
                "title": p.title,
                "location": p.location,
                "category": p.category,
                "status": p.status,
                "progress_pct": p.progress_pct,
                "required_volunteers": p.required_volunteers,
            }
            for p in active_projects
        ],
        "volunteer_opportunities": [
            {
                "id": p.id,
                "title": p.title,
                "location": p.location,
                "category": p.category,
                "required_volunteers": p.required_volunteers,
                "required_skills": p.required_skills or [],
                "status": p.status,
            }
            for p in active_projects
        ],
        "projects_needing_resources": [
            {
                "requirement_id": r.id,
                "project_id": r.project_id,
                "project_title": ptitle,
                "resource_name": r.name,
                "resource_type": r.resource_type,
                "remaining": max(0, r.quantity_needed - r.quantity_fulfilled),
                "unit": r.unit,
            }
            for r, ptitle in resource_needs
        ],
        "recent_activity": [
            {
                "id": u.id,
                "project_id": u.project_id,
                "project_title": ptitle,
                "title": u.title,
                "author_name": aname,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
            for u, ptitle, aname in recent_updates
        ],
        "my_communities": [
            {
                "id": g.id,
                "name": g.name,
                "category": g.category,
                "member_count": g.member_count,
                "my_role": role,
            }
            for g, role in my_groups
        ],
        "my_contributions": {
            "issues_reported": issues_reported_count,
            "issues_supported": issues_supported_count,
            "projects_joined": projects_joined_count,
            "communities_joined": communities_joined_count,
            "volunteer_applications": volunteer_apps_count,
            "resource_contributions": contributions_count,
            "confirmed_resource_contributions": confirmed_contributions_count,
            "recent_projects": [
                {"id": p.id, "title": p.title, "status": p.status, "my_role": role}
                for p, role in my_projects
            ],
        },
        "ai_recommendations": ai_suggestions,
    }

