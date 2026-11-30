import json
import time
from typing import Any

from app.core.config import get_settings
from app.core.logging import logger
from app.integrations.ai.base import AIAnalysisResult, AIProvider, ChatAIResult, parse_ai_json_dict
from app.integrations.ai.mock_provider import MockAIProvider


class OpenAIProvider(AIProvider):
    """OpenAI provider with structured JSON output, retries, and deterministic fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.fallback = MockAIProvider()

    def _get_client(self):
        from openai import OpenAI  # type: ignore

        return OpenAI(api_key=self.settings.OPENAI_API_KEY, timeout=self.settings.OPENAI_REQUEST_TIMEOUT)

    def analyze_feedback(self, title: str, body: str) -> AIAnalysisResult:
        if not self.settings.OPENAI_API_KEY:
            return self.fallback.analyze_feedback(title, body)

        for attempt in range(2):
            try:
                client = self._get_client()
                resp = client.chat.completions.create(
                    model=self.settings.OPENAI_MODEL,
                    response_format={"type": "json_object"},
                    temperature=0.2,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an AI assistant for a government feedback system. Return valid JSON.",
                        },
                        {
                            "role": "user",
                            "content": (
                                "Analyze this citizen feedback and return JSON with: "
                                "sentiment (positive|negative|neutral), urgency_level (low|medium|high|critical), "
                                "feedback_type (suggestion|problem|praise|question), tags (array), "
                                "department (string), summary (1-2 sentences), is_spam (boolean), is_toxic (boolean).\n\n"
                                f"Title: {title}\nBody: {body}"
                            ),
                        },
                    ],
                )
                data = parse_ai_json_dict(resp.choices[0].message.content or "{}")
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
                    model_version=self.settings.OPENAI_MODEL,
                )
            except Exception as exc:
                logger.warning("OpenAI analyze_feedback failed (attempt %d): %s", attempt + 1, exc)
                if attempt == 0:
                    time.sleep(1)

        return self.fallback.analyze_feedback(title, body)

    def chat(self, messages: list[dict[str, str]], max_tokens: int = 4000, temperature: float = 0.7) -> ChatAIResult:
        if not self.settings.OPENAI_API_KEY:
            return self.fallback.chat(messages, max_tokens=max_tokens, temperature=temperature)

        try:
            client = self._get_client()
            resp = client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                messages=messages,  # type: ignore[arg-type]
                max_tokens=max_tokens,
                temperature=temperature,
            )
            content = resp.choices[0].message.content or ""
            tokens = resp.usage.total_tokens if resp.usage else 0
            return ChatAIResult(content=content, token_usage=tokens, model=self.settings.OPENAI_MODEL)
        except Exception as exc:
            logger.warning("OpenAI chat failed, using fallback: %s", exc)
            return self.fallback.chat(messages, max_tokens=max_tokens, temperature=temperature)

    def generate_analytics(self, summary_data: dict[str, Any]) -> dict[str, Any]:
        if int(summary_data.get("total_feedback", 0) or 0) <= 0:
            return self.fallback.generate_analytics(summary_data)
        if not self.settings.OPENAI_API_KEY:
            return self.fallback.generate_analytics(summary_data)

        try:
            client = self._get_client()
            resp = client.chat.completions.create(
                model=self.settings.OPENAI_MODEL,
                response_format={"type": "json_object"},
                temperature=0.3,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are an AI assistant for government analytics. Return valid JSON. "
                            "Never invent topics, counts, or locations not present in the input."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            "Return JSON with 'prioritized_topics' and 'ai_recommendations' grounded strictly in:\n"
                            f"{json.dumps(summary_data)}"
                        ),
                    },
                ],
            )
            data = parse_ai_json_dict(resp.choices[0].message.content or "{}")
            if "prioritized_topics" in data and "ai_recommendations" in data:
                return data
        except Exception as exc:
            logger.warning("OpenAI generate_analytics failed, using fallback: %s", exc)

        return self.fallback.generate_analytics(summary_data)

