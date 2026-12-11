"""Compare verified eligibility lines with the pre-change frozen baseline."""
import json
from src.config import ROOT
from src.data.ctgov_client import load_snapshot
from src.web.presentation import patients, preview_cards, snapshot

# IDs observed before changing either the parser or the synthetic charts.
BASELINE = {
 "P-001": [
  [
   "NCT07455188",
   "C002"
  ],
  [
   "NCT07455188",
   "C006"
  ]
 ],
 "P-002": [
  [
   "NCT07455188",
   "C002"
  ],
  [
   "NCT07455188",
   "C006"
  ]
 ],
 "P-003": [
  [
   "NCT07455188",
   "C002"
  ],
  [
   "NCT07455188",
   "C006"
  ]
 ],
 "P-004": [
  [
   "NCT07455188",
   "C002"
  ]
 ],
 "P-005": [
  [
   "NCT07509671",
   "C005"
  ]
 ],
 "P-006": [
  [
   "NCT07509671",
   "C005"
  ]
 ],
 "P-007": [
  [
   "NCT07509671",
   "C005"
  ]
 ],
 "P-008": [],
 "P-009": [],
 "P-010": []
}
SNAPSHOT = "1a38b22140fb01a12a0a120e159039291cedefde5cf032c2af0a218cbcf19529"

def measure():
    if snapshot()["snapshot_id"] != SNAPSHOT:
        base=load_snapshot(ROOT/"data/snapshots/2026-12-10/trials-172116-1a38b221.json")
        current={t["nct_id"]:t["hash"] for group in snapshot()["groups"].values() for t in group}
        if base["snapshot_id"] != SNAPSHOT or any(current.get(t["nct_id"]) != t["hash"] for group in base["groups"].values() for t in group):
            raise ValueError("The original benchmark source records have changed")
    measurements = []
    for pid in BASELINE:
        cards = preview_cards(pid)
        after = {(t["id"],c["id"]) for t in cards for c in t["criteria"]
                 if c["category"] == "chart" and c["id"].startswith("C") and c["status"] != "UNKNOWN" and c["verified"] and c["evidence"]}
        before = {tuple(pair) for pair in BASELINE[pid]}
        measurements.append({"patient":pid,"before":len(before),"after":len(after),
                             "newly_resolved":len(after-before),"now_open":len(before-after)})
    return measurements

if __name__ == "__main__":
    rows = measure()
    lines = ["# Verified source-line coverage", "",
             "Ten synthetic charts, eight studies per chart. Each count is one patient and one frozen eligibility-text line with an exact registry and chart quote.",
             "The comparison includes both the broader deterministic rules and the richer chart documents. Registry age metadata is counted separately from eligibility text.",
             "", "| Patient | Before | After | Newly resolved | Previously resolved, now open |",
             "| --- | ---: | ---: | ---: | ---: |"]
    for r in rows:
        lines.append("| {patient} | {before} | {after} | {newly_resolved} | {now_open} |".format(**r))
    totals = [sum(r[k] for r in rows) for k in ("before","after","newly_resolved","now_open")]
    lines.append("| **Total** | " + " | ".join(map(str,totals)) + " |")
    lines.extend(["","Run `python -m scripts.rule_coverage` to reproduce on this snapshot.",
                  "The updated parser recognizes two additional section headers in each breast-cancer shortlist. Headings do not count as resolved checks."])
    lines.extend(["", "## Additional generated charts", "",
                  "New fixtures have no observed pre-change baseline. Counts below include only chart-checkable eligibility-text lines.",
                  "", "| Patient | Resolved chart lines |", "| --- | ---: |"])
    for pid in patients():
        if pid not in BASELINE:
            count = sum(c["category"] == "chart" and c["id"].startswith("C") and c["status"] != "UNKNOWN"
                        for t in preview_cards(pid) for c in t["criteria"])
            lines.append(f"| {pid} | {count} |")
    path = ROOT/"reports/fixture/rule_coverage.md"
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")
    print("\n".join(lines))
