# Verified source-line coverage

Ten synthetic charts, eight studies per chart. Each count is one patient and one frozen eligibility-text line with an exact registry and chart quote.
The comparison includes both the broader deterministic rules and the richer chart documents. Registry age metadata is counted separately from eligibility text.

| Patient | Before | After | Newly resolved | Previously resolved, now open |
| --- | ---: | ---: | ---: | ---: |
| P-001 | 2 | 15 | 13 | 0 |
| P-002 | 2 | 15 | 13 | 0 |
| P-003 | 2 | 15 | 13 | 0 |
| P-004 | 1 | 10 | 9 | 0 |
| P-005 | 1 | 17 | 16 | 0 |
| P-006 | 1 | 11 | 10 | 0 |
| P-007 | 1 | 8 | 7 | 0 |
| P-008 | 0 | 1 | 1 | 0 |
| P-009 | 0 | 1 | 1 | 0 |
| P-010 | 0 | 1 | 1 | 0 |
| **Total** | 10 | 94 | 84 | 0 |

Run `python -m scripts.rule_coverage` to reproduce on this snapshot.
The updated parser recognizes two additional section headers in each breast-cancer shortlist. Headings do not count as resolved checks.

## Additional generated charts

New fixtures have no observed pre-change baseline. Counts below include only chart-checkable eligibility-text lines.

| Patient | Resolved chart lines |
| --- | ---: |
| P-011 | 14 |
| P-012 | 10 |
| P-013 | 12 |
| P-014 | 13 |
| P-015 | 14 |
| P-016 | 14 |
| P-017 | 14 |
| P-018 | 14 |
| P-019 | 14 |
| P-020 | 14 |
| P-021 | 1 |
| P-022 | 1 |
| P-023 | 2 |
| P-024 | 2 |
| P-025 | 1 |
| P-026 | 1 |
| P-027 | 1 |
| P-028 | 1 |
| P-029 | 2 |
| P-030 | 2 |
| P-031 | 2 |
| P-032 | 2 |
