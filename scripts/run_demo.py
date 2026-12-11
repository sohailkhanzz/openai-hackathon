import argparse

from src.config import ROOT, Settings
from src.data.ctgov_client import load_snapshot
from src.data.patients import load_patients, visible_chart
from src.scenarios import treatment_conflict
from src.screening import screen

def main() -> None:
    parser = argparse.ArgumentParser(description="Screen synthetic charts against the frozen registry")
    parser.add_argument("--patient", action="append")
    parser.add_argument("--provider", choices=["fixture", "gemini", "openai"])
    parser.add_argument("--embeddings", choices=["keyword", "local", "openai"])
    parser.add_argument("--limit", type=int)
    parser.add_argument("--submission", action="store_true")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    settings = Settings.load(args.provider, args.embeddings)
    if args.submission:
        settings.require_openai()
    snapshot = load_snapshot(ROOT / "data/snapshots")
    people = load_patients()
    good_ids = {person["patient_id"] for person in people}
    if args.patient and not set(args.patient) <= good_ids:
        parser.error("Unknown synthetic patient ID")
    for person in people:
        if args.patient and person["patient_id"] not in args.patient:
            continue
        chart = visible_chart(person)
        if treatment_conflict(chart):
            chart["conflicting_course"] = True
        run = screen(chart, snapshot["groups"][chart["condition"]], snapshot["snapshot_id"], settings, args.limit)
        print(run["patient_id"], run["run_id"], len(run["results"]), run["pipeline_seconds"], "seconds", flush=True)
        for result in run["results"]:
            for error in result["errors"]:
                print(result["nct_id"], error, flush=True)

if __name__ == "__main__":
    main()
