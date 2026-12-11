"""Compose short explanations from source-checked rows. A provider may select citations."""
from typing import Protocol
from pydantic import BaseModel
from src.llm.base import ProviderError
from src.keyfit import field_label
from src.rules import MET, NOT_MET, OUT, READY, UNKNOWN

class Citations(BaseModel):
    source_ids: list[str]

class CitationProvider(Protocol):
    def generate(self, system, data, schema): ...

def why_status(verdict, rows, provider: CitationProvider | None = None):
    rows = [c for c in rows if c.category == "chart"]
    needed = NOT_MET if verdict == OUT else MET if verdict == READY else UNKNOWN
    candidates = {c.source_id:c for c in rows if c.result == needed}
    ids = list(candidates)[:3]
    if provider and ids:
        try:
            selected = provider.generate("Select up to three supplied source_ids that explain the prescreen status.",
                                         {"verdict":verdict,"checks":{k:c.reason for k,c in candidates.items()}}, Citations).source_ids
            if 0 < len(selected) <= 3 and len(set(selected)) == len(selected) and all(i in candidates for i in selected):
                ids = selected
        except ProviderError:
            pass
    if verdict == OUT:
        reason = "Screened out: " + candidates[ids[0]].reason
    elif verdict == READY:
        reason = f"Ready for coordinator review: all {len(rows)} chart checks met."
    else:
        fields = {f for c in candidates.values() for f in c.missing_fields}
        names = ", ".join(field_label(f) for f in sorted(fields)[:3])
        reason = f"Worth reviewing: {len(fields)} things to confirm" + (f" ({names})." if names else ".")
        if not rows:
            reason = "Needs information: no chart-checkable requirements have been identified."
    return {"text":reason,"source_ids":ids}
