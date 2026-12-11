"""Source spans, verified facts and supported three-valued checks."""
from datetime import date
from html import unescape
from dataclasses import dataclass, field
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict

MET, NOT_MET, UNKNOWN = "MET", "NOT_MET", "UNKNOWN"
READY, OUT, NEEDS = "CRITERIA_MET_FOR_REVIEW", "CRITERION_NOT_MET", "NEEDS_INFO"

class Structured(BaseModel):
    model_config = ConfigDict(extra="forbid")

class Atom(Structured):
    key: str
    quote: str

class ParsedRule(Structured):
    source_id: str
    scope: Literal["global", "specific", "unclear"]
    kind: Literal["inclusion", "exclusion", "unclear"]
    summary: str
    atoms: list[Atom]
    expression: list[str]
    requires_judgment: bool

class ParseBatch(Structured):
    rules: list[ParsedRule]

class JudgedRule(Structured):
    source_id: str
    verdict: Literal["MET", "NOT_MET", "UNKNOWN"]
    patient_doc: str
    patient_quote: str
    patient_field: str
    reasons: str
    missing_fields: list[str]

class JudgmentBatch(Structured):
    judgments: list[JudgedRule]

@dataclass
class Check:
    source_id: str
    quote: str
    scope: str = "unclear"
    result: str = UNKNOWN
    reason: str = "Criterion requires coordinator interpretation"
    patient_sources: list[dict] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
    method: str = "unresolved"
    evidence_rejected: bool = False
    category: str = "chart"
    rejected_sources: list[dict] = field(default_factory=list)

@dataclass(frozen=True)
class Comparison:
    field: str
    operator: str
    value: float | str
    unit: str = ""

FIELDS = {"age", "sex", "ecog", "hba1c", "egfr", "anc", "fev1_percent",
          "treatment_setting", "prior_progression", "diagnosis", "prior_therapy",
          "medications", "comorbidities", "labs", "stage", "timing", "hr", "er", "pr", "her2", "lvef", "headache_days"}

def verifies(quote: str, source: str) -> bool:
    return bool(quote and quote.strip()) and quote in source

HEADER = re.compile(r"^(?:key |main |study )?(?:inclusion|exclusion|eligibility|participation) criteria(?: at screening)?\s*:?$", re.I)

def source_spans(text: str) -> list[dict]:
    spans = []
    section = "unclear"
    for line in text.splitlines():
        quote = line.strip()
        if not quote:
            continue
        if HEADER.fullmatch(quote):
            section = "exclusion" if "exclusion" in quote.lower() else (
                "inclusion" if "inclusion" in quote.lower() else "unclear"
            )
            continue
        spans.append({"source_id": f"C{len(spans)+1:03}", "section": section, "quote": quote})
    return spans

def verified_facts(chart: dict, field_name: str, entity: str = "") -> list[dict]:
    docs = {doc["id"]: doc["text"] for doc in chart["documents"]}
    facts = [f for f in chart["facts"] if f["field"] == field_name and (
        not entity or entity == f.get("entity")
    ) and verifies(f["quote"], docs.get(f["doc_id"], ""))]
    if field_name in {"anc", "egfr", "hba1c", "fev1_percent", "lvef"}:
        # Demonstration freshness policy. A protocol-specific visit/window needs separate review.
        today = date.fromisoformat(chart["as_of"])
        limit = 90 if field_name == "hba1c" else 30
        dates = {d["id"]: d["date"] for d in chart["documents"]}
        facts = [f for f in facts if f.get("date") == dates[f["doc_id"]] and
                 0 <= (today - date.fromisoformat(f["date"])).days <= limit]
    return facts

def normalize_value(value: float | str, unit: str, field_name: str) -> tuple[float | str, str] | None:
    token = unit.lower().strip().replace("μ", "µ")
    if field_name == "age":
        if token.rstrip("s") in {"year", "yr"}:
            return float(value) * 12, "months"
        if token.rstrip("s") in {"month", "mo"}:
            return float(value), "months"
        return None
    if field_name == "anc":
        if token in {"10^9/l", "x10^9/l", "×10^9/l"}:
            return float(value) * 1000, "cells/µl"
        if token in {"/µl", "cells/µl", "/mm³", "cells/mm³", "/mm3"}:
            return float(value), "cells/µl"
        return None
    if field_name == "egfr":
        token = token.replace(" ", "").replace("²","2")
    return (value.lower() if isinstance(value, str) else value), token

def compare(rule: Comparison, facts: list[dict]) -> str:
    try:
        current = {normalize_value(f["value"], f["unit"], rule.field) for f in facts}
        expected = normalize_value(rule.value, rule.unit, rule.field)
    except (TypeError, ValueError):
        return UNKNOWN
    if len(current) != 1 or None in current or expected is None:
        return UNKNOWN
    actual, actual_unit = next(iter(current))
    value, expected_unit = expected
    if actual_unit != expected_unit:
        return UNKNOWN
    if rule.operator in {"eq", "ne"}:
        met = (actual == value) == (rule.operator == "eq")
    else:
        if type(actual) not in (int, float) or type(value) not in (int, float):
            return UNKNOWN
        met = {"gt": actual > value, "gte": actual >= value, "lt": actual < value,
               "lte": actual <= value}[rule.operator]
    return MET if met else NOT_MET

def logic(expression: list[str], values: dict[str, str]) -> str:
    stack = []
    for token in expression:
        if token in values:
            stack.append(values[token])
        elif token == "NOT" and stack:
            stack.append({MET: NOT_MET, NOT_MET: MET, UNKNOWN: UNKNOWN}[stack.pop()])
        elif token in {"AND", "OR"} and len(stack) > 1:
            a, b = stack.pop(), stack.pop()
            if token == "AND":
                stack.append(NOT_MET if NOT_MET in (a,b) else MET if a == b == MET else UNKNOWN)
            else:
                stack.append(MET if MET in (a,b) else NOT_MET if a == b == NOT_MET else UNKNOWN)
        else:
            return UNKNOWN
    return stack[0] if len(stack) == 1 else UNKNOWN

AGE = re.compile(r"^(?:[\-*•]\s*)?(?:age(?:d)?\s*:?\s*)?(?P<op>≥|>=|>|≤|<=|<)?\s*(?P<n>[0-9]+)\s*(?P<unit>years?|months?)\s*(?P<suffix>of age|of age or older|or older|or younger|and older)?\s*\.?$", re.I)
NUMERIC = re.compile(r"^(?:[\-*•]\s*)?(?P<name>ECOG(?: performance status)?|HbA1c|FEV1|ANC|eGFR|LVEF)\s*(?P<op>≥|>=|>|≤|<=|<|=)\s*(?P<n>[0-9]+(?:\.[0-9]+)?)\s*(?P<unit>% predicted|%|10\^9/L|/mm³|/mm3|/µL|mL/min/1\.73 m2)?\s*\.?$", re.I)
SEX = re.compile(r"^(?:[\-*•]\s*)?(?:participants:\s*)?(?P<sex>female|male)(?: participants| sex)? only\.?$", re.I)

def exact_comparison(quote: str) -> Comparison | None:
    limits = {"≥": "gte", ">=": "gte", ">": "gt", "≤": "lte", "<=": "lte", "<": "lt", "=": "eq"}
    if match := AGE.fullmatch(quote):
        g = match.groupdict()
        suffix = (g["suffix"] or "").lower()
        bound = limits.get(g["op"] or "") or (
            "gte" if suffix in {"or older", "and older", "of age or older"} else
            "lte" if suffix == "or younger" else None
        )
        return Comparison("age", bound, float(g["n"]), g["unit"].lower()) if bound else None
    if (match := NUMERIC.fullmatch(quote)) and (match["unit"] or match["name"].lower().startswith("ecog")):
        g = match.groupdict()
        name = g["name"].lower().split()[0]
        return Comparison("fev1_percent" if name == "fev1" else name, limits[g["op"]],
                          float(g["n"]), g["unit"] or "")
    if match := SEX.fullmatch(quote):
        return Comparison("sex", "eq", match["sex"].lower())
    return None

def exact_requirements(quote: str) -> list[Comparison]:
    """Recognize complete numbered clauses with explicit, local scope."""
    text = re.sub(r"^\s*(?:\\?[-*•]\s*|[0-9]+[.)]\s+)", "", quote).strip()
    text = unescape(text.replace("\\", "")).strip().rstrip(".")
    text = re.sub(r"^With an |^Eastern Cooperative Oncology Group \(|^With an Eastern Cooperative Oncology Group \(", "", text, flags=re.I)
    text = re.sub(r"^Eastern Cooperative Oncology Group \(ECOG\)|^ECOG\)", "ECOG", text, flags=re.I)
    text = re.sub(r"\bgreater than or equal to\b","≥",text,flags=re.I)
    text = re.sub(r"\bless than\b","<",text,flags=re.I)
    text = re.sub(r"^patients (?=[≥<>≤])","",text,flags=re.I)
    text = re.sub(r"^(?:men and women|both male and female participants with) (?:aged|ages) ","Age ",text,flags=re.I)
    text = re.sub(r"(?<=years) old$", "",text,flags=re.I)
    text = re.sub(r"(\d+)\s*yrs old and above$",r"\1 years or older",text,flags=re.I)
    if m := re.fullmatch(r"(female|male)(?: patients?| participants?)", text,re.I):
        return [Comparison("sex","eq",m[1].lower())]
    if m := re.fullmatch(r"(?:(female|male) patients? )?age[ds]? (?:between )?(\d+)\s*(?:-|to|and)\s*(\d+)(?: years)?(?: old)?", text,re.I):
        bounds = [Comparison("age","gte",float(m[2]),"years"),Comparison("age","lte",float(m[3]),"years")]
        return ([Comparison("sex","eq",m[1].lower())] if m[1] else []) + bounds
    if m := re.fullmatch(r"HbA1c\s*=\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)%",text,re.I):
        return [Comparison("hba1c","gte",float(m[1]),"%"),Comparison("hba1c","lte",float(m[2]),"%")]
    text = re.sub(r"^eGFR \(estimated glomerular filtration rate\)","eGFR",text,flags=re.I)
    text = re.sub(r"1\.73\s*m[²2]","1.73 m2",text,flags=re.I)
    text = re.sub(r"(ECOG(?: performance status)?(?: score)?(?: of)?\s+[0-5]) (?:to|or) ([0-5])$",r"\1-\2",text,flags=re.I) if not re.search(r"[0-5] or [2-5]$",text) else text
    if rule := exact_comparison(text):
        return [rule]
    demographic = re.fullmatch(r"(female|male)(?:\s+patients?)?,\s*((?:age|aged)\s+.+)", text, re.I)
    if demographic and (age := exact_comparison(demographic[2])):
        return [Comparison("sex", "eq", demographic[1].lower()), age]
    ecog = re.fullmatch(r"ECOG(?: performance status)?(?: score)?\s*(?:of|=|:)?\s*([0-5])\s*[-–−]\s*([0-5])\.?", text, re.I)
    if ecog and int(ecog[1]) <= int(ecog[2]):
        return [Comparison("ecog", "gte", float(ecog[1])), Comparison("ecog", "lte", float(ecog[2]))]
    return []

def trial_verdict(checks: list[Check]) -> str:
    checks = [c for c in checks if c.category == "chart"]
    if any(check.result == NOT_MET and check.scope == "global" for check in checks):
        return OUT
    if checks and all(check.result == MET and check.scope == "global" for check in checks):
        return READY
    return NEEDS
