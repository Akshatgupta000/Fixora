from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.aishe import AISHECollegeListItem, AISHEUniversityListItem


# ── Clusters ─────────────────────────────────────────────────────────────────

class ClusterMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cluster_id: int
    feedback_id: int
    similarity_score: float
    added_at: Optional[datetime] = None


class ClusterCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=255)
    summary: Optional[str] = None
    domain: str = Field(..., min_length=2, max_length=120)
    district: str = Field(default="General", max_length=120)
    department_assigned: Optional[str] = None
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    feedback_ids: list[int] = Field(default_factory=list)


class ClusterUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=3, max_length=255)
    summary: Optional[str] = None
    status: Optional[Literal["proposed", "reviewed", "active", "resolved", "archived"]] = None
    priority: Optional[Literal["low", "medium", "high", "critical"]] = None
    department_assigned: Optional[str] = None
    review_notes: Optional[str] = None


class ClusterSplitRequest(BaseModel):
    feedback_ids: list[int] = Field(..., min_length=1)
    new_name: str = Field(..., min_length=3, max_length=255)


class ClusterOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    summary: Optional[str] = None
    domain: str
    district: str
    department_assigned: Optional[str] = None
    priority: str
    status: str
    raw_total_population: int = 0
    deduplicated_population: int = 0
    review_notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    members: list[ClusterMemberOut] = Field(default_factory=list)


# ── Organizations, Universities, Faculty, Labs & Industry ────────────────────

class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    head_of_department: Optional[str] = None
    source: str = "organization_profile"
    source_url: Optional[str] = Field(None, max_length=500)
    verification_status: str = "PENDING"


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None
    head_of_department: Optional[str] = None
    source_url: Optional[str] = Field(None, max_length=500)
    is_archived: Optional[bool] = None


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    name: str
    code: str
    description: Optional[str] = None
    head_of_department: Optional[str] = None
    source: str = "organization_profile"
    source_url: Optional[str] = None
    verification_status: str = "PENDING"
    verification_notes: Optional[str] = None
    verified_by_id: Optional[int] = None
    verified_at: Optional[datetime] = None
    is_archived: bool = False


class FacultyCreate(BaseModel):
    department_id: Optional[int] = None
    name: str = Field(..., min_length=2, max_length=255)
    designation: str = "Professor"
    expertise_areas: list[str] = Field(default_factory=list)
    research_interests: list[str] = Field(default_factory=list)
    bio: Optional[str] = None
    publication_count: int = Field(default=0, ge=0)
    citations_count: int = Field(default=0, ge=0)
    previous_deployment_count: int = Field(default=0, ge=0)
    source: str = "organization_profile"
    source_url: Optional[str] = Field(None, max_length=500)


class FacultyUpdate(BaseModel):
    department_id: Optional[int] = None
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    designation: Optional[str] = None
    expertise_areas: Optional[list[str]] = None
    research_interests: Optional[list[str]] = None
    bio: Optional[str] = None
    publication_count: Optional[int] = Field(None, ge=0)
    citations_count: Optional[int] = Field(None, ge=0)
    previous_deployment_count: Optional[int] = Field(None, ge=0)
    source_url: Optional[str] = Field(None, max_length=500)
    is_archived: Optional[bool] = None


class FacultyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    department_id: Optional[int] = None
    name: str
    designation: str
    expertise_areas: list[str] = Field(default_factory=list)
    research_interests: list[str] = Field(default_factory=list)
    bio: Optional[str] = None
    publication_count: int = 0
    citations_count: int = 0
    previous_deployment_count: int = 0
    source: str = "organization_profile"
    source_url: Optional[str] = None
    verification_status: str = "PENDING"
    verification_notes: Optional[str] = None
    verified_by_id: Optional[int] = None
    verified_at: Optional[datetime] = None
    is_archived: bool = False


class LaboratoryCreate(BaseModel):
    department_id: Optional[int] = None
    name: str = Field(..., min_length=2, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    capabilities: list[str] = Field(default_factory=list)
    equipment_list: list[str] = Field(default_factory=list)
    facility_description: Optional[str] = None
    source: str = "organization_profile"
    source_url: Optional[str] = Field(None, max_length=500)
    verification_status: str = "PENDING"


class LaboratoryUpdate(BaseModel):
    department_id: Optional[int] = None
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    capabilities: Optional[list[str]] = None
    equipment_list: Optional[list[str]] = None
    facility_description: Optional[str] = None
    source_url: Optional[str] = Field(None, max_length=500)
    is_archived: Optional[bool] = None


class LaboratoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    department_id: Optional[int] = None
    name: str
    code: str
    capabilities: list[str] = Field(default_factory=list)
    equipment_list: list[str] = Field(default_factory=list)
    facility_description: Optional[str] = None
    source: str = "organization_profile"
    source_url: Optional[str] = None
    verification_status: str = "PENDING"
    verification_notes: Optional[str] = None
    verified_by_id: Optional[int] = None
    verified_at: Optional[datetime] = None
    is_archived: bool = False


class IndustryCapabilityUpsert(BaseModel):
    domains: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    mentorship_available: bool = True
    funding_available: bool = False
    equipment_available: bool = False
    api_access_available: bool = False
    deployment_support: bool = True
    details: Optional[dict[str, Any]] = None
    source: str = "organization_profile"
    source_url: Optional[str] = Field(None, max_length=500)


class IndustryCapabilityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    domains: list[str] = Field(default_factory=list)
    tech_stack: list[str] = Field(default_factory=list)
    mentorship_available: bool
    funding_available: bool
    equipment_available: bool
    api_access_available: bool
    deployment_support: bool
    details: Optional[dict[str, Any]] = None
    source: str = "organization_profile"
    source_url: Optional[str] = None
    verification_status: str = "PENDING_VERIFICATION"
    verification_notes: Optional[str] = None
    verified_by_id: Optional[int] = None
    verified_at: Optional[datetime] = None


class CapabilityVerificationRequest(BaseModel):
    status: Literal["UNVERIFIED", "PENDING_VERIFICATION", "VERIFIED", "REJECTED"]
    verification_notes: Optional[str] = Field(None, max_length=1500)


class CapabilityCsvImportRequest(BaseModel):
    csv_text: str = Field(..., min_length=5)
    source_label: str = Field(default="csv_import", max_length=60)


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = None
    org_type: Literal["university", "government_dept", "industry_company", "startup", "csr_org"] = "university"
    website: Optional[str] = Field(None, max_length=255)
    contact_email: Optional[str] = Field(None, max_length=255)
    contact_phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=120)
    district: str = Field(default="General", min_length=1, max_length=120)
    state: str = Field(default="General", min_length=1, max_length=120)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    areas_of_expertise: list[str] = Field(default_factory=list)
    available_resources: list[str] = Field(default_factory=list)
    capacity_status: Literal["available", "limited", "at_capacity", "unavailable"] = "available"
    max_active_projects: int = Field(default=5, ge=1, le=100)
    available_for_matching: bool = True
    aishe_university_id: Optional[int] = None
    aishe_code: Optional[str] = Field(None, max_length=32)
    departments: list[DepartmentCreate] = Field(default_factory=list)
    faculty_profiles: list[FacultyCreate] = Field(default_factory=list)
    laboratories: list[LaboratoryCreate] = Field(default_factory=list)
    industry_capability: Optional[IndustryCapabilityUpsert] = None

    @model_validator(mode="after")
    def validate_org_specific_fields(self) -> "OrganizationCreate":
        if not self.name.strip():
            raise ValueError("Organization name cannot be blank.")
        if not self.district.strip():
            raise ValueError("District cannot be blank.")
        if not self.state.strip():
            raise ValueError("State cannot be blank.")
        if self.org_type != "university" and (self.aishe_university_id is not None or (self.aishe_code and self.aishe_code.strip())):
            raise ValueError("AISHE university linking is only supported for university organizations.")
        if self.org_type != "university" and (self.departments or self.faculty_profiles or self.laboratories):
            raise ValueError("Departments, faculty profiles, and laboratories are only valid for university organizations.")
        return self


class OrganizationPublicOut(BaseModel):
    """Public-safe organization representation (excludes private contact and internal review fields)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    org_type: str
    verified_status: str
    website: Optional[str] = None
    address: Optional[str] = None
    district: str
    state: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    areas_of_expertise: Optional[list[str]] = Field(default_factory=list)
    available_resources: Optional[list[str]] = Field(default_factory=list)
    capacity_status: str = "available"
    max_active_projects: int = 5
    available_for_matching: bool = True
    is_sample_data: bool = False
    aishe_university_id: Optional[int] = None
    aishe_college_id: Optional[int] = None
    aishe_university: Optional[AISHEUniversityListItem] = None
    aishe_college: Optional[AISHECollegeListItem] = None
    departments: list[DepartmentOut] = Field(default_factory=list)
    faculty_profiles: list[FacultyOut] = Field(default_factory=list)
    laboratories: list[LaboratoryOut] = Field(default_factory=list)
    industry_capability: Optional[IndustryCapabilityOut] = None


class OrganizationOut(OrganizationPublicOut):
    """Admin organization representation (includes private contact and verification audit fields)."""

    verified_by_id: Optional[int] = None
    verified_at: Optional[datetime] = None
    verification_notes: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


class OrganizationFromAISHERequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = None
    website: Optional[str] = Field(None, max_length=255)
    contact_email: Optional[str] = Field(None, max_length=255)
    contact_phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = Field(None, max_length=500)
    city: Optional[str] = Field(None, max_length=120)
    district: Optional[str] = Field(None, max_length=120)
    state: Optional[str] = Field(None, max_length=120)
    areas_of_expertise: list[str] = Field(default_factory=list)
    available_resources: list[str] = Field(default_factory=list)
    capacity_status: Literal["available", "limited", "at_capacity", "unavailable"] = "available"
    max_active_projects: int = Field(default=5, ge=1, le=100)
    available_for_matching: bool = True
    initial_status: Literal["DRAFT", "PENDING_VERIFICATION"] = "PENDING_VERIFICATION"
    idempotent: bool = False
    departments: list[DepartmentCreate] = Field(default_factory=list)
    faculty_profiles: list[FacultyCreate] = Field(default_factory=list)
    laboratories: list[LaboratoryCreate] = Field(default_factory=list)
    industry_capability: Optional[IndustryCapabilityUpsert] = None


class OrganizationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = None
    website: Optional[str] = Field(None, max_length=255)
    contact_email: Optional[str] = Field(None, max_length=255)
    contact_phone: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = Field(None, max_length=500)
    district: Optional[str] = Field(None, min_length=1, max_length=120)
    state: Optional[str] = Field(None, min_length=1, max_length=120)
    areas_of_expertise: Optional[list[str]] = None
    available_resources: Optional[list[str]] = None
    capacity_status: Optional[Literal["available", "limited", "at_capacity", "unavailable"]] = None
    max_active_projects: Optional[int] = Field(None, ge=1, le=100)
    available_for_matching: Optional[bool] = None
    trigger_re_review: bool = False


class OrganizationVerificationRequest(BaseModel):
    status: Literal["DRAFT", "PENDING_VERIFICATION", "VERIFIED", "REJECTED", "SUSPENDED"]
    verification_notes: Optional[str] = Field(None, max_length=2000)


# ── Challenges & Matching ────────────────────────────────────────────────────

class ChallengeCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10)
    problem_statement: Optional[str] = None
    domain: str = Field(..., min_length=2, max_length=120)
    subdomain: Optional[str] = None
    department: Optional[str] = None
    district: str = "General"
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    priority: Literal["low", "medium", "high", "critical"] = "high"
    source_feedback_id: Optional[int] = None
    cluster_id: Optional[int] = None
    eligibility: Optional[str] = None
    evaluation_criteria: Optional[list[str]] = None
    submission_deadline: Optional[datetime] = None
    required_expertise: list[str] = Field(default_factory=list)
    estimated_beneficiaries: int = Field(default=0, ge=0)


class ChallengeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reference_number: str
    title: str
    description: str
    problem_statement: Optional[str] = None
    domain: str
    subdomain: Optional[str] = None
    department: Optional[str] = None
    district: str
    priority: str
    source_feedback_id: Optional[int] = None
    cluster_id: Optional[int] = None
    status: str
    eligibility: Optional[str] = None
    evaluation_criteria: Optional[list[str]] = None
    submission_deadline: Optional[datetime] = None
    required_expertise: list[str] = Field(default_factory=list)
    required_capabilities: list[str] = Field(default_factory=list)
    suggested_org_types: list[str] = Field(default_factory=list)
    complexity_level: str = "medium"
    ai_summary: Optional[str] = None
    estimated_beneficiaries: int = 0
    created_at: Optional[datetime] = None


# ── Teams & Proposals ────────────────────────────────────────────────────────

class TeamCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    university_id: Optional[int] = None
    challenge_id: Optional[int] = None


class TeamMemberAdd(BaseModel):
    user_id: int
    role: Literal["student_lead", "student_member", "faculty_mentor"] = "student_member"


class TeamMemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    team_id: int
    user_id: int
    role: str
    status: str


class TeamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    university_id: Optional[int] = None
    challenge_id: Optional[int] = None
    created_by_id: int
    created_at: Optional[datetime] = None
    members: list[TeamMemberOut] = Field(default_factory=list)


class ProposalCreate(BaseModel):
    challenge_id: int
    team_id: int
    title: str = Field(..., min_length=3, max_length=255)
    problem_understanding: str = Field(..., min_length=10)
    proposed_solution: str = Field(..., min_length=10)
    technical_approach: str = Field(..., min_length=10)
    required_resources: Optional[str] = None
    expected_beneficiaries: int = Field(default=0, ge=0)
    implementation_plan: str = Field(..., min_length=10)
    estimated_timeline: Optional[str] = None
    expected_impact: Optional[str] = None
    risks_and_limitations: Optional[str] = None


class ProposalReviewCreate(BaseModel):
    decision: Literal["approved", "rejected", "revision_requested"]
    feedback: str = Field(..., min_length=3, max_length=2000)


class ProposalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: int
    team_id: int
    submitted_by_id: int
    title: str
    problem_understanding: str
    proposed_solution: str
    technical_approach: str
    required_resources: Optional[str] = None
    expected_beneficiaries: int = 0
    implementation_plan: str
    estimated_timeline: Optional[str] = None
    expected_impact: Optional[str] = None
    status: str
    version: int = 1
    created_at: Optional[datetime] = None


# ── Projects, Milestones, IRL, Collaborations, Pilots, Deployments, Impact ───

class ProjectCreate(BaseModel):
    challenge_id: int
    proposal_id: Optional[int] = None
    team_id: int
    title: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = None
    department: Optional[str] = None
    repository_url: Optional[str] = None
    prototype_url: Optional[str] = None
    documentation_url: Optional[str] = None


class ProjectUpdate(BaseModel):
    status: Optional[Literal["active", "pilot", "completed", "on_hold"]] = None
    repository_url: Optional[str] = None
    prototype_url: Optional[str] = None
    documentation_url: Optional[str] = None
    completion_report: Optional[str] = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    challenge_id: Optional[int] = None
    proposal_id: Optional[int] = None
    team_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    department: Optional[str] = None
    status: str
    current_irl: str
    repository_url: Optional[str] = None
    prototype_url: Optional[str] = None
    documentation_url: Optional[str] = None
    completion_report: Optional[str] = None
    created_at: Optional[datetime] = None


class MilestoneCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: Optional[str] = None
    target_irl: str = "IRL_2"
    deliverable_url: Optional[str] = None


class MilestoneReview(BaseModel):
    status: Literal["in_progress", "submitted", "approved", "rejected"]
    notes: Optional[str] = None
    deliverable_url: Optional[str] = None


class MilestoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    title: str
    description: Optional[str] = None
    target_irl: str
    status: str
    deliverable_url: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None


class IRLAdvanceRequest(BaseModel):
    target_irl: Literal[
        "IRL_0", "IRL_1", "IRL_2", "IRL_3", "IRL_4",
        "IRL_5", "IRL_6", "IRL_7", "IRL_8", "IRL_9",
    ]
    reason: str = Field(..., min_length=3, max_length=1000)
    evidence_summary: Optional[str] = None


class CollaborationCreate(BaseModel):
    challenge_id: Optional[int] = None
    project_id: Optional[int] = None
    industry_org_id: int
    collaboration_type: Literal["mentorship", "funding", "tech_apis", "equipment", "testing", "deployment"] = "mentorship"
    description: str = Field(..., min_length=5)
    resource_commitment: Optional[str] = None


class PilotCreate(BaseModel):
    target_community: str = Field(..., min_length=2, max_length=255)
    location: str = Field(..., min_length=2, max_length=255)
    district: str = "General"
    objectives: str = Field(..., min_length=5)
    baseline_measurements: Optional[dict[str, Any]] = None


class DeploymentCreate(BaseModel):
    pilot_id: Optional[int] = None
    location: str = Field(..., min_length=2, max_length=255)
    district: str = "General"
    responsible_org_id: Optional[int] = None
    operational_status: Literal["proposed", "active", "suspended", "completed"] = "proposed"
    estimated_beneficiaries: int = Field(default=0, ge=0)
    sustainability_plan: Optional[str] = None
    evidence_summary: Optional[str] = None
    lessons_learned: Optional[str] = None


class ImpactCreate(BaseModel):
    deployment_id: Optional[int] = None
    target_population: int = Field(default=500, gt=0)
    raw_beneficiaries_count: int = Field(default=0, ge=0)
    verified_beneficiaries_count: int = Field(default=0, ge=0)
    baseline_value: Optional[float] = None
    post_deployment_value: Optional[float] = None
    citizen_satisfaction_avg: Optional[float] = Field(None, ge=1.0, le=5.0)
    sustainability_rating: Optional[float] = Field(None, ge=0.0, le=100.0)
    has_sustainability_plan: bool = False
    is_deployment_active: bool = False
    measurement_stage: Literal["PLANNED", "ESTIMATED", "MEASURED", "VERIFIED"] = "ESTIMATED"
    methodology_notes: Optional[str] = None
    evidence_links: list[str] = Field(default_factory=list)


class ImpactVerifyRequest(BaseModel):
    status: Literal["verified", "rejected"]
    verification_notes: str = Field(..., min_length=3, max_length=1000)
    verified_beneficiaries_count: Optional[int] = Field(None, ge=0)


# ── Notifications & Audit ────────────────────────────────────────────────────

class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    message: str
    type: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    is_read: bool
    created_at: Optional[datetime] = None


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_id: Optional[int] = None
    actor_role: str
    action: str
    resource_type: str
    resource_id: str
    before_state: Optional[dict[str, Any]] = None
    after_state: Optional[dict[str, Any]] = None
    reason: Optional[str] = None
    created_at: Optional[datetime] = None

