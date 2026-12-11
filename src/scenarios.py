"""Evidence grounded demonstration of one conflict across two registry records."""
from datetime import date
import re

from src.planner import LOOKUPS, best_plan, oncology_scenarios, stable_decisions
from src.rules import verified_facts

DEMO_TRIALS = ("NCT06377852", "NCT07137871")

def _quote(record: dict, required: str) -> str:
    return next((line.strip() for line in record["criteria"].splitlines()
                 if required in line.lower()), "")

def demo_sources(snapshot: dict) -> dict:
    records = {row["nct_id"]: row for row in snapshot.get("historical_examples", [])}
    if not all(identifier in records for identifier in DEMO_TRIALS):
        return {}
    first, second = (records[identifier] for identifier in DEMO_TRIALS)
    a = _quote(first, "previous treatment with a cdk4/6 inhibitor for metastatic breast cancer")
    b = _quote(second, "progression on treatment with a cdk 4/6 inhibitor and hormonal therapy")
    c = _quote(second, "must be ribociclib or abemaciclib")
    if not a or not b or not c or "12 months" not in a or "metastatic setting" not in b:
        return {}
    return {first["nct_id"]: {"study": first, "quotes": [a]},
            second["nct_id"]: {"study": second, "quotes": [b, c]}}

def treatment_conflict(chart: dict, confirmed: bool = False) -> list[dict]:
    facts = verified_facts(chart, "treatment_setting", "RX-1")
    if len({f["value"] for f in facts}) < 2 or confirmed:
        return []
    return facts

def confirmed_lookups(chart: dict, accepted_rx_log: bool) -> dict[str, str]:
    observed = {}
    settings = verified_facts(chart, "treatment_setting", "RX-1")
    accepted = next((f for f in settings if f["doc_id"] == "RX-LOG"), None)
    if accepted_rx_log and accepted:
        observed["setting"] = accepted["value"]
    facts = verified_facts(chart, "prior_progression", "RX-1")
    if len(facts) == 1 and isinstance(facts[0]["value"], bool):
        observed["progression"] = "documented" if facts[0]["value"] else "documented absent"
    facts = verified_facts(chart, "treatment_end", "RX-1")
    if len(facts) == 1:
        end = date.fromisoformat(facts[0]["value"])
        as_of = date.fromisoformat(chart["as_of"])
        cutoff = as_of.replace(year=as_of.year - 1, day=28 if (as_of.month, as_of.day) == (2, 29) else as_of.day)
        if end <= as_of:
            observed["recency"] = "within 12 months" if end >= cutoff else "older than 12 months"
    return observed

def demo_projection(observed: dict[str, str], budget: int = 2) -> dict:
    scenarios = oncology_scenarios(*DEMO_TRIALS, observed)
    remaining = tuple(lookup for lookup in LOOKUPS if lookup not in observed)
    return {"plan": best_plan(scenarios, remaining, budget), "settled": stable_decisions(scenarios),
            "possible_outcomes": {key: sorted({row.checks[key] for row in scenarios}) for key in DEMO_TRIALS}}

def registry_recheck(old: dict, new: dict, previous_review: dict | None = None) -> dict:
    if old["nct_id"] != new["nct_id"]:
        raise ValueError("Compare snapshots of the same registry ID")
    import difflib
    old_text, new_text = old["criteria"], new["criteria"]
    eligibility_changed = old_text != new_text
    status_changed = old["status"] != new["status"]
    stale = bool(previous_review and previous_review.get("trial_hash") == old["hash"]
                 and (eligibility_changed or status_changed))
    return {"nct_id": old["nct_id"], "eligibility_changed": eligibility_changed,
            "status_changed": status_changed, "review_stale": stale,
            "diff": list(difflib.unified_diff(old_text.splitlines(), new_text.splitlines(),
                                             fromfile="previous", tofile="current", lineterm=""))}
