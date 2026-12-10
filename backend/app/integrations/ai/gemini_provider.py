import json
import threading
import time
from typing import Any, Iterator, Optional

from app.core.config import get_settings
from app.core.logging import logger
from app.integrations.ai.base import AIAnalysisResult, AIProvider, ChatAIResult, parse_ai_json_dict
from app.integrations.ai.mock_provider import MockAIProvider


class GeminiProvider(AIProvider):
    """Google Gemini AI provider with client reuse, streaming, and deterministic fallback."""

    _client_lock = threading.Lock()
    _cached_client: Any = None
    _cached_client_key: Optional[tuple[str, int]] = None

    def __init__(self) -> None:
        self.settings = get_settings()
        self.fallback = MockAIProvider()

    def _get_client(self) -> Any:
        from google import genai  # type: ignore
        from google.genai import types  # type: ignore

        timeout_ms = max(1000, int(self.settings.AI_REQUEST_TIMEOUT * 1000))
        key = (self.settings.GEMINI_API_KEY, timeout_ms)
        with self._client_lock:
            if self._cached_client is not None and self._cached_client_key == key:
                return self._cached_client
            client = genai.Client(
                api_key=self.settings.GEMINI_API_KEY,
                http_options=types.HttpOptions(timeout=timeout_ms),
            )
            self._cached_client = client
            self._cached_client_key = key
            return client

    @staticmethod
    def _is_transient_error(exc: Exception) -> bool:
        msg = str(exc).lower()
        return any(tok in msg for tok in ("429", "503", "502", "504", "timeout", "timed out", "temporarily"))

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
                if attempt == 0 and self._is_transient_error(exc):
                    time.sleep(0.6)
                else:
                    break

        return self.fallback.analyze_feedback(title, body)

    def chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 4000,
        temperature: float = 0.7,
        model_override: Optional[str] = None,
    ) -> ChatAIResult:
        if not self.settings.GEMINI_API_KEY:
            return self.fallback.chat(messages, max_tokens=max_tokens, temperature=temperature)

        model_name = (model_override or self.settings.GEMINI_MODEL).strip()
        try:
            client = self._get_client()
            formatted = "\n\n".join(f"[{m['role'].upper()}]: {m['content']}" for m in messages)
            response = client.models.generate_content(
                model=model_name,
                contents=formatted,
                config={"temperature": temperature, "max_output_tokens": max_tokens},
            )
            text = response.text or ""
            return ChatAIResult(
                content=text,
                token_usage=max(1, len(text.split())),
                model=model_name,
            )
        except Exception as exc:
            logger.warning("Gemini chat failed, using fallback: %s", exc)
            return self.fallback.chat(messages, max_tokens=max_tokens, temperature=temperature)

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 4000,
        temperature: float = 0.7,
        model_override: Optional[str] = None,
    ) -> Iterator[str]:
        if not self.settings.GEMINI_API_KEY:
            yield self.fallback.chat(messages, max_tokens=max_tokens, temperature=temperature).content
            return

        model_name = (model_override or self.settings.GEMINI_MODEL).strip()
        client = self._get_client()
        formatted = "\n\n".join(f"[{m['role'].upper()}]: {m['content']}" for m in messages)
        for chunk in client.models.generate_content_stream(
            model=model_name,
            contents=formatted,
            config={"temperature": temperature, "max_output_tokens": max_tokens},
        ):
            text = getattr(chunk, "text", None)
            if text:
                yield text

    def generate_analytics(self, summary_data: dict[str, Any]) -> dict[str, Any]:
        if int(summary_data.get("total_feedback", 0) or 0) <= 0:
            return self.fallback.generate_analytics(summary_data)
        if not self.settings.GEMINI_API_KEY:
            return self.fallback.generate_analytics(summary_data)

        prompt = (
            "Based ONLY on the following real citizen feedback summary and topics, return a JSON object with "
            "'prioritized_topics' (matching the provided topics and counts without inventing new topics, locations, or fake scores) "
            "and 'ai_recommendations' (object with immediate_actions, long_term_strategies, resource_allocation, "
            "communication_strategies grounded strictly in the provided data).\n\n"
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
