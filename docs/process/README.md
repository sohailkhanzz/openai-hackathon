# How TrialBridge works

TrialBridge helps a clinical trial coordinator compare a synthetic patient chart with public trial rules. It shows which rules appear to be met, why, and which evidence to check next. A coordinator makes the review decision.

## Try it in five minutes

1. Open Overview and choose Start guided demo for P-001.
2. Choose Frozen snapshot and check Rules only for a demo without API calls. Read the chart timeline and click Screen against 8 recruiting trials.
3. Open a trial’s evidence and select a rule. Compare the original trial sentence with any chart excerpt and its status.
4. Open Lookup planner. Reveal the medication administration record, confirm the source, and see why the next lookup changes.
5. Open Review log to see saved coordinator actions, or Performance to see which results have been measured.

If the app is stopped, follow the [startup steps](../../README.md#run-the-react-workspace). The walkthrough works offline on its own.

## The process, step by step

### 1. Choose a patient and a trial source

A coordinator selects a synthetic patient, such as P-001, and reads the chart timeline and starts screening. React shows the screens. FastAPI passes the request to the Python screening engine.

Start with a frozen snapshot so a demo or benchmark can be repeated. Live registry mode retrieves current study records. Rules only works without a model API key and leaves complex checks open.

**Where it happens:** [Screening workspace](../../web/src/App.tsx).

### 2. Find recruiting trials

The engine uses the patient’s condition to find candidate studies on ClinicalTrials.gov. Each study comes with an NCT ID, recruitment status and original eligibility text.

The bundled snapshot has 24 recruiting studies across breast cancer, type 2 diabetes and asthma. The app also keeps two referenced registry records for the planner demo.

**Where it happens:** [Registry client](../../src/data/ctgov_client.py).

### 3. Turn the rules into individual checks

A trial may put several requirements in a paragraph or list. The engine keeps the original text and asks the configured model to describe each rule in a predictable format, including who it applies to.

A condition that applies only to one study group cannot automatically rule out the whole trial. Unclear wording or scope stays open for review.

**Where it happens:** [Criteria interpretation](../../src/screening.py).

### 4. Find evidence in the chart

TrialBridge ranks excerpts from the synthetic chart by how closely they match a trial rule. Keyword search looks for overlapping words. An embedding model also looks for similar meanings. The hybrid option combines both rankings.

MiniLM is the temporary local embedding model. It helps bring useful excerpts to the top. The full small synthetic chart remains available for the check.

**Where it happens:** [Evidence ranking](../../src/embeddings.py).

### 5. Check the facts and verify the quotes

Python handles explicit comparisons it supports, such as an age limit or an ECOG range. The configured language model can assess harder criteria. Every displayed answered check needs text that can be found in the trial and chart sources.

A check can be Met, Not met or Unknown. For example, the age portion of a rule requiring someone to be 18 or older is met when the synthetic chart records an age of 67. A missing value, unresolved conflict or failed quote check stays Unknown. Finding a quote proves the text exists. Whether it supports the conclusion is a separate review question.

**Where it happens:** [Rules and evidence checks](../../src/rules.py).

### 6. Put the results into a shortlist

The engine combines the individual checks into a trial review status. Criteria met for review means the captured checks were met. Needs info means some checks are open. Screened out means a verified requirement for the whole trial was not met. The shortlist shows those groups in that order.

Open evidence to see the registry quote, the chart excerpt when available, and whether code or the model assessed the rule. A coordinator reviews the result.

**Where it happens:** [Trial evidence](../../web/src/components/tb/TrialDetail.tsx).

### 7. Work out what to look up next

The missing-information list shows which unresolved facts affect several trials. In the guided P-001 replay, two notes disagree about the same treatment course. The planner shows how either interpretation affects two selected trial checks.

Reveal the medication administration record and confirm it. If it confirms the metastatic setting, the next lookup is the progression assessment. The replay covers those two checks. A complete trial review still has other conditions.

**Where it happens:** [Two-lookup planner](../../src/planner.py).

### 8. Record the coordinator’s decision

The coordinator can accept a trial for further review, reject it, flag it or save a comment. The app stores that action in the local review log alongside the run and source versions.

The audit also records the provider and results. If the registry criteria or recruitment status changes, Registry recheck can flag saved reviews that used the older record. Accept for review is a review action, not enrolment.

**Where it happens:** [Reviews and registry recheck](../../src/web/api.py).

### 9. Check what worked

The evaluation compares saved predictions with independently labelled cases and compares assisted review time with manual review time on the same cases. It also reports whether displayed quotes were found in their source.

The planner resolved 16 of 16 selected checks versus 8 of 16 for a fixed lookup order in eight authored scenarios. That is a demo result. Clinical matching and time KPIs remain unmeasured until reviewers provide labels and timings.

**Where it happens:** [Evaluation script](../../scripts/evaluate.py).

### 10. Choose the provider for the run

Gemini and local MiniLM were used during development. Rules only is available for an offline demonstration on the frozen data. The OpenAI configuration uses the same application with OpenAI for reasoning and, optionally, embeddings.

An OpenAI submission run needs an approved API key set locally. The app keeps provider results separate. The submission report needs its own OpenAI run and reviewer inputs.

**Where it happens:** [Provider settings](../../src/config.py).

## Quick glossary

| Term | What it means here |
| --- | --- |
| NCT ID | A study’s identifier on ClinicalTrials.gov. |
| Snapshot | A saved copy of trial records from a particular date. |
| Criterion | One rule used to assess whether someone could join a trial. |
| Embedding | A numeric representation of text used to find passages with similar meaning. |
| Audit log | A record of what the system checked and what the coordinator decided. |
| Gold labels | Independent reviewer answers used to measure the system. |

## Open the other views

- [Browser walkthrough](index.html)
- [Playwright HTML report](playwright-report/index.html)
- [Screenshot of the lookup planner](../screenshots/light-1366-missing-information.png)
- [KPI report](../../reports/kpi_report.md)


## Follow a decision from beginning to end

P-001 has documented HER2-negative metastatic breast cancer. NCT07455188 requires HER2-positive disease. The Decision path identifies that global mismatch. Expand the criterion to find both exact quotes in their original sources. The suppressed-quote example stays open. For a positive example, P-005 meets all seven recorded checks for NCT05770687.

The shortlist sorts by verdict, key fit, distinct blocking categories and resolved share. Click a category in the planner worklist to filter the shortlist. Reveal the medication record and confirm it to highlight a branch in the two-lookup tree. Reset replay to try another path.

Reviewer mode records independent pair labels, criterion assessments and reference relevance. Timed session measures both review modes on the same randomly ordered studies. Performance shows how many human observations support each metric. [Coverage by patient](../../reports/fixture/rule_coverage.md)
