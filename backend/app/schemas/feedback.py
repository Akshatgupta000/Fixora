from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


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
    analysis_date: Optional[datetime] = None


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
    status: Literal["under_review", "resolved", "implemented"]
    comment: str = Field(..., min_length=3, max_length=2000)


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
    location: Optional[str] = None
    service: Optional[str] = None
    feedback_type: Literal["suggestion", "complaint", "question", "compliment", "problem", "praise"] = "suggestion"
    is_public: bool = False
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None


class FeedbackUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    body: Optional[str] = Field(None, min_length=10)
    location: Optional[str] = None
    service: Optional[str] = None
    feedback_type: Optional[Literal["suggestion", "complaint", "question", "compliment", "problem", "praise"]] = None
    is_public: Optional[bool] = None
    status: Optional[Literal["under_review", "resolved", "implemented"]] = None
    department_assigned: Optional[str] = None
    urgency_level: Optional[Literal["low", "medium", "high", "critical"]] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None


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
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    user: Optional[UserBrief] = None
    ai_analysis: Optional[AIAnalysisOut] = None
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

