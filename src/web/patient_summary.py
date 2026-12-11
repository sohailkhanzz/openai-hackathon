"""Describe visible chart observations without exposing sealed replay records."""
from collections import defaultdict
from datetime import date
from src.data.patients import visible_chart
from src.rules import normalize_value, verifies
from src.web.presentation import patient_view

STORIES = {"P-001":"Two notes disagree about past treatment.",
           "P-005":"A strong candidate with a complete recent treatment record.",
           "P-010":"A breathing test needs a compatible unit before comparison."}

def summarize_patient(patient: dict, trial_count: int) -> dict:
    chart = visible_chart(patient)
    docs = {d["id"]:d for d in chart["documents"]}
    groups = defaultdict(list)
    issues = []
    units = {"hba1c":"%","anc":"cells/µl","egfr":"mL/min/1.73 m2","fev1_percent":"% predicted","lvef":"%"}
    for f in chart["facts"]:
        if not verifies(f["quote"],docs.get(f["doc_id"],{}).get("text","")):
            continue
        groups[(f["field"],f.get("entity",""))].append(f)
        if f["field"] in units:
            age = (date.fromisoformat(chart["as_of"])-date.fromisoformat(f["date"])).days
            limit = 90 if f["field"] == "hba1c" else 30
            if not 0 <= age <= limit:
                issues.append({"kind":"stale","field":f["field"],"entity":f.get("entity",""),
                               "document_ids":[f["doc_id"]],"reason":f"Observation is outside the demo freshness window of {limit} days."})
            actual = normalize_value(f["value"],f["unit"],f["field"])
            expected = normalize_value(1,units[f["field"]],f["field"])
            if actual is None or actual[1] != expected[1]:
                issues.append({"kind":"unit","field":f["field"],"entity":f.get("entity",""),
                               "document_ids":[f["doc_id"]],"reason":"The recorded unit cannot be compared with the supported requirement."})
    for (field,entity),facts in groups.items():
        if len({str(f["value"]) for f in facts}) > 1:
            issues.append({"kind":"conflict","field":field,"entity":entity,
                           "document_ids":sorted({f["doc_id"] for f in facts}),
                           "reason":"Recorded values differ. Check their dates and context before deciding."})
    view = patient_view(patient)
    view["documents"] = [{**d,"type":d.get("type","medical record")} for d in sorted(view["documents"],key=lambda d:d["date"],reverse=True)]
    return {"patient":view,"issues":issues,"trial_count":trial_count,
            "story":patient_option(patient)["story"]}

def patient_option(patient: dict) -> dict:
    facts = patient["facts"]
    age = next((f["value"] for f in facts if f["field"] == "age"),None)
    sex = next((f["value"] for f in facts if f["field"] == "sex"),"not recorded")
    return {"id":patient["patient_id"],"condition":patient["condition"],"age":age,"sex":sex,
            "story":patient.get("story",STORIES.get(patient["patient_id"],"Review the documented history and identify missing information.")),
            "tags":patient.get("scenario_tags",[])}
