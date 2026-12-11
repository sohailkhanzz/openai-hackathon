# TrialBridge handoff for the next engineer and Codex

The application uses a React/TypeScript frontend and FastAPI backend. Follow [setup](SETUP.md) on a new machine. Open the repository root in Codex so it reads [AGENTS.md](../AGENTS.md).

## First message to Codex

Paste this into your new Codex session after cloning.

> Read AGENTS.md, docs/SETUP.md and docs/CODEX_HANDOFF.md. Inspect Git status, set up the documented dependencies, and start the React/FastAPI application in rules-only mode. Verify that Overview loads, P-001 screens out of NCT07455188 with the HER2 reason, P-005 has seven checks met for review on NCT05770687, and the planner changes its second lookup after confirming the medication record. Run the appropriate checks and report the result. Preserve the product guarantees and existing reviewer data.

## Implemented behavior

- Explainable ranking uses verdict tier, key-fit matches, distinct blocking categories and resolved share.
- Each chart has 12-16 dated synthetic documents. P-001 retains the conflicting treatment-setting notes and sealed replay sources. Examples include an old renal result and an incompatible FEV1 unit.
- Trial detail exposes decision paths, expanded source text, exact-quote verification and a labelled suppression demonstration.
- The planner shows its bounded decision tree and a cross-trial worklist that filters the shortlist.
- Reviewer mode records pair labels, criterion interpretation and reference relevance. Timed sessions randomize the trial order and which review mode comes first.
- Overview, a guided tour, performance diagnostics and a printable report support the demonstration.

## Evidence and remaining work

The last feature verification passed 14 Python tests, the frontend build, 40 visual/accessibility checks and three browser workflows. The visual run initially required reviewer-label and keyboard-scroll corrections, which passed on rerun. Check current files and rerun tests appropriate to any new changes.

The fixture coverage report records 10 to 94 resolved eligibility-text lines across ten patients. That reflects both rule expansion and richer charts. Registry age metadata is additional. Keyword retrieval recorded 32/36 expected documents in the top three. The planner resolved 16 selected checks across eight authored scenarios, with a fixed-order result of 8/16. See [fixture report](../reports/fixture/kpi_report.md) and [coverage report](../reports/fixture/rule_coverage.md).

Independent reviewers still need to produce clinical labels, semantic-reference assessments and paired timings. A qualifying OpenAI submission run also needs the team's approved key. Keep unmeasured KPIs explicit. The current UI performance view evaluates the fixture track. Provider-specific submission evaluation is available through the CLI.

The build emits a warning about the main JavaScript chunk exceeding 500 kB. The existing provider wiring was assigned separately by the project owner. Ask for the next task's scope before changing it.

## Files and commands

| Change | Primary files |
| --- | --- |
| Eligibility and ranking | `src/keyfit.py`, `src/rules.py`, `src/screening.py` |
| Cited status explanation | `src/explanations.py` |
| UI and routes | `web/src/App.tsx`, `web/src/components/tb/` |
| API contracts | `src/web/contracts.py`, `src/web/api.py`, `web/src/api/generated.ts` |
| Review and timing storage | `src/web/measurement.py`, `data/gold/*.csv` |
| Replay and planner | `src/planner.py`, `src/scenarios.py` |
| Evaluation | `scripts/evaluate.py`, `scripts/rule_coverage.py` |
| Demo and process | `docs/demo_script.md`, `docs/process/` |

Follow the verification commands in setup. Generate `web/openapi.json` from the backend before running `npm run api`. Keep theme changes in the existing design tokens. Preserve unsupported source lines as unresolved.

## State on a fresh clone

`.venv`, `web/node_modules`, model downloads, `.env`, `.trialbridge` audits/reviews/sessions and frontend build output are local. Install dependencies and generate new audit runs as needed. The tracked fixture reports and public snapshots provide a repeatable starting point. The report under `docs/process/playwright-report/` describes the offline process-guide checks.

Reviewer sheets are tracked. Automated measurement tests use temporary copies. The coordinator review workflow writes a synthetic QA comment into ignored local state. Coordinate edits to reviewer sheets between teammates before pushing.

## Share changes

Inspect `git status` and the staged diff, run relevant checks, commit with a clear message and push when the user requests it. Fetch the remote before integrating teammates' commits. Preserve their work when resolving conflicts. The submission ZIP command is `python -m scripts.package_submission --team "Your Team"` and requires actual OpenAI evidence tied to the frozen snapshot.

## Judge journey revision checkpoint

Part 1 is implemented. Criteria have chart, visit and administrative categories. Only chart checks affect verdicts, ranking, worklists and resolved counts. Mixed clinical/visit lines remain chart checks. Trial detail retains deferred items in a collapsed group. Ranking uses tier, key fit, chart resolved share and distinct missing facts. API contracts include category and ranking reason.

Part 1 verification passed 15 pytest cases and the frontend build. Source-line coverage remains 94 across ten patients after removing visit-only blockers. The per-patient count is in reports/fixture/rule_coverage.md. The main bundle size and TestClient deprecation warnings remain.

Next requested parts are the real event log and patient summary, the six-step UI, and the deterministic 20-patient generator with authored expectations. The final verification must include browser workflows, screenshots and visual inspection. Commit locally after each part and keep this revision local as requested.

Part 2 is implemented. Screening audits now store ordered, timestamped events emitted by the actual pipeline. The job endpoint supports an after-sequence cursor. GET /api/runs/{run_id}/replay returns the recorded events and an explicit recorded-run label without provider calls. GET /api/patients/{patient_id}/summary exposes the visible document timeline, sourced facts and conflict/stale/unit issues. Replay study sources are frozen in the run audit.

Part 2 verification passed 16 pytest cases, regenerated OpenAPI/TypeScript contracts and npm run build. One first test pass encountered a transient Windows atomic file replacement permission error in the existing storage helper. The repeat passed. Parts 3 and 4 and final browser verification remain.

Part 3 is implemented. Screening requests an empty preview and starts with three patient stories. The chart timeline shows sourced facts and observation issues. Real events populate the screening view, with pause, single-event inspection and a labelled saved-run replay. The six-step journey links shortlist, collection worklist and coordinator review. Overview contains a real HER2 worked example and scoped development measurements. Navigation is grouped into Demo, Evaluation and Records.

Part 3 verification passed the frontend build and backend checks, including a regression for a transient Windows atomic-save lock. The shared storage helper now retries that specific Windows failure while preserving atomic replacement. Provider selection and API clients are unchanged. Part 4 and final browser workflow/screenshot inspection remain.

Part 4 is implemented. The fixed-seed generator uses data/patient_histories.json to render 20 charts and 285 dated documents, with fourteen breast-cancer cases. Original P-001 conflict records, sealed records and P-005 clinical facts are preserved. New cases include distinct courses of the same drug, a missing biomarker addendum, stale labs, incompatible units and a harmless scheduling discrepancy. The human labels sheet gained only 80 blank patient-trial rows. Other human sheets are unchanged.

Part 4 verification passed 19 pytest cases and the build. The fixture report records 42/42 agreement with authored synthetic expectations. It also records the keyword retrieval decline to 19/36 after adding distractor documents. Overview reads the current result and its tooltip names the previous 32/36 baseline. Original ten-patient source-line coverage remains 10 to 94. The ten added charts have separately reported counts without an assumed earlier baseline.

All four implementation parts now have local commits. Final browser workflows, regenerated captures/PDF and visual inspection are still to be completed before the final verification commit.
