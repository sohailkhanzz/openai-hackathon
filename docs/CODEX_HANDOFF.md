# TrialBridge handoff for the next engineer and Codex

The current application has a six-step screening journey and fetches live ClinicalTrials.gov records by default and uses synthetic charts without requiring an AI key. The saved registry capture remains available for offline demonstrations and repeatable evaluation. Follow [setup](SETUP.md) and the guarantees in [AGENTS.md](../AGENTS.md).

## First message to Codex

> Read AGENTS.md, docs/SETUP.md and docs/CODEX_HANDOFF.md. Inspect Git status, install the documented dependencies and start the application in rules-only mode. Open Overview, start a new live screening and verify the run ID and registry retrieval time. Browse the 32-patient library across nine conditions. Open recorded replay and verify its banner. For repeatable study examples, choose Saved registry capture, inspect P-001's HER2 mismatch and confirm the medication record in the lookup planner. Verify P-005/NCT05770687 has seven chart checks met for review. Preserve the product guarantees and human reviewer observations.

## Current demonstration

1. Overview explains the purpose and starts a new live screening. The saved HER2 worked example and earlier measurements are collapsed and labelled.
2. Screening starts with one representative story for each of nine conditions. Condition, Situation and search filter the library. Browse all 32 patients reveals every chart.
3. Read the chart shows a dated timeline, highlighted fact sources, conflicting observations, stale labs and incompatible units.
4. Fetch live trials and start new screening retrieves up to eight current studies and records genuine ordered pipeline events. Pause and explain can inspect received events one at a time.
5. View shortlist shows plain-language reasons. Visit confirmations and registry context are collapsed in trial detail and excluded from chart counts, blockers and ranking.
6. What to collect next opens the missing-information worklist and the bounded lookup planner. Evidence view lets the coordinator record a review action.

The global provenance strip distinguishes READY FOR A NEW RUN, SCREENING NOW, NEW RUN COMPLETE, RUN STOPPED and RECORDED REPLAY. It shows source, retrieval/capture time, run ID and start time. Every new live request fetches again and creates a new run. Saved event replay is explicitly labelled with the run ID and recording time. The lookup planner is separately labelled as an authored scenario demonstration.

## Architecture and entry points

| Work | Primary files |
| --- | --- |
| Criterion categories | src/classification.py |
| Screening and real event emission | src/screening.py |
| Supported comparisons, quote verification and three-valued logic | src/rules.py |
| Key fit and ranking | src/keyfit.py |
| Citation-validated status explanations | src/explanations.py |
| Job polling, replay and workspace API | src/web/api.py, src/web/contracts.py |
| Chart timeline and observation issues | src/web/patient_summary.py |
| Reviewer sheets and paired sessions | src/web/measurement.py |
| Patient journey and presentation | web/src/App.tsx, web/src/components/tb/Journey.tsx |
| Planner and authored scenarios | src/planner.py, src/scenarios.py |
| Synthetic history renderer | scripts/generate_patients.py, data/patient_histories.json |
| Authored expectations and measurement | src/authored.py, scripts/evaluate.py |
| Source-line comparison | scripts/rule_coverage.py |

The UI requests include_preview=false. Other existing API callers can still request the fixture preview. Patient summary excludes sealed replay records.

RegistrySource records mode, retrieval time and optional snapshot ID in jobs, run-start events and audits. Registry recheck accepts the run ID and compares the current record against the study version used in that run.

Job polling supports an after-sequence cursor. GET /api/runs/{run_id}/replay returns recorded events and frozen run sources without calling a provider. Older audits without an event log return a request to record a new run.

Ranking orders verdict tier, key-fit matches, resolved share of chart checks and then distinct blocking facts. Mixed clinical/visit lines remain chart checks. A ready status covers the chart checks and still requires human and screening-visit confirmations.

## Synthetic data

The fixed-seed history specification produces 32 synthetic patients across nine conditions, including fourteen breast-cancer cases, and 461 documents. Each chart has 12-16 dated documents.

The original twenty charts retain their clinical records. The original ten charts retain their authored clinical records. Their structured observations are derived from exact source spans. P-001's treatment-setting conflict and sealed records, and P-005's ready-for-review facts, are preserved. Additional histories cover missing biomarkers, stale observations, incompatible units, a harmless scheduling discrepancy and two separately identified courses of the same drug. P-021 through P-032 add lung cancer, colorectal cancer, rheumatoid arthritis, chronic kidney disease, heart failure and migraine, with two cases each. Their diagnosis and numeric evidence is intentionally conservative. Complex requirements often remain UNKNOWN.

Run the generator from the repository root using the virtual environment.

```bash
python -m scripts.generate_patients
python -m scripts.generate_patients --update-blank-labels
```

The second command adds only missing blank patient-trial rows. Existing reviewer labels remain intact. The expanded labels.csv contains 416 patient-trial pairs. The original 160 rows are preserved, followed by 256 blank rows for the expanded capture. Other human gold sheets were preserved.

data/authored_expectations.json contains 42 selected key-fit and numeric expectations. It is labelled authored synthetic ground truth. Clinical accuracy needs independent reviewer observations.

The new saved capture is `data/snapshots/2026-12-11/trials-expanded-317cb990.json`. It extends the old capture without changing its original three condition groups. Per-group capture times distinguish original records from the six newly retrieved groups. The pinned original snapshot remains unchanged. The rule-coverage script checks the original source hashes before reusing its historical baseline.

## Measurements

- The original ten-patient source-line comparison remains 10 to 94 verified chart lines. Both rules and chart content were expanded in that historical comparison.
- P-011 through P-020 resolve another 133 chart-checkable eligibility-text lines. P-021 through P-032 resolve 18 additional lines. These cases have no observed pre-change baseline.
- Current keyword top-three retrieval is 19/36 authored queries after adding distractor documents. The earlier smaller corpus achieved 32/36.
- Authored selected-check agreement is 42/42.
- The adaptive planner settles 16 selected checks versus 8 for fixed order over eight authored scenarios and a two-lookup budget.

See [fixture report](../reports/fixture/kpi_report.md) and [per-patient chart-line counts](../reports/fixture/rule_coverage.md). Clinical labels, semantic reference relevance and paired human timings remain awaiting independent observations. A qualifying OpenAI submission run still requires the team's approved key.

## Verification

The current backend revision passed 24 Python tests, API contract generation, the frontend production build and five browser workflows. These include phone-width replay/planner use, failed live-request recovery, patient catalogue filtering and isolated reviewer/timed sessions.

A real live rules-only P-029 heart-failure run retrieved eight current studies and created a new run ID. Its recorded replay showed the separate replay banner. Model-assisted generation was outside this verification.

All 48 visual/accessibility checks passed across light/dark desktop projects. The captures and sample A4 report were refreshed and visually inspected. The six-step presentation is documented in [demo script](demo_script.md). The [simple user guide PDF](../output/pdf/trialbridge-user-guide.pdf) covers definitions, all screens, patient examples and startup. Its nine pages were rendered and visually inspected. Rebuild with `python -m scripts.build_user_guide` after installing `requirements-visual-qa.txt`.

Use these commands after relevant changes, with the environment's Python.

```bash
python -m pytest -q
python -m scripts.openapi_schema
python -m scripts.evaluate --provider fixture --embeddings keyword --screen-all --retrieval-ablation
python -m scripts.rule_coverage
cd web
npm run api
npm run build
npm test -- e2e/workflow.spec.ts e2e/measurement.spec.ts --project=light-1366
npm run shots
```

The shared atomic JSON writer includes bounded retries for transient Windows file locks observed during timed-session tests. Provider selection and model clients retain their existing wiring.

## Known limits and local state

The initial JavaScript chunk exceeds Vite's 500 kB warning threshold. The installed TestClient emits a third-party deprecation warning. The larger corpus exposes limited keyword retrieval quality, which is reported explicitly.

Credentials, dependencies, model downloads, audits and sessions are local and ignored. Reviewer sheets are tracked. Keep automated tests isolated from actual observations.

Check current Git status and the active task before sharing changes. The user requested pushing the live-source clarification, broader library and guide to the current branch.

## Live registry retrieval fix

Live registry requests use the public API field name `DesignPrimaryPurpose`. The earlier `PrimaryPurpose` field caused HTTP 400 before screening began. Both trial search and single-study retrieval use the corrected field list.

Retrieval failures now report the registry HTTP status or connection problem and write diagnostic logs. The screening view offers Retry screening and Back to chart actions, and stops its waiting narration after failure. Configuration errors are also caught inside the job boundary.

Verification passed 21 Python tests, the frontend build, the existing journey browser workflows and the added failed-request/retry workflow. A real live rules-only P-005 job loaded and screened eight studies, and its recorded replay matched the original event log. Model-assisted generation was outside this verification.
