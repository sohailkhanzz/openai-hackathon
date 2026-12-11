"""Adapt the screening engine to the typed web contract."""
from collections import defaultdict
from functools import lru_cache

from src.keyfit import rank_key, ranking_reason
from src.config import ROOT, Settings
from src.data.ctgov_client import load_snapshot
from src.data.patients import load_patients, visible_chart
from src.embeddings import EvidenceRanker
from src.llm.cache import CachedLLM
from src.rules import source_spans, verifies
from src.screening import assess_trial

@lru_cache(maxsize=1)
def snapshot() -> dict:
    return load_snapshot(ROOT / "data/snapshots")

@lru_cache(maxsize=1)
def patients() -> dict:
    return {p["patient_id"]: p for p in load_patients()}

def all_studies() -> dict:
    pack = snapshot()
    rows = [trial for group in pack["groups"].values() for trial in group]
    return {trial["nct_id"]: trial for trial in [*rows, *pack.get("historical_examples", [])]}

def provider(settings: Settings) -> dict:
    return {"name": settings.llm_provider, "model": settings.llm_model,
            "embeddings": settings.embedding_provider, "temporary": settings.llm_provider == "gemini"}

def trial_card(row: dict, trial: dict) -> dict:
    spans = {span["source_id"]: span for span in source_spans(trial["criteria"])}
    return {"id": row["nct_id"], "title": row["title"], "url": row["url"], "status": row["status"],
            "verdict": row["verdict"], "phase": trial.get("phase", []), "conditions": trial.get("conditions", []),
            "score":row["score"], "ranking_reason":ranking_reason(row["score"]), "key_fit":row["key_fit"], "summary":row["summary"], "registry_text":trial["criteria"],
            "errors": row["errors"], "criteria": [
                {"id": check["source_id"], "type": spans.get(check["source_id"], {}).get("section", "unclear"),
                 "category":check.get("category","chart"), "scope": check["scope"], "quote": check["quote"], "status": check["result"],
                 "method": check["method"], "reason": check["reason"], "evidence": check["patient_sources"],
                 "missing_fields": check["missing_fields"], "verified": verifies(check["quote"], trial.get(check["source_id"],trial["criteria"]) or ""),
                 "rejected": check["evidence_rejected"]}
                for check in row["checks"]
            ]}

@lru_cache(maxsize=128)
def preview_cards(patient_id: str) -> list[dict]:
    person = patients()[patient_id]
    chart = visible_chart(person)
    settings = Settings.load("fixture", "keyword")
    ranker, llm = EvidenceRanker(settings), CachedLLM(None, settings.state)
    rows = snapshot()["groups"][person["condition"]]
    index = {t["nct_id"]:t for t in rows}
    return [trial_card(row,index[row["nct_id"]]) for row in sorted(
        (assess_trial(t,chart,llm,ranker) for t in rows),key=rank_key)]

def patient_view(person: dict) -> dict:
    facts = []
    source = visible_chart(person)
    for value in source["facts"]:
        facts.append({"field": value["field"], "value": value["value"], "unit": value["unit"],
                      "quote": value["quote"], "source": value["doc_id"], "date": value["date"]})
    return {"id": source["patient_id"], "condition": source["condition"], "as_of": source["as_of"],
            "documents":[{**d,"title":d.get("title",d["id"])} for d in source["documents"]], "facts": facts, "synthetic": source["synthetic"]}
