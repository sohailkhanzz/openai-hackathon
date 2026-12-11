from src.config import Settings
from src.llm.base import LLM

def make_provider(settings: Settings) -> LLM | None:
    if settings.llm_provider == "fixture":
        return None
    if settings.llm_provider == "gemini":
        # TEMPORARY: replace with OpenAI before submission
        from src.llm.gemini_client import GeminiClient
        return GeminiClient(settings.llm_model)
    if settings.llm_provider == "openai":
        from src.llm.openai_client import OpenAIClient
        return OpenAIClient(settings.llm_model)
    raise ValueError("Invalid LLM provider")
