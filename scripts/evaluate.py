"""Compute observed scores with explicit denominators and provenance."""
import argparse
import csv
import json
from pathlib import Path
import statistics
from time import perf_counter

from src.config import ROOT, Settings
from src.authored import agreement
from src.data.ctgov_client import load_snapshot
from src.data.patients import load_patients, visible_chart
from src.embeddings import EvidenceRanker
from src.llm.cache import write_json
from src.planner import LOOKUPS, best_plan, oncology_scenarios, stable_decisions
from src.rules import NEEDS, OUT, READY, verifies
from src.scenarios import DEMO_TRIALS, demo_sources

ALIASES = {"ELIGIBLE": READY, "NOT_ELIGIBLE": OUT, "UNKNOWN": NEEDS,
           "NEEDS_INFO": NEEDS, READY: READY, OUT: OUT}

def csv_rows(path: Path, snapshot_id: str) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return [row for row in rows if row.get("snapshot_id", "").strip() == snapshot_id]

def metric(value, n: int, unit: str = "%") -> dict:
    return {"value": round(value, 3) if value is not None else None, "n": n, "unit": unit}

def rate(correct: int, total: int) -> dict:
    return metric(100 * correct / total if total else None, total)

def latest_runs(state: Path, provider: str, snapshot_id: str) -> list[dict]:
    latest = {}
    for path in (state / "runs" / provider).glob("*.json"):
        run = json.loads(path.read_text(encoding="utf-8"))
        if run["snapshot_id"] != snapshot_id or run["llm_provider"] != provider:
            continue
        patient_id = run["patient_id"]
        old = latest.get(patient_id)
        if old is None or (len(run["results"]), run["created_at"]) > (len(old["results"]), old["created_at"]):
            latest[patient_id] = run
    return list(latest.values())

def yesno(row: dict, key: str) -> bool | None:
    return {"yes": True, "no": False}.get(row.get(key, "").strip().lower())

def planner_benchmark() -> dict:
    def run(strategy: str) -> dict:
        truth = oncology_scenarios(*DEMO_TRIALS)
        resolved_counts = []
        wrong_exclusions = 0
        for expected in truth:
            subset = truth
            available = tuple(LOOKUPS)
            for budget in (2, 1):
                selection = best_plan(subset, available, budget)["lookup"] if strategy == "adaptive" else (
                    next((key for key in ("recency", "progression", "setting") if key in available), None)
                )
                if not selection:
                    break
                subset = [case for case in subset if case.facts[selection] == expected.facts[selection]]
                available = tuple(key for key in available if key != selection)
            actual = stable_decisions(subset)
            resolved_counts.append(sum(actual[key] == expected.checks[key] for key in actual))
            wrong_exclusions += sum(value == "NOT_MET" and expected.checks[key] == "MET"
                                    for key, value in actual.items())
        return {"scenarios": len(truth), "resolved_checks": sum(resolved_counts),
                "worst_case_resolved": min(resolved_counts), "wrong_exclusions": wrong_exclusions,
                "open_checks": len(truth) * 2 - sum(resolved_counts)}
    return {"reference": "Exhaustive proof over eight authored scenarios, two cited registry clauses",
            "fixed_order_baseline": run("fixed"), "adaptive": run("adaptive")}

def retrieval_benchmark(settings: Settings) -> dict:
    path = ROOT / "data/gold/evidence_queries.json"
    cases = json.loads(path.read_text(encoding="utf-8"))
    patients = {person["patient_id"]: person for person in load_patients()}
    outputs = {}
    configurations = [("keyword", Settings.load("fixture", "keyword"), False)]
    if settings.embedding_provider != "keyword":
        configurations.extend([(settings.embedding_provider, settings, False),
                               (settings.embedding_provider + " + keyword", settings, True)])
    for name, current, hybrid in configurations:
        ranker = EvidenceRanker(current, hybrid=hybrid)
        start = perf_counter()
        examples = []
        for case in cases:
            p = patients[case["patient_id"]]
            docs = visible_chart(p, tuple(packet["doc"]["id"] for packet in p["sealed"]))["documents"]
            hit = [row["id"] for row in ranker.rank(case["query"], docs)]
            examples.append({"case": case["id"], "top3": hit, "expected": case["expected"],
                             "found": case["expected"] in hit})
        outputs[name] = {
            "recall_at_3": rate(sum(row["found"] for row in examples), len(cases)),
            "seconds": round(perf_counter()-start, 3), "cases": examples, "events": ranker.events,
            "fallback": any("fallback_from" in event for event in ranker.events),
        }
    return outputs

def evaluate(snapshot: dict, settings: Settings, gold: Path, compare_retrieval: bool = False, fixture_predictions: dict | None = None) -> dict:
    sid = snapshot["snapshot_id"]
    runs = latest_runs(settings.state, settings.llm_provider, sid)
    study_index = {s["nct_id"]: s["criteria"] for group in snapshot["groups"].values() for s in group}
    label_rows = csv_rows(gold / "labels.csv", sid)
    votes = {}
    for row in label_rows:
        if (label := row["label"].strip().upper()) in ALIASES:
            votes.setdefault((row["patient_id"],row["nct_id"]),set()).add(ALIASES[label])
    labels = {(row["patient_id"], row["nct_id"]): ALIASES[label]
              for row in label_rows if len(votes.get((row["patient_id"],row["nct_id"]),())) == 1
              if (label := row["label"].strip().upper()) in ALIASES}
    predictions, observed, reference_total, reference_exact = {}, [], 0, 0
    review_reasons = {(r["patient_id"],r["nct_id"]):r.get("category","") for r in label_rows if r["label"]}
    studies = {s["nct_id"]:s for group in snapshot["groups"].values() for s in group}
    rejected, lines, shown_claims = 0, 0, 0
    for run in runs:
        chart = {doc["id"]: doc["text"] for doc in run["synthetic_chart"]["documents"]}
        for row in run["results"]:
            nct = row["nct_id"]
            predictions[(run["patient_id"], nct)] = row["verdict"]
            for check in row["checks"]:
                if check.get("category","chart") != "chart":
                    continue
                lines += 1
                rejected += int(check["evidence_rejected"])
                if check["result"] == "UNKNOWN":
                    continue
                shown_claims += 1
                reference_total += 1
                reference_exact += int(verifies(check["quote"], studies.get(nct,{}).get(check["source_id"],study_index.get(nct,"")) or ""))
                for source in check["patient_sources"]:
                    reference_total += 1
                    reference_exact += int(verifies(source["quote"], chart.get(source["doc_id"], "")))
    if settings.llm_provider == "fixture" and fixture_predictions is not None:
        predictions.update(fixture_predictions)
    for key, label in sorted(labels.items()):
        predicted = predictions.get(key, "MISSING")
        if predicted != label:
            observed.append({"patient_id": key[0], "nct_id": key[1], "expected": label, "actual": predicted, "category": review_reasons.get(key) or "Awaiting error review"})
    classes = {READY: "Criteria met", NEEDS: "Needs information", OUT: "Criterion unmet"}
    confusion = {}
    for pair, expected in labels.items():
        expected_name = classes[expected]
        actual = classes.get(predictions.get(pair, ""), "Missing")
        counts = confusion.setdefault(expected_name, {})
        counts[actual] = counts.get(actual, 0) + 1
    eligible = [key for key, label in labels.items() if label == READY]
    timing = []
    for row in csv_rows(gold / "timings.csv", sid):
        try:
            if row.get("provider") not in (None,"",settings.llm_provider):
                continue
            manual, assisted = float(row["manual_seconds"]), float(row["assisted_seconds"])
        except (ValueError, TypeError):
            continue
        if manual > 0 and assisted >= 0:
            timing.append((manual, assisted))
    planned = [value for row in csv_rows(gold / "criteria.csv", sid)
               if row.get("provider") in (None,"",settings.llm_provider) and (value := yesno(row, "correct")) is not None]
    references = [value for row in csv_rows(gold / "references.csv", sid)
                  if row.get("provider") in (None,"",settings.llm_provider) and (value := yesno(row, "relevant")) is not None]
    manual = statistics.mean(x[0] for x in timing) if timing else None
    assisted = statistics.mean(x[1] for x in timing) if timing else None
    return {
        "snapshot_id": sid, "provider": settings.llm_provider, "run_ids": [r["run_id"] for r in runs], "paired_manual_seconds": manual, "confusion": confusion,
        "kpis": {
            "Prescreening time per patient": metric(assisted, len(timing), "seconds"),
            "Manual screening time reduction": metric(
                100 * (manual - assisted) / manual if manual else None, len(timing)),
            "Eligible trials surfaced for review": rate(
                sum(predictions.get(key) in {READY, NEEDS} for key in eligible), len(eligible)),
            "Trial matching accuracy": rate(len(labels) - len(observed), len(labels)),
            "Eligibility criteria interpretation accuracy": rate(sum(planned), len(planned)),
            "Supporting reference relevance accuracy": rate(sum(references), len(references)),
        },
        "diagnostics": {
            "recall_numerator": sum(predictions.get(key) in {READY, NEEDS} for key in eligible),
            "pairs_awaiting_adjudication":sum(len(v) > 1 for v in votes.values()),
            "strict_ready_recall": rate(sum(predictions.get(key) == READY for key in eligible), len(eligible)),
            "exact_quote_verification": rate(reference_exact, reference_total),
            "answered_source_lines": rate(shown_claims, lines),
            "eligible_label_count": len(eligible), "labelled_pairs": len(labels), "rejected_claims": rejected,
            "pipeline_seconds_per_patient": metric(
                statistics.mean(r["pipeline_seconds"] for r in runs) if runs else None, len(runs), "seconds"),
            "upstream_generation_attempts": sum(call["attempts"] for r in runs for call in r["calls"]),
            "cached_generations": sum(call["cached"] for r in runs for call in r["calls"]),
            "input_tokens": sum(call.get("input_tokens", 0) for r in runs for call in [*r["calls"], *r["embedding_events"]]),
            "output_tokens": sum(call.get("output_tokens", 0) for r in runs for call in r["calls"]),
        },
        "planner": planner_benchmark() if demo_sources(snapshot) else None,
        "retrieval": retrieval_benchmark(settings) if compare_retrieval else {},
        "authored_expectations": agreement(snapshot) if settings.llm_provider == "fixture" else None,
        "errors": observed,
    }

def fmt(row: dict) -> str:
    return "Unmeasured" if row["value"] is None else f"{row['value']:g} {row['unit']}"

def render(report: dict) -> str:
    lines = ["# TrialBridge KPI report", "",
             f"Snapshot: `{report['snapshot_id']}`", "",
             f"Provider: **{report['provider']}** · {len(report['run_ids'])} matched audit runs", "",
             "Blank gold labels or human measurements produce Unmeasured.", "",
             "| KPI | Observed | Denominator |", "| --- | --- | --- |"]
    for kpi, row in report["kpis"].items():
        lines.append(f"| {kpi} | {fmt(row)} | {row['n']} |")
    lines.extend(["", "## Diagnostics", ""])
    for key, value in report["diagnostics"].items():
        rendered = f"{fmt(value)} (n={value['n']})" if isinstance(value, dict) else str(value)
        lines.append(f"- {key.replace('_', ' ')}: {rendered}")
    if report["planner"]:
        lines.extend(["", "## Two-lookup planner", "", report["planner"]["reference"], ""])
        for name in ("fixed_order_baseline", "adaptive"):
            line = report["planner"][name]
            lines.append(f"- {name.replace('_', ' ')}: {line['resolved_checks']} resolved, "
                         f"{line['open_checks']} open, {line['wrong_exclusions']} false exclusions")
    if report["retrieval"]:
        lines.extend(["", "## Evidence retrieval ablation", ""])
        for name, row in report["retrieval"].items():
            suffix = " (keyword fallback observed)" if row["fallback"] else ""
            lines.append(f"- {name}: {fmt(row['recall_at_3'])} recall@3 "
                         f"on {row['recall_at_3']['n']} authored synthetic evidence queries{suffix}")
    authored = report.get("authored_expectations")
    if authored:
        lines.extend(["", "## Agreement with authored expectations", "",
                      authored["label"] + ". " + authored["scope"],
                      f"{authored['correct']}/{authored['n']} selected checks agree ({authored['value']}%).",
                      "Human clinical accuracy remains awaiting independent reviewer labels."])
        for row in authored["disagreements"]:
            lines.append(f"- {row['id']} expected {row['expected']}, observed {row['actual']}")
    lines.extend(["", "## Error examples", ""])
    if report["errors"]:
        for row in report["errors"][:10]:
            lines.append(f"- {row['patient_id']} · {row['nct_id']} · expected {row['expected']}, got {row['actual']}")
    else:
        lines.append("No labelled disagreements available to display.")
    return "\n".join(lines) + "\n"

def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate frozen TrialBridge prescreen runs")
    parser.add_argument("--provider", choices=["fixture", "gemini", "openai"])
    parser.add_argument("--embeddings", choices=["keyword", "local", "openai"])
    parser.add_argument("--screen-all", action="store_true",help="Generate fresh rules-only runs for every frozen chart")
    parser.add_argument("--retrieval-ablation", action="store_true")
    parser.add_argument("--gold", type=Path, default=ROOT / "data/gold")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    settings = Settings.load(args.provider, args.embeddings)
    pack = load_snapshot(ROOT / "data/snapshots")
    if args.screen_all:
        if settings.llm_provider != "fixture":
            parser.error("--screen-all is a rules-only benchmark")
        from src.screening import screen
        for person in load_patients():
            screen(visible_chart(person),pack["groups"][person["condition"]],pack["snapshot_id"],settings)
    out = args.out or (ROOT / "reports/fixture" if settings.llm_provider == "fixture" else settings.state / "reports" / "gemini" if settings.llm_provider == "gemini" else ROOT / "reports")
    report = evaluate(load_snapshot(ROOT / "data/snapshots"), settings, args.gold, args.retrieval_ablation)
    write_json(out / "kpi_report.json", report)
    (out / "kpi_report.md").write_text(render(report), encoding="utf-8")
    print(out)

if __name__ == "__main__":
    main()
