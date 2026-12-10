"""Smart Matching & Collaboration Workflow API endpoints."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_officer_or_admin
from app.database.session import get_db
from app.models.models import (
    Collaboration,
    InnovationChallenge,
    Organization,
    Project,
    SmartMatchRecommendation,
    Team,
    TeamMember,
    User,
)
from app.schemas.civic import ChallengeOut
from app.schemas.matching import (
    CapabilityExtractOut,
    CapabilityExtractRequest,
    ChallengeFromSourceRequest,
    CollaborationFromMatchRequest,
    CollaborationOut,
    CollaborationTransitionRequest,
    SmartMatchReviewRequest,
    SmartMatchRunRequest,
)
from app.services.audit_service import create_notification, record_audit_event
from app.services.smart_matching_service import (
    create_challenge_from_source,
    discover_aishe_institutions_for_challenge,
    extract_challenge_capabilities,
    get_matching_eligibility_diagnostics,
    run_smart_matching_for_challenge,
)

router = APIRouter(prefix="/matching", tags=["Smart Matching & Collaborations"])

ALLOWED_COLLAB_TRANSITIONS: dict[str, set[str]] = {
    "proposed": {"DRAFT", "PENDING_APPROVAL", "APPROVED", "REJECTED", "CANCELLED"},
    "DRAFT": {"PENDING_APPROVAL", "APPROVED", "CANCELLED"},
    "PENDING_APPROVAL": {"APPROVED", "REJECTED", "CANCELLED", "ON_HOLD"},
    "APPROVED": {"ACCEPTED_BY_PARTNER", "IN_PROGRESS", "REJECTED", "CANCELLED", "ON_HOLD"},
    "ACCEPTED_BY_PARTNER": {"IN_PROGRESS", "PILOT", "CANCELLED", "ON_HOLD"},
    "IN_PROGRESS": {"PILOT", "COMPLETED", "ON_HOLD", "CANCELLED"},
    "PILOT": {"COMPLETED", "IN_PROGRESS", "ON_HOLD", "CANCELLED"},
    "ON_HOLD": {"PENDING_APPROVAL", "APPROVED", "IN_PROGRESS", "PILOT", "CANCELLED"},
    "REJECTED": {"DRAFT", "PENDING_APPROVAL"},
    "CANCELLED": set(),
    "COMPLETED": set(),
}


def _serialize_smart_match(rec: SmartMatchRecommendation) -> dict[str, Any]:
    org = rec.organization
    return {
        "id": rec.id,
        "challenge_id": rec.challenge_id,
        "organization_id": rec.organization_id,
        "organization_name": org.name if org else f"Organization #{rec.organization_id}",
        "org_type": rec.org_type,
        "verified_status": org.verified_status if org else "pending",
        "aishe_linked": bool(org and (org.aishe_university_id or org.aishe_college_id)),
        "district": org.district if org else "General",
        "state": org.state if org else "General",
        "is_sample_data": org.is_sample_data if org else False,
        "total_score": rec.total_score,
        "match_category": rec.match_category,
        "confidence_level": rec.confidence_level,
        "score_coverage": rec.score_coverage,
        "domain_match_score": rec.domain_match_score,
        "capability_match_score": rec.capability_match_score,
        "geographic_proximity_score": rec.geographic_proximity_score,
        "resource_readiness_score": rec.resource_readiness_score,
        "support_fit_score": rec.support_fit_score,
        "track_record_score": rec.track_record_score,
        "capacity_fit_score": rec.capacity_fit_score,
        "credibility_score": rec.credibility_score,
        "rank": rec.rank,
        "matched_capabilities": rec.matched_capabilities,
        "missing_capabilities": rec.missing_capabilities,
        "recommended_collaboration_type": rec.recommended_collaboration_type,
        "dimension_breakdown": rec.dimension_breakdown,
        "why_recommended": rec.why_recommended,
        "algorithm_version": rec.algorithm_version,
        "admin_status": rec.admin_status,
        "reviewed_by_id": rec.reviewed_by_id,
        "reviewed_at": rec.reviewed_at,
        "review_notes": rec.review_notes,
        "generated_at": rec.generated_at,
    }


def _serialize_collaboration(db: Session, c: Collaboration) -> CollaborationOut:
    org = c.industry_org
    ch_title = None
    if c.challenge_id:
        ch = db.query(InnovationChallenge.title).filter(InnovationChallenge.id == c.challenge_id).first()
        ch_title = ch[0] if ch else None
    return CollaborationOut(
        id=c.id,
        challenge_id=c.challenge_id,
        challenge_title=ch_title,
        project_id=c.project_id,
        industry_org_id=c.industry_org_id,
        organization_name=org.name if org else None,
        organization_type=org.org_type if org else None,
        smart_match_id=c.smart_match_id,
        proposed_by_type=c.proposed_by_type,
        collaboration_type=c.collaboration_type,
        description=c.description,
        resource_commitment=c.resource_commitment,
        status=c.status,
        status_notes=c.status_notes,
        approved_at=c.approved_at,
        partner_responded_at=c.partner_responded_at,
        target_start_date=c.target_start_date,
        target_end_date=c.target_end_date,
        created_at=c.created_at,
        updated_at=c.updated_at,
    )


@router.post("/extract-capabilities", response_model=CapabilityExtractOut)
def extract_capabilities(
    payload: CapabilityExtractRequest,
    officer: User = Depends(require_officer_or_admin),
) -> CapabilityExtractOut:
    res = extract_challenge_capabilities(
        title=payload.title,
        description=payload.description,
        domain=payload.domain,
        subdomain=payload.subdomain,
        problem_statement=payload.problem_statement,
    )
    return CapabilityExtractOut(**res)


@router.post("/challenges/from-source", response_model=ChallengeOut, status_code=status.HTTP_201_CREATED)
def create_challenge_from_feedback_or_cluster(
    payload: ChallengeFromSourceRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> ChallengeOut:
    try:
        challenge = create_challenge_from_source(
            db,
            actor=officer,
            feedback_id=payload.feedback_id,
            cluster_id=payload.cluster_id,
            title_override=payload.title_override,
            priority_override=payload.priority_override,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="CHALLENGE_GENERATED_FROM_SOURCE",
        resource_type="InnovationChallenge",
        resource_id=challenge.id,
        after_state={
            "feedback_id": payload.feedback_id,
            "cluster_id": payload.cluster_id,
            "domain": challenge.domain,
            "required_capabilities": challenge.required_capabilities,
        },
    )
    db.commit()
    return ChallengeOut.model_validate(challenge)


@router.post("/challenges/{challenge_id}/run")
def run_smart_matching(
    challenge_id: int,
    payload: SmartMatchRunRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> dict[str, Any]:
    challenge = db.query(InnovationChallenge).filter(InnovationChallenge.id == challenge_id).first()
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")

    matches = run_smart_matching_for_challenge(
        db,
        challenge,
        org_types=payload.org_types,
        district=payload.district,
        state=payload.state,
        verified_only=payload.verified_only,
        aishe_linked_only=payload.aishe_linked_only,
        min_score=payload.min_score,
    )
    aishe_outreach = discover_aishe_institutions_for_challenge(db, challenge, limit=10)

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="SMART_MATCHING_EXECUTED",
        resource_type="InnovationChallenge",
        resource_id=challenge.id,
        after_state={"match_count": len(matches), "aishe_outreach_count": len(aishe_outreach)},
    )
    db.commit()

    return {
        "challenge_id": challenge.id,
        "challenge_title": challenge.title,
        "total_matches": len(matches),
        "strong_matches": sum(1 for m in matches if m["match_category"] == "STRONG_MATCH"),
        "matches": matches,
        "aishe_outreach": aishe_outreach,
        "eligibility_diagnostics": get_matching_eligibility_diagnostics(db),
    }


@router.get("/challenges/{challenge_id}")
def get_challenge_smart_matches(
    challenge_id: int,
    org_type: Optional[str] = Query(None),
    match_category: Optional[str] = Query(None),
    admin_status: Optional[str] = Query(None),
    min_score: float = Query(0.0, ge=0.0, le=100.0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    challenge = db.query(InnovationChallenge).filter(InnovationChallenge.id == challenge_id).first()
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")

    q = (
        db.query(SmartMatchRecommendation)
        .options(joinedload(SmartMatchRecommendation.organization))
        .filter(SmartMatchRecommendation.challenge_id == challenge_id)
    )
    if org_type:
        q = q.filter(SmartMatchRecommendation.org_type == org_type)
    if match_category:
        q = q.filter(SmartMatchRecommendation.match_category == match_category)
    if admin_status:
        q = q.filter(SmartMatchRecommendation.admin_status == admin_status)
    if min_score > 0:
        q = q.filter(SmartMatchRecommendation.total_score >= min_score)

    recs = q.order_by(SmartMatchRecommendation.rank.asc()).all()
    aishe_outreach = discover_aishe_institutions_for_challenge(db, challenge, limit=10)

    return {
        "challenge": ChallengeOut.model_validate(challenge),
        "matches": [_serialize_smart_match(r) for r in recs],
        "aishe_outreach": aishe_outreach,
        "eligibility_diagnostics": get_matching_eligibility_diagnostics(db),
    }


@router.get("/challenges/{challenge_id}/aishe-outreach")
def get_challenge_aishe_outreach(
    challenge_id: int,
    limit: int = Query(12, ge=1, le=50),
    state: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, Any]:
    challenge = db.query(InnovationChallenge).filter(InnovationChallenge.id == challenge_id).first()
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    candidates = discover_aishe_institutions_for_challenge(db, challenge, limit=limit, state_filter=state)
    return {
        "challenge_id": challenge.id,
        "challenge_title": challenge.title,
        "candidates": candidates,
    }


@router.patch("/recommendations/{match_id}/review")
def review_smart_match(
    match_id: int,
    payload: SmartMatchReviewRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> dict[str, Any]:
    rec = (
        db.query(SmartMatchRecommendation)
        .options(joinedload(SmartMatchRecommendation.organization))
        .filter(SmartMatchRecommendation.id == match_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Match recommendation not found")

    prev_status = rec.admin_status
    rec.admin_status = payload.admin_status
    rec.review_notes = payload.review_notes
    rec.reviewed_by_id = officer.id
    rec.reviewed_at = datetime.now(timezone.utc)

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="SMART_MATCH_REVIEWED",
        resource_type="SmartMatchRecommendation",
        resource_id=rec.id,
        before_state={"admin_status": prev_status},
        after_state={"admin_status": rec.admin_status},
        reason=payload.review_notes,
    )
    db.commit()
    db.refresh(rec)
    return _serialize_smart_match(rec)


@router.post("/recommendations/{match_id}/collaborate", response_model=CollaborationOut, status_code=status.HTTP_201_CREATED)
def initiate_collaboration_from_match(
    match_id: int,
    payload: CollaborationFromMatchRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> CollaborationOut:
    rec = (
        db.query(SmartMatchRecommendation)
        .options(joinedload(SmartMatchRecommendation.organization))
        .filter(SmartMatchRecommendation.id == match_id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=404, detail="Match recommendation not found")
    if rec.admin_status == "rejected":
        raise HTTPException(status_code=400, detail="Cannot initiate collaboration from a rejected match")

    if rec.admin_status == "pending_review":
        rec.admin_status = "approved"
        rec.reviewed_by_id = officer.id
        rec.reviewed_at = datetime.now(timezone.utc)

    now = datetime.now(timezone.utc)
    initial_status = "APPROVED" if payload.auto_approve else "PENDING_APPROVAL"
    collab = Collaboration(
        challenge_id=rec.challenge_id,
        industry_org_id=rec.organization_id,
        smart_match_id=rec.id,
        proposed_by_type="ADMIN",
        collaboration_type=payload.collaboration_type,
        description=payload.description,
        resource_commitment=payload.resource_commitment,
        status=initial_status,
        initiated_by_id=officer.id,
        approved_by_id=officer.id if payload.auto_approve else None,
        approved_at=now if payload.auto_approve else None,
        target_start_date=payload.target_start_date,
        target_end_date=payload.target_end_date,
    )
    db.add(collab)
    db.flush()

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="COLLABORATION_INITIATED",
        resource_type="Collaboration",
        resource_id=collab.id,
        after_state={"status": collab.status, "organization_id": rec.organization_id, "smart_match_id": rec.id},
    )
    create_notification(
        db,
        user_id=officer.id,
        title="Collaboration Request Created",
        message=f"Collaboration with {rec.organization.name if rec.organization else 'Partner'} is {collab.status}.",
        notif_type="COLLABORATION",
        resource_type="Collaboration",
        resource_id=collab.id,
    )
    db.commit()
    db.refresh(collab)
    return _serialize_collaboration(db, collab)


@router.get("/collaborations", response_model=list[CollaborationOut])
def list_collaborations(
    challenge_id: Optional[int] = Query(None),
    status_filter: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[CollaborationOut]:
    q = db.query(Collaboration).options(joinedload(Collaboration.industry_org))
    if challenge_id is not None:
        q = q.filter(Collaboration.challenge_id == challenge_id)
    if status_filter:
        q = q.filter(Collaboration.status == status_filter)
    rows = q.order_by(desc(Collaboration.created_at)).all()
    return [_serialize_collaboration(db, c) for c in rows]


@router.patch("/collaborations/{collab_id}/status", response_model=CollaborationOut)
def transition_collaboration_status(
    collab_id: int,
    payload: CollaborationTransitionRequest,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> CollaborationOut:
    collab = (
        db.query(Collaboration)
        .options(joinedload(Collaboration.industry_org))
        .filter(Collaboration.id == collab_id)
        .first()
    )
    if not collab:
        raise HTTPException(status_code=404, detail="Collaboration not found")

    prev_status = collab.status
    allowed = ALLOWED_COLLAB_TRANSITIONS.get(prev_status, set())
    if payload.status != prev_status and payload.status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid collaboration status transition from {prev_status} to {payload.status}",
        )

    now = datetime.now(timezone.utc)
    collab.status = payload.status
    if payload.status_notes is not None:
        collab.status_notes = payload.status_notes
    if payload.status == "APPROVED":
        collab.approved_by_id = officer.id
        collab.approved_at = now
    if payload.status == "ACCEPTED_BY_PARTNER":
        collab.partner_responded_at = now

    # Auto-create a linked Project workspace if requested when entering IN_PROGRESS or PILOT
    if payload.create_project and collab.project_id is None and collab.challenge_id is not None:
        challenge = db.query(InnovationChallenge).filter(InnovationChallenge.id == collab.challenge_id).first()
        if challenge:
            org_name = collab.industry_org.name if collab.industry_org else "Partner"
            team = Team(
                name=f"{org_name} — {challenge.reference_number}",
                university_id=collab.industry_org_id if (collab.industry_org and collab.industry_org.org_type == "university") else None,
                challenge_id=challenge.id,
                created_by_id=officer.id,
            )
            db.add(team)
            db.flush()
            db.add(TeamMember(team_id=team.id, user_id=officer.id, role="faculty_mentor", status="accepted"))

            project = Project(
                challenge_id=challenge.id,
                team_id=team.id,
                title=payload.project_title or f"{challenge.title} ({org_name})",
                description=collab.description,
                department=challenge.domain,
                status="active",
                current_irl="IRL_2" if payload.status == "IN_PROGRESS" else "IRL_6",
            )
            db.add(project)
            db.flush()
            collab.project_id = project.id

    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="COLLABORATION_STATUS_UPDATED",
        resource_type="Collaboration",
        resource_id=collab.id,
        before_state={"status": prev_status},
        after_state={"status": collab.status, "project_id": collab.project_id},
        reason=payload.status_notes,
    )
    db.commit()
    db.refresh(collab)
    return _serialize_collaboration(db, collab)
