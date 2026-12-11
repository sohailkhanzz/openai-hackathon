"""Budgeted chart review over explicit, bounded scenarios."""
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import product

from src.rules import MET, NOT_MET, UNKNOWN

@dataclass(frozen=True)
class Scenario:
    facts: dict[str, str]
    checks: dict[str, str]

LOOKUPS = {
    "setting": "Verify the treatment setting for this course",
    "progression": "Find the progression assessment for this course",
    "recency": "Find the documented course end date",
}

def stable_decisions(scenarios: Sequence[Scenario]) -> dict[str, str]:
    if not scenarios:
        return {}
    return {key: value for key, value in scenarios[0].checks.items()
            if value != UNKNOWN and all(case.checks[key] == value for case in scenarios)}

def best_plan(scenarios: Sequence[Scenario], remaining: tuple[str, ...], budget: int) -> dict:
    settled = stable_decisions(scenarios)
    best = {"lookup": None, "guaranteed_resolutions": len(settled), "settled": settled, "branches": {}}
    if budget <= 0 or not scenarios:
        return best
    for lookup in remaining:
        groups: dict[str, list[Scenario]] = defaultdict(list)
        for case in scenarios:
            groups[case.facts[lookup]].append(case)
        if len(groups) < 2:
            continue
        rest = tuple(key for key in remaining if key != lookup)
        branches = {answer: best_plan(group, rest, budget - 1) for answer, group in sorted(groups.items())}
        floor = min(result["guaranteed_resolutions"] for result in branches.values())
        if floor > best["guaranteed_resolutions"]:
            best = {"lookup": lookup, "guaranteed_resolutions": floor, "settled": settled,
                    "branches": branches}
    return best

def oncology_scenarios(first: str, second: str, observed: dict[str, str] | None = None) -> list[Scenario]:
    observed = observed or {}
    expected = []
    for setting, progression, recency in product(
        ("adjuvant", "metastatic"), ("documented", "documented absent"), ("older than 12 months", "within 12 months")
    ):
        facts = {"setting": setting, "progression": progression, "recency": recency}
        if any(facts[key] != value for key, value in observed.items()):
            continue
        expected.append(Scenario(facts, {
            first: NOT_MET if setting == "metastatic" or recency == "within 12 months" else MET,
            second: MET if setting == "metastatic" and progression == "documented" else NOT_MET,
        }))
    return expected

def missing_worklist(results: list[dict]) -> list[dict]:
    work: dict[str, dict[str, set[str]]] = defaultdict(lambda: {"trials": set(), "only_recorded_gap": set()})
    for trial in results:
        if trial["verdict"] != "NEEDS_INFO":
            continue
        unknown = [check for check in trial["checks"] if check["result"] == UNKNOWN and check.get("category", "chart") == "chart"]
        fields = {name for check in unknown for name in check["missing_fields"]}
        for field in fields:
            work[field]["trials"].add(trial["nct_id"])
            if len(unknown) == 1 and unknown[0]["missing_fields"] == [field] and unknown[0]["scope"] == "global":
                work[field]["only_recorded_gap"].add(trial["nct_id"])
    return sorted(
        [{"field": field, **{key: sorted(ids) for key, ids in value.items()}} for field, value in work.items()],
        key=lambda item: (-len(item["only_recorded_gap"]), -len(item["trials"]), item["field"]),
    )
