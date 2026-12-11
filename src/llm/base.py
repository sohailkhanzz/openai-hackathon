from typing import Protocol

from pydantic import BaseModel

class LLM(Protocol):
    provider: str
    model: str
    usage: dict[str, int]

    def generate_json(self, system: str, user: str, schema: type[BaseModel]) -> dict: ...

class ProviderError(RuntimeError):
    """A provider failure safe to show without exposing request data."""
