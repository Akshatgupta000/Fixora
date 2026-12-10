from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class UserBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: Optional[str] = None
    role: Optional[str] = None


class AIAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    feedback_id: int
    sentiment: str
    suggested_tags: list[str] = Field(default_factory=list)
    summary: Optional[str] = None
    department_suggestion: Optional[str] = None
    severity: Optional[str] = None
    urgency: Optional[str] = None
    estimated_affected_population: int = 0
    required_expertise: Optional[list[str]] = Field(default_factory=list)
    confidence: float = 0.0
    is_spam: bool = False
    is_toxic: bool = False
    is_fallback: bool = True
    model_version: str = "fallback-v1"
    processing_status: str = "completed"
    analysis_date: Optional[datetime] = None


class PriorityAssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    feedback_id: int
    severity_score: float
    population_score: float
    urgency_score: float
    public_safety_score: float
    recurrence_score: float
    priority_score: float
    recommended_priority: str
    factor_breakdown: list[dict[str, Any]] = Field(default_factory=list)
    algorithm_version: str
    created_at: Optional[datetime] = None


class PriorityDecisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    feedback_id: int
    officer_id: int
    original_score: Optional[float] = None
    recommended_priority: str
    final_priority: str
    decision_type: str
    reason: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None


class PriorityOverrideRequest(BaseModel):
    final_priority: Literal["low", "medium", "high", "critical"]
    reason: str = Field(..., min_length=3, max_length=1000)
    notes: Optional[str] = None


class FeedbackStatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    feedback_id: int
    status: str
    admin_id: str
    comment: str
    changed_at: Optional[datetime] = None
    user_id: int


class FeedbackStatusCreate(BaseModel):
    feedback_id: int
    status: Literal[
        "submitted",
        "under_review",
        "verified",
        "assigned",
        "in_progress",
        "resolved",
        "implemented",
        "rejected",
        "reopened",
    ]
    comment: str = Field(..., min_length=3, max_length=2000)
    department_assigned: Optional[str] = None
    assigned_officer_id: Optional[int] = None


class FeedbackCommentCreate(BaseModel):
    content: str = Field(..., min_length=2, max_length=5000)
    parent_id: Optional[int] = None


class FeedbackCommentUpdate(BaseModel):
    content: str = Field(..., min_length=2, max_length=5000)


class FeedbackCommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    feedback_id: int
    user_id: Optional[int] = None
    parent_id: Optional[int] = None
    content: str
    is_pinned: bool = False
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    user: Optional[UserBrief] = None
    replies: list["FeedbackCommentOut"] = Field(default_factory=list)


class FeedbackVoteCreate(BaseModel):
    feedback_id: int
    vote: Literal["upvote", "downvote"]


class VoteCountsOut(BaseModel):
    upvotes: int
    downvotes: int
    total: int
    userVote: Optional[str] = None


class FeedbackCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=10)
    location: Optional[str] = Field(None, max_length=255)
    service: Optional[str] = Field(None, max_length=255)
    feedback_type: Literal["suggestion", "complaint", "question", "compliment", "problem", "praise"] = "suggestion"
    is_public: bool = False
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    address: Optional[str] = Field(None, max_length=255)
    domain: Optional[str] = Field(None, max_length=120)
    subdomain: Optional[str] = Field(None, max_length=120)
    district: Optional[str] = Field(None, max_length=120)
    severity: Optional[Literal["low", "medium", "high", "critical"]] = "medium"
    urgency_level: Optional[Literal["low", "medium", "high", "critical"]] = None
    estimated_affected_population: int = Field(default=0, ge=0)
    public_safety_concern: bool = False
    recurrence: Optional[Literal["once", "recurring_daily", "recurring_weekly", "recurring_seasonal", "continuous"]] = "once"

    @model_validator(mode="after")
    def validate_coordinates_pair(self) -> "FeedbackCreate":
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together.")
        return self


class FeedbackUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    body: Optional[str] = Field(None, min_length=10)
    location: Optional[str] = None
    service: Optional[str] = None
    feedback_type: Optional[Literal["suggestion", "complaint", "question", "compliment", "problem", "praise"]] = None
    is_public: Optional[bool] = None
    status: Optional[
        Literal[
            "submitted",
            "under_review",
            "verified",
            "assigned",
            "in_progress",
            "resolved",
            "implemented",
            "rejected",
            "reopened",
        ]
    ] = None
    department_assigned: Optional[str] = None
    urgency_level: Optional[Literal["low", "medium", "high", "critical"]] = None
    severity: Optional[Literal["low", "medium", "high", "critical"]] = None
    domain: Optional[str] = None
    district: Optional[str] = None
    estimated_affected_population: Optional[int] = Field(None, ge=0)
    public_safety_concern: Optional[bool] = None
    recurrence: Optional[Literal["once", "recurring_daily", "recurring_weekly", "recurring_seasonal", "continuous"]] = None
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    address: Optional[str] = Field(None, max_length=255)


class FeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    body: str
    location: Optional[str] = None
    tracking_code: Optional[str] = None
    service: Optional[str] = None
    is_public: bool = False
    sentiment: Optional[str] = None
    status: Optional[str] = "under_review"
    feedback_type: Optional[str] = "suggestion"
    urgency_level: Optional[str] = None
    intent: Optional[str] = None
    topic_cluster: Optional[str] = None
    department_assigned: Optional[str] = None
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    address: Optional[str] = Field(None, max_length=255)
    domain: Optional[str] = None
    subdomain: Optional[str] = None
    district: Optional[str] = None
    severity: Optional[str] = None
    image_url: Optional[str] = None
    estimated_affected_population: int = 0
    public_safety_concern: bool = False
    recurrence: Optional[str] = None
    assigned_officer_id: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    user: Optional[UserBrief] = None
    ai_analysis: Optional[AIAnalysisOut] = None
    priority_assessment: Optional[PriorityAssessmentOut] = None
    priority_decisions: list[PriorityDecisionOut] = Field(default_factory=list)
    comments_count: int = 0
    upvotes_count: int = 0
    downvotes_count: int = 0
    comments: list[FeedbackCommentOut] = Field(default_factory=list)
    feedback_statuses: list[FeedbackStatusOut] = Field(default_factory=list)


class PaginationMeta(BaseModel):
    current_page: int
    last_page: int
    per_page: int
    total: int


class PaginatedFeedbackResponse(BaseModel):
    data: list[FeedbackOut]
    meta: PaginationMeta


class MapFeedbackOut(BaseModel):
    id: int
    title: str
    body: str
    location: Optional[str] = None
    feedback_type: Optional[str] = None
    latitude: float
    longitude: float
    sentiment: Optional[str] = None
    urgency_level: Optional[str] = None
    department_assigned: Optional[str] = None
    status: Optional[str] = None
    image_url: Optional[str] = None
    created_at: str
    user: dict[str, Any]
    analysis: dict[str, Any]

