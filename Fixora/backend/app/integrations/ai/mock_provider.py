from typing import Any

from app.integrations.ai.base import AIAnalysisResult, AIProvider, ChatAIResult


class MockAIProvider(AIProvider):
    """Deterministic keyword-based AI provider used as fallback or when AI_PROVIDER=mock."""

    POSITIVE_KEYWORDS = ["good", "great", "excellent", "amazing", "wonderful", "fantastic", "love", "like", "thank"]
    NEGATIVE_KEYWORDS = ["bad", "terrible", "awful", "horrible", "hate", "dislike", "broken", "problem", "issue", "complaint"]
    URGENT_KEYWORDS = ["urgent", "emergency", "critical", "immediately", "asap", "broken", "dangerous", "hazard"]
    SPAM_KEYWORDS = ["buy now", "click here", "free money", "casino", "viagra"]
    TOXIC_KEYWORDS = ["idiot", "stupid", "moron", "hate you", "kill"]

    DEPARTMENT_KEYWORDS = {
        "Public Works": ["road", "street", "pothole", "traffic", "infrastructure", "streetlight", "sidewalk"],
        "Parks and Recreation": ["park", "playground", "recreation", "sports", "bench", "tree"],
        "Public Safety": ["police", "fire", "emergency", "safety", "crime", "hazard"],
        "Transportation": ["bus", "transport", "transit", "parking", "bike", "lane"],
        "Environment": ["waste", "recycling", "pollution", "environment", "trash", "garbage"],
    }

    def analyze_feedback(self, title: str, body: str) -> AIAnalysisResult:
        text = f"{title} {body}".lower()

        sentiment = "neutral"
        if any(k in text for k in self.NEGATIVE_KEYWORDS):
            sentiment = "negative"
        elif any(k in text for k in self.POSITIVE_KEYWORDS):
            sentiment = "positive"

        urgency = "medium"
        if "critical" in text or "emergency" in text or "dangerous" in text:
            urgency = "critical"
        elif any(k in text for k in self.URGENT_KEYWORDS):
            urgency = "high"
        elif sentiment == "positive":
            urgency = "low"

        feedback_type = "suggestion"
        if any(k in text for k in ["complain", "problem", "broken", "pothole", "issue"]):
            feedback_type = "problem"
        elif any(k in text for k in ["thank", "great", "excellent"]):
            feedback_type = "praise"
        elif "?" in text:
            feedback_type = "question"

        department = "General Services"
        for dept, keywords in self.DEPARTMENT_KEYWORDS.items():
            if any(k in text for k in keywords):
                department = dept
                break

        tags = [department.lower().replace(" ", "-"), feedback_type]
        if urgency in ("high", "critical"):
            tags.append("urgent")

        is_spam = any(k in text for k in self.SPAM_KEYWORDS)
        is_toxic = any(k in text for k in self.TOXIC_KEYWORDS)

        summary = body[:140] + ("..." if len(body) > 140 else "")

        return AIAnalysisResult(
            sentiment=sentiment,
            urgency_level=urgency,
            severity=urgency,
            feedback_type=feedback_type,
            tags=tags,
            department=department,
            domain=department,
            required_expertise=[department.lower(), feedback_type],
            estimated_affected_population=100 if urgency in ("high", "critical") else 25,
            confidence=0.82,
            is_fallback=True,
            model_version="mock-v1",
            summary=summary,
            is_spam=is_spam,
            is_toxic=is_toxic,
        )

    def chat(self, messages: list[dict[str, str]], max_tokens: int = 4000, temperature: float = 0.7) -> ChatAIResult:
        user_msg = ""
        system_msg = ""
        for m in messages:
            if m.get("role") == "user":
                user_msg = m.get("content", "")
            elif m.get("role") == "system":
                system_msg = m.get("content", "")

        # Extract total feedback count from system prompt if available
        summary_lines = [line for line in system_msg.splitlines() if "Total Feedback Reports:" in line or "CRITICAL ISSUES" in line or line.startswith("- \"")]
        context_snippet = "\n".join(summary_lines[:6]) if summary_lines else "Feedback database connected."

        reply = (
            f"Based on the current Fixora feedback data:\n\n"
            f"{context_snippet}\n\n"
            f"Regarding your question (*\"{user_msg[:120]}\"*): "
            f"Prioritize high and critical urgency reports in Public Works and Public Safety, "
            f"and review the linked feedback items above for full citizen details."
        )
        return ChatAIResult(
            content=reply,
            token_usage=max(20, len(reply.split()) + len(user_msg.split())),
            model="mock-deterministic",
        )

    def generate_analytics(self, summary_data: dict[str, Any]) -> dict[str, Any]:
        dept_dist: dict[str, int] = summary_data.get("department_distribution", {}) or {}
        top_depts = sorted(dept_dist.items(), key=lambda x: x[1], reverse=True)

        prioritized_topics = []
        for idx, (dept, count) in enumerate(top_depts[:5]):
            prioritized_topics.append({
                "id": f"topic_{idx + 1}",
                "topic": f"{dept} Improvements",
                "category": dept,
                "description": f"Citizen feedback reports assigned to {dept}",
                "urgency_score": max(40, 90 - idx * 10),
                "sentiment_score": 65,
                "frequency": count,
                "impact_score": max(50, 88 - idx * 8),
                "priority_score": max(50, 90 - idx * 8),
                "department": dept,
                "feedback_count": count,
                "locations": ["Downtown", "Citywide"],
                "timeframe": "Last 30 days",
                "trend": "up" if idx == 0 else "stable",
                "recommended_action": f"Review and triage pending {dept} items",
                "ai_summary": f"{count} citizen submissions currently routed to {dept}.",
                "related_keywords": [dept.lower(), "service", "community"],
                "citizen_voices": {"positive": 25, "negative": 55, "neutral": 20},
            })

        if not prioritized_topics:
            prioritized_topics.append({
                "id": "topic_infrastructure",
                "topic": "Infrastructure Maintenance",
                "category": "Public Works",
                "description": "Road repairs, utility maintenance, and infrastructure updates",
                "urgency_score": 85,
                "sentiment_score": 70,
                "frequency": summary_data.get("total_feedback", 0),
                "impact_score": 88,
                "priority_score": 88,
                "department": "Public Works",
                "feedback_count": summary_data.get("total_feedback", 0),
                "locations": ["Downtown"],
                "timeframe": "Last 30 days",
                "trend": "up",
                "recommended_action": "Prioritize road repair schedule and increase maintenance frequency",
                "ai_summary": "Citizens are reporting infrastructure issues requiring attention.",
                "related_keywords": ["roads", "potholes", "maintenance"],
                "citizen_voices": {"positive": 20, "negative": 65, "neutral": 15},
            })

        return {
            "prioritized_topics": prioritized_topics,
            "ai_recommendations": {
                "immediate_actions": [
                    "Address critical and high-urgency infrastructure issues first",
                    "Acknowledge pending citizen submissions under review",
                ],
                "long_term_strategies": [
                    "Establish department-specific SLA response targets",
                    "Expand proactive neighborhood maintenance schedules",
                ],
                "resource_allocation": [
                    "Allocate additional field crews to highest-volume departments",
                ],
                "communication_strategies": [
                    "Publish regular status updates on resolved and implemented feedback",
                ],
            },
        }

