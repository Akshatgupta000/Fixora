"""Pydantic schemas for Smart Matching & Collaboration Workflow."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class CapabilityExtractRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10)
    domain: Optional[str] = None
    subdomain: Optional[str] = None
    problem_statement: Optional[str] = None


class CapabilityExtractOut(BaseModel):
    domain: str
    subdomain: str
    required_capabilities: list[str]
    suggested_org_types: list[str]
    complexity_level: str
    ai_summary: str


class ChallengeFromSourceRequest(BaseModel):
    feedback_id: Optional[int] = None
    cluster_id: Optional[int] = None
    title_override: Optional[str] = Field(None, min_length=3, max_length=255)
    priority_override: Optional[Literal["low", "medium", "high", "critical"]] = None


class SmartMatchRunRequest(BaseModel):
    org_types: Optional[list[Literal["university", "industry_company", "startup", "csr_org"]]] = None
    district: Optional[str] = None
    state: Optional[str] = None
    verified_only: bool = False
    aishe_linked_only: bool = False
    min_score: float = Field(default=0.0, ge=0.0, le=100.0)


class SmartMatchReviewRequest(BaseModel):
    admin_status: Literal["pending_review", "shortlisted", "approved", "rejected"]
    review_notes: Optional[str] = Field(None, max_length=1500)


class CollaborationFromMatchRequest(BaseModel):
    collaboration_type: Literal[
        "RESEARCH",
        "PROTOTYPE",
        "PILOT",
        "FUNDING",
        "DEPLOYMENT",
        "MENTORSHIP",
        "JOINT_CONSORTIUM",
    ] = "RESEARCH"
    description: str = Field(..., min_length=5, max_length=3000)
    resource_commitment: Optional[str] = Field(None, max_length=2000)
    auto_approve: bool = False
    target_start_date: Optional[datetime] = None
    target_end_date: Optional[datetime] = None


COLLABORATION_STATUSES = (
    "DRAFT",
    "PENDING_APPROVAL",
    "APPROVED",
    "ACCEPTED_BY_PARTNER",
    "IN_PROGRESS",
    "PILOT",
    "COMPLETED",
    "REJECTED",
    "CANCELLED",
    "ON_HOLD",
)


class CollaborationTransitionRequest(BaseModel):
    status: Literal[
        "DRAFT",
        "PENDING_APPROVAL",
        "APPROVED",
        "ACCEPTED_BY_PARTNER",
        "IN_PROGRESS",
        "PILOT",
        "COMPLETED",
        "REJECTED",
        "CANCELLED",
        "ON_HOLD",
    ]
    status_notes: Optional[str] = Field(None, max_length=2000)
    create_project: bool = False
    project_title: Optional[str] = Field(None, min_length=3, max_length=255)


class CollaborationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: Optional[int] = None
    challenge_title: Optional[str] = None
    project_id: Optional[int] = None
    industry_org_id: int
    organization_name: Optional[str] = None
    organization_type: Optional[str] = None
    smart_match_id: Optional[int] = None
    proposed_by_type: str
    collaboration_type: str
    description: str
    resource_commitment: Optional[str] = None
    status: str
    status_notes: Optional[str] = None
    approved_at: Optional[datetime] = None
    partner_responded_at: Optional[datetime] = None
    target_start_date: Optional[datetime] = None
    target_end_date: Optional[datetime] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
