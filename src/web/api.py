"""Local API for the TrialBridge coordinator workspace."""
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
import json
import logging
import os
from threading import Lock
from scripts.evaluate import evaluate, planner_benchmark
from src.web import measurement
from uuid import UUID, uuid4

from fastapi import FastAPI, HTTPException
import requests

from src.config import ROOT, Settings
from src.data.ctgov_client import Registry, digest, normalize
from src.data.patients import visible_chart
from src.llm.base import ProviderError
from src.planner import LOOKUPS, missing_worklist
from src.scenarios import confirmed_lookups, demo_projection, demo_sources, registry_recheck, treatment_conflict
from src.screening import record_review, screen
from src.web.contracts import (
    PatientSummary, SavedReplay, Job, Metrics, Recheck, Replay, ReplayRequest, Review, ReviewRequest, ScreenRequest, Started, Workspace,
)
from src.web.patient_summary import summarize_patient, patient_option
from src.web.presentation import all_studies, patient_view, patients, preview_cards, provider, snapshot, trial_card

app = FastAPI(title="TrialBridge coordinator API", version="1.0.0")
app.include_router(measurement.router)
jobs: dict[str, dict] = {}
job_lock = Lock()
workers = ThreadPoolExecutor(max_workers=2, thread_name_prefix="trialbridge")
REPLAY_NAMES = {"RX-LOG": "Medication administration record", "RX-END": "Pharmacy end date",
                "PROGRESSION": "Progression assessment"}

def person(identifier: str) -> dict:
    if identifier not in patients():
        raise HTTPException(404, "Synthetic chart not found")
    return patients()[identifier]

def stored_run(identifier: UUID) -> dict:
    state = Settings.load().state
    for mode in ("fixture", "gemini", "openai"):
        path = state / "runs" / mode / f"{identifier}.json"
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    raise HTTPException(404, "Saved run not found")

def reviews() -> list[dict]:
    state = Settings.load().state / "reviews"
    items = []
    for path in state.glob("*/*.json"):
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            if entry.get("nct_id"):
                items.append(entry)
        except (OSError, ValueError):
            continue
    return sorted(items, key=lambda item: item.get("created_at", ""), reverse=True)

def review_view(record: dict) -> dict:
    return {"id": record["review_id"], "patient_id": record.get("patient_id", ""),
            "trial_id": record["nct_id"], "action": record["action"],
            "comment": record["comment"], "created_at": record["created_at"]}

@app.get("/api/workspace", response_model=Workspace)
def get_workspace(patient_id: str = "P-001", include_preview: bool = True):
    current = person(patient_id)
    data = snapshot()
    return {"patients": [patient_option(p) for p in patients().values()],
            "patient": patient_view(current), "provider": provider(Settings.load()),
            "captured_at": data.get("group_captured_at",{}).get(current["condition"],data["captured_at"]), "snapshot_id": data["snapshot_id"],
            "trials": preview_cards(patient_id) if include_preview else [], "preview": include_preview,
            "ai_available": bool((Settings.load().llm_provider == "openai" and os.getenv("OPENAI_API_KEY")) or
                                 (Settings.load().llm_provider == "gemini" and os.getenv("GEMINI"))),
            "worklist": missing_worklist([{"nct_id":t["id"],"verdict":t["verdict"],"checks":[
                {**c,"result":c["status"]} for c in t["criteria"]]} for t in preview_cards(patient_id)]) if include_preview else []}

def update_job(identifier: str, **updates) -> None:
    with job_lock:
        jobs[identifier].update(updates)

def execute_screen(identifier: str, request: ScreenRequest, incoming: dict) -> None:
    try:
        settings = Settings.load("fixture", "keyword") if request.provider == "fixture" else Settings.load()
        pack = snapshot()
        update_job(identifier, step="Retrieve", provider=provider(settings))
        if request.mode == "live":
            studies = [normalize(raw) for raw in islice(Registry().studies(incoming["condition"]), request.count)]
            sid = "live-" + digest(studies)
            retrieved_at = datetime.now(timezone.utc).isoformat()
        else:
            studies = pack["groups"][incoming["condition"]]
            sid = pack["snapshot_id"]
            retrieved_at = pack.get("group_captured_at",{}).get(incoming["condition"],pack["captured_at"])
        registry_source = {"mode":request.mode,"retrieved_at":retrieved_at,"snapshot_id":sid}
        update_job(identifier, step="Rank", total=min(len(studies), request.count),registry_source=registry_source)
        def record_event(event):
            with job_lock:
                jobs[identifier]["events"].append(event)
                jobs[identifier]["run_id"] = event["run_id"]
                if event["type"] == "run_started":
                    jobs[identifier]["created_at"] = event["payload"]["started_at"]
        report = screen(visible_chart(incoming), studies, sid, settings, request.count,
                        progress=lambda step, i, total: update_job(identifier, step=step, current=i, total=total),
                        event_sink=record_event,registry_source=registry_source)
        indexed = {entry["nct_id"]: entry for entry in studies}
        update_job(identifier, state="complete", step="Shortlist", current=len(report["results"]),
                   run_id=report["run_id"], elapsed=report["pipeline_seconds"],
                   trials=[trial_card(row, indexed[row["nct_id"]]) for row in report["results"]],
                   worklist=missing_worklist(report["results"]))
    except requests.RequestException as error:
        logging.getLogger(__name__).exception("Live registry retrieval failed for screening job %s", identifier)
        status = error.response.status_code if error.response is not None else None
        message = (
            f"ClinicalTrials.gov could not load live trials (HTTP {status}). Return to the chart to retry or choose Saved registry capture."
            if status else
            "ClinicalTrials.gov could not be reached. Check your connection and retry, or choose Saved registry capture."
        )
        update_job(identifier, state="error", error=message)
    except (ProviderError, ValueError) as error:
        logging.getLogger(__name__).exception("Screening configuration or data failed for job %s", identifier)
        message = str(error) if isinstance(error, ProviderError) else "Screening configuration or data could not be processed. Return to the chart and retry."
        update_job(identifier, state="error", error=message)
    except Exception:
        logging.getLogger(__name__).exception("Screen job failed for job %s", identifier)
        update_job(identifier, state="error", error="Screening could not finish. Retry the request.")

@app.post("/api/screen", response_model=Started, status_code=202)
def start_screen(request: ScreenRequest):
    incoming = person(request.patient_id)
    identifier = str(uuid4())
    with job_lock:
        jobs[identifier] = {"state": "running", "step": "Retrieve", "total": 0, "current": 0, "events": [], "registry_source":{"mode":request.mode}}
    workers.submit(execute_screen, identifier, request, incoming)
    return {"job_id": identifier}

@app.get("/api/screen/{job_id}", response_model=Job)
def get_screen(job_id: UUID, after: int = 0):
    with job_lock:
        row = jobs.get(str(job_id))
        if row is None:
            raise HTTPException(404, "Screening job not found")
        if after < 0:
            raise HTTPException(422,"Event cursor must be nonnegative")
        return {**row,"events":[e for e in row["events"] if e["sequence"] > after]}

@app.get("/api/patients/{patient_id}/summary",response_model=PatientSummary)
def patient_summary(patient_id: str):
    p = person(patient_id)
    return summarize_patient(p,len(snapshot()["groups"][p["condition"]]))

@app.get("/api/runs/{run_id}/replay",response_model=SavedReplay)
def replay_run(run_id: UUID):
    run = stored_run(run_id)
    if "events" not in run:
        raise HTTPException(409,"This older run has no recorded event log. Start a new screening.")
    # Run metadata is frozen in the audit. Replaying never invokes providers.
    studies = run.get("trial_sources",all_studies())
    trials = [trial_card(row,studies[row["nct_id"]]) for row in run["results"] if row["nct_id"] in studies]
    return {"run_id":run["run_id"],"created_at":run["created_at"],
            "label":f"Replay of run {run['run_id']} recorded {run['created_at']}",
            "registry_source":run.get("registry_source"),
            "events":run["events"],"trials":trials,"worklist":missing_worklist(run["results"])}


@app.get("/api/reviews", response_model=list[Review])
def get_reviews(patient_id: str = "P-001"):
    person(patient_id)
    return [review_view(row) for row in reviews() if row.get("patient_id") == patient_id]

@app.post("/api/reviews", response_model=Review, status_code=201)
def save_review(request: ReviewRequest):
    selected = person(request.patient_id)
    settings = Settings.load()
    if request.run_id:
        try:
            run = stored_run(UUID(request.run_id))
        except ValueError:
            raise HTTPException(422, "Invalid run identifier") from None
    else:
        choice = next((row for row in snapshot()["groups"][selected["condition"]]
                       if row["nct_id"] == request.trial_id), None)
        if choice is None:
            raise HTTPException(404, "Trial is not in the current review set")
        settings = Settings.load("fixture", "keyword")
        run = screen(visible_chart(selected), [choice], snapshot()["snapshot_id"], settings)
    if run["patient_id"] != request.patient_id:
        raise HTTPException(422, "The saved run belongs to a different chart")
    try:
        review = record_review(settings, run, request.trial_id, request.action, request.comment)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    return review_view(review)

@app.post("/api/replay", response_model=Replay)
def get_replay(request: ReplayRequest):
    if len(set(request.revealed)) != len(request.revealed) or not set(request.revealed) <= REPLAY_NAMES.keys():
        raise HTTPException(422, "Invalid record selection")
    chart = visible_chart(person("P-001"), tuple(request.revealed))
    confirmed = request.confirmed and "RX-LOG" in request.revealed
    conflicted = treatment_conflict(chart, confirmed)
    observed = confirmed_lookups(chart, confirmed)
    projection = demo_projection(observed, max(0, 2-len(request.revealed)))
    sources = demo_sources(snapshot())
    revealed = {row["id"]: row["text"] for row in chart["documents"] if row["id"] in request.revealed}
    variants = []
    for setting in ("adjuvant", "metastatic"):
        variant = demo_projection({"setting": setting}, 1)
        variants.append({"setting": setting, "next_lookup": LOOKUPS.get(variant["plan"]["lookup"]),
                         "checks": variant["possible_outcomes"]})
    benchmark = planner_benchmark()
    guarantee = benchmark["adaptive"]["worst_case_resolved"]
    open_fixed = len(sources)-benchmark["fixed_order_baseline"]["worst_case_resolved"]
    return {"tree":demo_projection({})["plan"],"observed":observed,
            "explanation":f"Across {benchmark['adaptive']['scenarios']} authored scenarios, checking the setting first settles {guarantee} cited checks in two lookups in every case. Fixed order leaves up to {open_fixed} open.",
            "available": bool(sources), "verified": confirmed, "conflict": [
                {key: fact[key] for key in ("doc_id", "quote", "field", "date")} for fact in conflicted],
            "documents": [{"id": key, "name": label, "text": revealed.get(key)}
                          for key, label in REPLAY_NAMES.items()],
            "sources": [{"id": key, "quotes": row["quotes"], "url": row["study"]["url"]}
                        for key, row in sources.items()],
            "branches": variants, "next_lookup": LOOKUPS.get(projection["plan"]["lookup"]),
            "settled": projection["settled"], "guaranteed": projection["plan"]["guaranteed_resolutions"]}

@app.get("/api/metrics", response_model=Metrics)
def get_metrics():
    settings = Settings.load("fixture","keyword")
    fixture = json.loads((ROOT / "reports/fixture/kpi_report.json").read_text(encoding="utf-8"))
    predictions = {(pid,t["id"]):t["verdict"] for pid in patients() for t in preview_cards(pid)}
    data = evaluate(snapshot(),settings,measurement.GOLD,fixture_predictions=predictions)
    return {"scores":[{"name":k,**v} for k,v in data["kpis"].items()],
            "provider":"fixture","confusion":data["confusion"],"errors":data["errors"],
            "recall_numerator":data["diagnostics"]["recall_numerator"],
            "manual_seconds":data["paired_manual_seconds"],"assisted_seconds":data["kpis"]["Prescreening time per patient"]["value"],
            "reduction":data["kpis"]["Manual screening time reduction"]["value"],
            "retrieval":[{"name":k,"recall":v["recall_at_3"]["value"],"n":v["recall_at_3"]["n"],"fallback":v["fallback"]}
                         for k,v in fixture["retrieval"].items()],
            "planner":[{"name":label,"resolved":data["planner"][k]["resolved_checks"],"open":data["planner"][k]["open_checks"]}
                       for k,label in (("fixed_order_baseline","Fixed order"),("adaptive","Adaptive plan"))]}

@app.get("/api/overview")
def overview():
    report = json.loads((ROOT/"reports/fixture/kpi_report.json").read_text(encoding="utf-8"))
    scores = report["kpis"]
    report_path = ROOT/"reports/fixture/kpi_report.json"
    if any(path.stat().st_mtime_ns > report_path.stat().st_mtime_ns for path in measurement.GOLD.glob("*.csv")):
        scores = {row["name"]:{key:row[key] for key in ("value","n","unit")} for row in get_metrics()["scores"]}
    example = next(t for t in preview_cards("P-001") if t["id"] == "NCT07455188")
    decisive = next(c for c in example["criteria"] if c["status"] == "NOT_MET")
    return {"scores":scores,"snapshot_id":report["snapshot_id"],"provider":report["provider"],
            "patient_count":len(patients()),"condition_count":len({p["condition"] for p in patients().values()}),
            "retrieval_hits":sum(c["found"] for c in report["retrieval"]["keyword"]["cases"]),
            "retrieval_n":report["retrieval"]["keyword"]["recall_at_3"]["n"],
            "example":{"trial_id":example["id"],"registry_quote":decisive["quote"],
                       "chart_quote":decisive["evidence"][0]["quote"],
                       "doc_id":decisive["evidence"][0]["doc_id"],"verified":decisive["verified"],
                       "result":example["verdict"]}}


@app.get("/api/comparison/{patient_id}/{trial_id}")
def comparison(patient_id: str, trial_id: str):
    p = person(patient_id)
    settings = Settings.load()
    if settings.llm_provider == "fixture" or not get_workspace(patient_id)["ai_available"]:
        raise HTTPException(409,"A configured provider key is required for comparison")
    t = next((r for r in snapshot()["groups"][p["condition"]] if r["nct_id"] == trial_id),None)
    if not t:
        raise HTTPException(404,"Frozen study unavailable")
    result = screen(visible_chart(p),[t],snapshot()["snapshot_id"],settings)["results"][0]
    baseline = next(b for b in preview_cards(patient_id) if b["id"] == trial_id)
    return {"rules":baseline,"assisted":trial_card(result,t),"provider":settings.llm_provider}

@app.get("/api/registry/{trial_id}", response_model=Recheck)
def recheck_registry(trial_id: str, run_id: UUID | None = None):
    original = stored_run(run_id).get("trial_sources",{}).get(trial_id) if run_id else all_studies().get(trial_id)
    if not original:
        raise HTTPException(404, "The study is unavailable in the selected run or saved capture")
    try:
        current = normalize(Registry().study(trial_id))
    except requests.RequestException:
        raise HTTPException(502, "The public trial registry did not respond") from None
    result = registry_recheck(original, current)
    count = sum(row["trial_hash"] == original["hash"] and row["nct_id"] == trial_id for row in reviews())
    return {"trial_id": trial_id, "eligibility_changed": result["eligibility_changed"],
            "status_changed": result["status_changed"], "diff": result["diff"],
            "affected_reviews": count if result["eligibility_changed"] or result["status_changed"] else 0}
