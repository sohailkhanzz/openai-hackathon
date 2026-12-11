# Evidence index for screening and jury review

| Criterion | What to open | Inspectable evidence |
| --- | --- | --- |
| Business impact (25%) | [KPI report](../reports/kpi_report.md), [timing data](../data/gold/timings.csv), [demo](demo_script.md) | Same case scope for paired manual and assisted timing. Waiting on reviewers for observed clinical and workflow metrics. |
| Effective OpenAI use (20%) | [OpenAI client](../src/llm/openai_client.py), [schema](../src/rules.py), [usage disclosure](openai_usage.md) | Responses API structured output and token provenance are implemented. OpenAI key and a recorded qualifying run still required. |
| Innovation (15%) | [Planner](../src/planner.py), [registry examples](../src/scenarios.py), [fixture report](../reports/fixture/kpi_report.md) | The first lookup changes the second. The bounded benchmark compares adaptive and fixed work orders. |
| Feasibility and scalability (15%) | [Architecture](architecture.md), [cache](../src/llm/cache.py), [snapshot API](api_reference.md) | Versioned prompts and cached responses. Frozen public study records and field restricted live requests. |
| Working prototype (10%) | [React workspace](../web/src/App.tsx), [API](../src/web/api.py), [README](../README.md), [tests](../tests/test_trialbridge.py) | Coordinator flow, verified source cards, live registry toggle, and local review persistence. |
| UX and adoption (10%) | [Demo script](demo_script.md), [design system](design_system.md) | Explicit needs information state and a separate interactive conflict replay. |
| Responsible AI (5%) | [Responsible AI](responsible_ai.md), [rules](../src/rules.py), [audited evaluation](../scripts/evaluate.py) | Synthetic data only, exact quote gates, surfaced unknowns, human review, and limited claims. |


## Rules-only judging route

| Question | Demonstration |
| --- | --- |
| Why is a study screened out? | P-001 and NCT07455188 show the HER2 mismatch, decision path and both source excerpts. |
| Can a candidate pass? | P-005 and NCT05770687 show all seven checks resolved. |
| What happens to bad evidence? | The HER2 study includes a labelled, deliberately inexact quote that stays suppressed. |
| Can the team collect business evidence? | Reviewer mode saves blinded decisions. Timed session uses the same randomized set in both passes. Performance reports disagreement categories and denominators. |
| How much can deterministic rules resolve? | [Observed results for each patient](../reports/fixture/rule_coverage.md). |
| How well does keyword retrieval work here? | [Fixture retrieval diagnostics](../reports/fixture/kpi_report.md) report 19 hits among 36 authored top-three searches on the expanded charts. |
