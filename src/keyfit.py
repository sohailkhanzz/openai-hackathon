"""Conservative, locally verifiable fit signals for the coordinator's shortlist."""
import re

from src.rules import Check, MET, NEEDS, NOT_MET, READY, UNKNOWN, verified_facts, verifies

SCOPED = re.compile(r"\b(?:cohorts?|arms?|part [a-z0-9]|group [a-z0-9]|healthy controls?|one of the following (?:groups|populations))\b", re.I)
ALTERNATIVE = re.compile(r"\b(?:or|unless|except|if|either|without|previous|prior|history|may|allowed|possible|suspected)\b", re.I)
MARKER = re.compile(r"\b(HER-?2|HR|ER|PR|estrogen[- ]receptor|progesterone[- ]receptor|hormone[- ]receptor)\s*(?:[- ]?(positive|negative|low)\b|([+-])(?=\W|$))", re.I)
ALIASES = {"estrogen-receptor": "er", "progesterone-receptor": "pr", "hormone-receptor": "hr", "her-2": "her2"}
SETTING = re.compile(r"\b(early[- ]stage|neoadjuvant|adjuvant|advanced|metastatic|stage (?:ii-iii|iv))\b", re.I)
CONDITION = re.compile(r"\b(breast cancer|lung cancer|colorectal cancer|rheumatoid arthritis|chronic kidney disease|heart failure|migraine|asthma|type (?:2|ii) diabetes(?: mellitus)?|T2DM)\b", re.I)
SHARED_STAGE = re.compile(r"histologically confirmed diagnosis of HER2-positive advanced or metastatic breast cancer\.?", re.I)
PUNCT = re.compile(r"^\s*(?:\d+[.)]\s*|[*-]\s*)")

def field_label(field):
    return {"her2": "HER2", "hr": "HR", "er": "ER", "pr": "PR", "registry_review": "registry interpretation",
            "study_intent": "study purpose"}.get(field, field.replace("_", " "))

def tokens(text):
    for marker, word, sign in MARKER.findall(text):
        key = marker.lower().replace(" ", "-")
        yield ALIASES.get(key, key), (word or {"+": "positive", "-": "negative"}[sign]).lower()
    for match in SETTING.finditer(text):
        yield "stage", match[0].lower().replace("early stage", "early-stage")
    for match in CONDITION.finditer(text):
        condition = match[0].lower()
        yield "diagnosis", "type 2 diabetes" if condition.startswith(("type", "t2")) else condition

def chart_signals(chart):
    evidence = {}
    for field in ("diagnosis", "her2", "hr", "er", "pr", "stage", "study_intent"):
        for fact in verified_facts(chart, field):
            if field == "study_intent":
                items = [(field, fact["value"])]
            else:
                items = [(k,v) for k,v in tokens(fact["quote"]) if field == "diagnosis" or k == field]
            for key,value in items:
                evidence.setdefault(key, {}).setdefault(value, []).append(fact)
    return evidence

def evidence_sources(facts):
    return [{"doc_id": f["doc_id"], "date": f["date"], "field": f["field"], "quote": f["quote"]} for f in facts]

def signal(field, required, quote, facts):
    observed = facts.get(field, {})
    if len(observed) != 1:
        return None
    actual, sources = next(iter(observed.items()))
    compatible = actual == required or (field == "stage" and (actual, required) in {
        ("metastatic", "advanced"), ("metastatic", "stage iv"), ("stage iv", "metastatic")})
    opposed = field in {"her2", "hr", "er", "pr"} and {actual, required} == {"positive", "negative"}
    opposed |= field == "stage" and actual in {"metastatic", "stage iv"} and required in {"early-stage", "stage ii-iii"}
    result = MET if compatible else NOT_MET if opposed else UNKNOWN
    return {"field": field, "required": required, "actual": actual, "registry_quote": quote,
            "result": result, "evidence": evidence_sources(sources)}

def key_check(span, facts, safe):
    quote = span["quote"]
    clause = PUNCT.sub("", quote)
    if safe and span["section"] == "exclusion" and clause.lower().rstrip(".") == "stage iv breast cancer":
        stage = signal("stage","stage iv",quote,facts)
        cancer = signal("diagnosis","breast cancer",quote,facts)
        if stage and cancer and stage["result"] == cancer["result"] == MET:
            return Check(span["source_id"],quote,"global",NOT_MET,"This trial excludes stage IV breast cancer. The chart documents metastatic breast cancer.",stage["evidence"],[],"deterministic"), []
    if not safe or span["section"] != "inclusion":
        return None, []
    # The registry's shared receptor modifier precedes a stage alternative. Prove only the receptor.
    shared = bool(SHARED_STAGE.fullmatch(clause))
    route = clause.lower().rstrip(".") == "histologically and/or cytologically confirmed diagnosis of estrogen-receptor negative breast cancer by local laboratory testing (based on most recently analyzed biopsy)"
    if not shared and not route and ALTERNATIVE.search(clause):
        return None, []
    if not (CONDITION.search(clause) or re.search(r"\b(?:diagnos\w*|histolog\w*|patients? with|stage|breast cancer|asthma|diabetes|HER2)\b", clause, re.I)):
        return None, []
    items = [("her2","positive")] if shared else list(dict.fromkeys(tokens(clause)))
    signals = [s for key,val in items if (s := signal(key,val,quote,facts))]
    setting_only = re.fullmatch(r"(?:(?:patients with|confirmed diagnosis of) )?(?:early[- ]stage|advanced|metastatic|stage (?:II-III|IV)) breast cancer\.?",clause,re.I)
    simple = setting_only or re.fullmatch(r"(?:diagnosed case of |positive diagnosis of |physician-diagnosed |physician-diagnosed asthma documented in EHR$|patients with )?(?:type 2 diabetes(?: mellitus)?|asthma|breast cancer|lung cancer|colorectal cancer|rheumatoid arthritis|chronic kidney disease|heart failure|migraine|(?:HER2|HR|ER|PR)[- ]?(?:positive|negative|low)(?: breast cancer)?)\.?",clause,re.I)
    # A contradicted necessary component can fail a line. Passing it cannot clear other predicates.
    for s in signals:
        if s["result"] == NOT_MET and (simple or shared or route and s["field"] == "er" or re.fullmatch(
            r"histologically diagnosed with Stage II-III HER2\+ breast cancer \(primary diameter \\?>2cm\)|"
            r"Node-positive breast cancer \(.+\) American Joint Committee on Cancer/ International Union Against Cancer \(AJCC/UICC\) stage II-III \(all molecular subtypes allowed\)\.",clause,re.I)):
            reason = f"Requires {field_label(s['field'])} {s['required']}. The chart records {s['actual']}."
            return Check(span["source_id"], quote, "global", NOT_MET, reason, s["evidence"], [], "deterministic"), signals
    simple = simple or clause.lower() == "physician-diagnosed asthma documented in ehr"
    if simple and signals and len(signals) == len(items) and all(s["result"] == MET for s in signals):
        return Check(span["source_id"],quote,"global",MET,"The diagnosis or marker matches the requirement.",
                     [e for s in signals for e in s["evidence"]], [], "deterministic"), signals
    return None, signals

# Each mapping covers the complete registry predicate. Negative chart facts must be explicit.
DOCUMENTED = {
    "acute myocardial infarction who were treated with percutaneous coronary intervention": ("mi_pci",True),
    "started sglt2 inhibitors <1 month before/after pci": ("sglt2_days_from_pci","within_month"),
    "type 1 diabetes mellitus": ("type1",True), "insulin / glp-1 analogue users": ("insulin_glp1",True),
    "previous users of sglt2 inhibitors": ("previous_sglt2",True), "pregnancy": ("pregnancy",True),
}

def documented_check(span, chart):
    clause = PUNCT.sub("",span["quote"]).replace("\\","").lower().rstrip(".")
    if clause not in DOCUMENTED or span["section"] not in {"inclusion","exclusion"}:
        return None
    field, expected = DOCUMENTED[clause]
    facts = verified_facts(chart,field)
    values = {f["value"] for f in facts}
    if len(values) != 1:
        return Check(span["source_id"],span["quote"],"global",missing_fields=[field])
    actual = values.pop()
    if expected == "within_month":
        # Days close to a calendar-month boundary require the original dates.
        if any(f["unit"] != "days" for f in facts) or type(actual) is not int or abs(actual) >= 28:
            return Check(span["source_id"],span["quote"],"global",missing_fields=[field])
        matches = True
    else:
        matches = actual is expected
    met = matches != (span["section"] == "exclusion")
    return Check(span["source_id"],span["quote"],"global",MET if met else NOT_MET,
                 "The dated chart explicitly documents the observation for this requirement.",
                 evidence_sources(facts),[],"deterministic")

def context_signals(trial, facts):
    title = trial["title"]
    signals = []
    for field,required in dict.fromkeys(tokens(title)):
        if field != "diagnosis" and (ALTERNATIVE.search(title) or SCOPED.search(title)):
            continue
        if result := signal(field,required,title,facts):
            signals.append(result)
    purpose = trial.get("primary_purpose") or trial.get("study_type") or ""
    if purpose.lower() not in {"treatment","supportive_care","observational"}:
        purpose = ""
    quote = purpose or title
    if not purpose:
        if re.search(r"rehabilitation|exercise|registry study|peer support|service uptake",title,re.I):
            purpose = "supportive/observational"
        elif re.search(r"chemotherapy|treatment with|dose.ranging|first.line|neoadjuvant treatment",title,re.I):
            purpose = "treatment"
    if purpose and (s := signal("study_intent",purpose.lower(),quote,facts)):
        signals.append(s)
    return signals

GAPS = {"her2":r"her-?2", "hr":r"hormone receptor|\bHR[+-]", "stage":r"metastatic|stage|neoadjuvant",
        "prior_therapy":r"prior|previous|first.line", "labs":r"renal|hepatic|marrow|chemistr|blood|laboratory",
        "consent":r"consent", "ecog":r"ECOG", "age":r"\bage|years old", "medications":r"medication|insulin",
        "comorbidities":r"history|disorder|infection", "pregnancy":r"pregnan", "diagnosis":r"diagnos|histolog|lung cancer|colorectal cancer|rheumatoid|kidney|heart failure|migraine"}

def age_metadata(trial,chart):
    from src.rules import Comparison, compare
    checks = []
    for key,op in (("minimum_age","gte"),("maximum_age","lte")):
        quote = trial.get(key) or ""
        match = re.fullmatch(r"(\d+(?:\.\d+)?) (years?|months?)",quote,re.I)
        facts = verified_facts(chart,"age")
        if match and verifies(quote,trial[key]) and compare(Comparison("age",op,float(match[1]),match[2]),facts) == NOT_MET:
            label = key.replace("_"," ")
            checks.append(Check(key,quote,"global",NOT_MET,f"Registry {label} is {quote}. The chart records {facts[0]['quote']}.",
                                evidence_sources(facts),[],"deterministic"))
    return checks

def gaps(quote):
    return [key for key,pattern in GAPS.items() if re.search(pattern,quote,re.I)] or ["registry_review"]

def ranking(verdict, checks, signals):
    checks = [c for c in checks if c.category == "chart"]
    blocking = sorted({f for c in checks if c.result == UNKNOWN for f in c.missing_fields})
    return {"tier": {READY:0,NEEDS:1}.get(verdict,2),
            "key_fit_met":len({s["field"] for s in signals if s["result"] == MET}),
            "blocking_facts":blocking, "resolved":sum(c.result != UNKNOWN for c in checks), "total":len(checks)}

def ranking_reason(score):
    status = {0:"ready for review",1:"needs information",2:"screened out"}[score["tier"]]
    return (f"Grouped as {status}, then ordered by {score['key_fit_met']} key-fit matches, "
            f"{score['resolved']} of {score['total']} chart checks answered and "
            f"{len(score['blocking_facts'])} things to confirm.")

def rank_key(row):
    s = row["score"]
    return (s["tier"], -s["key_fit_met"], -s["resolved"]/max(1,s["total"]), len(s["blocking_facts"]),row["nct_id"])
