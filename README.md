# TrialBridge

Coordinators read scattered chart notes against long trial eligibility records.

TrialBridge ranks trials for review, shows the exact sentences behind each check and identifies the missing record that could change the shortlist.

A coordinator makes every decision. The demo has 32 synthetic charts across nine conditions. Screening fetches live public registry records by default and works without an AI key. A saved registry capture supports offline demonstrations.

![TrialBridge screening overview](docs/screenshots/light-1366-overview.png)

[Simple user guide (PDF)](output/pdf/trialbridge-user-guide.pdf) · [Fresh-clone setup](docs/SETUP.md) · [Codex handoff](docs/CODEX_HANDOFF.md) · [Repository instructions for Codex](AGENTS.md)

## Run the React workspace

From this prepared Windows checkout, start the rules-only workspace with one command.

```powershell
.\.venv\Scripts\python.exe -m scripts.start_workspace
```

Open [Overview](http://127.0.0.1:5173/) and select **Start a new live screening**. Screening begins by choosing a synthetic patient and reading the chart. For a fresh checkout, install Python 3.11 and Node 22.12+, create a virtual environment with `py -3.11 -m venv .venv`, then run `.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt`. The launcher installs frontend dependencies on first use. The default source is Live ClinicalTrials.gov with Rules only selected. Select **Fetch live trials and start new screening** after reading a chart. A new run shows its ID, start time and registry retrieval time. **Open recorded replay** is explicitly labelled as saved events.

## What is Rule vs AI vs Human?

| Role | Work | What you can inspect |
| --- | --- | --- |
| Rule | Parse supported criteria, check required markers and units, verify exact quotes, rank studies and plan two lookups | Decision path, source text, resolved counts and planner branches |
| AI, when configured | Interpret complex clauses, nominate chart evidence and select citations for summaries | Compared checks, validated source IDs, per-provider audit |
| Human | Confirm conflicting evidence, decide which studies proceed and provide independent evaluation | Review log, blinded labels, paired stopwatch sessions |

## Browse the patient library

Use Condition, Situation and search to find a case, or choose **Browse all 32 patients**. The library covers breast cancer, type 2 diabetes, asthma, lung cancer, colorectal cancer, rheumatoid arthritis, chronic kidney disease, heart failure and migraine. Charts include missing records, conflicting medication details, older results, unit problems and recent tests. Each has 12–16 dated documents, totalling 461.

## Try three cases

For the two named study examples below, choose **Saved registry capture** so the study IDs and source versions stay repeatable. Live studies and ordering can change.

- **P-001 · breast cancer.** Open NCT07455188. Its HER2-positive requirement conflicts with the chart. Inspect the failed requirement and the separate suppressed-quote demonstration.
- **P-005 · type 2 diabetes.** Open NCT05770687. Seven verified checks make this candidate ready for coordinator review.
- **P-001 · lookup planner.** Reveal the medication administration record, confirm it and inspect the next branch. The tree explains which of two cited trial checks each answer settles.

## Measure results

Open **Reviewer mode** to record a pair label, criterion assessment, or reference relevance judgement. **Timed session** randomizes the eight studies and the order of manual and assisted passes. Both passes use the same patient and study set. Completed pairs go into `data/gold/timings.csv`. **Performance** reports independent observations with denominators.

```powershell
.\.venv\Scripts\python.exe -m scripts.evaluate --provider fixture --embeddings keyword --screen-all --retrieval-ablation
.\.venv\Scripts\python.exe -m scripts.rule_coverage
```

[Rules-only measurements](reports/fixture/kpi_report.md) · [Source-line coverage by patient](reports/fixture/rule_coverage.md) · [Demo script](docs/demo_script.md) · [Offline process guide](docs/process/index.html) · [Judging evidence](docs/criteria_evidence_index.md) · [Printable sample](output/pdf/patient-prescreen.pdf)

## Verification and optional model use

Run `python -m pytest` in the virtual environment. From `web/`, run `npm run build`, `npm run shots` and `npm test -- e2e/workflow.spec.ts e2e/measurement.spec.ts --project=light-1366`. Regenerate the API types with `python -m scripts.openapi_schema` from the root and `npm run api` from `web/`.

The existing provider configuration is documented in [.env.example](.env.example). A configured key enables the optional AI contribution comparison on a frozen trial. The OpenAI submission path uses `python -m scripts.run_demo --submission` followed by `python -m scripts.evaluate --provider openai`. The submission packager checks for recorded provider evidence. [Usage and submission evidence](docs/openai_usage.md)

## Limits

This prototype uses synthetic patient records and public registry text. Unsupported clauses, incompatible units, unresolved conflicts and stale observations need review. The demo freshness policy allows 90 days for HbA1c and 30 days for other supported numeric tests. A trial-specific visit or window needs independent interpretation. Checks on the planner’s two cited clauses apply only to the eight authored scenarios. Clinical accuracy and staff time savings need independent labels and paired human sessions.
