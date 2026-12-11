from dataclasses import replace

from src.config import ROOT, Settings
from src.data.ctgov_client import load_snapshot
from src.data.patients import load_patients, visible_chart
from src.llm.factory import make_provider
from src.planner import best_plan, oncology_scenarios
from src.rules import (
    Check, Comparison, MET, NEEDS, NOT_MET, OUT, UNKNOWN,
    compare, exact_comparison, logic, trial_verdict, verifies,
)
from src.scenarios import DEMO_TRIALS, confirmed_lookups, demo_sources, registry_recheck, treatment_conflict
from src.screening import record_review, screen

def test_exact_quote():
    source = "No prior treatment. There is a separate age limit."
    assert verifies("No prior treatment.", source)
    assert not verifies("no prior treatment.", source)
    assert not verifies("", source)

def test_age_sex_and_lab_units():
    age = exact_comparison("≥ 18 months")
    assert age is not None
    assert compare(age, [{"value": 1.5, "unit": "years"}]) == MET
    assert compare(age, [{"value": 1, "unit": "years"}]) == NOT_MET
    sex = exact_comparison("Female only")
    assert sex is not None
    assert compare(sex, [{"value": "female", "unit": ""}]) == MET
    assert compare(sex, []) == UNKNOWN
    assert compare(Comparison("anc", "gte", 1000, "/µL"), [{"value": 1.2, "unit": "10^9/L"}]) == MET
    assert compare(Comparison("anc", "gte", 1000, "/µL"), [{"value": 1.2, "unit": "mg/dL"}]) == UNKNOWN
    assert exact_comparison("Age 18 years") is None

def test_scoped_failed_rule_and_nested_boolean():
    check = Check("C001", "scope example", "specific", NOT_MET)
    assert trial_verdict([check]) == NEEDS
    check.scope = "global"
    assert trial_verdict([check]) == OUT
    values = {"a": MET, "b": UNKNOWN, "c": NOT_MET}
    assert logic(["a", "b", "OR", "c", "NOT", "AND"], values) == MET
    assert logic(["b", "c", "AND"], values) == NOT_MET

def test_factory_selects_provider(monkeypatch):
    assert make_provider(Settings.load("fixture", "keyword")) is None
    monkeypatch.setenv("GEMINI", "test-placeholder")
    assert make_provider(Settings.load("gemini", "keyword")).provider == "gemini"
    monkeypatch.setenv("OPENAI_API_KEY", "test-placeholder")
    settings = Settings.load("openai", "keyword")
    assert make_provider(settings).provider == "openai"
    settings.require_openai()

def test_adaptive_planner_changes_second_lookup():
    plan = best_plan(oncology_scenarios(*DEMO_TRIALS), ("setting", "progression", "recency"), 2)
    assert plan["lookup"] == "setting"
    assert plan["guaranteed_resolutions"] == 2
    assert plan["branches"]["adjuvant"]["lookup"] == "recency"
    assert plan["branches"]["metastatic"]["lookup"] == "progression"

def test_exact_demo_registry_evidence_and_chart_disagreement():
    snapshot = load_snapshot(ROOT / "data/snapshots")
    sources = demo_sources(snapshot)
    assert set(sources) == set(DEMO_TRIALS)
    for record in sources.values():
        assert all(verifies(quote, record["study"]["criteria"]) for quote in record["quotes"])
    patient = load_patients()[0]
    assert len(treatment_conflict(visible_chart(patient))) == 2
    chart = visible_chart(patient, ("RX-LOG", "PROGRESSION"))
    assert confirmed_lookups(chart, False) == {"progression": "documented"}
    assert confirmed_lookups(chart, True) == {"setting": "metastatic", "progression": "documented"}

def test_frozen_run_and_human_review(tmp_path):
    settings = replace(Settings.load("fixture", "keyword"), state=tmp_path)
    snapshot = load_snapshot(ROOT / "data/snapshots")
    chart = visible_chart(load_patients()[0])
    run = screen(chart, snapshot["groups"][chart["condition"]], snapshot["snapshot_id"], settings, 1)
    assert len(run["results"]) == 1
    assert "sealed" not in run["synthetic_chart"]
    assert run["synthetic_chart"]["conflicting_course"]
    result = run["results"][0]
    saved = record_review(settings, run, result["nct_id"], "accept for review", "synthetic fixture")
    assert saved["trial_hash"] == result["trial_hash"]
    assert len(list((tmp_path / "reviews" / "fixture").glob("*.json"))) == 1

def test_registry_recheck_marks_only_relevant_saved_version():
    previous = {"nct_id": "NCT12345678", "criteria": "Age > 18", "status": "RECRUITING", "hash": "old"}
    current = {**previous, "criteria": "Age ≥ 18", "hash": "new"}
    result = registry_recheck(previous, current, {"trial_hash": "old"})
    assert result["eligibility_changed"] and result["review_stale"]
    assert not registry_recheck(previous, current, {"trial_hash": "different"})["review_stale"]


def test_verdict_and_unknown_truth_tables():
    assert trial_verdict([]) == NEEDS
    assert trial_verdict([Check("a","line","global",MET)]) == "CRITERIA_MET_FOR_REVIEW"
    assert trial_verdict([Check("a","line","global",MET),Check("b","line")]) == NEEDS
    assert logic(["a","NOT"],{"a":UNKNOWN}) == UNKNOWN
    for op,known,expected in [("AND",MET,UNKNOWN),("AND",NOT_MET,NOT_MET),("OR",MET,MET),("OR",NOT_MET,UNKNOWN)]:
        assert logic(["a","b",op],{"a":known,"b":UNKNOWN}) == expected
    assert not verifies("HER2 negative","HER2-negative")
    assert not verifies("ANC 1.3","ANC 1.2")

def test_frozen_key_fit_and_strong_candidate():
    from src.web.presentation import preview_cards,patients
    p = patients()["P-001"]
    rows = preview_cards("P-001")
    target = next(t for t in rows if t["id"]=="NCT07455188")
    assert rows[0]["id"] != target["id"] and target["verdict"] == OUT
    assert "HER2" in target["summary"]["text"]
    assert any(c["rejected"] and c["status"]==UNKNOWN for c in target["criteria"])
    assert all(c["verified"] and all(verifies(e["quote"],next(d["text"] for d in p["documents"] if d["id"]==e["doc_id"]))
               for e in c["evidence"]) for c in target["criteria"] if c["status"]!=UNKNOWN)
    best = preview_cards("P-005")[0]
    assert best["id"]=="NCT05770687" and best["verdict"]=="CRITERIA_MET_FOR_REVIEW"
    chart_checks=[c for c in best["criteria"] if c["category"]=="chart"]
    assert len(chart_checks)==7 and all(c["verified"] and c["evidence"] for c in chart_checks)
    assert all(12<=len(p["documents"])<=20 for p in patients().values())

def test_unknown_or_scoped_biomarker_is_never_negative():
    from src.web.presentation import all_studies
    from src.embeddings import EvidenceRanker
    from src.llm.cache import CachedLLM
    from src.screening import assess_trial
    chart=visible_chart(load_patients()[0])
    settings=Settings.load("fixture","keyword")
    def check(text,c):
        trial={**all_studies()["NCT07455188"],"criteria":"Inclusion Criteria:\n* "+text}
        return assess_trial(trial,c,CachedLLM(None,settings.state),EvidenceRanker(settings))
    assert check("HER2-positive breast cancer.",chart)["verdict"]==OUT
    absent={**chart,"facts":[f for f in chart["facts"] if f["field"] not in {"her2","diagnosis"}]}
    assert check("HER2-positive breast cancer.",absent)["verdict"]==NEEDS
    for text in ("Cohort A: HER2-positive breast cancer.","HER2-positive or HR-positive breast cancer.","HER2-positive unless advanced disease."):
        assert check(text,chart)["checks"][0]["result"]==UNKNOWN

def test_comparable_ranking_and_lab_windows():
    from src.keyfit import rank_key
    from src.rules import exact_requirements, verified_facts
    def rank(n,resolved):
        return rank_key({"nct_id":"same","score":{"tier":1,"key_fit_met":2,"blocking_facts":["labs"],"total":n,"resolved":resolved}})
    assert rank(20,10)==rank(2,1)
    assert rank(20,15)<rank(2,1)
    assert not verified_facts(visible_chart(load_patients()[6]),"egfr")
    rule=exact_requirements("FEV1 ≥ 60% predicted")[0]
    assert compare(rule,verified_facts(visible_chart(load_patients()[9]),"fev1_percent"))==UNKNOWN
    for line in ("Age 20-89 years","ECOG performance status 0 or 1","HbA1c = 7.0-11%","Female patients"):
        assert exact_requirements(line),line

def test_explanation_rejects_invented_source_ids():
    from src.explanations import Citations,why_status
    class InvalidProvider:
        def generate(self,*args):
            return Citations(source_ids=["invented"])
    checks=[Check("C001","Exact line","global",NOT_MET,"Verified mismatch")]
    assert why_status(OUT,checks,InvalidProvider())=={"text":"Screened out: Verified mismatch","source_ids":["C001"]}

def test_measurement_routes_and_paired_timer(tmp_path,monkeypatch):
    import csv,shutil
    from fastapi.testclient import TestClient
    from src.web.api import app
    from src.web import measurement
    from scripts.evaluate import evaluate
    gold=tmp_path/"gold"
    shutil.copytree(ROOT/"data/gold",gold)
    monkeypatch.setattr(measurement,"GOLD",gold)
    monkeypatch.setattr(measurement,"SESSIONS",tmp_path/"sessions")
    client=TestClient(app)
    assert client.get("/api/overview").status_code==200
    assert client.get("/api/workspace").json()["worklist"]
    replay=client.post("/api/replay",json={"revealed":["RX-LOG"],"confirmed":True}).json()
    assert replay["tree"]["lookup"]=="setting" and replay["observed"]=={"setting":"metastatic"}
    for kind,answer in (("labels","ELIGIBLE"),("criteria","yes"),("references","no")):
        item=client.get("/api/measurement/item",params={"kind":kind}).json()
        if kind=="labels":
            assert {"assistance","interpretation","verdict","score"}.isdisjoint(item)
        body={"kind":kind,"value":answer,"reviewer":"Test reviewer","reason":"Isolated QA","index":0,"token":item["token"],"category":"scope"}
        assert client.post("/api/measurement/label",json={**body,"token":"wrong"}).status_code==422
        assert client.post("/api/measurement/label",json=body).status_code==201
        assert client.post("/api/measurement/label",json=body).status_code==201
        with (gold/(kind+".csv")).open(encoding="utf-8",newline="") as stream:
            assert len([r for r in csv.DictReader(stream) if r["reviewer"]=="Test reviewer"])==1
    s=client.post("/api/measurement/timed",json={"patient_id":"P-005","reviewer":"QA"}).json()
    endpoint="/api/measurement/timed/"+s["id"]
    order={}
    while s["mode"]!="complete":
        mode=s["mode"]
        assert ("assistance" in s["case"])==(mode=="assisted")
        order.setdefault(mode,[]).append(s["case"]["nct_id"])
        body={"mode":mode,"nct_id":s["case"]["nct_id"],"decision":"UNKNOWN"}
        s=client.post(endpoint+"/decision",json=body).json()
        assert client.post(endpoint+"/decision",json=body).json()==s
    assert order["manual"]==order["assisted"] and len(order["manual"])==8
    assert client.get(endpoint).json()["mode"]=="complete"
    metrics=client.get("/api/metrics").json()
    assert metrics["manual_seconds"]>0 and metrics["assisted_seconds"]>0
    assert metrics["scores"][3]["n"]==1 and metrics["errors"][0]["category"]=="scope"

def test_visit_classifier_and_mixed_clinical_predicates():
    from src.classification import classify
    from src.planner import missing_worklist
    from src.keyfit import ranking
    for quote in ("Written informed consent.","Willing to comply with study procedures.","Ability to swallow capsules.","Contraception agreement.","Investigator judgment."):
        assert classify(quote)=="visit",quote
    assert classify("Willing to sign informed consent and ECOG ≤ 1")=="chart"
    assert classify("Note: the following definitions apply")=="administrative"
    assert classify("Definitions: HER2 classification")=="administrative"
    assert classify("Investigator discretion for severe cardiac disease.")=="chart"
    clinical=Check("C001","Age ≥ 18 years","global",MET)
    visit=Check("C002","Written informed consent.",category="visit")
    assert trial_verdict([clinical,visit])=="CRITERIA_MET_FOR_REVIEW"
    assert ranking(NEEDS,[clinical],[])==ranking(NEEDS,[clinical,visit],[])
    assert missing_worklist([{"nct_id":"test","verdict":NEEDS,"checks":[{"result":UNKNOWN,"category":"visit","missing_fields":["consent"],"scope":"global"}]}])==[]

def test_recorded_events_replay_and_patient_summary(tmp_path,monkeypatch):
    import json
    from fastapi.testclient import TestClient
    from src.web import api
    p=visible_chart(load_patients()[0])
    pack=load_snapshot(ROOT/"data/snapshots")
    settings=replace(Settings.load("fixture","keyword"),state=tmp_path)
    observed=[]
    run=screen(p,pack["groups"][p["condition"]][:1],pack["snapshot_id"],settings,event_sink=observed.append)
    assert run["events"]==observed
    assert [e["sequence"] for e in observed]==list(range(1,len(observed)+1))
    assert observed[0]["type"]=="run_started" and observed[-1]["type"]=="run_finished"
    assert {"trial_loaded","criterion_classified","evidence_ranked","quote_verified","check_result","trial_verdict","worklist_updated"} <= {e["type"] for e in observed}
    assert any(e["type"]=="quote_verified" and not e["payload"]["passed"] for e in observed)
    assert all(e["run_id"]==run["run_id"] for e in observed)
    saved=json.loads((tmp_path/"runs/fixture"/(run["run_id"]+".json")).read_text(encoding="utf-8"))
    assert saved["events"]==observed
    monkeypatch.setattr(api,"stored_run",lambda identifier:saved)
    client=TestClient(api.app)
    replay=client.get("/api/runs/"+run["run_id"]+"/replay").json()
    assert replay["events"]==observed and replay["label"].startswith("Replay of run ")
    summary=client.get("/api/patients/P-001/summary").json()
    assert any(i["kind"]=="conflict" and i["entity"]=="RX-1" for i in summary["issues"])
    assert {"RX-LOG","RX-END","PROGRESSION"}.isdisjoint(d["id"] for d in summary["patient"]["documents"])
    assert any(i["kind"]=="stale" for i in client.get("/api/patients/P-007/summary").json()["issues"])
    assert any(i["kind"]=="unit" for i in client.get("/api/patients/P-010/summary").json()["issues"])
    api.jobs["11111111-1111-1111-1111-111111111111"]={"state":"complete","step":"Shortlist","current":1,"total":1,"events":observed}
    r=client.get("/api/screen/11111111-1111-1111-1111-111111111111?after=2").json()
    assert r["events"][0]["sequence"]==3
    assert client.get("/api/screen/11111111-1111-1111-1111-111111111111?after=-1").status_code==422

def test_workspace_can_load_without_precomputed_screening():
    from fastapi.testclient import TestClient
    from src.web.api import app
    client=TestClient(app)
    workspace=client.get("/api/workspace?include_preview=false").json()
    assert not workspace["trials"] and not workspace["worklist"] and not workspace["preview"]
    example=client.get("/api/overview").json()["example"]
    assert example["result"]==OUT and example["verified"] and "HER2" in example["registry_quote"]

def test_atomic_save_retries_transient_windows_lock(tmp_path,monkeypatch):
    import os
    from src.llm import cache
    if os.name != "nt":
        return
    original=cache.os.replace
    attempts=[]
    def busy_once(source,target):
        attempts.append(target)
        if len(attempts)==1:
            raise PermissionError("Transient test file lock")
        return original(source,target)
    monkeypatch.setattr(cache.os,"replace",busy_once)
    cache.write_json(tmp_path/"audit.json",{"observed":True})
    assert len(attempts)==2 and len(list(tmp_path.iterdir()))==1

def test_authored_history_generation_and_expectations(tmp_path):
    import json
    from scripts.generate_patients import generate,validate,append_blank_pairs
    from src.authored import agreement
    from src.rules import verified_facts
    spec=json.loads((ROOT/"data/patient_histories.json").read_text(encoding="utf-8"))
    generated=generate(spec)
    assert generated==generate(spec)
    assert len(generated)==32 and sum(p["condition"]=="breast cancer" for p in generated)==14
    validate(generated)
    for pid in ("P-001","P-005"):
        original=next(p["preserved_chart"] for p in spec["patients"] if p["patient_id"]==pid)
        actual=next(p for p in generated if p["patient_id"]==pid)
        assert actual["facts"]==original["facts"] and actual["sealed"]==original["sealed"]
        for d in original["documents"]:
            retained=next(row for row in actual["documents"] if row["id"]==d["id"])
            assert retained["text"]==d["text"] and retained["date"]==d["date"]
    separate=next(p for p in generated if p["patient_id"]=="P-017")
    assert {f["value"] for f in verified_facts(separate,"treatment_setting","COURSE-A")}=={"adjuvant"}
    assert {f["value"] for f in verified_facts(separate,"treatment_setting","COURSE-B")}=={"metastatic"}
    generated[0]["facts"][0]["quote"]="Invented quote"
    import pytest
    with pytest.raises(ValueError):
        validate(generated)
    result=agreement(load_snapshot(ROOT/"data/snapshots"))
    assert result["correct"]==result["n"]==42,result["disagreements"]

def test_registry_field_selection_and_design_metadata(monkeypatch):
    from src.data.ctgov_client import Registry,normalize
    raw={"protocolSection":{
        "identificationModule":{"nctId":"NCT12345678","briefTitle":"Registry request regression"},
        "eligibilityModule":{"eligibilityCriteria":"Inclusion Criteria:\nAge ≥ 18 years"},
        "designModule":{"studyType":"INTERVENTIONAL","designInfo":{"primaryPurpose":"TREATMENT"}}
    }}
    registry=Registry()
    observed=[]
    class Response:
        def raise_for_status(self):
            pass
        def json(self):
            return {"studies":[raw]} if observed[-1][0].endswith("/studies") else raw
    def get(url,params,timeout):
        fields=set(params["fields"].split(","))
        assert "DesignPrimaryPurpose" in fields
        assert "PrimaryPurpose" not in fields
        observed.append((url,params))
        return Response()
    monkeypatch.setattr(registry.session,"get",get)
    found=list(registry.studies("type 2 diabetes"))
    assert observed[0][1]["filter.overallStatus"]=="RECRUITING"
    assert found==[raw]
    study=normalize(registry.study("NCT12345678"))
    assert study["primary_purpose"]=="TREATMENT" and study["study_type"]=="INTERVENTIONAL"

def test_failed_live_job_reports_registry_status_and_can_retry(tmp_path,monkeypatch,caplog):
    import requests
    from src.web import api
    settings=replace(Settings.load("fixture","keyword"),state=tmp_path)
    monkeypatch.setattr(api.Settings,"load",lambda *args,**kwargs:settings)
    response=requests.Response()
    response.status_code=400
    class RejectedRegistry:
        def studies(self,*args):
            raise requests.HTTPError("Unsupported field",response=response)
    monkeypatch.setattr(api,"Registry",RejectedRegistry)
    identifier="registry-failure-regression"
    api.jobs[identifier]={"state":"running","step":"Retrieve","current":0,"total":0,"events":[]}
    request=api.ScreenRequest(patient_id="P-005",mode="live",provider="fixture")
    api.execute_screen(identifier,request,api.person("P-005"))
    job=api.jobs[identifier]
    assert job["state"]=="error" and not job["events"]
    assert "ClinicalTrials.gov" in job["error"] and "HTTP 400" in job["error"]
    assert "Live registry retrieval failed" in caplog.text
    # Retrying with the frozen source completes through the same job executor.
    request.mode="frozen"
    api.jobs[identifier]={"state":"running","step":"Retrieve","current":0,"total":0,"events":[]}
    api.execute_screen(identifier,request,api.person("P-005"))
    assert api.jobs[identifier]["state"]=="complete"
    assert len(api.jobs[identifier]["trials"])==8

def test_live_source_provenance_is_saved_and_each_request_fetches_again(tmp_path,monkeypatch):
    import json
    from datetime import datetime,timezone
    from fastapi.testclient import TestClient
    from src.web import api
    settings=replace(Settings.load("fixture","keyword"),state=tmp_path)
    monkeypatch.setattr(api.Settings,"load",lambda *args,**kwargs:settings)
    calls=[]
    class LiveRegistry:
        def studies(self,condition):
            calls.append(condition)
            return iter([{"protocolSection":{
                "identificationModule":{"nctId":"NCT12345678","briefTitle":"Provenance regression"},
                "statusModule":{"overallStatus":"RECRUITING"},
                "eligibilityModule":{"eligibilityCriteria":"Inclusion Criteria:\nAge ≥ 18 years."}
            }}])
    monkeypatch.setattr(api,"Registry",LiveRegistry)
    before=datetime.now(timezone.utc).isoformat()
    ids=[]
    for index in range(2):
        key=f"provenance-{index}"
        api.jobs[key]={"state":"running","step":"Retrieve","current":0,"total":0,"events":[]}
        api.execute_screen(key,api.ScreenRequest(patient_id="P-005",mode="live",provider="fixture"),api.person("P-005"))
        job=api.jobs[key]
        assert job["state"]=="complete"
        assert job["registry_source"]["mode"]=="live"
        assert job["registry_source"]["retrieved_at"] >= before
        assert job["created_at"] >= job["registry_source"]["retrieved_at"]
        ids.append(job["run_id"])
        audit=json.loads((tmp_path/"runs/fixture"/(job["run_id"]+".json")).read_text(encoding="utf-8"))
        assert audit["registry_source"]==job["registry_source"]
        replay=TestClient(api.app).get("/api/runs/"+job["run_id"]+"/replay").json()
        assert replay["registry_source"]==job["registry_source"] and replay["label"].startswith("Replay of run ")
    assert len(calls)==2 and ids[0]!=ids[1]

def test_expanded_patient_catalogue_and_general_condition_checks():
    from fastapi.testclient import TestClient
    from src.web.api import app
    from src.web.presentation import patients,preview_cards
    from src.rules import exact_requirements,verified_facts
    from src.screening import assess_trial
    from src.embeddings import EvidenceRanker
    from src.llm.cache import CachedLLM
    client=TestClient(app)
    workspace=client.get("/api/workspace?include_preview=false").json()
    assert len(workspace["patients"])==32
    conditions={p["condition"] for p in workspace["patients"]}
    assert len(conditions)==9
    assert all(p["story"] and p["tags"] and p["age"] is not None for p in workspace["patients"])
    for identifier in ("P-021","P-023","P-025","P-027","P-029","P-031"):
        summary=client.get("/api/patients/"+identifier+"/summary")
        assert summary.status_code==200 and len(summary.json()["patient"]["documents"])>=12
        assert preview_cards(identifier)
    assert any(i["kind"]=="unit" for i in client.get("/api/patients/P-028/summary").json()["issues"])
    assert any(i["kind"]=="conflict" for i in client.get("/api/patients/P-026/summary").json()["issues"])
    rule=exact_requirements("LVEF >= 40%")[0]
    assert compare(rule,verified_facts(visible_chart(patients()["P-029"]),"lvef"))==NOT_MET
    p=visible_chart(patients()["P-025"])
    trial={"nct_id":"test","title":"Rheumatoid arthritis study","url":"https://example.test",
           "criteria":"Inclusion Criteria:\nRheumatoid arthritis.","hash":"test","status":"RECRUITING"}
    settings=Settings.load("fixture","keyword")
    check=assess_trial(trial,p,CachedLLM(None,settings.state),EvidenceRanker(settings))["checks"][0]
    assert check["result"]==MET and check["patient_sources"]

def test_recheck_uses_the_study_version_from_a_live_run(monkeypatch):
    from fastapi.testclient import TestClient
    from src.web import api
    from src.data.ctgov_client import normalize
    raw={"protocolSection":{
        "identificationModule":{"nctId":"NCT12345678","briefTitle":"Live record outside the saved capture"},
        "statusModule":{"overallStatus":"RECRUITING"},
        "eligibilityModule":{"eligibilityCriteria":"Inclusion Criteria:\nAge ≥ 18 years."}
    }}
    study=normalize(raw)
    monkeypatch.setattr(api,"stored_run",lambda identifier:{"trial_sources":{study["nct_id"]:study}})
    class Registry:
        def study(self,identifier):
            assert identifier==study["nct_id"]
            return raw
    monkeypatch.setattr(api,"Registry",Registry)
    response=TestClient(api.app).get("/api/registry/NCT12345678?run_id=11111111-1111-1111-1111-111111111111")
    assert response.status_code==200 and not response.json()["eligibility_changed"]
