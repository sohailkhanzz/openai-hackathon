import json
import os
from pathlib import Path
import random
import tempfile
from time import sleep
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from src.data.ctgov_client import digest
from src.llm.base import LLM, ProviderError

Schema = TypeVar("Schema", bound=BaseModel)
PROMPT_VERSION = "trialbridge-2026-12-10-v1"

def write_json(path: Path, value: object, indent: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w", encoding="utf-8") as tmp:
            tmp_path = Path(tmp.name)
            json.dump(value, tmp, ensure_ascii=False, indent=indent)
        for attempt in range(5):
            try:
                os.replace(tmp_path, path)
                break
            except PermissionError:
                # Windows scanners can briefly lock an otherwise writable destination.
                if os.name != "nt" or attempt == 4:
                    raise
                sleep(0.025 * 2 ** attempt)
    finally:
        if tmp_path:
            tmp_path.unlink(missing_ok=True)

class CachedLLM:
    def __init__(self, provider: LLM | None, state: Path) -> None:
        self.provider = provider
        self.state = state
        self.events: list[dict] = []

    def generate(self, system: str, data: dict, schema: type[Schema]) -> Schema:
        if self.provider is None:
            raise ProviderError("Fixture mode uses local rules")
        user = json.dumps(data, ensure_ascii=False, sort_keys=True)
        provider = self.provider
        key = digest([PROMPT_VERSION, provider.provider, provider.model, system, user, schema.model_json_schema()])
        path = self.state / "responses" / provider.provider / f"{key}.json"
        event = {"provider": provider.provider, "model": provider.model, "request_id": key,
                 "schema": schema.__name__, "prompt_version": PROMPT_VERSION}
        if path.exists():
            try:
                result = schema.model_validate_json(path.read_text(encoding="utf-8"))
            except (OSError, ValidationError):
                pass
            else:
                self.events.append({**event, "cached": True, "attempts": 0})
                return result
        for attempt in range(1, 5):
            try:
                result = schema.model_validate(provider.generate_json(system, user, schema))
            except Exception as exc:
                status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
                temporary = status in (408, 429, 500, 502, 503, 504) or (
                    type(exc).__name__ in {"APITimeoutError", "APIConnectionError", "ReadTimeout", "ConnectError"}
                )
                if temporary and attempt < 4:
                    sleep(2 ** (attempt - 1) + random.uniform(0, 0.4))
                    continue
                detail = f"HTTP {status}" if isinstance(status, int) else type(exc).__name__
                self.events.append({**event, "error": detail, "attempts": attempt, "cached": False})
                raise ProviderError(f"{provider.provider} request failed ({detail})") from None
            write_json(path, result.model_dump(mode="json"))
            self.events.append({**event, "cached": False, "attempts": attempt, **provider.usage})
            return result
        raise AssertionError("unreachable")
