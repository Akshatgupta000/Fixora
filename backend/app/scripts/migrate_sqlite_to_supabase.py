"""Idempotent SQLite-to-Supabase PostgreSQL Migrator for Fixora Lucknow Demo Data.

Usage (from backend/):
    # Dry-run (rolls back without persisting)
    ../.venv/bin/python -m app.scripts.migrate_sqlite_to_supabase --source-sqlite sqlite:///./fixora.db --use-env-target --dry-run

    # Execute migration
    ../.venv/bin/python -m app.scripts.migrate_sqlite_to_supabase --source-sqlite sqlite:///./fixora.db --use-env-target

Safety guarantees:
  - Never truncates, drops, or deletes existing Supabase data.
  - Never overwrites existing user passwords, roles, or profiles.
  - Maps source IDs -> new PostgreSQL sequence IDs to avoid primary-key collisions.
  - Idempotent across repeated runs via natural/demo unique keys.
  - Never prints database credentials or connection strings.
"""

from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

_BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from sqlalchemy import create_engine, func, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
import app.models  # noqa: F401
from app.models.community import (
    FeedbackFollow,
    Group,
    GroupMembership,
    GroupProjectCollaboration,
    GroupVerificationRequest,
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
    AIAnalysis,
    AuditEvent,
    Category,
    ClusterMember,
    Collaboration,
    Conversation,
    Deployment,
    FacultyProfile,
    Feedback,
    FeedbackCategory,
    FeedbackComment,
    FeedbackStatus,
    FeedbackVote,
    IRLTransition,
    ImpactAssessment,
    IndustryCapability,
    InnovationChallenge,
    Laboratory,
    Message,
    Notification,
    Organization,
    Pilot,
    PriorityAssessment,
    PriorityDecision,
    ProblemCluster,
    Project,
    ProjectMilestone,
    Proposal,
    ProposalReview,
    SmartMatchRecommendation,
    Team,
    TeamMember,
    UniversityDepartment,
    User,
)


def _safe_host_label(url: str) -> str:
    if url.startswith("sqlite"):
        return "sqlite-local"
    parsed = urlparse(url)
    return parsed.hostname or "unknown-host"


def migrate(src: Session, dst: Session, *, dry_run: bool = False) -> dict[str, dict[str, int]]:
    imported: Counter[str] = Counter()
    skipped: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()

    # 1. Users (match by email; NEVER overwrite existing user credentials/roles)
    user_map: dict[int, int] = {}
    src_users = src.query(User).order_by(User.id.asc()).all()
    source_counts["users"] = len(src_users)
    for su in src_users:
        du = dst.query(User).filter(User.email == su.email).first()
        if du:
            user_map[su.id] = du.id
            skipped["users"] += 1
        else:
            du = User(
                name=su.name,
                email=su.email,
                email_verified_at=su.email_verified_at,
                role=su.role,
                is_active=su.is_active,
                password=su.password,
                bio=su.bio,
                location=su.location,
                skills=su.skills,
                interests=su.interests,
                availability=su.availability,
                created_at=su.created_at,
            )
            dst.add(du)
            dst.flush()
            user_map[su.id] = du.id
            imported["users"] += 1

    # 2. Categories (match by name)
    cat_map: dict[int, int] = {}
    src_cats = src.query(Category).order_by(Category.id.asc()).all()
    source_counts["categories"] = len(src_cats)
    for sc in src_cats:
        dc = dst.query(Category).filter(Category.name == sc.name).first()
        if dc:
            cat_map[sc.id] = dc.id
            skipped["categories"] += 1
        else:
            dc = Category(name=sc.name, description=sc.description)
            dst.add(dc)
            dst.flush()
            cat_map[sc.id] = dc.id
            imported["categories"] += 1

    # 3. Feedback (match by tracking_code)
    fb_map: dict[int, int] = {}
    src_fbs = src.query(Feedback).order_by(Feedback.id.asc()).all()
    source_counts["feedback"] = len(src_fbs)
    for sf in src_fbs:
        df = dst.query(Feedback).filter(Feedback.tracking_code == sf.tracking_code).first() if sf.tracking_code else None
        if df:
            fb_map[sf.id] = df.id
            skipped["feedback"] += 1
        else:
            df = Feedback(
                user_id=user_map[sf.user_id],
                title=sf.title,
                body=sf.body,
                location=sf.location,
                tracking_code=sf.tracking_code,
                service=sf.service,
                is_public=sf.is_public,
                sentiment=sf.sentiment,
                status=sf.status,
                feedback_type=sf.feedback_type,
                urgency_level=sf.urgency_level,
                intent=sf.intent,
                topic_cluster=sf.topic_cluster,
                department_assigned=sf.department_assigned,
                latitude=sf.latitude,
                longitude=sf.longitude,
                address=sf.address,
                image_url=sf.image_url,
                domain=sf.domain,
                subdomain=sf.subdomain,
                district=sf.district,
                severity=sf.severity,
                estimated_affected_population=sf.estimated_affected_population,
                public_safety_concern=sf.public_safety_concern,
                recurrence=sf.recurrence,
                assigned_officer_id=user_map.get(sf.assigned_officer_id) if sf.assigned_officer_id else None,
                created_at=sf.created_at,
                updated_at=sf.updated_at,
            )
            dst.add(df)
            dst.flush()
            fb_map[sf.id] = df.id
            imported["feedback"] += 1

    # 4. FeedbackCategory
    src_fcs = src.query(FeedbackCategory).all()
    source_counts["feedback_categories"] = len(src_fcs)
    for sfc in src_fcs:
        fid, cid = fb_map[sfc.feedback_id], cat_map[sfc.category_id]
        if dst.query(FeedbackCategory).filter(FeedbackCategory.feedback_id == fid, FeedbackCategory.category_id == cid).first():
            skipped["feedback_categories"] += 1
        else:
            dst.add(FeedbackCategory(feedback_id=fid, category_id=cid))
            imported["feedback_categories"] += 1

    # 5. AIAnalysis
    src_ais = src.query(AIAnalysis).all()
    source_counts["a_i_analyses"] = len(src_ais)
    for sa in src_ais:
        fid = fb_map[sa.feedback_id]
        if dst.query(AIAnalysis).filter(AIAnalysis.feedback_id == fid).first():
            skipped["a_i_analyses"] += 1
        else:
            dst.add(AIAnalysis(
                feedback_id=fid, sentiment=sa.sentiment, suggested_tags=sa.suggested_tags,
                summary=sa.summary, department_suggestion=sa.department_suggestion,
                severity=sa.severity, urgency=sa.urgency,
                estimated_affected_population=sa.estimated_affected_population,
                required_expertise=sa.required_expertise, entities=sa.entities,
                confidence=sa.confidence, is_spam=sa.is_spam, is_toxic=sa.is_toxic,
                is_fallback=sa.is_fallback, model_version=sa.model_version,
                processing_status=sa.processing_status, analysis_date=sa.analysis_date,
            ))
            imported["a_i_analyses"] += 1

    # 6. PriorityAssessment
    src_pas = src.query(PriorityAssessment).all()
    source_counts["priority_assessments"] = len(src_pas)
    for sp in src_pas:
        fid = fb_map[sp.feedback_id]
        if dst.query(PriorityAssessment).filter(PriorityAssessment.feedback_id == fid).first():
            skipped["priority_assessments"] += 1
        else:
            dst.add(PriorityAssessment(
                feedback_id=fid, severity_score=sp.severity_score,
                population_score=sp.population_score, urgency_score=sp.urgency_score,
                public_safety_score=sp.public_safety_score, recurrence_score=sp.recurrence_score,
                priority_score=sp.priority_score, recommended_priority=sp.recommended_priority,
                factor_breakdown=sp.factor_breakdown, algorithm_version=sp.algorithm_version,
            ))
            imported["priority_assessments"] += 1

    # 7. PriorityDecision
    src_pds = src.query(PriorityDecision).all()
    source_counts["priority_decisions"] = len(src_pds)
    for spd in src_pds:
        fid, oid = fb_map[spd.feedback_id], user_map[spd.officer_id]
        if dst.query(PriorityDecision).filter(
            PriorityDecision.feedback_id == fid, PriorityDecision.officer_id == oid,
            PriorityDecision.final_priority == spd.final_priority,
        ).first():
            skipped["priority_decisions"] += 1
        else:
            dst.add(PriorityDecision(
                feedback_id=fid, officer_id=oid, original_score=spd.original_score,
                recommended_priority=spd.recommended_priority, final_priority=spd.final_priority,
                decision_type=spd.decision_type, reason=spd.reason, notes=spd.notes,
            ))
            imported["priority_decisions"] += 1

    # 8. FeedbackStatus
    src_fsts = src.query(FeedbackStatus).all()
    source_counts["feedback_statuses"] = len(src_fsts)
    for sfs in src_fsts:
        fid = fb_map[sfs.feedback_id]
        uid = user_map[sfs.user_id]
        if dst.query(FeedbackStatus).filter(
            FeedbackStatus.feedback_id == fid, FeedbackStatus.status == sfs.status, FeedbackStatus.comment == sfs.comment
        ).first():
            skipped["feedback_statuses"] += 1
        else:
            dst.add(FeedbackStatus(
                feedback_id=fid, status=sfs.status, admin_id=str(uid),
                comment=sfs.comment, changed_at=sfs.changed_at, user_id=uid,
            ))
            imported["feedback_statuses"] += 1

    # 9. FeedbackVote
    src_votes = src.query(FeedbackVote).all()
    source_counts["feedback_votes"] = len(src_votes)
    for sv in src_votes:
        fid, uid = fb_map[sv.feedback_id], user_map[sv.user_id]
        if dst.query(FeedbackVote).filter(FeedbackVote.feedback_id == fid, FeedbackVote.user_id == uid).first():
            skipped["feedback_votes"] += 1
        else:
            dst.add(FeedbackVote(feedback_id=fid, user_id=uid, vote=sv.vote))
            imported["feedback_votes"] += 1

    # 10. FeedbackComment (parents first, then replies)
    comment_map: dict[int, int] = {}
    src_comments = src.query(FeedbackComment).order_by(FeedbackComment.parent_id.isnot(None), FeedbackComment.id.asc()).all()
    source_counts["feedback_comments"] = len(src_comments)
    for sc in src_comments:
        fid = fb_map[sc.feedback_id]
        uid = user_map.get(sc.user_id) if sc.user_id else None
        dc = dst.query(FeedbackComment).filter(
            FeedbackComment.feedback_id == fid, FeedbackComment.user_id == uid, FeedbackComment.content == sc.content
        ).first()
        if dc:
            comment_map[sc.id] = dc.id
            skipped["feedback_comments"] += 1
        else:
            dc = FeedbackComment(
                feedback_id=fid, user_id=uid,
                parent_id=comment_map.get(sc.parent_id) if sc.parent_id else None,
                content=sc.content, is_pinned=sc.is_pinned,
            )
            dst.add(dc)
            dst.flush()
            comment_map[sc.id] = dc.id
            imported["feedback_comments"] += 1

    # 11. FeedbackFollow
    src_follows = src.query(FeedbackFollow).all()
    source_counts["feedback_follows"] = len(src_follows)
    for sfl in src_follows:
        fid, uid = fb_map[sfl.feedback_id], user_map[sfl.user_id]
        if dst.query(FeedbackFollow).filter(FeedbackFollow.feedback_id == fid, FeedbackFollow.user_id == uid).first():
            skipped["feedback_follows"] += 1
        else:
            dst.add(FeedbackFollow(feedback_id=fid, user_id=uid))
            imported["feedback_follows"] += 1

    # 12. Organizations (demo orgs matched by name)
    org_map: dict[int, int] = {}
    src_orgs = src.query(Organization).order_by(Organization.id.asc()).all()
    source_counts["organizations"] = len(src_orgs)
    for so in src_orgs:
        do = dst.query(Organization).filter(Organization.name == so.name).first()
        if do:
            org_map[so.id] = do.id
            skipped["organizations"] += 1
        else:
            do = Organization(
                name=so.name, description=so.description, org_type=so.org_type,
                verified_status=so.verified_status,
                verified_by_id=user_map.get(so.verified_by_id) if so.verified_by_id else None,
                verified_at=so.verified_at, district=so.district, state=so.state,
                latitude=so.latitude, longitude=so.longitude,
                areas_of_expertise=so.areas_of_expertise, available_resources=so.available_resources,
                is_sample_data=so.is_sample_data,
            )
            dst.add(do)
            dst.flush()
            org_map[so.id] = do.id
            imported["organizations"] += 1

    # Departments, Faculty, Labs, IndustryCapability
    dept_map: dict[int, int] = {}
    for sd in src.query(UniversityDepartment).all():
        oid = org_map[sd.organization_id]
        dd = dst.query(UniversityDepartment).filter(UniversityDepartment.organization_id == oid, UniversityDepartment.code == sd.code).first()
        if dd:
            dept_map[sd.id] = dd.id
            skipped["university_departments"] += 1
        else:
            dd = UniversityDepartment(organization_id=oid, name=sd.name, code=sd.code, verification_status=sd.verification_status)
            dst.add(dd)
            dst.flush()
            dept_map[sd.id] = dd.id
            imported["university_departments"] += 1

    for sf in src.query(FacultyProfile).all():
        oid = org_map[sf.organization_id]
        if dst.query(FacultyProfile).filter(FacultyProfile.organization_id == oid, FacultyProfile.name == sf.name).first():
            skipped["faculty_profiles"] += 1
        else:
            dst.add(FacultyProfile(
                organization_id=oid, department_id=dept_map.get(sf.department_id) if sf.department_id else None,
                name=sf.name, designation=sf.designation, expertise_areas=sf.expertise_areas,
                research_interests=sf.research_interests, verification_status=sf.verification_status,
            ))
            imported["faculty_profiles"] += 1

    for sl in src.query(Laboratory).all():
        oid = org_map[sl.organization_id]
        if dst.query(Laboratory).filter(Laboratory.organization_id == oid, Laboratory.code == sl.code).first():
            skipped["laboratories"] += 1
        else:
            dst.add(Laboratory(
                organization_id=oid, department_id=dept_map.get(sl.department_id) if sl.department_id else None,
                name=sl.name, code=sl.code, capabilities=sl.capabilities,
                equipment_list=sl.equipment_list, verification_status=sl.verification_status,
            ))
            imported["laboratories"] += 1

    for sic in src.query(IndustryCapability).all():
        oid = org_map[sic.organization_id]
        if dst.query(IndustryCapability).filter(IndustryCapability.organization_id == oid).first():
            skipped["industry_capabilities"] += 1
        else:
            dst.add(IndustryCapability(
                organization_id=oid, domains=sic.domains, tech_stack=sic.tech_stack,
                mentorship_available=sic.mentorship_available, equipment_available=sic.equipment_available,
                deployment_support=sic.deployment_support, verification_status=sic.verification_status,
            ))
            imported["industry_capabilities"] += 1

    # 13. Groups (matched by slug)
    group_map: dict[int, int] = {}
    src_groups = src.query(Group).order_by(Group.id.asc()).all()
    source_counts["groups"] = len(src_groups)
    for sg in src_groups:
        dg = dst.query(Group).filter(Group.slug == sg.slug).first()
        if dg:
            group_map[sg.id] = dg.id
            skipped["groups"] += 1
        else:
            dg = Group(
                name=sg.name, slug=sg.slug, description=sg.description, category=sg.category,
                location=sg.location, visibility=sg.visibility, creator_id=user_map[sg.creator_id],
                verification_status=sg.verification_status, verification_type=sg.verification_type,
                member_count=sg.member_count,
            )
            dst.add(dg)
            dst.flush()
            group_map[sg.id] = dg.id
            imported["groups"] += 1

    for sgm in src.query(GroupMembership).all():
        gid, uid = group_map[sgm.group_id], user_map[sgm.user_id]
        if dst.query(GroupMembership).filter(GroupMembership.group_id == gid, GroupMembership.user_id == uid).first():
            skipped["group_memberships"] += 1
        else:
            dst.add(GroupMembership(group_id=gid, user_id=uid, role=sgm.role, status=sgm.status))
            imported["group_memberships"] += 1

    for sgv in src.query(GroupVerificationRequest).all():
        gid, ruid = group_map[sgv.group_id], user_map[sgv.requested_by_id]
        if dst.query(GroupVerificationRequest).filter(GroupVerificationRequest.group_id == gid, GroupVerificationRequest.requested_by_id == ruid).first():
            skipped["group_verification_requests"] += 1
        else:
            dst.add(GroupVerificationRequest(
                group_id=gid, requested_by_id=ruid, verification_type=sgv.verification_type,
                supporting_info=sgv.supporting_info, status=sgv.status,
                reviewed_by_id=user_map.get(sgv.reviewed_by_id) if sgv.reviewed_by_id else None,
                reviewed_at=sgv.reviewed_at,
            ))
            imported["group_verification_requests"] += 1

    # 14. ProblemClusters & ClusterMembers
    cluster_map: dict[int, int] = {}
    for scl in src.query(ProblemCluster).order_by(ProblemCluster.id.asc()).all():
        dcl = dst.query(ProblemCluster).filter(ProblemCluster.name == scl.name).first()
        if dcl:
            cluster_map[scl.id] = dcl.id
            skipped["problem_clusters"] += 1
        else:
            dcl = ProblemCluster(
                name=scl.name, summary=scl.summary, domain=scl.domain, district=scl.district,
                department_assigned=scl.department_assigned, priority=scl.priority, status=scl.status,
                raw_total_population=scl.raw_total_population, deduplicated_population=scl.deduplicated_population,
                created_by_id=user_map.get(scl.created_by_id) if scl.created_by_id else None,
            )
            dst.add(dcl)
            dst.flush()
            cluster_map[scl.id] = dcl.id
            imported["problem_clusters"] += 1

    for scm in src.query(ClusterMember).all():
        cid, fid = cluster_map[scm.cluster_id], fb_map[scm.feedback_id]
        if dst.query(ClusterMember).filter(ClusterMember.cluster_id == cid, ClusterMember.feedback_id == fid).first():
            skipped["cluster_members"] += 1
        else:
            dst.add(ClusterMember(cluster_id=cid, feedback_id=fid, similarity_score=scm.similarity_score))
            imported["cluster_members"] += 1

    # 15. InnovationChallenges, SmartMatches, Teams, Proposals
    chal_map: dict[int, int] = {}
    for sch in src.query(InnovationChallenge).order_by(InnovationChallenge.id.asc()).all():
        dch = dst.query(InnovationChallenge).filter(InnovationChallenge.reference_number == sch.reference_number).first()
        if dch:
            chal_map[sch.id] = dch.id
            skipped["innovation_challenges"] += 1
        else:
            dch = InnovationChallenge(
                reference_number=sch.reference_number, title=sch.title, description=sch.description,
                domain=sch.domain, district=sch.district, priority=sch.priority,
                cluster_id=cluster_map.get(sch.cluster_id) if sch.cluster_id else None,
                created_by_id=user_map[sch.created_by_id], status=sch.status,
                required_expertise=sch.required_expertise, required_capabilities=sch.required_capabilities,
                estimated_beneficiaries=sch.estimated_beneficiaries,
            )
            dst.add(dch)
            dst.flush()
            chal_map[sch.id] = dch.id
            imported["innovation_challenges"] += 1

    for ssm in src.query(SmartMatchRecommendation).all():
        chid, oid = chal_map[ssm.challenge_id], org_map[ssm.organization_id]
        if dst.query(SmartMatchRecommendation).filter(SmartMatchRecommendation.challenge_id == chid, SmartMatchRecommendation.organization_id == oid).first():
            skipped["smart_match_recommendations"] += 1
        else:
            dst.add(SmartMatchRecommendation(
                challenge_id=chid, organization_id=oid, org_type=ssm.org_type,
                total_score=ssm.total_score, match_category=ssm.match_category,
                confidence_level=ssm.confidence_level, score_coverage=ssm.score_coverage,
                domain_match_score=ssm.domain_match_score, capability_match_score=ssm.capability_match_score,
                geographic_proximity_score=ssm.geographic_proximity_score, resource_readiness_score=ssm.resource_readiness_score,
                support_fit_score=ssm.support_fit_score, track_record_score=ssm.track_record_score,
                capacity_fit_score=ssm.capacity_fit_score, credibility_score=ssm.credibility_score,
                rank=ssm.rank, matched_capabilities=ssm.matched_capabilities,
                missing_capabilities=ssm.missing_capabilities,
                recommended_collaboration_type=ssm.recommended_collaboration_type,
                dimension_breakdown=ssm.dimension_breakdown, why_recommended=ssm.why_recommended,
                algorithm_version=ssm.algorithm_version, admin_status=ssm.admin_status,
            ))
            imported["smart_match_recommendations"] += 1

    team_map: dict[int, int] = {}
    for st in src.query(Team).order_by(Team.id.asc()).all():
        chid = chal_map.get(st.challenge_id) if st.challenge_id else None
        dt = dst.query(Team).filter(Team.name == st.name, Team.challenge_id == chid).first()
        if dt:
            team_map[st.id] = dt.id
            skipped["teams"] += 1
        else:
            dt = Team(
                name=st.name, university_id=org_map.get(st.university_id) if st.university_id else None,
                challenge_id=chid, created_by_id=user_map[st.created_by_id],
            )
            dst.add(dt)
            dst.flush()
            team_map[st.id] = dt.id
            imported["teams"] += 1

    for stm in src.query(TeamMember).all():
        tid, uid = team_map[stm.team_id], user_map[stm.user_id]
        if dst.query(TeamMember).filter(TeamMember.team_id == tid, TeamMember.user_id == uid).first():
            skipped["team_members"] += 1
        else:
            dst.add(TeamMember(team_id=tid, user_id=uid, role=stm.role, status=stm.status))
            imported["team_members"] += 1

    prop_map: dict[int, int] = {}
    for spr in src.query(Proposal).order_by(Proposal.id.asc()).all():
        chid, tid = chal_map[spr.challenge_id], team_map[spr.team_id]
        dpr = dst.query(Proposal).filter(Proposal.challenge_id == chid, Proposal.team_id == tid, Proposal.title == spr.title).first()
        if dpr:
            prop_map[spr.id] = dpr.id
            skipped["proposals"] += 1
        else:
            dpr = Proposal(
                challenge_id=chid, team_id=tid, submitted_by_id=user_map[spr.submitted_by_id],
                title=spr.title, problem_understanding=spr.problem_understanding,
                proposed_solution=spr.proposed_solution, technical_approach=spr.technical_approach,
                implementation_plan=spr.implementation_plan, expected_beneficiaries=spr.expected_beneficiaries,
                status=spr.status,
            )
            dst.add(dpr)
            dst.flush()
            prop_map[spr.id] = dpr.id
            imported["proposals"] += 1

    for srev in src.query(ProposalReview).all():
        pid, rid = prop_map[srev.proposal_id], user_map[srev.reviewer_id]
        if dst.query(ProposalReview).filter(ProposalReview.proposal_id == pid, ProposalReview.reviewer_id == rid).first():
            skipped["proposal_reviews"] += 1
        else:
            dst.add(ProposalReview(proposal_id=pid, reviewer_id=rid, decision=srev.decision, feedback=srev.feedback))
            imported["proposal_reviews"] += 1

    # 16. Projects & all child records
    proj_map: dict[int, int] = {}
    src_projs = src.query(Project).order_by(Project.id.asc()).all()
    source_counts["projects"] = len(src_projs)
    for sp in src_projs:
        dp = dst.query(Project).filter(Project.title == sp.title).first()
        if dp:
            proj_map[sp.id] = dp.id
            skipped["projects"] += 1
        else:
            dp = Project(
                challenge_id=chal_map.get(sp.challenge_id) if sp.challenge_id else None,
                proposal_id=prop_map.get(sp.proposal_id) if sp.proposal_id else None,
                team_id=team_map.get(sp.team_id) if sp.team_id else None,
                owner_user_id=user_map.get(sp.owner_user_id) if sp.owner_user_id else None,
                owner_group_id=group_map.get(sp.owner_group_id) if sp.owner_group_id else None,
                title=sp.title, description=sp.description, objectives=sp.objectives,
                category=sp.category, location=sp.location, visibility=sp.visibility,
                requires_approval=sp.requires_approval, progress_pct=sp.progress_pct,
                required_volunteers=sp.required_volunteers, required_skills=sp.required_skills,
                status=sp.status, current_irl=sp.current_irl,
                start_date=sp.start_date, target_completion_date=sp.target_completion_date,
                completed_at=sp.completed_at,
            )
            dst.add(dp)
            dst.flush()
            proj_map[sp.id] = dp.id
            imported["projects"] += 1

    for sil in src.query(ProjectIssueLink).all():
        pid, fid = proj_map[sil.project_id], fb_map[sil.feedback_id]
        if dst.query(ProjectIssueLink).filter(ProjectIssueLink.project_id == pid, ProjectIssueLink.feedback_id == fid).first():
            skipped["project_issue_links"] += 1
        else:
            dst.add(ProjectIssueLink(project_id=pid, feedback_id=fid, linked_by_id=user_map.get(sil.linked_by_id) if sil.linked_by_id else None))
            imported["project_issue_links"] += 1

    for spm in src.query(ProjectMember).all():
        pid, uid = proj_map[spm.project_id], user_map[spm.user_id]
        if dst.query(ProjectMember).filter(ProjectMember.project_id == pid, ProjectMember.user_id == uid).first():
            skipped["project_members"] += 1
        else:
            dst.add(ProjectMember(project_id=pid, user_id=uid, role=spm.role, assigned_responsibility=spm.assigned_responsibility))
            imported["project_members"] += 1

    for sva in src.query(VolunteerApplication).all():
        pid, uid = proj_map[sva.project_id], user_map[sva.user_id]
        if dst.query(VolunteerApplication).filter(VolunteerApplication.project_id == pid, VolunteerApplication.user_id == uid).first():
            skipped["volunteer_applications"] += 1
        else:
            dst.add(VolunteerApplication(
                project_id=pid, user_id=uid, message=sva.message, skills_offered=sva.skills_offered,
                availability=sva.availability, status=sva.status,
                reviewed_by_id=user_map.get(sva.reviewed_by_id) if sva.reviewed_by_id else None,
                reviewed_at=sva.reviewed_at,
            ))
            imported["volunteer_applications"] += 1

    for spt in src.query(ProjectTask).all():
        pid = proj_map[spt.project_id]
        if dst.query(ProjectTask).filter(ProjectTask.project_id == pid, ProjectTask.title == spt.title).first():
            skipped["project_tasks"] += 1
        else:
            dst.add(ProjectTask(
                project_id=pid, title=spt.title, status=spt.status,
                assigned_to_user_id=user_map.get(spt.assigned_to_user_id) if spt.assigned_to_user_id else None,
                created_by_id=user_map.get(spt.created_by_id) if spt.created_by_id else None,
            ))
            imported["project_tasks"] += 1

    for spu in src.query(ProjectUpdate).all():
        pid = proj_map[spu.project_id]
        if dst.query(ProjectUpdate).filter(ProjectUpdate.project_id == pid, ProjectUpdate.title == spu.title).first():
            skipped["project_updates"] += 1
        else:
            dst.add(ProjectUpdate(project_id=pid, author_id=user_map[spu.author_id], title=spu.title, body=spu.body))
            imported["project_updates"] += 1

    for spc in src.query(ProjectComment).all():
        pid, uid = proj_map[spc.project_id], user_map[spc.user_id]
        if dst.query(ProjectComment).filter(ProjectComment.project_id == pid, ProjectComment.user_id == uid, ProjectComment.content == spc.content).first():
            skipped["project_comments"] += 1
        else:
            dst.add(ProjectComment(project_id=pid, user_id=uid, content=spc.content))
            imported["project_comments"] += 1

    req_map: dict[int, int] = {}
    for srr in src.query(ResourceRequirement).order_by(ResourceRequirement.id.asc()).all():
        pid = proj_map[srr.project_id]
        drr = dst.query(ResourceRequirement).filter(ResourceRequirement.project_id == pid, ResourceRequirement.name == srr.name).first()
        if drr:
            req_map[srr.id] = drr.id
            skipped["resource_requirements"] += 1
        else:
            drr = ResourceRequirement(
                project_id=pid, resource_type=srr.resource_type, name=srr.name,
                quantity_needed=srr.quantity_needed, quantity_fulfilled=srr.quantity_fulfilled,
                unit=srr.unit, notes=srr.notes,
            )
            dst.add(drr)
            dst.flush()
            req_map[srr.id] = drr.id
            imported["resource_requirements"] += 1

    for src_c in src.query(ResourceContribution).all():
        rid, pid, uid = req_map[src_c.requirement_id], proj_map[src_c.project_id], user_map[src_c.contributor_user_id]
        if dst.query(ResourceContribution).filter(
            ResourceContribution.requirement_id == rid, ResourceContribution.contributor_user_id == uid, ResourceContribution.status == src_c.status
        ).first():
            skipped["resource_contributions"] += 1
        else:
            dst.add(ResourceContribution(
                requirement_id=rid, project_id=pid, contributor_user_id=uid,
                quantity=src_c.quantity, notes=src_c.notes, status=src_c.status,
            ))
            imported["resource_contributions"] += 1

    for sgpc in src.query(GroupProjectCollaboration).all():
        pid, gid = proj_map[sgpc.project_id], group_map[sgpc.group_id]
        if dst.query(GroupProjectCollaboration).filter(GroupProjectCollaboration.project_id == pid, GroupProjectCollaboration.group_id == gid).first():
            skipped["group_project_collaborations"] += 1
        else:
            dst.add(GroupProjectCollaboration(
                project_id=pid, group_id=gid, requested_by_id=user_map[sgpc.requested_by_id],
                role_description=sgpc.role_description, status=sgpc.status,
            ))
            imported["group_project_collaborations"] += 1

    for spm in src.query(ProjectMilestone).all():
        pid = proj_map[spm.project_id]
        if dst.query(ProjectMilestone).filter(ProjectMilestone.project_id == pid, ProjectMilestone.title == spm.title).first():
            skipped["project_milestones"] += 1
        else:
            dst.add(ProjectMilestone(project_id=pid, title=spm.title, target_irl=spm.target_irl, status=spm.status))
            imported["project_milestones"] += 1

    for sit in src.query(IRLTransition).all():
        pid = proj_map[sit.project_id]
        if dst.query(IRLTransition).filter(IRLTransition.project_id == pid, IRLTransition.from_irl == sit.from_irl, IRLTransition.to_irl == sit.to_irl).first():
            skipped["irl_transitions"] += 1
        else:
            dst.add(IRLTransition(
                project_id=pid, from_irl=sit.from_irl, to_irl=sit.to_irl,
                actor_id=user_map[sit.actor_id],
                approved_by_id=user_map.get(sit.approved_by_id) if sit.approved_by_id else None,
                reason=sit.reason,
            ))
            imported["irl_transitions"] += 1

    for scb in src.query(Collaboration).all():
        pid = proj_map[scb.project_id] if scb.project_id else None
        oid = org_map[scb.industry_org_id]
        if dst.query(Collaboration).filter(Collaboration.project_id == pid, Collaboration.industry_org_id == oid, Collaboration.collaboration_type == scb.collaboration_type).first():
            skipped["collaborations"] += 1
        else:
            dst.add(Collaboration(
                challenge_id=chal_map.get(scb.challenge_id) if scb.challenge_id else None,
                project_id=pid, industry_org_id=oid, collaboration_type=scb.collaboration_type,
                description=scb.description, status=scb.status,
            ))
            imported["collaborations"] += 1

    pilot_map: dict[int, int] = {}
    for spl in src.query(Pilot).order_by(Pilot.id.asc()).all():
        pid = proj_map[spl.project_id]
        dpl = dst.query(Pilot).filter(Pilot.project_id == pid, Pilot.target_community == spl.target_community).first()
        if dpl:
            pilot_map[spl.id] = dpl.id
            skipped["pilots"] += 1
        else:
            dpl = Pilot(
                project_id=pid, target_community=spl.target_community, location=spl.location,
                district=spl.district, state=spl.state, objectives=spl.objectives, status=spl.status,
            )
            dst.add(dpl)
            dst.flush()
            pilot_map[spl.id] = dpl.id
            imported["pilots"] += 1

    dep_map: dict[int, int] = {}
    for sdp in src.query(Deployment).order_by(Deployment.id.asc()).all():
        pid = proj_map[sdp.project_id]
        ddp = dst.query(Deployment).filter(Deployment.project_id == pid, Deployment.location == sdp.location, Deployment.operational_status == sdp.operational_status).first()
        if ddp:
            dep_map[sdp.id] = ddp.id
            skipped["deployments"] += 1
        else:
            ddp = Deployment(
                project_id=pid, pilot_id=pilot_map.get(sdp.pilot_id) if sdp.pilot_id else None,
                location=sdp.location, district=sdp.district, state=sdp.state,
                operational_status=sdp.operational_status, estimated_beneficiaries=sdp.estimated_beneficiaries,
                status=sdp.status,
            )
            dst.add(ddp)
            dst.flush()
            dep_map[sdp.id] = ddp.id
            imported["deployments"] += 1

    for sia in src.query(ImpactAssessment).all():
        pid = proj_map[sia.project_id]
        if dst.query(ImpactAssessment).filter(ImpactAssessment.project_id == pid, ImpactAssessment.measurement_stage == sia.measurement_stage).first():
            skipped["impact_assessments"] += 1
        else:
            dst.add(ImpactAssessment(
                project_id=pid, deployment_id=dep_map.get(sia.deployment_id) if sia.deployment_id else None,
                population_benefited_score=sia.population_benefited_score,
                problem_reduction_score=sia.problem_reduction_score,
                citizen_satisfaction_score=sia.citizen_satisfaction_score,
                sustainability_score=sia.sustainability_score,
                deployment_success_score=sia.deployment_success_score,
                total_impact_score=sia.total_impact_score,
                measurement_stage=sia.measurement_stage,
                methodology_notes=sia.methodology_notes, status=sia.status,
            ))
            imported["impact_assessments"] += 1

    # 17. Notifications
    for sn in src.query(Notification).all():
        uid = user_map[sn.user_id]
        if dst.query(Notification).filter(Notification.user_id == uid, Notification.title == sn.title).first():
            skipped["notifications"] += 1
        else:
            rid = sn.resource_id
            if sn.resource_type == "Feedback" and rid and rid.isdigit() and int(rid) in fb_map:
                rid = str(fb_map[int(rid)])
            elif sn.resource_type == "Group" and rid and rid.isdigit() and int(rid) in group_map:
                rid = str(group_map[int(rid)])
            elif sn.resource_type == "Project" and rid and rid.isdigit() and int(rid) in proj_map:
                rid = str(proj_map[int(rid)])
            dst.add(Notification(
                user_id=uid, title=sn.title, message=sn.message, type=sn.type,
                resource_type=sn.resource_type, resource_id=rid,
                is_read=sn.is_read, created_at=sn.created_at,
            ))
            imported["notifications"] += 1

    # 18. Conversations & Messages
    conv_map: dict[int, int] = {}
    for scv in src.query(Conversation).order_by(Conversation.id.asc()).all():
        uid = user_map[scv.user_id]
        dcv = dst.query(Conversation).filter(Conversation.user_id == uid, Conversation.title == scv.title).first()
        if dcv:
            conv_map[scv.id] = dcv.id
            skipped["conversations"] += 1
        else:
            dcv = Conversation(user_id=uid, title=scv.title, token_usage=scv.token_usage, last_activity_at=scv.last_activity_at)
            dst.add(dcv)
            dst.flush()
            conv_map[scv.id] = dcv.id
            imported["conversations"] += 1

    for sm in src.query(Message).order_by(Message.id.asc()).all():
        cid = conv_map[sm.conversation_id]
        if dst.query(Message).filter(Message.conversation_id == cid, Message.role == sm.role, Message.content == sm.content).first():
            skipped["messages"] += 1
        else:
            dst.add(Message(
                conversation_id=cid, role=sm.role, content=sm.content,
                meta_data=sm.meta_data, token_count=sm.token_count,
            ))
            imported["messages"] += 1

    if dry_run:
        dst.rollback()
    else:
        dst.commit()

    return {
        "source_counts": dict(source_counts),
        "imported": dict(imported),
        "skipped": dict(skipped),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Idempotent SQLite-to-Supabase migrator for Fixora")
    parser.add_argument("--source-sqlite", default="sqlite:///./fixora.db", help="Source SQLite URL")
    parser.add_argument("--target-postgres", default="", help="Explicit target PostgreSQL URL")
    parser.add_argument("--use-env-target", action="store_true", help="Use DATABASE_URL from backend/.env as target")
    parser.add_argument("--dry-run", action="store_true", help="Run inside a transaction and roll back")
    args = parser.parse_args()

    if not args.source_sqlite.startswith("sqlite:///"):
        raise RuntimeError("Source must be a local sqlite:/// URL")

    target_url = get_settings().DATABASE_URL if args.use_env_target else args.target_postgres.strip()
    if not target_url or target_url.startswith("sqlite"):
        raise RuntimeError("Target must be a PostgreSQL URL (pass --use-env-target or --target-postgres)")

    print(f"Source: {_safe_host_label(args.source_sqlite)} -> Target: {_safe_host_label(target_url)}")
    src_eng = create_engine(args.source_sqlite, connect_args={"check_same_thread": False})
    dst_eng = create_engine(target_url, pool_pre_ping=True)

    SrcSession = sessionmaker(autocommit=False, autoflush=False, bind=src_eng)
    DstSession = sessionmaker(autocommit=False, autoflush=False, bind=dst_eng)

    src = SrcSession()
    dst = DstSession()
    try:
        report = migrate(src, dst, dry_run=args.dry_run)
        mode = "DRY-RUN (rolled back)" if args.dry_run else "COMMITTED"
        print(f"Migration [{mode}] complete:")
        print("  Source counts:", report["source_counts"])
        print("  Imported:", report["imported"])
        print("  Skipped:", report["skipped"])
    except Exception:
        dst.rollback()
        raise
    finally:
        src.close()
        dst.close()


if __name__ == "__main__":
    main()

