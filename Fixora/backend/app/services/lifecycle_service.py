from typing import Any, Optional

from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from app.models.models import IRLTransition, ImpactAssessment, Project, User
from app.services.audit_service import record_audit_event

IRL_DEFINITIONS = [
    {"level": "IRL_0", "label": "IRL-0", "name": "Problem Reported", "order": 0},
    {"level": "IRL_1", "label": "IRL-1", "name": "Problem Validated", "order": 1},
    {"level": "IRL_2", "label": "IRL-2", "name": "Research Completed", "order": 2},
    {"level": "IRL_3", "label": "IRL-3", "name": "Concept Developed", "order": 3},
    {"level": "IRL_4", "label": "IRL-4", "name": "Prototype Developed", "order": 4},
    {"level": "IRL_5", "label": "IRL-5", "name": "Prototype Tested", "order": 5},
    {"level": "IRL_6", "label": "IRL-6", "name": "Community Pilot", "order": 6},
    {"level": "IRL_7", "label": "IRL-7", "name": "Deployment Ready", "order": 7},
    {"level": "IRL_8", "label": "IRL-8", "name": "Deployed", "order": 8},
    {"level": "IRL_9", "label": "IRL-9", "name": "Impact Verified", "order": 9},
]

IRL_ORDER = {d["level"]: d["order"] for d in IRL_DEFINITIONS}

IMPACT_WEIGHTS = {
    "POPULATION_BENEFITED": 0.25,
    "PROBLEM_REDUCTION": 0.30,
    "CITIZEN_SATISFACTION": 0.20,
    "SUSTAINABILITY": 0.15,
    "DEPLOYMENT_SUCCESS": 0.10,
}


def advance_project_irl(
    db: Session,
    *,
    project_id: int,
    target_irl: str,
    reason: str,
    evidence_summary: Optional[str],
    actor: User,
) -> dict[str, Any]:
    project = (
        db.query(Project)
        .options(
            joinedload(Project.pilots),
            joinedload(Project.deployments),
            joinedload(Project.impact_assessments),
        )
        .filter(Project.id == project_id)
        .first()
    )
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    current_order = IRL_ORDER.get(project.current_irl, 1)
    target_order = IRL_ORDER.get(target_irl)
    if target_order is None:
        raise HTTPException(status_code=422, detail=f"Invalid IRL level: {target_irl}")

    if target_order <= current_order:
        raise HTTPException(
            status_code=400,
            detail=f"Target IRL ({target_irl}) must be ahead of current level ({project.current_irl})",
        )
    if target_order > current_order + 1:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid IRL jump: Cannot advance directly from {project.current_irl} to {target_irl}. Sequential progression required.",
        )

    if target_irl == "IRL_6" and not project.pilots:
        raise HTTPException(status_code=400, detail="Advancement to IRL-6 requires a registered community pilot")
    if target_irl == "IRL_8" and not project.deployments:
        raise HTTPException(status_code=400, detail="Advancement to IRL-8 requires a registered operational deployment")
    if target_irl == "IRL_9":
        if not any(ia.status == "verified" for ia in project.impact_assessments):
            raise HTTPException(status_code=400, detail="Advancement to IRL-9 requires a verified Impact Assessment")

    from_irl = project.current_irl
    project.current_irl = target_irl
    transition = IRLTransition(
        project_id=project.id,
        from_irl=from_irl,
        to_irl=target_irl,
        actor_id=actor.id,
        approved_by_id=actor.id,
        reason=reason,
        evidence_summary=evidence_summary,
    )
    db.add(transition)
    record_audit_event(
        db,
        actor_id=actor.id,
        actor_role=actor.role,
        action="IRL_TRANSITION_APPROVED",
        resource_type="Project",
        resource_id=project.id,
        before_state={"irl": from_irl},
        after_state={"irl": target_irl},
        reason=reason,
    )
    db.commit()
    db.refresh(project)
    db.refresh(transition)
    return {"project": project, "transition": transition}


def calculate_impact(
    *,
    target_population: int = 500,
    verified_beneficiaries_count: int = 0,
    raw_beneficiaries_count: int = 0,
    baseline_value: Optional[float] = None,
    post_deployment_value: Optional[float] = None,
    citizen_satisfaction_avg: Optional[float] = None,
    sustainability_rating: Optional[float] = None,
    has_sustainability_plan: bool = False,
    is_deployment_active: bool = False,
) -> dict[str, Any]:
    beneficiaries = verified_beneficiaries_count or raw_beneficiaries_count or 0
    target = target_population if target_population > 0 else 500
    pop_score = float(min(100, round((beneficiaries / target) * 100)))

    reduction_pct: Optional[float] = None
    if baseline_value is not None and post_deployment_value is not None and baseline_value > 0:
        raw_red = ((baseline_value - post_deployment_value) / baseline_value) * 100.0
        reduction_pct = round(max(-100.0, min(100.0, raw_red)), 2)

    red_score = 50.0
    if reduction_pct is not None:
        red_score = 10.0 if reduction_pct <= 0 else float(min(100, round(reduction_pct)))

    sat_score = 60.0
    if citizen_satisfaction_avg is not None and citizen_satisfaction_avg >= 1.0:
        sat_score = float(min(100, max(0, round(((citizen_satisfaction_avg - 1.0) / 4.0) * 100))))

    sus_score = sustainability_rating if sustainability_rating is not None else 60.0
    if has_sustainability_plan:
        sus_score = min(100.0, sus_score + 20.0)

    dep_score = 100.0 if is_deployment_active else 40.0

    pop_contr = round(pop_score * IMPACT_WEIGHTS["POPULATION_BENEFITED"], 2)
    red_contr = round(red_score * IMPACT_WEIGHTS["PROBLEM_REDUCTION"], 2)
    sat_contr = round(sat_score * IMPACT_WEIGHTS["CITIZEN_SATISFACTION"], 2)
    sus_contr = round(sus_score * IMPACT_WEIGHTS["SUSTAINABILITY"], 2)
    dep_contr = round(dep_score * IMPACT_WEIGHTS["DEPLOYMENT_SUCCESS"], 2)

    total_score = round(pop_contr + red_contr + sat_contr + sus_contr + dep_contr, 2)

    factor_breakdown = [
        {
            "factor": "populationBenefited",
            "name": "Population Benefited",
            "weight": IMPACT_WEIGHTS["POPULATION_BENEFITED"],
            "rawScore": pop_score,
            "contribution": pop_contr,
            "explanation": f"{beneficiaries} beneficiaries out of target {target} ({pop_score}/100).",
        },
        {
            "factor": "problemReduction",
            "name": "Measured Problem Reduction",
            "weight": IMPACT_WEIGHTS["PROBLEM_REDUCTION"],
            "rawScore": red_score,
            "contribution": red_contr,
            "explanation": (
                f"Problem reduced by {reduction_pct}% ({baseline_value} -> {post_deployment_value})."
                if reduction_pct is not None
                else "Baseline comparison pending; neutral score applied."
            ),
        },
        {
            "factor": "citizenSatisfaction",
            "name": "Citizen Satisfaction",
            "weight": IMPACT_WEIGHTS["CITIZEN_SATISFACTION"],
            "rawScore": sat_score,
            "contribution": sat_contr,
            "explanation": (
                f"Average satisfaction: {citizen_satisfaction_avg:.1f}/5.0 ({sat_score}/100)."
                if citizen_satisfaction_avg is not None
                else "Satisfaction survey in progress."
            ),
        },
        {
            "factor": "sustainability",
            "name": "Solution Sustainability",
            "weight": IMPACT_WEIGHTS["SUSTAINABILITY"],
            "rawScore": sus_score,
            "contribution": sus_contr,
            "explanation": f"Sustainability & maintenance readiness ({sus_score}/100).",
        },
        {
            "factor": "deploymentSuccess",
            "name": "Operational Deployment",
            "weight": IMPACT_WEIGHTS["DEPLOYMENT_SUCCESS"],
            "rawScore": dep_score,
            "contribution": dep_contr,
            "explanation": "Active field deployment (100/100)." if is_deployment_active else "Transitional phase (40/100).",
        },
    ]

    return {
        "population_benefited_score": pop_score,
        "problem_reduction_score": red_score,
        "citizen_satisfaction_score": sat_score,
        "sustainability_score": sus_score,
        "deployment_success_score": dep_score,
        "total_impact_score": total_score,
        "reduction_percentage": reduction_pct,
        "factor_breakdown": factor_breakdown,
    }

