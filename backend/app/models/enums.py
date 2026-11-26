from enum import Enum


class UserRole(str, Enum):
    ADMIN = "admin"
    CITIZEN = "citizen"


class FeedbackSentiment(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


class FeedbackStatusEnum(str, Enum):
    UNDER_REVIEW = "under_review"
    RESOLVED = "resolved"
    IMPLEMENTED = "implemented"

    @property
    def label(self) -> str:
        return {
            self.UNDER_REVIEW: "Under Review",
            self.RESOLVED: "Resolved",
            self.IMPLEMENTED: "Implemented",
        }[self]

    @property
    def color(self) -> str:
        return {
            self.UNDER_REVIEW: "yellow",
            self.RESOLVED: "blue",
            self.IMPLEMENTED: "green",
        }[self]

    @property
    def icon(self) -> str:
        return {
            self.UNDER_REVIEW: "clock",
            self.RESOLVED: "check-circle",
            self.IMPLEMENTED: "rocket-launch",
        }[self]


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


class VoteType(str, Enum):
    UPVOTE = "upvote"
    DOWNVOTE = "downvote"

