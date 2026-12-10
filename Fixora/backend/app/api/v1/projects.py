from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.api.deps import OFFICER_ROLES, get_current_user, require_officer_or_admin
from app.database.session import get_db
from app.models.community import GroupMembership, ProjectMember
from app.models.models import (
    Collaboration,
    Deployment,
    ImpactAssessment,
    Pilot,
    Project,
    ProjectMilestone,
    User,
)
from app.schemas.civic import (
    CollaborationCreate,
    DeploymentCreate,
    IRLAdvanceRequest,
    ImpactCreate,
    ImpactVerifyRequest,
    MilestoneCreate,
    MilestoneOut,
    MilestoneReview,
    PilotCreate,
    ProjectCreate,
    ProjectOut,
    ProjectUpdate,
)
from app.services.audit_service import record_audit_event
from app.services.lifecycle_service import (
    IRL_DEFINITIONS,
    advance_project_irl,
    calculate_impact,
)

router = APIRouter(prefix="/projects", tags=["Projects, IRL, Pilots & Impact"])


@router.get("/irl-definitions")
def get_irl_definitions() -> dict[str, object]:
    return {"definitions": IRL_DEFINITIONS}


@router.get("", response_model=list[ProjectOut])
def list_projects(
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ProjectOut]:
    q = db.query(Project)
    if current_user.role != "admin":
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
    if status_filter:
        q = q.filter(Project.status == status_filter)
    return [ProjectOut.model_validate(p) for p in q.order_by(desc(Project.created_at)).all()]


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProjectOut:
    project = Project(**payload.model_dump(), status="active", current_irl="IRL_1")
    db.add(project)
    db.flush()
    record_audit_event(
        db,
        actor_id=current_user.id,
        actor_role=current_user.role,
        action="PROJECT_CREATED",
        resource_type="Project",
        resource_id=project.id,
        after_state={"title": project.title, "current_irl": project.current_irl},
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project_workspace(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> ProjectOut:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    if payload.status == "completed" and project.completed_at is None:
        project.completed_at = datetime.now(timezone.utc)
    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="PROJECT_WORKSPACE_UPDATED",
        resource_type="Project",
        resource_id=project.id,
        after_state=payload.model_dump(exclude_unset=True),
    )
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


@router.get("/{project_id}")
def get_project_detail(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    project = (
        db.query(Project)
        .options(
            joinedload(Project.milestones),
            joinedload(Project.irl_transitions),
            joinedload(Project.collaborations),
            joinedload(Project.pilots),
            joinedload(Project.deployments),
            joinedload(Project.impact_assessments),
        )
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if (project.visibility or "public").lower() == "private" and current_user.role != "admin":
        is_member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == current_user.id)
            .first()
            is not None
        )
        is_group_leader = False
        if project.owner_group_id is not None:
            is_group_leader = (
                db.query(GroupMembership)
                .filter(
                    GroupMembership.group_id == project.owner_group_id,
                    GroupMembership.user_id == current_user.id,
                    GroupMembership.status == "active",
                    GroupMembership.role.in_(["owner", "admin", "project_lead"]),
                )
                .first()
                is not None
            )
        if project.owner_user_id != current_user.id and not is_member and not is_group_leader:
            raise HTTPException(status_code=403, detail="This project is private.")
    return {
        "project": ProjectOut.model_validate(project),
        "irl_definitions": IRL_DEFINITIONS,
        "milestones": [MilestoneOut.model_validate(m) for m in project.milestones],
        "irl_transitions": [
            {
                "id": t.id,
                "from_irl": t.from_irl,
                "to_irl": t.to_irl,
                "reason": t.reason,
                "evidence_summary": t.evidence_summary,
                "created_at": t.created_at,
            }
            for t in project.irl_transitions
        ],
        "collaborations": [
            {
                "id": c.id,
                "industry_org_id": c.industry_org_id,
                "collaboration_type": c.collaboration_type,
                "description": c.description,
                "resource_commitment": c.resource_commitment,
                "status": c.status,
            }
            for c in project.collaborations
        ],
        "pilots": [
            {
                "id": p.id,
                "target_community": p.target_community,
                "location": p.location,
                "district": p.district,
                "objectives": p.objectives,
                "status": p.status,
                "review_status": p.review_status,
            }
            for p in project.pilots
        ],
        "deployments": [
            {
                "id": d.id,
                "location": d.location,
                "district": d.district,
                "operational_status": d.operational_status,
                "estimated_beneficiaries": d.estimated_beneficiaries,
                "verified_beneficiaries": d.verified_beneficiaries,
                "status": d.status,
                "lessons_learned": d.lessons_learned,
            }
            for d in project.deployments
        ],
        "impact_assessments": [
            {
                "id": ia.id,
                "total_impact_score": ia.total_impact_score,
                "population_benefited_score": ia.population_benefited_score,
                "problem_reduction_score": ia.problem_reduction_score,
                "citizen_satisfaction_score": ia.citizen_satisfaction_score,
                "sustainability_score": ia.sustainability_score,
                "deployment_success_score": ia.deployment_success_score,
                "reduction_percentage": ia.reduction_percentage,
                "raw_beneficiaries_count": ia.raw_beneficiaries_count,
                "verified_beneficiaries_count": ia.verified_beneficiaries_count,
                "factor_breakdown": ia.factor_breakdown,
                "measurement_stage": ia.measurement_stage,
                "methodology_notes": ia.methodology_notes,
                "evidence_links": ia.evidence_links,
                "status": ia.status,
                "verification_notes": ia.verification_notes,
            }
            for ia in project.impact_assessments
        ],
    }


@router.post("/{project_id}/milestones", response_model=MilestoneOut, status_code=status.HTTP_201_CREATED)
def add_milestone(
    project_id: int,
    payload: MilestoneCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MilestoneOut:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if (project.visibility or "public").lower() == "private" and current_user.role != "admin":
        is_member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == current_user.id)
            .first()
            is not None
        )
        is_group_leader = False
        if project.owner_group_id is not None:
            is_group_leader = (
                db.query(GroupMembership)
                .filter(
                    GroupMembership.group_id == project.owner_group_id,
                    GroupMembership.user_id == current_user.id,
                    GroupMembership.status == "active",
                    GroupMembership.role.in_(["owner", "admin", "project_lead"]),
                )
                .first()
                is not None
            )
        if project.owner_user_id != current_user.id and not is_member and not is_group_leader:
            raise HTTPException(status_code=403, detail="This project is private.")
    ms = ProjectMilestone(project_id=project.id, **payload.model_dump())
    db.add(ms)
    db.commit()
    db.refresh(ms)
    return MilestoneOut.model_validate(ms)


@router.patch("/milestones/{milestone_id}", response_model=MilestoneOut)
def update_milestone(
    milestone_id: int,
    payload: MilestoneReview,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MilestoneOut:
    ms = db.query(ProjectMilestone).filter(ProjectMilestone.id == milestone_id).first()
    if not ms:
        raise HTTPException(status_code=404, detail="Milestone not found")
    if payload.status in ("approved", "rejected") and current_user.role not in OFFICER_ROLES:
        raise HTTPException(status_code=403, detail="Admin privileges required to approve or reject milestones")
    ms.status = payload.status
    if payload.notes is not None:
        ms.notes = payload.notes
    if payload.deliverable_url is not None:
        ms.deliverable_url = payload.deliverable_url
    if payload.status in ("approved", "rejected"):
        ms.reviewed_by_id = current_user.id
        ms.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ms)
    return MilestoneOut.model_validate(ms)


@router.post("/{project_id}/irl/advance")
def advance_irl(
    project_id: int,
    payload: IRLAdvanceRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> dict[str, object]:
    res = advance_project_irl(
        db,
        project_id=project_id,
        target_irl=payload.target_irl,
        reason=payload.reason,
        evidence_summary=payload.evidence_summary,
        actor=officer,
    )
    return {
        "project": ProjectOut.model_validate(res["project"]),
        "transition": {
            "id": res["transition"].id,
            "from_irl": res["transition"].from_irl,
            "to_irl": res["transition"].to_irl,
            "reason": res["transition"].reason,
        },
    }


@router.post("/{project_id}/collaborations", status_code=status.HTTP_201_CREATED)
def add_collaboration(
    project_id: int,
    payload: CollaborationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if (project.visibility or "public").lower() == "private" and current_user.role != "admin":
        is_member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == current_user.id)
            .first()
            is not None
        )
        is_group_leader = False
        if project.owner_group_id is not None:
            is_group_leader = (
                db.query(GroupMembership)
                .filter(
                    GroupMembership.group_id == project.owner_group_id,
                    GroupMembership.user_id == current_user.id,
                    GroupMembership.status == "active",
                    GroupMembership.role.in_(["owner", "admin", "project_lead"]),
                )
                .first()
                is not None
            )
        if project.owner_user_id != current_user.id and not is_member and not is_group_leader:
            raise HTTPException(status_code=403, detail="This project is private.")
    collab = Collaboration(
        project_id=project.id,
        challenge_id=payload.challenge_id or project.challenge_id,
        industry_org_id=payload.industry_org_id,
        collaboration_type=payload.collaboration_type,
        description=payload.description,
        resource_commitment=payload.resource_commitment,
    )
    db.add(collab)
    db.commit()
    db.refresh(collab)
    return {"id": collab.id, "status": collab.status, "collaboration_type": collab.collaboration_type}


@router.post("/{project_id}/pilots", status_code=status.HTTP_201_CREATED)
def create_pilot(
    project_id: int,
    payload: PilotCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if (project.visibility or "public").lower() == "private" and current_user.role != "admin":
        is_member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == current_user.id)
            .first()
            is not None
        )
        is_group_leader = False
        if project.owner_group_id is not None:
            is_group_leader = (
                db.query(GroupMembership)
                .filter(
                    GroupMembership.group_id == project.owner_group_id,
                    GroupMembership.user_id == current_user.id,
                    GroupMembership.status == "active",
                    GroupMembership.role.in_(["owner", "admin", "project_lead"]),
                )
                .first()
                is not None
            )
        if project.owner_user_id != current_user.id and not is_member and not is_group_leader:
            raise HTTPException(status_code=403, detail="This project is private.")
    pilot = Pilot(project_id=project.id, **payload.model_dump())
    db.add(pilot)
    db.commit()
    db.refresh(pilot)
    return {"id": pilot.id, "status": pilot.status, "location": pilot.location}


@router.post("/{project_id}/deployments", status_code=status.HTTP_201_CREATED)
def create_deployment(
    project_id: int,
    payload: DeploymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if (project.visibility or "public").lower() == "private" and current_user.role != "admin":
        is_member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == current_user.id)
            .first()
            is not None
        )
        is_group_leader = False
        if project.owner_group_id is not None:
            is_group_leader = (
                db.query(GroupMembership)
                .filter(
                    GroupMembership.group_id == project.owner_group_id,
                    GroupMembership.user_id == current_user.id,
                    GroupMembership.status == "active",
                    GroupMembership.role.in_(["owner", "admin", "project_lead"]),
                )
                .first()
                is not None
            )
        if project.owner_user_id != current_user.id and not is_member and not is_group_leader:
            raise HTTPException(status_code=403, detail="This project is private.")
    dep = Deployment(project_id=project.id, **payload.model_dump())
    db.add(dep)
    db.commit()
    db.refresh(dep)
    return {"id": dep.id, "status": dep.status, "operational_status": dep.operational_status}


@router.post("/{project_id}/impact", status_code=status.HTTP_201_CREATED)
def create_impact_assessment(
    project_id: int,
    payload: ImpactCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if (project.visibility or "public").lower() == "private" and current_user.role != "admin":
        is_member = (
            db.query(ProjectMember)
            .filter(ProjectMember.project_id == project.id, ProjectMember.user_id == current_user.id)
            .first()
            is not None
        )
        is_group_leader = False
        if project.owner_group_id is not None:
            is_group_leader = (
                db.query(GroupMembership)
                .filter(
                    GroupMembership.group_id == project.owner_group_id,
                    GroupMembership.user_id == current_user.id,
                    GroupMembership.status == "active",
                    GroupMembership.role.in_(["owner", "admin", "project_lead"]),
                )
                .first()
                is not None
            )
        if project.owner_user_id != current_user.id and not is_member and not is_group_leader:
            raise HTTPException(status_code=403, detail="This project is private.")
    calc = calculate_impact(
        target_population=payload.target_population,
        verified_beneficiaries_count=payload.verified_beneficiaries_count,
        raw_beneficiaries_count=payload.raw_beneficiaries_count,
        baseline_value=payload.baseline_value,
        post_deployment_value=payload.post_deployment_value,
        citizen_satisfaction_avg=payload.citizen_satisfaction_avg,
        sustainability_rating=payload.sustainability_rating,
        has_sustainability_plan=payload.has_sustainability_plan,
        is_deployment_active=payload.is_deployment_active,
    )
    ia = ImpactAssessment(
        project_id=project.id,
        deployment_id=payload.deployment_id,
        baseline_value=payload.baseline_value,
        post_deployment_value=payload.post_deployment_value,
        raw_beneficiaries_count=payload.raw_beneficiaries_count,
        verified_beneficiaries_count=payload.verified_beneficiaries_count,
        citizen_satisfaction_avg=payload.citizen_satisfaction_avg,
        measurement_stage=payload.measurement_stage,
        methodology_notes=payload.methodology_notes,
        evidence_links=payload.evidence_links,
        status="submitted",
        **calc,
    )
    db.add(ia)
    db.commit()
    db.refresh(ia)
    return {
        "id": ia.id,
        "total_impact_score": ia.total_impact_score,
        "status": ia.status,
        "factor_breakdown": ia.factor_breakdown,
    }


@router.post("/impact/{impact_id}/verify")
def verify_impact_assessment(
    impact_id: int,
    payload: ImpactVerifyRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> dict[str, object]:
    ia = db.query(ImpactAssessment).filter(ImpactAssessment.id == impact_id).first()
    if not ia:
        raise HTTPException(status_code=404, detail="Impact assessment not found")
    prev_status = ia.status
    ia.status = payload.status
    if payload.status == "verified":
        ia.measurement_stage = "VERIFIED"
    ia.verification_notes = payload.verification_notes
    ia.verified_by_id = officer.id
    ia.verified_at = datetime.now(timezone.utc)
    if payload.verified_beneficiaries_count is not None:
        ia.verified_beneficiaries_count = payload.verified_beneficiaries_count
    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="IMPACT_VERIFIED",
        resource_type="ImpactAssessment",
        resource_id=ia.id,
        before_state={"status": prev_status},
        after_state={"status": ia.status},
        reason=payload.verification_notes,
    )
    db.commit()
    db.refresh(ia)
    return {"id": ia.id, "status": ia.status, "total_impact_score": ia.total_impact_score}

