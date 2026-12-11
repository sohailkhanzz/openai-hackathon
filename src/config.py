from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".trialbridge"

@dataclass(frozen=True)
class Settings:
    llm_provider: str
    llm_model: str
    embedding_provider: str
    embedding_model: str
    state: Path = STATE

    @classmethod
    def load(cls, llm: str | None = None, embedding: str | None = None) -> "Settings":
        load_dotenv(ROOT / ".env", override=False)
        # The original workspace stores its development credential one level above the clone.
        load_dotenv(ROOT.parent / ".env", override=False)
        provider = llm or os.getenv("LLM_PROVIDER") or (
            "openai" if os.getenv("OPENAI_API_KEY") else
            "gemini" if os.getenv("GEMINI") else "fixture"
        )
        embedding_provider = embedding or os.getenv("EMBEDDING_PROVIDER") or {
            "openai": "openai", "gemini": "local", "fixture": "keyword"
        }.get(provider, "keyword")
        llm_defaults = {"gemini": "gemini-3.5-flash-lite", "openai": "gpt-5.4-mini", "fixture": "verified-rules"}
        embedding_defaults = {
            "openai": "text-embedding-3-small",
            "local": "sentence-transformers/all-MiniLM-L6-v2",
            "keyword": "term-overlap",
        }
        if provider not in llm_defaults or embedding_provider not in embedding_defaults:
            raise ValueError("Invalid LLM_PROVIDER or EMBEDDING_PROVIDER")
        return cls(
            provider, (None if llm else os.getenv("LLM_MODEL")) or llm_defaults[provider],
            embedding_provider, (None if embedding else os.getenv("EMBEDDING_MODEL")) or embedding_defaults[embedding_provider],
        )

    def require_openai(self) -> None:
        if self.llm_provider != "openai" or self.embedding_provider not in {"openai", "keyword"}:
            raise ValueError("Submission mode requires OpenAI generation and OpenAI or keyword retrieval")
