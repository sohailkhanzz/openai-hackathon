from collections.abc import Sequence
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re

from src.config import Settings
from src.data.ctgov_client import digest
from src.llm.cache import write_json

def keyword_score(left: str, right: str) -> float:
    a = set(re.findall(r"[a-z0-9]+", left.lower()))
    b = set(re.findall(r"[a-z0-9]+", right.lower()))
    return len(a & b) / math.sqrt(len(a) * len(b)) if a and b else 0.0

def fuse_rankings(lexical: list[float], semantic: list[float]) -> list[int]:
    """Equal-weight reciprocal rank fusion without learned calibration."""
    merged = [0.0] * len(semantic)
    for scores in (lexical, semantic):
        for rank, index in enumerate(sorted(range(len(scores)), key=lambda i: -scores[i]), start=1):
            if scores is semantic or scores[index] > 0:
                merged[index] += 1 / (10 + rank)
    return sorted(range(len(merged)), key=lambda i: -merged[i])

def normalized(vector: Sequence[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    return [float(value / norm) for value in vector] if norm else [0.0 for value in vector]

@lru_cache(maxsize=2)
def local_encoder(model: str, path: Path):
    # TEMPORARY: replace with OpenAI before submission
    from fastembed import TextEmbedding
    return TextEmbedding(model_name=model, cache_dir=str(path), threads=2)

class EvidenceRanker:
    def __init__(self, settings: Settings, hybrid: bool = True) -> None:
        self.settings = settings
        self.hybrid = hybrid
        self.events: list[dict] = []

    def _vectors(self, texts: list[str]) -> list[list[float]]:
        provider, model = self.settings.embedding_provider, self.settings.embedding_model
        path = self.settings.state / "embeddings" / provider
        keys = [digest([provider, model, text]) for text in texts]
        vectors: dict[str, list[float]] = {}
        missing = {}
        for key, text in zip(keys, texts):
            source = path / f"{key}.json"
            if source.exists():
                try:
                    vectors[key] = json.loads(source.read_text(encoding="utf-8"))
                    continue
                except (ValueError, OSError):
                    pass
            missing[key] = text
        if missing:
            if provider == "openai":
                from openai import OpenAI
                api = OpenAI(api_key=os.environ["OPENAI_API_KEY"], timeout=30)
                reply = api.embeddings.create(model=model, input=list(missing))
                items = [item.embedding for item in sorted(reply.data, key=lambda item: item.index)]
                self.events.append({"provider": provider, "model": model, "input_tokens": reply.usage.prompt_tokens})
            elif provider == "local":
                encoder = local_encoder(model, self.settings.state / "models")
                items = list(encoder.embed(list(missing)))
                self.events.append({"provider": provider, "model": model, "encoded_texts": len(missing)})
            else:
                raise ValueError("Invalid embedding provider")
            for key, item in zip(missing, items, strict=True):
                vectors[key] = normalized(item)
                write_json(path / f"{key}.json", vectors[key])
        return [vectors[key] for key in keys]

    def rank(self, query: str, records: list[dict], limit: int = 3) -> list[dict]:
        return self.rank_many([query], records, limit)[0]

    def rank_many(self, queries: list[str], records: list[dict], limit: int = 3) -> list[list[dict]]:
        if not queries or not records:
            return [[] for _ in queries]
        texts = [row["text"] for row in records]
        lexical = [[keyword_score(query, text) for text in texts] for query in queries]
        order = [sorted(range(len(row)), key=lambda i: -row[i]) for row in lexical]
        if self.settings.embedding_provider == "keyword":
            return [[records[i] for i in row[:limit]] for row in order]
        try:
            vectors = self._vectors([*queries, *texts])
            docs = vectors[len(queries):]
            dense = [[sum(a * b for a, b in zip(query, doc, strict=True)) for doc in docs]
                     for query in vectors[:len(queries)]]
            order = [fuse_rankings(sparse, semantic) if self.hybrid else
                     sorted(range(len(semantic)), key=lambda i: -semantic[i])
                     for sparse, semantic in zip(lexical, dense, strict=True)]
        except Exception as exc:
            self.events.append({"provider": "keyword", "fallback_from": self.settings.embedding_provider,
                                "reason": type(exc).__name__})
        return [[records[i] for i in row[:limit]] for row in order]
