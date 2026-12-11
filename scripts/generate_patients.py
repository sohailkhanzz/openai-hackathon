"""Render reproducible synthetic charts from authored patient histories."""
import argparse
from copy import deepcopy
import csv
from datetime import date, timedelta
import json
from pathlib import Path
from random import Random

from src.config import ROOT
from src.data.ctgov_client import load_snapshot
from src.llm.cache import write_json
from src.rules import verifies

def add_record(chart, identifier, title, kind, day, observations, text=""):
    parts = [text] if text else []
    for field,value,unit,entity,sentence in observations:
        parts.append(sentence)
        chart["facts"].append({"field":field,"value":value,"unit":unit,"entity":entity,"quote":sentence,
                               "doc_id":identifier,"date":day})
    chart["documents"].append({"id":identifier,"date":day,"title":title,"type":kind,"text":" ".join(parts)})

def render_general_history(spec: dict) -> dict:
    truth=spec["true_history"]
    chart={"patient_id":spec["patient_id"],"synthetic":True,"condition":spec["condition"],"as_of":"2026-12-10",
           "documents":[],"facts":[],"sealed":[]}
    add_record(chart,"BASE","Clinic intake","clinic note","2026-12-07",[
        ("age",truth["age"],"years","",f"Age {truth['age']} years."),
        ("sex",truth["sex"],"","",f"Recorded sex: {truth['sex']}."),
        ("diagnosis",truth["diagnosis"],"","",truth["diagnosis"])])
    for record in truth["records"]:
        add_record(chart,record["id"],record["title"],record["type"],record["date"],
                   record.get("observations",[]),record.get("text",""))
    return chart

def render_history(spec: dict, rng: Random) -> dict:
    if "preserved_chart" in spec:
        chart = deepcopy(spec["preserved_chart"])
        documents = {d["id"]:d for d in chart["documents"]}
        chart["facts"] = []
        for observation in spec["true_history"]["observations"]:
            fact = {k:v for k,v in observation.items() if k != "source_span"}
            start,end = observation["source_span"]
            text = documents[fact["doc_id"]]["text"]
            if not 0 <= start < end <= len(text):
                raise ValueError("Invalid preserved source span")
            fact["quote"] = text[start:end]
            chart["facts"].append(fact)
    elif spec["condition"] != "breast cancer":
        chart = render_general_history(spec)
    else:
        truth = spec["true_history"]
        chart = {"patient_id":spec["patient_id"],"synthetic":True,"condition":spec["condition"],
                 "as_of":"2026-12-10","documents":[],"facts":[],"sealed":[]}
        diagnosis = truth["diagnosis"]
        add_record(chart,"BASE","Clinic intake","clinic note","2026-12-07",[
            ("age",truth["age"],"years","",f"Age {truth['age']} years."),
            ("sex",truth["sex"],"","",f"Recorded sex: {truth['sex']}."),
            ("diagnosis",diagnosis,"","",diagnosis)])
        markers = [(name,value,"","",f"{name.upper()}-{value}.") for name,value in truth["biomarkers"].items()]
        add_record(chart,"PATH","Pathology report","pathology","2026-12-03",markers,
               "Synthetic breast tissue report confirms invasive carcinoma." if markers else "The biomarker addendum has been requested and is missing.")
        add_record(chart,"IMAGING","Restaging scan","imaging","2026-12-02",[],
               truth["imaging"])
        add_record(chart,"PERFORMANCE","Functional assessment","performance status","2026-12-07",[
            ("ecog",truth["ecog"],"","",f"ECOG performance status {truth['ecog']}.")])
        for lab in truth["labs"]:
            add_record(chart,lab["id"],lab["title"],"laboratory",lab["date"],[
                ("anc",lab["value"],lab["unit"],"",f"ANC {lab['value']} {lab['unit']}.")])
        add_record(chart,"MEDLIST","Medication reconciliation","medication list","2026-12-06",[],
               "Acetaminophen as needed is documented. The oncology courses are listed separately.")
        for course in truth["courses"]:
            add_record(chart,course["id"],"Prior oncology treatment course","treatment history",course["date"],[
                ("treatment_setting",course["setting"],"",course["id"],
                 f"Course {course['id']}: abemaciclib plus letrozole in the {course['setting']} setting.")])
        add_record(chart,"SAFETY","Safety follow-up","clinic note","2026-12-08",[],
               "The referral team requests screening for a disease-directed treatment study.")
        add_record(chart,"CONTACT","Scheduling call","scheduling note","2026-11-19",[],
               "The patient requested a morning appointment.")
        if truth.get("harmless_conflict"):
            add_record(chart,"CONTACT-B","Scheduling correction","scheduling note","2026-11-20",[],
                   "The patient corrected the preferred appointment to the afternoon.")
        add_record(chart,"ALLERGY","Allergy review","clinic note","2026-11-26",[],
               "Seasonal rhinitis was documented during a routine review.")
    for doc in chart["documents"]:
        doc.setdefault("type",document_type(doc.get("title","")))
    target = rng.randint(12,16)
    for index in range(target-len(chart["documents"])):
        identifier = f"CONTEXT-{index+1}"
        day = (date(2026,11,28)-timedelta(days=index*4+rng.randint(0,2))).isoformat()
        notes = ["Transport arrangements were confirmed with the clinic.",
                 "An interpreter preference was checked by the coordinator.",
                 "The patient asked for a printed appointment summary.",
                 "A follow-up telephone number was confirmed.",
                 "The referring practice acknowledged the request for outside records."]
        chart["documents"].append({"id":identifier,"title":"Care coordination note","type":"administrative note",
                                   "date":day,"text":notes[index%len(notes)]})
    chart["story"]=spec.get("story","Review the documented history and identify missing information.")
    chart["scenario_tags"]=spec.get("scenario_tags",[])
    chart["synthetic"]=True
    chart["history_spec_id"]=spec["patient_id"]
    return chart

def document_type(title):
    for word,kind in (("patholog","pathology"),("imaging","imaging"),("scan","imaging"),
                      ("blood","laboratory"),("renal","laboratory"),("haemoglobin","laboratory"),
                      ("function","performance assessment"),("medication","medication list"),
                      ("treatment","treatment history")):
        if word in title.lower():
            return kind
    return "clinic note"

def validate(charts):
    if len({c["patient_id"] for c in charts}) != len(charts):
        raise ValueError("Patient IDs must be unique")
    for chart in charts:
        if chart["synthetic"] is not True or not 12<=len(chart["documents"])<=20:
            raise ValueError("Each synthetic chart needs 12-20 documents")
        docs = {d["id"]:d for d in chart["documents"]}
        if len(docs)!=len(chart["documents"]):
            raise ValueError("Document IDs must be unique")
        for doc in docs.values():
            date.fromisoformat(doc["date"])
            if not doc["text"] or not doc["title"] or not doc["type"]:
                raise ValueError("Every document needs text, title and type")
        for fact in chart["facts"]:
            doc=docs.get(fact["doc_id"],{})
            if not verifies(fact["quote"],doc.get("text","")) or fact["date"]!=doc["date"]:
                raise ValueError(f"Source mismatch for {chart['patient_id']}")
        for packet in chart.get("sealed",[]):
            for fact in packet["facts"]:
                if not verifies(fact["quote"],packet["doc"]["text"]):
                    raise ValueError("Sealed source mismatch")

def generate(spec: dict):
    if spec.get("synthetic") is not True:
        raise ValueError("A synthetic history specification is required")
    rng = Random(spec["seed"])
    charts=[render_history(p,rng) for p in spec["patients"]]
    validate(charts)
    return charts

def append_blank_pairs(charts, gold: Path, snapshot: dict):
    path=gold/"labels.csv"
    with path.open(encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream)
        columns=reader.fieldnames
        existing={(r["snapshot_id"],r["patient_id"],r["nct_id"]) for r in reader}
    additions=[]
    for p in charts:
        for t in snapshot["groups"][p["condition"]]:
            key=(snapshot["snapshot_id"],p["patient_id"],t["nct_id"])
            if key not in existing:
                additions.append(dict(zip(("snapshot_id","patient_id","nct_id"),key)))
    if additions:
        with path.open("a",encoding="utf-8",newline="") as stream:
            csv.DictWriter(stream,fieldnames=columns).writerows(additions)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec",type=Path,default=ROOT/"data/patient_histories.json")
    parser.add_argument("--out",type=Path,default=ROOT/"data/patients.json")
    parser.add_argument("--expectations",type=Path,default=ROOT/"data/authored_expectations.json")
    parser.add_argument("--update-blank-labels",action="store_true")
    args=parser.parse_args()
    spec=json.loads(args.spec.read_text(encoding="utf-8"))
    charts=generate(spec)
    write_json(args.out,charts,indent=2)
    write_json(args.expectations,{"label":"Authored synthetic ground truth","scope":"Agreement with authored expectations for selected key-fit and simple numeric checks. Independent clinical accuracy needs reviewer labels.",
                                 "seed":spec["seed"],"cases":spec["expectations"]},indent=2)
    if args.update_blank_labels:
        append_blank_pairs(charts,ROOT/"data/gold",load_snapshot(ROOT/"data/snapshots"))
    print(f"Generated {len(charts)} synthetic charts with {sum(len(p['documents']) for p in charts)} dated documents.")

if __name__=="__main__":
    main()
