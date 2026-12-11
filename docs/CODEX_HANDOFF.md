# TrialBridge handoff for the next engineer and Codex

The current application has a six-step screening journey and runs on frozen public registry data and synthetic charts without API keys. Follow [setup](SETUP.md) and the guarantees in [AGENTS.md](../AGENTS.md).

## First message to Codex

> Read AGENTS.md, docs/SETUP.md and docs/CODEX_HANDOFF.md. Inspect Git status, install the documented dependencies and start the application in rules-only mode. Open Overview, follow the guided P-001 journey, inspect the HER2 mismatch, replay recorded screening events and confirm the medication record in the lookup planner. Verify that P-005 has seven chart checks met for review. Preserve the product guarantees and human reviewer observations.

## Current demonstration

1. Overview explains a real HER2 requirement and its contradictory chart quote, source verification and coordinator action.
2. Screening starts with three patient stories and an additional-patient dropdown.
3. Read the chart shows a dated timeline, highlighted fact sources, conflicting observations, stale labs and incompatible units.
4. Screen against eight trials records genuine ordered pipeline events. Pause and explain can inspect received events one at a time.
5. View shortlist shows plain-language reasons. Visit confirmations and registry context are collapsed in trial detail and excluded from chart counts, blockers and ranking.
6. What to collect next opens the missing-information worklist and the bounded lookup planner. Evidence view lets the coordinator record a review action.

Saved event replay is explicitly labelled with the run ID and recording time. The lookup planner is separately labelled as an authored scenario demonstration.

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

Job polling supports an after-sequence cursor. GET /api/runs/{run_id}/replay returns recorded events and frozen run sources without calling a provider. Older audits without an event log return a request to record a new run.

Ranking orders verdict tier, key-fit matches, resolved share of chart checks and then distinct blocking facts. Mixed clinical/visit lines remain chart checks. A ready status covers the chart checks and still requires human and screening-visit confirmations.

## Synthetic data

The fixed-seed history specification produces twenty synthetic patients, including fourteen breast-cancer cases, and 285 documents. Each chart has 12-16 dated documents.

The original ten charts retain their authored clinical records. Their structured observations are derived from exact source spans. P-001's treatment-setting conflict and sealed records, and P-005's ready-for-review facts, are preserved. Additional histories cover missing biomarkers, stale observations, incompatible units, a harmless scheduling discrepancy and two separately identified courses of the same drug.

Run the generator from the repository root using the virtual environment.

```bash
python -m scripts.generate_patients
python -m scripts.generate_patients --update-blank-labels
```

The second command adds only missing blank patient-trial rows. Existing reviewer labels remain intact. The expanded labels.csv contains 160 patient-trial pairs. Other human gold sheets were preserved.

data/authored_expectations.json contains 42 selected key-fit and numeric expectations. It is labelled authored synthetic ground truth. Clinical accuracy needs independent reviewer observations.

## Measurements

- The original ten-patient source-line comparison remains 10 to 94 verified chart lines. Both rules and chart content were expanded in that historical comparison.
- The ten added charts resolve another 133 chart-checkable eligibility-text lines. They have no observed pre-change baseline.
- Current keyword top-three retrieval is 19/36 authored queries after adding distractor documents. The earlier smaller corpus achieved 32/36.
- Authored selected-check agreement is 42/42.
- The adaptive planner settles 16 selected checks versus 8 for fixed order over eight authored scenarios and a two-lookup budget.

See [fixture report](../reports/fixture/kpi_report.md) and [per-patient chart-line counts](../reports/fixture/rule_coverage.md). Clinical labels, semantic reference relevance and paired human timings remain awaiting independent observations. A qualifying OpenAI submission run still requires the team's approved key.

## Verification

The revision passed 19 Python tests, API contract generation, the frontend production build, three browser workflows and 48 visual/accessibility checks across light/dark desktop projects. A phone-width workflow covers the guided journey, event replay and active planner branch. Measurement tests use temporary reviewer sheets.

Visual inspection covers Overview, patient selection, the chart journey, planner and the regenerated A4 report. The six-step presentation is documented in [demo script](demo_script.md).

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

The four requested parts and verification updates were committed and subsequently pushed at the user's request. Check current Git status and the active task before sharing further changes.

## Live registry retrieval fix

Live registry requests use the public API field name `DesignPrimaryPurpose`. The earlier `PrimaryPurpose` field caused HTTP 400 before screening began. Both trial search and single-study retrieval use the corrected field list.

Retrieval failures now report the registry HTTP status or connection problem and write diagnostic logs. The screening view offers Retry screening and Back to chart actions, and stops its waiting narration after failure. Configuration errors are also caught inside the job boundary.

Verification passed 21 Python tests, the frontend build, the existing journey browser workflows and the added failed-request/retry workflow. A real live rules-only P-005 job loaded and screened eight studies, and its recorded replay matched the original event log. Model-assisted generation was outside this verification.
