import argparse
import csv
from pathlib import Path

from src.config import ROOT
from src.data.ctgov_client import load_snapshot
from src.data.patients import load_patients
from src.rules import source_spans

def create_file(path: Path, columns: list[str], rows: list[dict]) -> None:
    if path.exists():
        print("Existing sheet retained:", path.name)
        return
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare blank blinded reviewer sheets")
    parser.add_argument("--out", type=Path, default=ROOT / "data/gold")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    snap = load_snapshot(ROOT / "data/snapshots")
    people = load_patients()
    pairs = [{"snapshot_id": snap["snapshot_id"], "patient_id": person["patient_id"], "nct_id": study["nct_id"],
              "label": "", "reason": "", "reviewer": ""}
             for person in people for study in snap["groups"][person["condition"]]]
    create_file(args.out / "labels.csv", list(pairs[0]), pairs)
    by_id = {study["nct_id"]: study for group in snap["groups"].values() for study in group}
    groups = [(identifier, source_spans(by_id[identifier]["criteria"])) for identifier in sorted(by_id)]
    samples = []
    for i in range(max((len(spans) for _, spans in groups), default=0)):
        for identifier, spans in groups:
            if len(spans) > i:
                row = spans[i]
                samples.append({"snapshot_id": snap["snapshot_id"], "nct_id": identifier,
                                "source_id": row["source_id"], "source_quote": row["quote"],
                                "correct": "", "reason": "", "reviewer": ""})
    create_file(args.out / "criteria.csv", list(samples[0]), samples[:100])
    create_file(args.out / "timings.csv",
                ["snapshot_id", "patient_id", "manual_seconds", "assisted_seconds", "reviewer"],
                [{"snapshot_id": snap["snapshot_id"], "patient_id": person["patient_id"]}
                 for person in people])
    create_file(args.out / "references.csv",
                ["snapshot_id", "patient_id", "nct_id", "source_id", "relevant", "reason", "reviewer"], [])
    print("Pair labels:", len(pairs), "| Criterion review slots:", min(len(samples), 100))

if __name__ == "__main__":
    main()
