from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# ── User Community / Volunteer Profile ───────────────────────────────────────


class CommunityProfileUpdate(BaseModel):
    bio: Optional[str] = Field(None, max_length=1500)
    location: Optional[str] = Field(None, max_length=255)
    skills: Optional[list[str]] = None
    interests: Optional[list[str]] = None
    availability: Optional[str] = Field(None, max_length=120)


# ── Groups & Communities ─────────────────────────────────────────────────────


class GroupCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    slug: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = Field(None, max_length=3000)
    category: Literal[
        "local_community",
        "university",
        "ngo",
        "residential_society",
        "student_club",
        "environmental",
        "youth_organization",
        "interest_based",
        "other",
    ] = "local_community"
    location: Optional[str] = Field(None, max_length=255)
    visibility: Literal["public", "private"] = "public"
    logo_url: Optional[str] = Field(None, max_length=500)
    cover_image_url: Optional[str] = Field(None, max_length=500)
    rules: Optional[str] = Field(None, max_length=3000)
    social_links: Optional[dict[str, str]] = None


class GroupUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = Field(None, max_length=3000)
    category: Optional[
        Literal[
            "local_community",
            "university",
            "ngo",
            "residential_society",
            "student_club",
            "environmental",
            "youth_organization",
            "interest_based",
            "other",
        ]
    ] = None
    location: Optional[str] = Field(None, max_length=255)
    visibility: Optional[Literal["public", "private"]] = None
    logo_url: Optional[str] = Field(None, max_length=500)
    cover_image_url: Optional[str] = Field(None, max_length=500)
    rules: Optional[str] = Field(None, max_length=3000)
    social_links: Optional[dict[str, str]] = None


class GroupOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: Optional[str] = None
    logo_url: Optional[str] = None
    cover_image_url: Optional[str] = None
    category: str
    location: Optional[str] = None
    visibility: str
    creator_id: int
    organization_id: Optional[int] = None
    verification_status: str
    verification_type: Optional[str] = None
    rules: Optional[str] = None
    social_links: Optional[dict[str, Any]] = None
    member_count: int
    created_at: Optional[datetime] = None


class GroupMemberOut(BaseModel):
    id: int
    group_id: int
    user_id: int
    user_name: str
    role: str
    status: str
    created_at: Optional[datetime] = None


class GroupMembershipReview(BaseModel):
    decision: Literal["approve", "reject"]


class GroupMemberRoleUpdate(BaseModel):
    role: Literal["owner", "admin", "project_lead", "coordinator", "member"]


class GroupVerificationCreate(BaseModel):
    verification_type: Literal[
        "university_affiliated",
        "registered_ngo",
        "residential_society",
        "registered_organization",
        "other_institution",
    ]
    supporting_info: str = Field(..., min_length=10, max_length=3000)
    legal_registration_ref: Optional[str] = Field(None, max_length=255)


class GroupVerificationReview(BaseModel):
    decision: Literal["approve", "reject"]
    review_notes: Optional[str] = Field(None, max_length=1000)


class GroupVerificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    group_id: int
    requested_by_id: int
    verification_type: str
    supporting_info: str
    legal_registration_ref: Optional[str] = None
    status: str
    reviewed_by_id: Optional[int] = None
    review_notes: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: Optional[datetime] = None


# ── Community Projects, Volunteers & Resources ───────────────────────────────


class CommunityProjectCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=5000)
    objectives: Optional[str] = Field(None, max_length=3000)
    category: Optional[str] = Field(None, max_length=100)
    location: Optional[str] = Field(None, max_length=255)
    visibility: Literal["public", "private"] = "public"
    requires_approval: bool = True
    required_volunteers: int = Field(0, ge=0, le=10000)
    required_skills: list[str] = Field(default_factory=list)
    cover_image_url: Optional[str] = Field(None, max_length=500)
    owner_group_id: Optional[int] = None
    target_completion_date: Optional[datetime] = None
    issue_ids: list[int] = Field(default_factory=list)


class CommunityProjectUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=5000)
    objectives: Optional[str] = Field(None, max_length=3000)
    category: Optional[str] = Field(None, max_length=100)
    location: Optional[str] = Field(None, max_length=255)
    status: Optional[
        Literal[
            "draft",
            "open_for_volunteers",
            "planning",
            "in_progress",
            "on_hold",
            "completed",
            "cancelled",
            "active",
        ]
    ] = None
    progress_pct: Optional[int] = Field(None, ge=0, le=100)
    requires_approval: Optional[bool] = None
    required_volunteers: Optional[int] = Field(None, ge=0, le=10000)
    required_skills: Optional[list[str]] = None
    transfer_to_group_id: Optional[int] = None
    completion_report: Optional[str] = Field(None, max_length=5000)


class VolunteerApplyRequest(BaseModel):
    message: Optional[str] = Field(None, max_length=1500)
    skills_offered: list[str] = Field(default_factory=list)
    availability: Optional[str] = Field(None, max_length=120)


class VolunteerReviewRequest(BaseModel):
    decision: Literal["accept", "reject"]
    assigned_responsibility: Optional[str] = Field(None, max_length=255)
    review_notes: Optional[str] = Field(None, max_length=1000)


class ProjectTaskCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    assigned_to_user_id: Optional[int] = None
    due_date: Optional[datetime] = None


class ProjectTaskUpdate(BaseModel):
    status: Optional[Literal["todo", "in_progress", "done"]] = None
    assigned_to_user_id: Optional[int] = None
    title: Optional[str] = Field(None, min_length=2, max_length=255)


class ProjectUpdateCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    body: str = Field(..., min_length=2, max_length=4000)
    before_image_url: Optional[str] = Field(None, max_length=500)
    after_image_url: Optional[str] = Field(None, max_length=500)


class ResourceRequirementCreate(BaseModel):
    resource_type: Literal[
        "volunteer_hours",
        "equipment",
        "materials",
        "professional_skills",
        "transportation",
        "venue",
        "financial",
        "other",
    ] = "other"
    name: str = Field(..., min_length=2, max_length=255)
    quantity_needed: int = Field(1, ge=1, le=100000)
    unit: Optional[str] = Field(None, max_length=60)
    notes: Optional[str] = Field(None, max_length=1000)


class ResourceContributionCreate(BaseModel):
    quantity: int = Field(1, ge=1, le=100000)
    contributor_group_id: Optional[int] = None
    notes: Optional[str] = Field(None, max_length=1000)


class ResourceContributionStatusUpdate(BaseModel):
    status: Literal["confirmed", "delivered", "cancelled"]


class GroupCollaborationRequestCreate(BaseModel):
    group_id: int
    role_description: Optional[str] = Field(None, max_length=255)


class GroupCollaborationRespond(BaseModel):
    decision: Literal["accept", "reject"]

