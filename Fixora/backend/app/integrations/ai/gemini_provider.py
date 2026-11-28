import json
import time
from typing import Any

from app.core.config import get_settings
from app.core.logging import logger
from app.integrations.ai.base import AIAnalysisResult, AIProvider, ChatAIResult, parse_ai_json_dict
from app.integrations.ai.mock_provider import MockAIProvider


class GeminiProvider(AIProvider):
    """Google Gemini AI provider with structured JSON output and deterministic fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.fallback = MockAIProvider()

    def _get_client(self):
        from google import genai  # type: ignore

        return genai.Client(api_key=self.settings.GEMINI_API_KEY)

    def analyze_feedback(self, title: str, body: str) -> AIAnalysisResult:
        if not self.settings.GEMINI_API_KEY:
            return self.fallback.analyze_feedback(title, body)

        prompt = (
            "Analyze the following citizen feedback and return a JSON object with keys: "
            "sentiment (positive|negative|neutral), urgency_level (low|medium|high|critical), "
            "feedback_type (suggestion|problem|praise|question), tags (array of strings), "
            "department (string), summary (1-2 sentences), is_spam (boolean), is_toxic (boolean).\n\n"
            f"Title: {title}\nBody: {body}"
        )

        for attempt in range(2):
            try:
                client = self._get_client()
                response = client.models.generate_content(
                    model=self.settings.GEMINI_MODEL,
                    contents=prompt,
                    config={"response_mime_type": "application/json", "temperature": 0.2},
                )
                data = parse_ai_json_dict(response.text or "{}")
                raw_tags = data.get("tags", [])
                tags = [str(t) for t in raw_tags] if isinstance(raw_tags, list) else []
                return AIAnalysisResult(
                    sentiment=str(data.get("sentiment", "neutral")).lower(),
                    urgency_level=str(data.get("urgency_level", "medium")).lower(),
                    feedback_type=str(data.get("feedback_type", "suggestion")).lower(),
                    tags=tags,
                    department=str(data.get("department", "General Services")),
                    domain=str(data.get("department", "General Services")),
                    summary=str(data.get("summary", body[:140])),
                    is_spam=bool(data.get("is_spam", False)),
                    is_toxic=bool(data.get("is_toxic", False)),
                    is_fallback=False,
                    model_version=self.settings.GEMINI_MODEL,
                )
            except Exception as exc:
                logger.warning("Gemini analyze_feedback failed (attempt %d): %s", attempt + 1, exc)
                if attempt == 0:
                    time.sleep(1)

        return self.fallback.analyze_feedback(title, body)

    def chat(self, messages: list[dict[str, str]], max_tokens: int = 4000, temperature: float = 0.7) -> ChatAIResult:
        if not self.settings.GEMINI_API_KEY:
            return self.fallback.chat(messages, max_tokens=max_tokens, temperature=temperature)

        try:
            client = self._get_client()
            formatted = "\n\n".join(f"[{m['role'].upper()}]: {m['content']}" for m in messages)
            response = client.models.generate_content(
                model=self.settings.GEMINI_MODEL,
                contents=formatted,
                config={"temperature": temperature, "max_output_tokens": max_tokens},
            )
            text = response.text or ""
            return ChatAIResult(
                content=text,
                token_usage=max(1, len(text.split())),
                model=self.settings.GEMINI_MODEL,
            )
        except Exception as exc:
            logger.warning("Gemini chat failed, using fallback: %s", exc)
            return self.fallback.chat(messages, max_tokens=max_tokens, temperature=temperature)

    def generate_analytics(self, summary_data: dict[str, Any]) -> dict[str, Any]:
        if not self.settings.GEMINI_API_KEY:
            return self.fallback.generate_analytics(summary_data)

        prompt = (
            "Based on the following citizen feedback summary, return a JSON object with "
            "'prioritized_topics' (array of topic objects with id, topic, category, description, "
            "urgency_score, sentiment_score, frequency, impact_score, priority_score, department, "
            "feedback_count, locations, timeframe, trend, recommended_action, ai_summary, "
            "related_keywords, citizen_voices) and 'ai_recommendations' (object with "
            "immediate_actions, long_term_strategies, resource_allocation, communication_strategies).\n\n"
            f"Summary:\n{json.dumps(summary_data)}"
        )
        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=self.settings.GEMINI_MODEL,
                contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 0.3},
            )
            data = parse_ai_json_dict(response.text or "{}")
            if "prioritized_topics" in data and "ai_recommendations" in data:
                return data
        except Exception as exc:
            logger.warning("Gemini generate_analytics failed, using fallback: %s", exc)

        return self.fallback.generate_analytics(summary_data)

