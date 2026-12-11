from copy import deepcopy
import json
from pathlib import Path

from src.config import ROOT

def load_patients(path: Path = ROOT / "data/patients.json") -> list[dict]:
    patients = json.loads(path.read_text(encoding="utf-8"))
    for patient in patients:
        if patient.get("synthetic") is not True:
            raise ValueError("TrialBridge requires synthetic records")
        sources = {doc["id"]: doc["text"] for doc in patient["documents"]}
        for fact in patient["facts"]:
            if not fact["quote"] or fact["quote"] not in sources.get(fact["doc_id"], ""):
                raise ValueError(f"Invalid evidence in {patient['patient_id']}")
    return patients

def visible_chart(patient: dict, revealed: tuple[str, ...] = ()) -> dict:
    chart = deepcopy(patient)
    for packet in chart.pop("sealed", []):
        doc = packet["doc"]
        if doc["id"] in revealed:
            chart["documents"].append(doc)
            for fact in packet["facts"]:
                if fact["quote"] not in doc["text"]:
                    raise ValueError("Invalid revealed evidence")
                chart["facts"].append(fact)
    return chart
