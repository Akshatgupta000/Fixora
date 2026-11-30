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
        total_feedback = int(summary_data.get("total_feedback", 0) or 0)
        real_topics: list[dict[str, Any]] = summary_data.get("topics") or []
        dept_dist: dict[str, int] = summary_data.get("department_distribution", {}) or {}

        empty_recs = {
            "immediate_actions": [],
            "long_term_strategies": [],
            "resource_allocation": [],
            "communication_strategies": [],
        }

        if total_feedback <= 0 or (not real_topics and not dept_dist):
            return {
                "prioritized_topics": [],
                "ai_recommendations": empty_recs,
            }

        prioritized_topics = list(real_topics)
        if not prioritized_topics:
            top_depts = sorted(dept_dist.items(), key=lambda x: x[1], reverse=True)
            for idx, (dept, count) in enumerate(top_depts[:5]):
                prioritized_topics.append({
                    "id": f"dept_{idx + 1}",
                    "topic": dept,
                    "category": dept,
                    "description": f"Citizen feedback reports assigned to {dept}",
                    "urgency_score": 50.0,
                    "sentiment_score": 50.0,
                    "frequency": count,
                    "impact_score": 50.0,
                    "priority_score": 50.0,
                    "department": dept,
                    "feedback_count": count,
                    "locations": [],
                    "timeframe": "All recorded feedback",
                    "trend": "stable",
                    "recommended_action": f"Review and triage {count} item(s) routed to {dept}",
                    "ai_summary": f"{count} citizen submission(s) currently routed to {dept}.",
                    "related_keywords": [],
                    "citizen_voices": {"positive": 0, "negative": 0, "neutral": count},
                })

        lead = prioritized_topics[0]
        lead_dept = lead.get("department") or lead.get("topic") or "General Services"
        lead_count = lead.get("feedback_count", total_feedback)
        lead_locs = [str(loc) for loc in (lead.get("locations") or []) if loc]
        loc_phrase = f" in {', '.join(lead_locs[:3])}" if lead_locs else ""

        urgency_breakdown = summary_data.get("urgency_breakdown") or {}
        urgent_total = int(urgency_breakdown.get("critical", 0) or 0) + int(urgency_breakdown.get("high", 0) or 0)

        immediate_actions = [
            f"Triage {lead_count} submission(s) under '{lead.get('topic', lead_dept)}' ({lead_dept}){loc_phrase}."
        ]
        if urgent_total > 0:
            immediate_actions.append(
                f"Prioritize {urgent_total} high/critical-urgency report(s) currently awaiting resolution."
            )

        long_term_strategies = [
            f"Review recurring root causes in {lead_dept} across {total_feedback} total submission(s)."
        ]
        if len(prioritized_topics) > 1:
            second = prioritized_topics[1]
            long_term_strategies.append(
                f"Coordinate cross-department follow-up between {lead_dept} and {second.get('department', second.get('topic'))}."
            )

        resource_allocation = [
            f"Allocate review capacity proportionally to {lead_dept} ({lead_count} of {total_feedback} submissions)."
        ]
        communication_strategies = [
            f"Publish status updates for active {lead_dept} reports{loc_phrase} to keep citizens informed."
        ]

        return {
            "prioritized_topics": prioritized_topics,
            "ai_recommendations": {
                "immediate_actions": immediate_actions,
                "long_term_strategies": long_term_strategies,
                "resource_allocation": resource_allocation,
                "communication_strategies": communication_strategies,
            },
        }

