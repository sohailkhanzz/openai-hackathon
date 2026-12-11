# TEMPORARY: replace with OpenAI before submission
import os

from google import genai
from google.genai import types
from pydantic import BaseModel

from src.llm.base import ProviderError

class GeminiClient:
    provider = "gemini"

    def __init__(self, model: str) -> None:
        if not os.environ.get("GEMINI"):
            raise ProviderError("Set GEMINI in the local .env file")
        self.client = genai.Client(api_key=os.environ["GEMINI"], http_options=types.HttpOptions(timeout=60000))
        self.model = model
        self.usage: dict[str, int] = {}

    def generate_json(self, system: str, user: str, schema: type[BaseModel]) -> dict:
        self.usage = {}
        reply = self.client.models.generate_content(
            model=self.model, contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_json_schema=schema.model_json_schema(),
                max_output_tokens=16000,
                thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
            ),
        )
        if not reply.text:
            raise ProviderError("Gemini returned no structured text")
        metadata = reply.usage_metadata
        if metadata:
            self.usage = {
                "input_tokens": metadata.prompt_token_count or 0,
                "output_tokens": (metadata.candidates_token_count or 0) + (metadata.thoughts_token_count or 0),
            }
        return schema.model_validate_json(reply.text).model_dump(mode="json")
