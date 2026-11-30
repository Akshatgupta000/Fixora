import time
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import case, desc, func, or_
from sqlalchemy.orm import Session

from app.api.deps import OFFICER_ROLES
from app.core.config import get_settings
from app.integrations.ai.factory import get_ai_provider
from app.models.models import Conversation, Feedback, Message, User
from app.services.token_service import TokenOptimizationService

COMMON_STOPWORDS = {
    "the", "is", "at", "which", "on", "and", "a", "to", "are", "as", "was", "were",
    "been", "be", "have", "has", "had", "do", "does", "did", "will", "would", "should",
    "could", "can", "may", "might", "must", "shall", "about", "what", "where", "when",
    "why", "how", "who", "with", "from", "for", "of", "in", "by", "me", "show", "tell",
    "give", "get", "latest", "recent", "new", "old",
}


class ChatService:
    def __init__(self) -> None:
        self.token_service = TokenOptimizationService()
        self.settings = get_settings()

    def _extract_keywords(self, text: str) -> list[str]:
        words = [w.strip(".,!?;:\"'()[]{}").lower() for w in text.split()]
        seen: set[str] = set()
        result: list[str] = []
        for w in words:
            if len(w) > 3 and w not in COMMON_STOPWORDS and w not in seen:
                seen.add(w)
                result.append(w)
        return result

    def _get_feedback_context(
        self,
        db: Session,
        user_message: str,
        current_user: Optional[User] = None,
    ) -> dict[str, Any]:
        keywords = self._extract_keywords(user_message)
        urgency_order = case(
            (Feedback.urgency_level == "critical", 1),
            (Feedback.urgency_level == "high", 2),
            (Feedback.urgency_level == "medium", 3),
            else_=4,
        )
        scoped_query = db.query(Feedback)
        if current_user is None:
            scoped_query = scoped_query.filter(Feedback.is_public.is_(True))
        elif current_user.role not in OFFICER_ROLES:
            scoped_query = scoped_query.filter(
                or_(Feedback.is_public.is_(True), Feedback.user_id == current_user.id)
            )

        query = scoped_query.order_by(urgency_order, desc(Feedback.created_at))

        if keywords:
            filters = []
            for kw in keywords[:6]:
                like = f"%{kw}%"
                filters.extend(
                    [
                        Feedback.title.ilike(like),
                        Feedback.body.ilike(like),
                        Feedback.department_assigned.ilike(like),
                        Feedback.location.ilike(like),
                    ]
                )
            matched = query.filter(or_(*filters)).limit(self.settings.CHAT_FEEDBACK_SAMPLE_SIZE).all()
            samples = matched if matched else query.limit(10).all()
        else:
            samples = query.limit(self.settings.CHAT_FEEDBACK_SAMPLE_SIZE).all()

        total_feedback = scoped_query.with_entities(func.count(Feedback.id)).scalar() or 0
        sentiment_dist = {
            "positive": scoped_query.filter(Feedback.sentiment == "positive").with_entities(func.count(Feedback.id)).scalar() or 0,
            "negative": scoped_query.filter(Feedback.sentiment == "negative").with_entities(func.count(Feedback.id)).scalar() or 0,
            "neutral": scoped_query.filter(Feedback.sentiment == "neutral").with_entities(func.count(Feedback.id)).scalar() or 0,
        }
        urgency_dist = {
            "critical": scoped_query.filter(Feedback.urgency_level == "critical").with_entities(func.count(Feedback.id)).scalar() or 0,
            "high": scoped_query.filter(Feedback.urgency_level == "high").with_entities(func.count(Feedback.id)).scalar() or 0,
            "medium": scoped_query.filter(Feedback.urgency_level == "medium").with_entities(func.count(Feedback.id)).scalar() or 0,
            "low": scoped_query.filter(Feedback.urgency_level == "low").with_entities(func.count(Feedback.id)).scalar() or 0,
        }

        return {
            "samples": samples,
            "statistics": {
                "total_feedback": total_feedback,
                "sentiment_distribution": sentiment_dist,
                "urgency_distribution": urgency_dist,
            },
        }

    def _build_system_message(self, context: dict[str, Any]) -> str:
        stats = context["statistics"]
        samples: list[Feedback] = context["samples"]

        critical_lines = []
        high_lines = []
        other_lines = []
        for fb in samples:
            urgency = fb.urgency_level or "unknown"
            sentiment = fb.sentiment or "neutral"
            line = f'- "{fb.title}" (Location: {fb.location or "N/A"}, Urgency: {urgency}, Sentiment: {sentiment}) - View: /feedback/{fb.id}'
            if urgency == "critical":
                critical_lines.append(line)
            elif urgency == "high":
                high_lines.append(line)
            else:
                other_lines.append(line)

        summary_parts: list[str] = []
        if critical_lines:
            summary_parts.append("CRITICAL ISSUES (requiring immediate attention):")
            summary_parts.extend(critical_lines[:3])
        if high_lines:
            summary_parts.append("\nHIGH PRIORITY ISSUES:")
            summary_parts.extend(high_lines[:3])
        if other_lines and len(summary_parts) < 8:
            summary_parts.append("\nOTHER FEEDBACK:")
            summary_parts.extend(other_lines[:2])

        sample_summary = "\n".join(summary_parts) if summary_parts else "No specific feedback samples available."

        return (
            "You are Fixora AI, an intelligent assistant for government officials analyzing citizen feedback.\n\n"
            "CURRENT FEEDBACK DATABASE SUMMARY:\n"
            f"- Total Feedback Reports: {stats['total_feedback']}\n"
            f"- Sentiment Distribution: {stats['sentiment_distribution']['positive']} positive, "
            f"{stats['sentiment_distribution']['negative']} negative, {stats['sentiment_distribution']['neutral']} neutral\n"
            f"- Urgency Distribution: {stats['urgency_distribution']['critical']} critical, "
            f"{stats['urgency_distribution']['high']} high, {stats['urgency_distribution']['medium']} medium, "
            f"{stats['urgency_distribution']['low']} low\n\n"
            f"RECENT RELEVANT FEEDBACK SAMPLES:\n{sample_summary}\n"
        )

    def process_message(
        self,
        db: Session,
        conversation: Conversation,
        user_message: str,
        current_user: Optional[User] = None,
    ) -> dict[str, Any]:
        if self.token_service.should_compress_history(conversation):
            self.token_service.compress_old_messages(db, conversation)

        actor = current_user or db.query(User).filter(User.id == conversation.user_id).first()
        context = self._get_feedback_context(db, user_message, current_user=actor)
        system_msg = self._build_system_message(context)
        optimized_history = self.token_service.optimize_conversation_history(db, conversation)

        messages: list[dict[str, str]] = [{"role": "system", "content": system_msg}]
        token_budget = self.settings.CHAT_MAX_CONTEXT_TOKENS - self.token_service.estimate_tokens(system_msg)
        used = 0
        for item in optimized_history:
            t = int(item["token_count"])  # type: ignore[arg-type]
            if used + t > token_budget:
                break
            messages.append({"role": str(item["role"]), "content": str(item["content"])})
            used += t

        messages.append({"role": "user", "content": user_message})

        start = time.monotonic()
        provider = get_ai_provider()
        ai_result = provider.chat(
            messages,
            max_tokens=self.settings.CHAT_MAX_TOKENS,
            temperature=self.settings.CHAT_TEMPERATURE,
        )
        processing_time = round(time.monotonic() - start, 3)

        user_tokens = self.token_service.estimate_tokens(user_message)
        user_msg_record = Message(
            conversation_id=conversation.id,
            role="user",
            content=user_message,
            token_count=user_tokens,
        )
        assistant_msg_record = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=ai_result.content,
            token_count=ai_result.token_usage,
            meta_data={
                "processing_time": processing_time,
                "model": ai_result.model,
                "feedback_samples": len(context["samples"]),
            },
        )
        db.add(user_msg_record)
        db.add(assistant_msg_record)

        conversation.token_usage = (conversation.token_usage or 0) + user_tokens + ai_result.token_usage
        conversation.last_activity_at = datetime.now(timezone.utc)

        existing_count = db.query(func.count(Message.id)).filter(Message.conversation_id == conversation.id).scalar() or 0
        if existing_count == 0:
            words = user_message.split()[:6]
            title = " ".join(words)
            if len(title) > 50:
                title = title[:47] + "..."
            conversation.title = title or conversation.title

        db.commit()
        db.refresh(user_msg_record)
        db.refresh(assistant_msg_record)

        return {
            "success": True,
            "user_message": user_msg_record,
            "assistant_message": assistant_msg_record,
            "token_usage": user_tokens + ai_result.token_usage,
        }

