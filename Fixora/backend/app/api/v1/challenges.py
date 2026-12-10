import secrets
import string

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_officer_or_admin
from app.database.session import get_db
from app.models.models import (
    InnovationChallenge,
    Proposal,
    ProposalReview,
    Team,
    TeamMember,
    User,
)
from app.schemas.civic import (
    ChallengeCreate,
    ChallengeOut,
    ProposalCreate,
    ProposalOut,
    ProposalReviewCreate,
    TeamCreate,
    TeamMemberAdd,
    TeamOut,
)
from app.services.audit_service import create_notification, record_audit_event
from app.services.matching_service import match_industry_for_challenge, match_universities_for_challenge

router = APIRouter(tags=["Challenges, Matching, Teams & Proposals"])


def _gen_ref(prefix: str = "CHG") -> str:
    code = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
    return f"{prefix}-{code}"


@router.get("/challenges", response_model=list[ChallengeOut])
def list_challenges(
    domain: str | None = None,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
) -> list[ChallengeOut]:
    q = db.query(InnovationChallenge)
    if domain:
        q = q.filter(InnovationChallenge.domain == domain)
    if status_filter:
        q = q.filter(InnovationChallenge.status == status_filter)
    return [ChallengeOut.model_validate(c) for c in q.order_by(desc(InnovationChallenge.created_at)).all()]


@router.post("/challenges", response_model=ChallengeOut, status_code=status.HTTP_201_CREATED)
def create_challenge(
    payload: ChallengeCreate,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> ChallengeOut:
    challenge = InnovationChallenge(
        reference_number=_gen_ref("CHG"),
        title=payload.title,
        description=payload.description,
        problem_statement=payload.problem_statement,
        domain=payload.domain,
        subdomain=payload.subdomain,
        department=payload.department or payload.domain,
        district=payload.district,
        latitude=payload.latitude,
        longitude=payload.longitude,
        priority=payload.priority,
        source_feedback_id=payload.source_feedback_id,
        cluster_id=payload.cluster_id,
        created_by_id=officer.id,
        eligibility=payload.eligibility,
        evaluation_criteria=payload.evaluation_criteria,
        submission_deadline=payload.submission_deadline,
        required_expertise=payload.required_expertise,
        estimated_beneficiaries=payload.estimated_beneficiaries,
    )
    db.add(challenge)
    db.flush()
    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="CHALLENGE_CREATED",
        resource_type="InnovationChallenge",
        resource_id=challenge.id,
        after_state={"title": challenge.title, "domain": challenge.domain},
    )
    db.commit()
    db.refresh(challenge)
    return ChallengeOut.model_validate(challenge)


@router.get("/challenges/{challenge_id}")
def get_challenge(challenge_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    challenge = (
        db.query(InnovationChallenge)
        .options(
            joinedload(InnovationChallenge.university_recommendations),
            joinedload(InnovationChallenge.industry_recommendations),
            joinedload(InnovationChallenge.proposals),
            joinedload(InnovationChallenge.teams).joinedload(Team.members),
        )
        .filter(InnovationChallenge.id == challenge_id)
        .first()
    )
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    return {
        "challenge": ChallengeOut.model_validate(challenge),
        "proposals": [ProposalOut.model_validate(p) for p in challenge.proposals],
        "teams": [TeamOut.model_validate(t) for t in challenge.teams],
        "university_recommendations": [
            {
                "university_id": r.university_id,
                "rank": r.rank,
                "total_score": r.total_score,
                "score_coverage": r.score_coverage,
                "why_recommended": r.why_recommended,
                "factor_breakdown": r.factor_breakdown,
            }
            for r in sorted(challenge.university_recommendations, key=lambda x: x.rank)
        ],
        "industry_recommendations": [
            {
                "industry_org_id": r.industry_org_id,
                "rank": r.rank,
                "total_score": r.total_score,
                "why_recommended": r.why_recommended,
                "factor_breakdown": r.factor_breakdown,
            }
            for r in sorted(challenge.industry_recommendations, key=lambda x: x.rank)
        ],
    }


@router.post("/challenges/{challenge_id}/match-universities")
def match_universities(
    challenge_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_officer_or_admin),
) -> dict[str, object]:
    challenge = db.query(InnovationChallenge).filter(InnovationChallenge.id == challenge_id).first()
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    matches = match_universities_for_challenge(db, challenge)
    return {"challenge_id": challenge.id, "matches": matches}


@router.post("/challenges/{challenge_id}/match-industry")
def match_industry(
    challenge_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_officer_or_admin),
) -> dict[str, object]:
    challenge = db.query(InnovationChallenge).filter(InnovationChallenge.id == challenge_id).first()
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    matches = match_industry_for_challenge(db, challenge)
    return {"challenge_id": challenge.id, "matches": matches}


# ── Teams ────────────────────────────────────────────────────────────────────

@router.get("/teams", response_model=list[TeamOut])
def list_teams(db: Session = Depends(get_db)) -> list[TeamOut]:
    teams = db.query(Team).options(joinedload(Team.members)).order_by(desc(Team.created_at)).all()
    return [TeamOut.model_validate(t) for t in teams]


@router.post("/teams", response_model=TeamOut, status_code=status.HTTP_201_CREATED)
def create_team(
    payload: TeamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TeamOut:
    team = Team(
        name=payload.name,
        university_id=payload.university_id,
        challenge_id=payload.challenge_id,
        created_by_id=current_user.id,
    )
    db.add(team)
    db.flush()
    db.add(TeamMember(team_id=team.id, user_id=current_user.id, role="student_lead", status="accepted"))
    db.commit()
    db.refresh(team)
    return TeamOut.model_validate(team)


@router.post("/teams/{team_id}/members")
def add_team_member(
    team_id: int,
    payload: TeamMemberAdd,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
    if team.created_by_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only team creator or admin can add members")
    existing = db.query(TeamMember).filter(TeamMember.team_id == team_id, TeamMember.user_id == payload.user_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="User already in team")
    db.add(TeamMember(team_id=team.id, user_id=payload.user_id, role=payload.role, status="invited"))
    create_notification(
        db,
        user_id=payload.user_id,
        title="Team Invitation",
        message=f"You have been invited to join team '{team.name}'.",
        notif_type="TEAM",
        resource_type="Team",
        resource_id=team.id,
    )
    db.commit()
    return {"message": "Team member invited"}


# ── Proposals ────────────────────────────────────────────────────────────────

@router.get("/proposals", response_model=list[ProposalOut])
def list_proposals(
    challenge_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[ProposalOut]:
    q = db.query(Proposal)
    if challenge_id:
        q = q.filter(Proposal.challenge_id == challenge_id)
    return [ProposalOut.model_validate(p) for p in q.order_by(desc(Proposal.created_at)).all()]


@router.post("/proposals", response_model=ProposalOut, status_code=status.HTTP_201_CREATED)
def create_proposal(
    payload: ProposalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ProposalOut:
    challenge = db.query(InnovationChallenge).filter(InnovationChallenge.id == payload.challenge_id).first()
    if not challenge:
        raise HTTPException(status_code=404, detail="Challenge not found")
    team = db.query(Team).filter(Team.id == payload.team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    proposal = Proposal(
        **payload.model_dump(),
        submitted_by_id=current_user.id,
        status="submitted",
    )
    db.add(proposal)
    db.commit()
    db.refresh(proposal)
    return ProposalOut.model_validate(proposal)


@router.post("/proposals/{proposal_id}/review", response_model=ProposalOut)
def review_proposal(
    proposal_id: int,
    payload: ProposalReviewCreate,
    db: Session = Depends(get_db),
    officer: User = Depends(require_officer_or_admin),
) -> ProposalOut:
    proposal = db.query(Proposal).filter(Proposal.id == proposal_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    prev_status = proposal.status
    proposal.status = payload.decision
    db.add(
        ProposalReview(
            proposal_id=proposal.id,
            reviewer_id=officer.id,
            decision=payload.decision,
            feedback=payload.feedback,
        )
    )
    record_audit_event(
        db,
        actor_id=officer.id,
        actor_role=officer.role,
        action="PROPOSAL_REVIEWED",
        resource_type="Proposal",
        resource_id=proposal.id,
        before_state={"status": prev_status},
        after_state={"status": payload.decision},
        reason=payload.feedback,
    )
    create_notification(
        db,
        user_id=proposal.submitted_by_id,
        title="Proposal Reviewed",
        message=f"Your proposal '{proposal.title}' was marked {payload.decision}.",
        notif_type="PROPOSAL",
        resource_type="Proposal",
        resource_id=proposal.id,
    )
    db.commit()
    db.refresh(proposal)
    return ProposalOut.model_validate(proposal)

