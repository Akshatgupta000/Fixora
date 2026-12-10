from app.core.config import get_settings
from app.integrations.ai.base import AIProvider
from app.integrations.ai.gemini_provider import GeminiProvider
from app.integrations.ai.mock_provider import MockAIProvider
from app.integrations.ai.openai_provider import OpenAIProvider


def get_ai_provider() -> AIProvider:
    settings = get_settings()
    provider_name = settings.AI_PROVIDER.lower().strip()
    if provider_name == "gemini":
        return GeminiProvider()
    if provider_name == "openai":
        return OpenAIProvider()
    if provider_name in ("local", "local_nlp", "dl"):
        from app.integrations.ai.local_provider import LocalNLPProvider

        return LocalNLPProvider()
    return MockAIProvider()

