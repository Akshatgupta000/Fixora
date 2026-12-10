from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    CITIZEN = "citizen"
    # Future phase roles (deferred; do not activate until phase 2+):
    GOVERNMENT_OFFICER = "government_officer"
    UNIVERSITY_ADMIN = "university_admin"
    FACULTY = "faculty"
    STUDENT = "student"
    INDUSTRY_PARTNER = "industry_partner"


# Active roles enforced in the current development phase
ACTIVE_USER_ROLES: tuple[str, ...] = (UserRole.ADMIN.value, UserRole.CITIZEN.value)
ACTIVE_ROLES_SET: set[str] = set(ACTIVE_USER_ROLES)


class FeedbackSentiment(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class FeedbackStatusEnum(str, Enum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    VERIFIED = "verified"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    IMPLEMENTED = "implemented"
    REJECTED = "rejected"
    REOPENED = "reopened"

    @property
    def label(self) -> str:
        return {
            self.SUBMITTED: "Submitted",
            self.UNDER_REVIEW: "Under Review",
            self.VERIFIED: "Verified",
            self.ASSIGNED: "Assigned",
            self.IN_PROGRESS: "In Progress",
            self.RESOLVED: "Resolved",
            self.IMPLEMENTED: "Implemented",
            self.REJECTED: "Rejected",
            self.REOPENED: "Reopened",
        }.get(self, self.value.replace("_", " ").title())


class FeedbackType(str, Enum):
    SUGGESTION = "suggestion"
    PROBLEM = "problem"
    PRAISE = "praise"
    COMPLAINT = "complaint"
    QUESTION = "question"
    COMPLIMENT = "compliment"


class UrgencyLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SeverityLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RecurrenceType(str, Enum):
    ONCE = "once"
    RECURRING_DAILY = "recurring_daily"
    RECURRING_WEEKLY = "recurring_weekly"
    RECURRING_SEASONAL = "recurring_seasonal"
    CONTINUOUS = "continuous"


class VoteType(str, Enum):
    UPVOTE = "upvote"
    DOWNVOTE = "downvote"


class ClusterStatus(str, Enum):
    PROPOSED = "proposed"
    REVIEWED = "reviewed"
    ACTIVE = "active"
    RESOLVED = "resolved"
    ARCHIVED = "archived"


class ChallengeStatus(str, Enum):
    OPEN = "open"
    MATCHING = "matching"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    PILOT_STAGE = "pilot_stage"
    DEPLOYED = "deployed"
    COMPLETED = "completed"
    CLOSED = "closed"


class OrgType(str, Enum):
    UNIVERSITY = "university"
    GOVERNMENT_DEPT = "government_dept"
    INDUSTRY_COMPANY = "industry_company"
    STARTUP = "startup"
    CSR_ORG = "csr_org"


class TeamRole(str, Enum):
    STUDENT_LEAD = "student_lead"
    STUDENT_MEMBER = "student_member"
    FACULTY_MENTOR = "faculty_mentor"


class ProposalStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    REVISION_REQUESTED = "revision_requested"


class ProjectStatus(str, Enum):
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    TERMINATED = "terminated"


class IRLLevel(str, Enum):
    IRL_0 = "IRL_0"
    IRL_1 = "IRL_1"
    IRL_2 = "IRL_2"
    IRL_3 = "IRL_3"
    IRL_4 = "IRL_4"
    IRL_5 = "IRL_5"
    IRL_6 = "IRL_6"
    IRL_7 = "IRL_7"
    IRL_8 = "IRL_8"
    IRL_9 = "IRL_9"


class MilestoneStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"


class CollaborationType(str, Enum):
    MENTORSHIP = "mentorship"
    FUNDING = "funding"
    TECH_APIS = "tech_apis"
    EQUIPMENT = "equipment"
    TESTING = "testing"
    DEPLOYMENT = "deployment"


class CollaborationStatus(str, Enum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    ACTIVE = "active"
    COMPLETED = "completed"


class PilotStatus(str, Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"
    TERMINATED = "terminated"


class DeploymentStatus(str, Enum):
    PROPOSED = "proposed"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    COMPLETED = "completed"


class ImpactAssessmentStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    VERIFIED = "verified"
    REJECTED = "rejected"


class ParentRelationshipStatus(str, Enum):
    MATCHED = "MATCHED"
    MISSING_PARENT_CODE = "MISSING_PARENT_CODE"
    INVALID_PARENT_CODE = "INVALID_PARENT_CODE"
    UNIVERSITY_NOT_FOUND = "UNIVERSITY_NOT_FOUND"
    UNIVERSITY_NAME_MISMATCH = "UNIVERSITY_NAME_MISMATCH"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class ImportStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"


class DataQualitySeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class DataQualityResolutionStatus(str, Enum):
    OPEN = "open"
    IN_REVIEW = "in_review"
    RESOLVED = "resolved"
    IGNORED = "ignored"


class GroupCategory(str, Enum):
    LOCAL_COMMUNITY = "local_community"
    UNIVERSITY = "university"
    NGO = "ngo"
    RESIDENTIAL_SOCIETY = "residential_society"
    STUDENT_CLUB = "student_club"
    ENVIRONMENTAL = "environmental"
    YOUTH_ORGANIZATION = "youth_organization"
    INTEREST_BASED = "interest_based"
    OTHER = "other"


class GroupRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    PROJECT_LEAD = "project_lead"
    COORDINATOR = "coordinator"
    MEMBER = "member"


class GroupMembershipStatus(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    REJECTED = "rejected"
    LEFT = "left"


class GroupVerificationType(str, Enum):
    UNIVERSITY_AFFILIATED = "university_affiliated"
    REGISTERED_NGO = "registered_ngo"
    RESIDENTIAL_SOCIETY = "residential_society"
    REGISTERED_ORGANIZATION = "registered_organization"
    OTHER_INSTITUTION = "other_institution"


class GroupVerificationStatus(str, Enum):
    UNVERIFIED = "unverified"
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"


class CommunityProjectStatus(str, Enum):
    DRAFT = "draft"
    OPEN_FOR_VOLUNTEERS = "open_for_volunteers"
    PLANNING = "planning"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    ACTIVE = "active"


class VolunteerApplicationStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class ResourceType(str, Enum):
    VOLUNTEER_HOURS = "volunteer_hours"
    EQUIPMENT = "equipment"
    MATERIALS = "materials"
    PROFESSIONAL_SKILLS = "professional_skills"
    TRANSPORTATION = "transportation"
    VENUE = "venue"
    FINANCIAL = "financial"
    OTHER = "other"


class ResourceContributionStatus(str, Enum):
    PLEDGED = "pledged"
    CONFIRMED = "confirmed"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class ProjectTaskStatus(str, Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
