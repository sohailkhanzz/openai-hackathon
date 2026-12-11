"""Development agreement with authored synthetic expectations for selected checks."""
import json
from src.config import ROOT, Settings
from src.data.patients import load_patients, visible_chart
from src.embeddings import EvidenceRanker
from src.llm.cache import CachedLLM
from src.rules import UNKNOWN, compare, exact_requirements, logic, verified_facts
from src.screening import assess_trial

def agreement(snapshot: dict) -> dict:
    spec=json.loads((ROOT/"data/authored_expectations.json").read_text(encoding="utf-8"))
    people={p["patient_id"]:visible_chart(p) for p in load_patients()}
    studies={t["nct_id"]:t for group in snapshot["groups"].values() for t in group}
    settings=Settings.load("fixture","keyword")
    ranker=EvidenceRanker(settings)
    evaluated={}
    rows=[]
    for case in spec["cases"]:
        chart=people[case["patient_id"]]
        if case["kind"]=="registry":
            key=(case["patient_id"],case["nct_id"])
            if key not in evaluated:
                evaluated[key]=assess_trial(studies[case["nct_id"]],chart,CachedLLM(None,settings.state),ranker)
            actual=next((c["result"] for c in evaluated[key]["checks"] if c["source_id"]==case["source_id"]),"MISSING")
        else:
            rules=exact_requirements(case["requirement"])
            values={str(i):compare(r,verified_facts(chart,r.field)) for i,r in enumerate(rules)}
            expression=[]
            for key in values:
                expression.extend([key,"AND"] if expression else [key])
            actual=logic(expression,values) if rules else UNKNOWN
        rows.append({"id":case["id"],"expected":case["expected"],"actual":actual,"agrees":actual==case["expected"]})
    correct=sum(r["agrees"] for r in rows)
    return {"label":spec["label"],"scope":spec["scope"],"correct":correct,"n":len(rows),
            "value":round(100*correct/len(rows),3) if rows else None,
            "disagreements":[r for r in rows if not r["agrees"]]}
