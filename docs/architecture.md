# Architecture

- Registry and data: `src/data/ctgov_client.py` normalizes field restricted public studies, records a hash per version, and freezes query results with registry version metadata. `src/data/patients.py` exposes a synthetic chart without sealed demo evidence.
- Reasoning: `src/llm/` selects the provider. Responses are validated against the schema before caching. Provider, model, schema, prompt version and prompt hash separate development and submission artifacts. Transient model errors retry with backoff. Failed requests remain in the run audit.
- Evidence: `src/embeddings.py` ranks exact document excerpts. `src/rules.py` checks quote existence, typed units and supported logical expressions. `src/screening.py` batches structured model judgments where code cannot resolve a condition. It records every source line, including skipped or unresolved lines.
- Coordinator workflow: FastAPI exposes the typed API and the React application presents reviewed candidates, registry and chart quotes, missing fields, review actions and a saved run audit. Registry recheck compares public eligibility text and status and flags saved reviews tied to the older record.
- Adaptive review: `src/planner.py` enumerates a bounded scenario space for two sourced checks. It chooses a first lookup that maximizes the worst-case number of settleable checks under the budget. This guarantee covers only the enumerated outcomes with an available, definitive chart source. `src/scenarios.py` verifies registry clauses against the frozen originals and keeps projections distinct from actual screening.
- Evaluation: `scripts/label_gold.py` generates independent reviewer templates. `scripts/evaluate.py` compares audit runs to the same snapshot's labels and timings and reports missing data as unmeasured. Embeddings and adaptive planning have separately scoped diagnostics.

The development specification is exported to `web/openapi.json`. `npm run api` regenerates the UI contract.
