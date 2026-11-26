from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.models import Conversation, Message

MAX_CONVERSATION_TOKENS = 6000
PRIORITY_MESSAGES = 5


class TokenOptimizationService:
    @staticmethod
    def estimate_tokens(text: str) -> int:
        words = len(text.split())
        chars = len(text)
        return int(max(words * 0.75, chars / 4))

    @staticmethod
    def should_compress_history(conversation: Conversation) -> bool:
        return (conversation.token_usage or 0) > MAX_CONVERSATION_TOKENS

    def compress_old_messages(self, db: Session, conversation: Conversation) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=7)
        old_messages = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id, Message.created_at < cutoff)
            .order_by(Message.created_at.asc())
            .all()
        )
        if not old_messages:
            return

        user_msgs = [m.content for m in old_messages if m.role == "user"][:3]
        assistant_msgs = [m.content for m in old_messages if m.role == "assistant"][:3]
        summary = (
            f"User discussed: {'; '.join(user_msgs)}. "
            f"Assistant provided information about: {'; '.join(assistant_msgs)}"
        )[:500] + "..."

        summary_msg = Message(
            conversation_id=conversation.id,
            role="system",
            content=f"Previous conversation summary: {summary}",
            token_count=self.estimate_tokens(summary),
            meta_data={"type": "summary", "original_messages": len(old_messages)},
        )
        db.add(summary_msg)
        for m in old_messages:
            db.delete(m)
        db.commit()

    def optimize_conversation_history(self, db: Session, conversation: Conversation) -> list[dict[str, object]]:
        messages = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.desc())
            .all()
        )
        if not messages:
            return []

        priority = messages[:PRIORITY_MESSAGES]
        remaining = messages[PRIORITY_MESSAGES:]

        total_tokens = sum(m.token_count or 0 for m in priority)
        optimized = [
            {"role": m.role, "content": m.content, "token_count": m.token_count or 0}
            for m in reversed(priority)
        ]

        for m in remaining:
            t = m.token_count or 0
            if total_tokens + t > MAX_CONVERSATION_TOKENS:
                break
            total_tokens += t
            optimized.insert(0, {"role": m.role, "content": m.content, "token_count": t})

        return optimized

