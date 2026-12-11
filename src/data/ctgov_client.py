"""Public ClinicalTrials.gov API. All requests restrict fields before fetching data."""
from collections.abc import Iterator
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE = "https://clinicaltrials.gov/api/v2"
FIELDS = ",".join((
    "NCTId", "BriefTitle", "OverallStatus", "Condition", "Phase",
    "EligibilityCriteria", "MinimumAge", "MaximumAge", "Sex",
    "StudyType", "DesignPrimaryPurpose", "HealthyVolunteers", "LastUpdatePostDate",
))
DEFAULT_CONDITIONS = ("breast cancer", "type 2 diabetes", "asthma")

def digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

class Registry:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.mount("https://", HTTPAdapter(max_retries=Retry(
            total=3, backoff_factor=0.5, status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
        )))

    def get(self, route: str, **params: object) -> dict:
        response = self.session.get(BASE + route, params=params, timeout=(5, 35))
        response.raise_for_status()
        return response.json()

    def studies(self, condition: str, page_size: int = 20) -> Iterator[dict]:
        params = {"query.cond": condition, "filter.overallStatus": "RECRUITING",
                  "fields": FIELDS, "pageSize": min(max(1, page_size), 1000), "countTotal": "true"}
        seen = set()
        while True:
            result = self.get("/studies", **params)
            yield from result.get("studies", [])
            token = result.get("nextPageToken")
            if not token or token in seen:
                break
            seen.add(token)
            params["pageToken"] = token

    def study(self, nct_id: str) -> dict:
        if not re.fullmatch(r"NCT[0-9]{8}", nct_id):
            raise ValueError("Expected NCT followed by eight digits")
        return self.get(f"/studies/{nct_id}", fields=FIELDS)

def normalize(raw: dict) -> dict:
    p = raw["protocolSection"]
    i, e = p["identificationModule"], p.get("eligibilityModule", {})
    s = p.get("statusModule", {})
    record = {
        "nct_id": i["nctId"], "title": i.get("briefTitle", i["nctId"]),
        "criteria": e.get("eligibilityCriteria", ""), "status": s.get("overallStatus", "UNKNOWN"),
        "updated": s.get("lastUpdatePostDateStruct", {}).get("date"),
        "conditions": p.get("conditionsModule", {}).get("conditions", []),
        "phase": p.get("designModule", {}).get("phases", []),
        "minimum_age": e.get("minimumAge"), "maximum_age": e.get("maximumAge"),
        "sex": e.get("sex"), "healthy_volunteers": e.get("healthyVolunteers"),
        "url": f"https://clinicaltrials.gov/study/{i['nctId']}",
    }
    design = p.get("designModule",{})
    for key,value in (("study_type",design.get("studyType")),("primary_purpose", design.get("designInfo",{}).get("primaryPurpose"))):
        if value:
            record[key] = value
    record["hash"] = digest(record)
    return record

def capture(path: Path, conditions: list[str], per_condition: int = 8,
            include_ids: tuple[str, ...] = ()) -> dict:
    from itertools import islice
    registry = Registry()
    groups = {}
    for condition in conditions:
        groups[condition] = [normalize(raw) for raw in islice(registry.studies(condition), per_condition)]
    references = [normalize(registry.study(nct_id)) for nct_id in include_ids]
    now = datetime.now(timezone.utc)
    result = {"source": BASE, "version": registry.get("/version"),
              "captured_at": now.isoformat(), "groups": groups, "historical_examples": references}
    result["snapshot_id"] = digest(result)
    folder = path / now.date().isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / f"trials-{now:%H%M%S}-{result['snapshot_id'][:8]}.json"
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result

def load_snapshot(path: Path) -> dict:
    if path.is_dir():
        paths = sorted(path.glob("*/trials-*.json"))
        if not paths:
            raise FileNotFoundError("No snapshot found. Run python -m scripts.capture_snapshot")
        path = paths[-1]
    return json.loads(path.read_text(encoding="utf-8-sig"))
