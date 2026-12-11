# Blinded reference data

`labels.csv` contains prefilled keys only. Review each synthetic patient and the exact frozen registry trial before inspecting predictions. Use ELIGIBLE, NOT_ELIGIBLE, or UNKNOWN, record a decisive source and write your reviewer ID. A blank cell means unlabelled. Use a second reviewer for ambiguous cases when available.

`criteria.csv` has 100 source lines sampled across the frozen studies. Mark correct yes/no only after confirming the complete meaning against the source, including omissions, polarity, scope, timing and group logic. `references.csv` starts with a header because it requires a displayed quote from an assessed check. Score relevance against the assessment, independently of exact textual existence.

For `timings.csv`, start the stopwatch at opening the same candidate set for the same patient. Stop when the coordinator records a reviewed shortlist. Measure a manual and an assisted attempt with equal review scope. Time the pipeline itself separately. Report reviewer qualifications and held cases.
