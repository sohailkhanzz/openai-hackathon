import os
from openai import OpenAI
from pydantic import BaseModel

from src.llm.base import ProviderError

class OpenAIClient:
    provider = "openai"

    def __init__(self, model: str) -> None:
        if not os.environ.get("OPENAI_API_KEY"):
            raise ProviderError("Set OPENAI_API_KEY in the local .env file")
        self.client = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=60, max_retries=0)
        self.model = model
        self.usage: dict[str, int] = {}

    def generate_json(self, system: str, user: str, schema: type[BaseModel]) -> dict:
        self.usage = {}
        reply = self.client.responses.parse(
            model=self.model, input=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            text_format=schema, store=False,
        )
        if reply.usage:
            self.usage = {"input_tokens": reply.usage.input_tokens, "output_tokens": reply.usage.output_tokens}
        if reply.output_parsed is None:
            raise ProviderError("OpenAI returned no parsed output")
        return reply.output_parsed.model_dump(mode="json")
