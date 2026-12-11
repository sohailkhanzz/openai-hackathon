# TrialBridge guide for Codex

Read `docs/CODEX_HANDOFF.md` for the current state and `docs/SETUP.md` for fresh-clone commands. Run commands from the repository root unless a step explicitly changes directories. The application uses React with FastAPI. Start it with `python -m scripts.start_workspace` using the repository's Python environment.

## Product guarantees

- Use synthetic patient data and public registry records. Preserve the explicit synthetic markers.
- Every MET or NOT_MET check needs exact registry and chart quotations validated by `src.rules.verifies`. A quote existing in a source does not establish semantic correctness.
- Keep missing, ambiguous, conflicting, stale or unit-incompatible evidence UNKNOWN. Preserve cohort scope and AND/OR/NOT three-valued logic.
- The coordinator owns decisions. Ready for review means further human review.
- Keep rules-only mode usable without model credentials. Model-dependent additions need a deterministic fallback and validated citations.
- Preserve P-001's treatment-setting conflict and sealed-record replay. Frozen snapshots are benchmark inputs. Capture new versions separately.
- Record actual observations only. Leave absent labels and timings blank and report denominators for measured results.

## Code map

- `src/screening.py` orchestrates checks and persists provider-specific runs.
- `src/classification.py`, `src/keyfit.py`, `src/rules.py` and `src/explanations.py` implement conservative fit, verification and cited explanations.
- `src/llm/`, `src/config.py` and `src/embeddings.py` handle providers and retrieval. Provider changes were assigned separately by the project owner. Check the new task's scope before editing them.
- `src/planner.py` and `src/scenarios.py` implement the bounded two-lookup planner.
- `src/web/api.py`, `contracts.py`, `presentation.py` and `measurement.py` serve UI data and reviewer observations.
- `web/src/` contains the React application, shared components and theme tokens.
- `scripts/generate_patients.py` renders the fixed-seed history specification. Preserve the protected demonstration records and keep authored expectations separate from human gold labels.
- `scripts/evaluate.py` and `scripts/rule_coverage.py` generate reproducible fixture reports.

## Working and checking changes

1. Inspect current files and Git status before editing. Preserve unrelated changes.
2. Use Python 3.11 and Node 22.12 or newer. Windows virtual-environment Python is `.venv/Scripts/python.exe`. On macOS/Linux use `.venv/bin/python`.
3. Run `python -m pytest -q` for backend changes and `npm run build` from `web/` for frontend changes.
4. For API contract changes run `python -m scripts.openapi_schema` from the root, then `npm run api` from `web/`. Commit both generated files.
5. Verify workflow changes with `npm test -- e2e/workflow.spec.ts e2e/measurement.spec.ts --project=light-1366` from `web/`. The measurement test writes to temporary sheets. The main workflow saves a synthetic QA review in ignored local state.
6. Run `npm run shots` for intended visual changes. Inspect the refreshed captures and PDF before committing them. The PDF renderer needs `requirements-visual-qa.txt`.
7. Describe verification and any remaining blockers honestly in the handoff.

## Local state and sharing

Credentials belong in ignored `.env` files. `.trialbridge/` stores runtime caches, downloaded models, audits and sessions and is ignored. Dependency directories and build output are ignored. Install them on a fresh clone.

Reviewer actions write to tracked `data/gold/*.csv`. Preserve real reviewer observations. Use temporary copies for automated measurement tests. Treat changes to those sheets as data changes to review before committing.

Only commit and push when the user asks for it. Check staged files for credentials, personal paths and large caches before sharing. GitHub delivery and the OpenAI submission ZIP are separate workflows. The latter requires a recorded qualifying OpenAI run.
