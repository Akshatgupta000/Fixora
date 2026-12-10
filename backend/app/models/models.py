from datetime import date, datetime
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.aishe import AISHECollege, AISHEUniversity


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    email_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="citizen")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    password: Mapped[str] = mapped_column(String(255), nullable=False)
    remember_token: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    skills: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True, default=list)
    interests: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True, default=list)
    availability: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedbacks: Mapped[list["Feedback"]] = relationship(
        back_populates="user", foreign_keys="Feedback.user_id", cascade="all, delete-orphan"
    )
    feedback_statuses: Mapped[list["FeedbackStatus"]] = relationship(back_populates="user")
    comments: Mapped[list["FeedbackComment"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    votes: Mapped[list["FeedbackVote"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    conversations: Mapped[list["Conversation"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    notifications: Mapped[list["Notification"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Feedback(Base):
    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    tracking_code: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    service: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    sentiment: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    status: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default="under_review")
    feedback_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default="suggestion")
    urgency_level: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    intent: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    topic_cluster: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    department_assigned: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    # JanSamadhan civic intelligence fields
    domain: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    subdomain: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    district: Mapped[Optional[str]] = mapped_column(String(120), nullable=True, index=True)
    severity: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default="medium")
    estimated_affected_population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    public_safety_concern: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    recurrence: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default="once")
    assigned_officer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="feedbacks", foreign_keys=[user_id])
    ai_analysis: Mapped[Optional["AIAnalysis"]] = relationship(
        back_populates="feedback", uselist=False, cascade="all, delete-orphan"
    )
    priority_assessment: Mapped[Optional["PriorityAssessment"]] = relationship(
        back_populates="feedback", uselist=False, cascade="all, delete-orphan"
    )
    priority_decisions: Mapped[list["PriorityDecision"]] = relationship(
        back_populates="feedback", cascade="all, delete-orphan"
    )
    cluster_memberships: Mapped[list["ClusterMember"]] = relationship(
        back_populates="feedback", cascade="all, delete-orphan"
    )
    comments: Mapped[list["FeedbackComment"]] = relationship(
        back_populates="feedback", cascade="all, delete-orphan"
    )
    votes: Mapped[list["FeedbackVote"]] = relationship(
        back_populates="feedback", cascade="all, delete-orphan"
    )
    feedback_statuses: Mapped[list["FeedbackStatus"]] = relationship(
        back_populates="feedback", cascade="all, delete-orphan"
    )
    feedback_categories: Mapped[list["FeedbackCategory"]] = relationship(
        back_populates="feedback", cascade="all, delete-orphan"
    )


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedback_categories: Mapped[list["FeedbackCategory"]] = relationship(back_populates="category")


class FeedbackCategory(Base):
    __tablename__ = "feedback_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id"), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedback: Mapped["Feedback"] = relationship(back_populates="feedback_categories")
    category: Mapped["Category"] = relationship(back_populates="feedback_categories")


class AIAnalysis(Base):
    __tablename__ = "a_i_analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id"), nullable=False, unique=True)
    sentiment: Mapped[str] = mapped_column(String(50), nullable=False, default="neutral")
    suggested_tags: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    department_suggestion: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # JanSamadhan civic intelligence fields
    severity: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default="medium")
    urgency: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, default="medium")
    estimated_affected_population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    required_expertise: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True, default=list)
    entities: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True, default=dict)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_spam: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_toxic: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_fallback: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    model_version: Mapped[str] = mapped_column(String(100), nullable=False, default="fallback-v1")
    processing_status: Mapped[str] = mapped_column(String(50), nullable=False, default="completed")
    analysis_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedback: Mapped["Feedback"] = relationship(back_populates="ai_analysis")


class AIModelMetrics(Base):
    __tablename__ = "a_i_model_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    model_name: Mapped[str] = mapped_column(String(255), nullable=False)
    avg_processing_time: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    analyses_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    coverage_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    accuracy_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    tokens_used: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class FeedbackStatus(Base):
    __tablename__ = "feedback_statuses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="under_review")
    admin_id: Mapped[str] = mapped_column(String(255), nullable=False)
    comment: Mapped[str] = mapped_column(Text, nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedback: Mapped["Feedback"] = relationship(back_populates="feedback_statuses")
    user: Mapped["User"] = relationship(back_populates="feedback_statuses")


class FeedbackComment(Base):
    __tablename__ = "feedback_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    parent_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("feedback_comments.id", ondelete="CASCADE"), nullable=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedback: Mapped["Feedback"] = relationship(back_populates="comments")
    user: Mapped[Optional["User"]] = relationship(back_populates="comments")
    parent: Mapped[Optional["FeedbackComment"]] = relationship(
        remote_side="FeedbackComment.id", back_populates="replies"
    )
    replies: Mapped[list["FeedbackComment"]] = relationship(
        back_populates="parent", cascade="all, delete-orphan"
    )


class FeedbackVote(Base):
    __tablename__ = "feedback_votes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    vote: Mapped[str] = mapped_column(String(20), nullable=False, default="upvote")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedback: Mapped["Feedback"] = relationship(back_populates="votes")
    user: Mapped["User"] = relationship(back_populates="votes")


class Departament(Base):
    __tablename__ = "departaments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    keywords: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    priority_window: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    priority_window_description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    priority_geographic: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    context_data: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    token_usage: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_activity_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="conversations")
    messages: Mapped[list["Message"]] = relationship(
        back_populates="conversation", order_by="Message.created_at", cascade="all, delete-orphan"
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[int] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="user", index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    meta_data: Mapped[Optional[Any]] = mapped_column("metadata", JSON, nullable=True)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class Changelog(Base):
    __tablename__ = "changelogs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )



# ============================================================================
# JanSamadhan Civic Intelligence, Clustering, Priority & Innovation Models
# ============================================================================


class PriorityAssessment(Base):
    __tablename__ = "priority_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), nullable=False, unique=True)
    severity_score: Mapped[float] = mapped_column(Float, nullable=False, default=50.0)
    population_score: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)
    urgency_score: Mapped[float] = mapped_column(Float, nullable=False, default=50.0)
    public_safety_score: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)
    recurrence_score: Mapped[float] = mapped_column(Float, nullable=False, default=20.0)
    priority_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0, index=True)
    recommended_priority: Mapped[str] = mapped_column(String(50), nullable=False, default="medium", index=True)
    factor_breakdown: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    algorithm_version: Mapped[str] = mapped_column(String(50), nullable=False, default="priority-v1.0.0")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    feedback: Mapped["Feedback"] = relationship(back_populates="priority_assessment")


class PriorityDecision(Base):
    __tablename__ = "priority_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), nullable=False, index=True)
    officer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    original_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recommended_priority: Mapped[str] = mapped_column(String(50), nullable=False)
    final_priority: Mapped[str] = mapped_column(String(50), nullable=False)
    decision_type: Mapped[str] = mapped_column(String(50), nullable=False, default="MODIFIED")
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    feedback: Mapped["Feedback"] = relationship(back_populates="priority_decisions")
    officer: Mapped["User"] = relationship()


class ProblemCluster(Base):
    __tablename__ = "problem_clusters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    domain: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(120), nullable=False, default="General", index=True)
    department_assigned: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    priority: Mapped[str] = mapped_column(String(50), nullable=False, default="medium")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="proposed", index=True)
    raw_total_population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    deduplicated_population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    members: Mapped[list["ClusterMember"]] = relationship(
        back_populates="cluster", cascade="all, delete-orphan"
    )
    challenges: Mapped[list["InnovationChallenge"]] = relationship(back_populates="cluster")


class ClusterMember(Base):
    __tablename__ = "cluster_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("problem_clusters.id", ondelete="CASCADE"), nullable=False, index=True)
    feedback_id: Mapped[int] = mapped_column(ForeignKey("feedback.id", ondelete="CASCADE"), nullable=False, index=True)
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    added_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    cluster: Mapped["ProblemCluster"] = relationship(back_populates="members")
    feedback: Mapped["Feedback"] = relationship(back_populates="cluster_memberships")


class Organization(Base):
    __tablename__ = "organizations"
    __table_args__ = (
        CheckConstraint(
            "NOT (aishe_university_id IS NOT NULL AND aishe_college_id IS NOT NULL)",
            name="ck_organizations_single_aishe_link",
        ),
        Index(
            "uq_organizations_aishe_university_id",
            "aishe_university_id",
            unique=True,
            postgresql_where=text("aishe_university_id IS NOT NULL"),
            sqlite_where=text("aishe_university_id IS NOT NULL"),
        ),
        Index(
            "uq_organizations_aishe_college_id",
            "aishe_college_id",
            unique=True,
            postgresql_where=text("aishe_college_id IS NOT NULL"),
            sqlite_where=text("aishe_college_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    org_type: Mapped[str] = mapped_column(String(50), nullable=False, default="university", index=True)
    verified_status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending", index=True)
    verified_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    website: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    district: Mapped[str] = mapped_column(String(120), nullable=False, default="General", index=True)
    state: Mapped[str] = mapped_column(String(120), nullable=False, default="General")
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    areas_of_expertise: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True, default=list)
    available_resources: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True, default=list)
    capacity_status: Mapped[str] = mapped_column(String(40), nullable=False, default="available", server_default="available")
    max_active_projects: Mapped[int] = mapped_column(Integer, nullable=False, default=5, server_default="5")
    available_for_matching: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    is_sample_data: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    aishe_university_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("aishe_universities.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    aishe_college_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("aishe_colleges.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    aishe_university: Mapped[Optional["AISHEUniversity"]] = relationship(
        back_populates="organizations",
        foreign_keys=[aishe_university_id],
    )
    aishe_college: Mapped[Optional["AISHECollege"]] = relationship(
        back_populates="organizations",
        foreign_keys=[aishe_college_id],
    )
    departments: Mapped[list["UniversityDepartment"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    faculty_profiles: Mapped[list["FacultyProfile"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    laboratories: Mapped[list["Laboratory"]] = relationship(
        back_populates="organization", cascade="all, delete-orphan"
    )
    industry_capability: Mapped[Optional["IndustryCapability"]] = relationship(
        back_populates="organization", uselist=False, cascade="all, delete-orphan"
    )
    teams: Mapped[list["Team"]] = relationship(back_populates="university", cascade="all, delete-orphan")


class UniversityDepartment(Base):
    __tablename__ = "university_departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    head_of_department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    source: Mapped[str] = mapped_column(String(60), nullable=False, default="organization_profile", server_default="organization_profile")
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING", server_default="PENDING")
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    organization: Mapped["Organization"] = relationship(back_populates="departments")
    faculty_profiles: Mapped[list["FacultyProfile"]] = relationship(back_populates="department")
    laboratories: Mapped[list["Laboratory"]] = relationship(back_populates="department")


class FacultyProfile(Base):
    __tablename__ = "faculty_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id: Mapped[Optional[int]] = mapped_column(ForeignKey("university_departments.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    designation: Mapped[str] = mapped_column(String(255), nullable=False, default="Professor")
    expertise_areas: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    research_interests: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    publication_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    citations_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    previous_deployment_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    source: Mapped[str] = mapped_column(String(60), nullable=False, default="organization_profile", server_default="organization_profile")
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING", server_default="PENDING")
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    organization: Mapped["Organization"] = relationship(back_populates="faculty_profiles")
    department: Mapped[Optional["UniversityDepartment"]] = relationship(back_populates="faculty_profiles")


class Laboratory(Base):
    __tablename__ = "laboratories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id: Mapped[Optional[int]] = mapped_column(ForeignKey("university_departments.id", ondelete="SET NULL"), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    source: Mapped[str] = mapped_column(String(60), nullable=False, default="organization_profile", server_default="organization_profile")
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING", server_default="PENDING")
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    capabilities: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    equipment_list: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    facility_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    organization: Mapped["Organization"] = relationship(back_populates="laboratories")
    department: Mapped[Optional["UniversityDepartment"]] = relationship(back_populates="laboratories")


class IndustryCapability(Base):
    __tablename__ = "industry_capabilities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, unique=True)
    domains: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    tech_stack: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    mentorship_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    funding_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    equipment_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    api_access_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deployment_support: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    details: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    source: Mapped[str] = mapped_column(String(60), nullable=False, default="organization_profile", server_default="organization_profile")
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING_VERIFICATION", server_default="PENDING_VERIFICATION")
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    organization: Mapped["Organization"] = relationship(back_populates="industry_capability")


class InnovationChallenge(Base):
    __tablename__ = "innovation_challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    reference_number: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    problem_statement: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    domain: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    subdomain: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    district: Mapped[str] = mapped_column(String(120), nullable=False, default="General", index=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    priority: Mapped[str] = mapped_column(String(50), nullable=False, default="high")
    source_feedback_id: Mapped[Optional[int]] = mapped_column(ForeignKey("feedback.id", ondelete="SET NULL"), nullable=True)
    cluster_id: Mapped[Optional[int]] = mapped_column(ForeignKey("problem_clusters.id", ondelete="SET NULL"), nullable=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="open", index=True)
    eligibility: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    evaluation_criteria: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    submission_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    required_expertise: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    required_capabilities: Mapped[Any] = mapped_column(JSON, nullable=False, default=list, server_default="[]")
    suggested_org_types: Mapped[Any] = mapped_column(JSON, nullable=False, default=list, server_default="[]")
    complexity_level: Mapped[str] = mapped_column(String(30), nullable=False, default="medium", server_default="medium")
    ai_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estimated_beneficiaries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    cluster: Mapped[Optional["ProblemCluster"]] = relationship(back_populates="challenges")
    source_feedback: Mapped[Optional["Feedback"]] = relationship()
    university_recommendations: Mapped[list["UniversityRecommendation"]] = relationship(
        back_populates="challenge", cascade="all, delete-orphan"
    )
    industry_recommendations: Mapped[list["IndustryRecommendation"]] = relationship(
        back_populates="challenge", cascade="all, delete-orphan"
    )
    smart_matches: Mapped[list["SmartMatchRecommendation"]] = relationship(
        back_populates="challenge", cascade="all, delete-orphan"
    )
    teams: Mapped[list["Team"]] = relationship(back_populates="challenge")
    proposals: Mapped[list["Proposal"]] = relationship(back_populates="challenge", cascade="all, delete-orphan")
    projects: Mapped[list["Project"]] = relationship(back_populates="challenge", cascade="all, delete-orphan")


class UniversityRecommendation(Base):
    __tablename__ = "university_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False, index=True)
    university_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    score_coverage: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    faculty_expertise_score: Mapped[float] = mapped_column(Float, nullable=False)
    department_score: Mapped[float] = mapped_column(Float, nullable=False)
    previous_project_score: Mapped[float] = mapped_column(Float, nullable=False)
    laboratory_score: Mapped[float] = mapped_column(Float, nullable=False)
    success_score: Mapped[float] = mapped_column(Float, nullable=False)
    geography_score: Mapped[float] = mapped_column(Float, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    factor_breakdown: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    why_recommended: Mapped[str] = mapped_column(Text, nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(50), nullable=False, default="univ-match-v1.0.0")
    generated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    challenge: Mapped["InnovationChallenge"] = relationship(back_populates="university_recommendations")
    university: Mapped["Organization"] = relationship()


class IndustryRecommendation(Base):
    __tablename__ = "industry_recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False, index=True)
    industry_org_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    tech_expertise_score: Mapped[float] = mapped_column(Float, nullable=False)
    mentorship_score: Mapped[float] = mapped_column(Float, nullable=False)
    funding_score: Mapped[float] = mapped_column(Float, nullable=False)
    equipment_score: Mapped[float] = mapped_column(Float, nullable=False)
    deployment_score: Mapped[float] = mapped_column(Float, nullable=False)
    geography_score: Mapped[float] = mapped_column(Float, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    factor_breakdown: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    why_recommended: Mapped[str] = mapped_column(Text, nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(50), nullable=False, default="industry-match-v1.0.0")
    generated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    challenge: Mapped["InnovationChallenge"] = relationship(back_populates="industry_recommendations")
    industry_org: Mapped["Organization"] = relationship()


class SmartMatchRecommendation(Base):
    __tablename__ = "smart_match_recommendations"
    __table_args__ = (
        UniqueConstraint("challenge_id", "organization_id", name="uq_smart_match_challenge_org"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False, index=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    org_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    match_category: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    confidence_level: Mapped[str] = mapped_column(String(20), nullable=False, default="MEDIUM")
    score_coverage: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    domain_match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    capability_match_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    geographic_proximity_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    resource_readiness_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    support_fit_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    track_record_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    capacity_fit_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    credibility_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    matched_capabilities: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    missing_capabilities: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    recommended_collaboration_type: Mapped[str] = mapped_column(String(50), nullable=False, default="RESEARCH")
    dimension_breakdown: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    why_recommended: Mapped[str] = mapped_column(Text, nullable=False)
    algorithm_version: Mapped[str] = mapped_column(String(50), nullable=False, default="smart-match-v2.0.0")
    admin_status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending_review", index=True)
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    generated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    challenge: Mapped["InnovationChallenge"] = relationship(back_populates="smart_matches")
    organization: Mapped["Organization"] = relationship()
    reviewed_by: Mapped[Optional["User"]] = relationship()


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    university_id: Mapped[Optional[int]] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True)
    challenge_id: Mapped[Optional[int]] = mapped_column(ForeignKey("innovation_challenges.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    university: Mapped[Optional["Organization"]] = relationship(back_populates="teams")
    challenge: Mapped[Optional["InnovationChallenge"]] = relationship(back_populates="teams")
    members: Mapped[list["TeamMember"]] = relationship(back_populates="team", cascade="all, delete-orphan")
    proposals: Mapped[list["Proposal"]] = relationship(back_populates="team", cascade="all, delete-orphan")
    projects: Mapped[list["Project"]] = relationship(back_populates="team", cascade="all, delete-orphan")


class TeamMember(Base):
    __tablename__ = "team_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="student_member")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="accepted")
    joined_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    team: Mapped["Team"] = relationship(back_populates="members")
    user: Mapped["User"] = relationship()


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    challenge_id: Mapped[int] = mapped_column(ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=False, index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id", ondelete="CASCADE"), nullable=False, index=True)
    submitted_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    problem_understanding: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_solution: Mapped[str] = mapped_column(Text, nullable=False)
    technical_approach: Mapped[str] = mapped_column(Text, nullable=False)
    required_resources: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expected_beneficiaries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    implementation_plan: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_timeline: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    expected_impact: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    risks_and_limitations: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="submitted", index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    challenge: Mapped["InnovationChallenge"] = relationship(back_populates="proposals")
    team: Mapped["Team"] = relationship(back_populates="proposals")
    submitted_by: Mapped["User"] = relationship()
    reviews: Mapped[list["ProposalReview"]] = relationship(back_populates="proposal", cascade="all, delete-orphan")


class ProposalReview(Base):
    __tablename__ = "proposal_reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    proposal_id: Mapped[int] = mapped_column(ForeignKey("proposals.id", ondelete="CASCADE"), nullable=False, index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    decision: Mapped[str] = mapped_column(String(50), nullable=False)
    feedback: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    proposal: Mapped["Proposal"] = relationship(back_populates="reviews")
    reviewer: Mapped["User"] = relationship()


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    challenge_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("innovation_challenges.id", ondelete="CASCADE"), nullable=True, index=True
    )
    proposal_id: Mapped[Optional[int]] = mapped_column(ForeignKey("proposals.id", ondelete="SET NULL"), nullable=True)
    team_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("teams.id", ondelete="CASCADE"), nullable=True, index=True
    )
    owner_user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    owner_group_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("groups.id", ondelete="SET NULL"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    objectives: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    location: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    visibility: Mapped[str] = mapped_column(String(30), nullable=False, default="public", server_default="public")
    requires_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    progress_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    cover_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    required_volunteers: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    required_skills: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True, default=list)
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="active", index=True)
    current_irl: Mapped[str] = mapped_column(String(20), nullable=False, default="IRL_1", index=True)
    repository_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    prototype_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    documentation_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    completion_report: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    target_completion_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    challenge: Mapped[Optional["InnovationChallenge"]] = relationship(back_populates="projects")
    team: Mapped[Optional["Team"]] = relationship(back_populates="projects")
    milestones: Mapped[list["ProjectMilestone"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    irl_transitions: Mapped[list["IRLTransition"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    collaborations: Mapped[list["Collaboration"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    pilots: Mapped[list["Pilot"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    deployments: Mapped[list["Deployment"]] = relationship(back_populates="project", cascade="all, delete-orphan")
    impact_assessments: Mapped[list["ImpactAssessment"]] = relationship(back_populates="project", cascade="all, delete-orphan")


class ProjectMilestone(Base):
    __tablename__ = "project_milestones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_irl: Mapped[str] = mapped_column(String(20), nullable=False, default="IRL_2")
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending", index=True)
    deliverable_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    project: Mapped["Project"] = relationship(back_populates="milestones")


class IRLTransition(Base):
    __tablename__ = "irl_transitions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    from_irl: Mapped[str] = mapped_column(String(20), nullable=False)
    to_irl: Mapped[str] = mapped_column(String(20), nullable=False)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    approved_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    project: Mapped["Project"] = relationship(back_populates="irl_transitions")


class Collaboration(Base):
    __tablename__ = "collaborations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    challenge_id: Mapped[Optional[int]] = mapped_column(ForeignKey("innovation_challenges.id", ondelete="SET NULL"), nullable=True)
    project_id: Mapped[Optional[int]] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=True)
    industry_org_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    smart_match_id: Mapped[Optional[int]] = mapped_column(ForeignKey("smart_match_recommendations.id", ondelete="SET NULL"), nullable=True, index=True)
    proposed_by_type: Mapped[str] = mapped_column(String(50), nullable=False, default="INDUSTRY")
    collaboration_type: Mapped[str] = mapped_column(String(50), nullable=False, default="mentorship")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    resource_commitment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="proposed", index=True)
    initiated_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    partner_responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_start_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    target_end_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    project: Mapped[Optional["Project"]] = relationship(back_populates="collaborations")
    industry_org: Mapped["Organization"] = relationship()
    smart_match: Mapped[Optional["SmartMatchRecommendation"]] = relationship()


class Pilot(Base):
    __tablename__ = "pilots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    target_community: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    district: Mapped[str] = mapped_column(String(120), nullable=False, default="General")
    state: Mapped[str] = mapped_column(String(120), nullable=False, default="General")
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    end_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    objectives: Mapped[str] = mapped_column(Text, nullable=False)
    baseline_measurements: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    test_results: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    participant_feedback: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    issues_encountered: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="planned", index=True)
    review_status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING")
    reviewed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    project: Mapped["Project"] = relationship(back_populates="pilots")


class Deployment(Base):
    __tablename__ = "deployments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    pilot_id: Mapped[Optional[int]] = mapped_column(ForeignKey("pilots.id", ondelete="SET NULL"), nullable=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    district: Mapped[str] = mapped_column(String(120), nullable=False, default="General")
    state: Mapped[str] = mapped_column(String(120), nullable=False, default="General")
    deployment_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    responsible_org_id: Mapped[Optional[int]] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True)
    operational_status: Mapped[str] = mapped_column(String(50), nullable=False, default="proposed", index=True)
    estimated_beneficiaries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    verified_beneficiaries: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sustainability_plan: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    lessons_learned: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="PENDING_VERIFICATION")
    verified_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    project: Mapped["Project"] = relationship(back_populates="deployments")


class ImpactAssessment(Base):
    __tablename__ = "impact_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    deployment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("deployments.id", ondelete="SET NULL"), nullable=True)
    population_benefited_score: Mapped[float] = mapped_column(Float, nullable=False)
    problem_reduction_score: Mapped[float] = mapped_column(Float, nullable=False)
    citizen_satisfaction_score: Mapped[float] = mapped_column(Float, nullable=False)
    sustainability_score: Mapped[float] = mapped_column(Float, nullable=False)
    deployment_success_score: Mapped[float] = mapped_column(Float, nullable=False)
    total_impact_score: Mapped[float] = mapped_column(Float, nullable=False)
    baseline_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    post_deployment_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reduction_percentage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    raw_beneficiaries_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    verified_beneficiaries_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    citizen_satisfaction_avg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    factor_breakdown: Mapped[Any] = mapped_column(JSON, nullable=False, default=list)
    algorithm_version: Mapped[str] = mapped_column(String(50), nullable=False, default="impact-v1.0.0")
    measurement_stage: Mapped[str] = mapped_column(String(30), nullable=False, default="ESTIMATED", server_default="ESTIMATED")
    methodology_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence_links: Mapped[Any] = mapped_column(JSON, nullable=False, default=list, server_default="[]")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="submitted", index=True)
    verified_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    project: Mapped["Project"] = relationship(back_populates="impact_assessments")


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False, default="INFO")
    resource_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    resource_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped["User"] = relationship(back_populates="notifications")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_role: Mapped[str] = mapped_column(String(50), nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    resource_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    before_state: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    after_state: Mapped[Optional[Any]] = mapped_column(JSON, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)

    actor: Mapped[Optional["User"]] = relationship()
