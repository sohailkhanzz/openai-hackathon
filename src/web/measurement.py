"""Local reviewer observations and paired, server-timed screening sessions."""
import csv
from datetime import datetime, timezone
from functools import lru_cache
import json
import os
from pathlib import Path
from random import SystemRandom
import tempfile
from threading import RLock
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.config import ROOT, STATE
from src.data.ctgov_client import digest
from src.llm.cache import write_json
from src.web.presentation import all_studies, patients, preview_cards, snapshot

router = APIRouter(prefix="/api/measurement")
GOLD = ROOT / "data/gold"
SESSIONS = STATE / "timed"
lock = RLock()
Kind = Literal["labels","criteria","references"]
Decision = Literal["ELIGIBLE","NOT_ELIGIBLE","UNKNOWN"]
CATEGORIES = ("scope","missing fact","rule error","retrieval miss")

def upsert(sheet, keys, values):
    path = GOLD / (sheet+".csv")
    with lock:
        with path.open(encoding="utf-8-sig",newline="") as stream:
            reader = csv.DictReader(stream)
            columns = list(dict.fromkeys([*reader.fieldnames,*keys,*values]))
            rows = list(reader)
        existing = next((r for r in rows if all(r.get(k,"") == v for k,v in keys.items())),None)
        if existing is None:
            existing = {}
            rows.append(existing)
        existing.update({**keys,**values})
        with tempfile.NamedTemporaryFile("w",encoding="utf-8",newline="",dir=path.parent,delete=False) as stream:
            tmp = Path(stream.name)
            writer = csv.DictWriter(stream,fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)
        try:
            os.replace(tmp,path)
        finally:
            tmp.unlink(missing_ok=True)

def raw_case(pid, nct):
    p,t = patients()[pid],all_studies()[nct]
    return {"patient_id":pid,"nct_id":nct,"title":t["title"],"registry":t["criteria"],
            "demographics":{k:t.get(k) for k in ("minimum_age","maximum_age","sex")},
            "documents":p["documents"]}

@lru_cache(maxsize=4)
def tasks(kind):
    rows = []
    for pid in patients():
        for trial in preview_cards(pid):
            base = {"patient_id":pid,"nct_id":trial["id"]}
            if kind == "labels":
                rows.append(base)
                continue
            for c in trial["criteria"]:
                if c["status"] == "UNKNOWN" or not c["evidence"]:
                    continue
                item = {**base,"source_id":c["id"],"source_quote":c["quote"],"interpretation":c["reason"]}
                if kind == "criteria":
                    rows.append({**item,"interpretation":c["reason"]+" Recorded result: "+c["status"]})
                else:
                    for e in c["evidence"]:
                        rows.append({**item,"doc_id":e["doc_id"],"excerpt":e["quote"]})
    return rows

@router.get("/item")
def item(kind: Kind = "labels", index: int = 0):
    rows = tasks(kind)
    if not 0 <= index < len(rows):
        raise HTTPException(404,"Review item unavailable")
    row = rows[index]
    return {**raw_case(row["patient_id"],row["nct_id"]),**row,"index":index,"total":len(rows),"token":digest(row)}

class Label(BaseModel):
    kind: Kind
    index: int = Field(ge=0)
    token: str
    reviewer: str = Field(min_length=1,max_length=100)
    reason: str = Field(min_length=1,max_length=2000)
    value: Literal["ELIGIBLE","NOT_ELIGIBLE","UNKNOWN","yes","no"]
    category: Literal["","scope","missing fact","rule error","retrieval miss"] = ""

@router.post("/label",status_code=201)
def save_label(body: Label):
    row = item(body.kind,body.index)
    if row["token"] != body.token or not body.reviewer.strip() or not body.reason.strip():
        raise HTTPException(422,"Review item, name and reason are required")
    if (body.kind == "labels") != (body.value in {"ELIGIBLE","NOT_ELIGIBLE","UNKNOWN"}):
        raise HTTPException(422,"Invalid response for this review")
    keys = {"snapshot_id":snapshot()["snapshot_id"],"reviewer":body.reviewer.strip(),"patient_id":row["patient_id"],
            "nct_id":row["nct_id"]}
    values = {"reason":body.reason.strip(),"category":body.category,
              {"labels":"label","criteria":"correct","references":"relevant"}[body.kind]:body.value}
    if body.kind != "labels":
        keys["source_id"] = row["source_id"]
        values["source_quote"] = row["source_quote"]
        values["provider"] = "fixture"
    if body.kind == "references":
        keys["doc_id"],keys["excerpt"] = row["doc_id"],row["excerpt"]
    upsert(body.kind,keys,values)
    return {"saved":True}

class NewSession(BaseModel):
    patient_id: str
    reviewer: str = Field(min_length=1,max_length=100)

class TimedDecision(BaseModel):
    nct_id: str
    mode: Literal["manual","assisted"]
    decision: Decision

def now():
    return datetime.now(timezone.utc).timestamp()

def session_view(s):
    mode = s["modes"][s["phase"]] if s["phase"] < 2 else "complete"
    answers = s["answers"].get(mode, {})
    nct = next((k for k in s["order"] if k not in answers),None) if mode != "complete" else None
    case = raw_case(s["patient_id"],nct) if nct else None
    if case and mode == "assisted":
        trial = next(t for t in preview_cards(s["patient_id"]) if t["id"] == nct)
        case["assistance"] = trial
    return {"id":s["id"],"mode":mode,"index":len(answers),"total":len(s["order"]),"case":case,
            "started":s["started"],"times":s["times"]}

def path_for(identifier):
    path = SESSIONS / (str(identifier)+".json")
    if not path.exists():
        raise HTTPException(404,"Timed session unavailable")
    return path

@router.post("/timed",status_code=201)
def start_session(body: NewSession):
    if body.patient_id not in patients() or not body.reviewer.strip():
        raise HTTPException(422,"Choose a synthetic chart and enter the reviewer name")
    order = [t["id"] for t in preview_cards(body.patient_id)]
    rng = SystemRandom()
    rng.shuffle(order)
    modes = ["manual","assisted"]
    rng.shuffle(modes)
    s = {"id":str(uuid4()),"patient_id":body.patient_id,"reviewer":body.reviewer.strip(),"order":order,
         "snapshot_id":snapshot()["snapshot_id"],"modes":modes,"phase":0,"answers":{},"times":{},"started":now()}
    write_json(SESSIONS/(s["id"]+".json"),s)
    return session_view(s)

@router.get("/timed/{identifier}")
def resume(identifier: UUID):
    return session_view(json.loads(path_for(identifier).read_text(encoding="utf-8")))

@router.post("/timed/{identifier}/decision")
def timed_decision(identifier: UUID,body: TimedDecision):
    with lock:
        path = path_for(identifier)
        s = json.loads(path.read_text(encoding="utf-8"))
        view = session_view(s)
        if body.nct_id in s["answers"].get(body.mode,{}):
            return view
        if view["mode"] != body.mode or not view["case"] or view["case"]["nct_id"] != body.nct_id:
            raise HTTPException(409,"This item is no longer active. Resume the session.")
        answers = s["answers"].setdefault(body.mode,{})
        answers[body.nct_id] = body.decision
        if len(answers) == len(s["order"]):
            s["times"][body.mode] = now()-s["started"]
            s["phase"] += 1
            s["started"] = now()
        if s["phase"] == 2:
            upsert("timings",{"snapshot_id":s["snapshot_id"],"patient_id":s["patient_id"],"reviewer":s["reviewer"],
                              "session_id":s["id"]},{"manual_seconds":s["times"]["manual"],"assisted_seconds":s["times"]["assisted"],
                              "trial_order":" ".join(s["order"]),"first_mode":s["modes"][0],"provider":"fixture"})
        write_json(path,s)
        return session_view(s)
