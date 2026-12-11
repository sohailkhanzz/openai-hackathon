# TrialBridge | UC2 analysis

## Problem and proposed workflow

PQR Pharma coordinators search trial registries, interpret free-text inclusion and exclusion criteria, and check patient evidence by hand. Time spent repeating that work delays follow-up. A patient may lose an option when a trial or an applicable cohort is overlooked, and sponsors have a slower path to accrual.

TrialBridge is a coordinator prescreening tool. It takes an explicitly synthetic patient and finds recruiting studies from ClinicalTrials.gov. It preserves the registry text, turns it into structured checks, finds the best chart excerpts, verifies quotations, and evaluates supported rules. Missing or conflicting evidence remains visible. The worklist chooses which documented fact to verify next across several trials. A coordinator owns the review and any downstream clinical action.

1. Freeze the registry query, date, and study text. Use a separate, labelled live lookup mode.
2. Extract source anchored rules. Preserve supported OR, AND, scope, negation, comparison, and timing. Mark uncertain scope, omitted source, and unsupported interpretation unresolved.
3. Rank synthetic chart excerpts by semantic similarity. Run supported comparisons in code. Batch the remaining interpretation requests.
4. Require a verbatim trial quote and verifiable, scoped synthetic patient evidence for answered checks. Derive trial status in code.
5. Simulate supported answers to missing or contradictory facts. Compare impacts across trials, show why the next lookup matters, and log a human review.

## Measures and targets

The targets below come from slide 9 and the UC2 context brief. The evaluation script writes Markdown and JSON and distinguishes observed values from unmeasured rows.

| KPI | Formula and scope | Target | Inputs |
| --- | --- | --- | --- |
| Prescreening time per patient | Mean assisted seconds for matched cases, including coordinator review where captured. Report raw pipeline time separately. | At most 30% of paired manual mean | Timings per patient in the blinded evaluation sheet |
| Reduction in manual screening time | 100 × (mean manual seconds − mean assisted seconds) / mean manual seconds on the same cases | 70% | Paired human stopwatch readings |
| Recall of eligible trials | Human-labelled eligible pairs surfaced for review / all human-labelled eligible pairs in the frozen reference set, including missing predictions | ≥90% | Blinded pair labels, audited shortlist |
| Trial matching accuracy | Exact status agreement / all labelled pairs. Unknown is a separate class, and missing predictions count as incorrect. | ≥85% | Pair labels and audited statuses |
| Criteria interpretation accuracy | Human-approved complete interpretations / all independently reviewed source criteria, including omitted rules | ≥90% | Blinded criterion sheet and plan review |
| Supporting reference accuracy | Human-validated relevant references / all independently checked displayed references. Report exact quote verification, rejected claims, and evidence coverage separately. | 100% | Source and patient quote audit, human relevance review |

The ML ablation compares keyword and embedding evidence recall at three with the same labelled source excerpts. The planner comparison uses the same lookup budget, answer order frozen before evaluation, and measures correctly resolved trials, wrong exclusions, and open cases.

## Judging and evidence

| Criterion | Weight | Submission evidence |
| --- | --- | --- |
| Business impact | 25% | Paired timings and recall with labelled denominators, coordinator walkthrough |
| Effective OpenAI use | 20% | Provider and schema source, sanitized OpenAI run provenance, model and token usage |
| Innovation | 15% | Decision-changing chart conflict, adaptive lookup plan, prior review recheck |
| Feasibility and scalability | 15% | Parse reuse, pinned inputs, hash-based cache, runtime and cost disclosure |
| Working prototype | 10% | React and FastAPI workflow, real registry snapshots, screenshots and a replay |
| UX and adoption | 10% | Evidence cards, actionable worklist and persisted human decisions |
| Responsible AI | 5% | Synthetic data, quote verification, careful unknowns and review authority |

## Decisions and boundaries

- The deck proposes 25 patients, about 300 labels and five minutes. Start with ten synthetic patients, one primary subtype with additional conditions, at most 100 candidate pairs to label, and a three minute core demo. Unlabelled pairs remain unlabelled.
- The brief's likely-eligible-with-unknowns status is replaced by Needs information. A supported unmet condition can produce a prescreen screen-out if its scope is unambiguous. Re-check notes with inconsistent sources, stale labs, incompatible units, incomplete treatment history, unknown dates, inclusive thresholds, months versus years, multiple arms, nested alternatives and investigator discretion.
- The original event materials say OpenAI only. The user authorized Gemini and a local embedding model as temporary development choices. Label their runs and segregate caches. Final submission uses verifiable OpenAI runs or accurately labelled fixtures with OpenAI provenance where available. Confirm organizer expectations about development tools before representing the overall build as OpenAI only.
- The deck depicts several agents, location filters and embeddings. Use an inspectable Python pipeline and one measurable embedding component. Exclude custom training, contact actions, clinical advice, site-level enrolment decisions, EHR integration and automatic amendments to patient evidence.
