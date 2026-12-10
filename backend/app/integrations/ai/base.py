from abc import ABC, abstractmethod
import json
from typing import Any, Iterator, Optional

from pydantic import BaseModel, Field


def parse_ai_json_dict(raw_text: str) -> dict[str, Any]:
    """Parse an LLM JSON response safely, stripping optional markdown code fences."""
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 2 and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    if not cleaned:
        return {}
    parsed = json.loads(cleaned)
    return parsed if isinstance(parsed, dict) else {}


class AIAnalysisResult(BaseModel):
    sentiment: str = "neutral"  # positive | negative | neutral
    urgency_level: str = "medium"  # low | medium | high | critical
    severity: str = "medium"  # low | medium | high | critical
    feedback_type: str = "suggestion"  # suggestion | problem | praise | complaint | question
    tags: list[str] = Field(default_factory=list)
    department: str = "General Services"
    domain: str = "General Services"
    required_expertise: list[str] = Field(default_factory=list)
    estimated_affected_population: int = 0
    entities: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.75
    is_fallback: bool = False
    model_version: str = "ai-v1"
    summary: str = ""
    is_spam: bool = False
    is_toxic: bool = False
    duplicate_of_id: Optional[int] = None


from typing import Optional  # noqa: E402


class ChatAIResult(BaseModel):
    content: str
    token_usage: int = 0
    model: str = "mock"


class AIProvider(ABC):
    @abstractmethod
    def analyze_feedback(self, title: str, body: str) -> AIAnalysisResult:
        """Analyze a single piece of citizen feedback."""

    @abstractmethod
    def chat(self, messages: list[dict[str, str]], max_tokens: int = 4000, temperature: float = 0.7) -> ChatAIResult:
        """Generate a chat completion given conversation history."""

    def stream_chat(
        self,
        messages: list[dict[str, str]],
        max_tokens: int = 4000,
        temperature: float = 0.7,
        model_override: Optional[str] = None,
    ) -> Iterator[str]:
        """Yield chat response chunks progressively. Defaults to single-chunk non-streaming."""
        res = self.chat(messages, max_tokens=max_tokens, temperature=temperature)
        if res.content:
            yield res.content

    @abstractmethod
    def generate_analytics(self, summary_data: dict[str, Any]) -> dict[str, Any]:
        """Generate prioritized topics and strategic recommendations from aggregated feedback."""

