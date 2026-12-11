"""Classify only clearly visit-only or administrative lines. Mixed predicates stay chart checks."""
import re

PREFIX = re.compile(r"^\s*(?:\d+[.)]\s*|[*•-]\s*)")
VISIT = re.compile(
    r"\b(?:informed consent|consent form|sign(?:ed|ing)? (?:the |a )?(?:consent|form)|"
    r"willing(?:ness)?|able to comply|ability to comply|compliance|"
    r"(?:able|ability) to swallow|contracepti(?:on|ve)|investigator(?:'s)? (?:judg[e]?ment|opinion|discretion)|"
    r"deemed by the investigator|ability to attend|able to attend)\b", re.I)
CLINICAL = re.compile(
    r"\b(?:HER-?2|ECOG|HbA1c|eGFR|ANC|FEV1|diagnos\w*|histolog\w*|biopsy|pregnan\w*|cancer|metasta\w*|stage|"
    r"prior (?:therapy|treatment)|previous (?:therapy|treatment)|pregnan\w* test|"
    r"negative (?:serum|urine)|age[d]?|history of|renal|hepatic|cardiac|diseases?|disorders?|infections?|allerg\w*|cogniti\w*|psychiatri\w*|chemotherap\w*|surgery|malignan\w*|diabetes|asthma|cancer)\b", re.I)
ADMIN = re.compile(
    r"^(?:(?:key |main |study )?(?:inclusion|exclusion|eligibility|participation) criteria.*|"
    r"participants must meet all the following criteria.*|"
    r"(?:note|definition|definitions|footnote)\s*:.*|"
    r"for part [a-z0-9]+.*|for (?:the )?(?:asthma|copd) cohort.*|"
    r"(?:inclusion|exclusion) criteria for .*|[-\\]+)$", re.I)

def classify(quote: str) -> str:
    text = PREFIX.sub("", quote).strip()
    if re.match(r"^(?:definitions?\b|(?:inclusion|exclusion) criteria(?:\s*[-:]|\s+for\b|\s*$))",text,re.I):
        return "administrative"
    if ADMIN.fullmatch(text) and not CLINICAL.search(text):
        return "administrative"
    if VISIT.search(text) and not CLINICAL.search(text):
        return "visit"
    return "chart"
