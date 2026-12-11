# Set up TrialBridge from GitHub

Install Git, Python 3.11 and Node.js 22.12 or newer. The clone includes source code, versioned public registry captures, synthetic charts and sample reports. The initial dependency install requires internet access.

## Windows PowerShell

```powershell
git clone https://github.com/sohailkhanzz/openai-hackathon.git
cd openai-hackathon
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.\.venv\Scripts\python.exe -m scripts.start_workspace
```

Using the environment's Python directly also works when PowerShell blocks activation scripts. The launcher installs frontend packages from `web/package-lock.json` on first use. Open http://127.0.0.1:5173/ and choose **Start a new live screening**. FastAPI runs at http://127.0.0.1:8000/docs.

## macOS or Linux

```bash
git clone https://github.com/sohailkhanzz/openai-hackathon.git
cd openai-hackathon
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-web.txt
.venv/bin/python -m scripts.start_workspace
```

Leave the launcher running. Ctrl+C stops the frontend and any API process the launcher started. An API already running before launch is reused. Restart it after backend code changes.

## Run a new live screening

The default UI selects **Rules only** and **Live ClinicalTrials.gov**. It fetches current recruiting studies when you press **Fetch live trials and start new screening**. Both work without an AI key. Choose from 32 synthetic patients across nine conditions using Condition, Situation or search. Use **Browse all 32 patients** to see every case.

The source receipt shows a new run ID, start time and registry retrieval time. **Open recorded replay** shows saved events under a **RECORDED REPLAY** banner. Select **Saved registry capture** for an offline demonstration or to reproduce the named examples below. A `.env` file is optional. If the machine already has model-provider variables and you want all local runs to use fixture settings, set these in a repository `.env` file, or in the shell before launch.

```dotenv
LLM_PROVIDER=fixture
EMBEDDING_PROVIDER=keyword
```

The configuration reads environment variables, the repository `.env` and a parent-directory `.env`. Existing shell values take precedence. Restart after changing configuration.

For repeatable named examples, select Saved registry capture first.

1. P-001 and NCT07455188 show a HER2 mismatch and a labelled suppressed-quote example.
2. P-005 and NCT05770687 show seven checks met for coordinator review.
3. Lookup planner reveals the medication administration record and then the relevant next record. Confirm the medication source to follow the active path.
4. Reviewer mode saves independent observations. Timed session records both passes on the same randomized set. Those actions update `data/gold/*.csv`.

## Optional models

Use `.env.example` as a field reference and supply keys locally. Set the provider and embedding choice explicitly. The existing OpenAI setup uses `LLM_PROVIDER=openai`, `EMBEDDING_PROVIDER=openai` and `OPENAI_API_KEY`. Model overrides are available through `LLM_MODEL` and `EMBEDDING_MODEL`.

Local embeddings require `requirements-local-embeddings.txt`. MiniLM downloads on first use under `.trialbridge/models/`. Keyword mode needs no model download. Existing Gemini integration is described in `docs/openai_usage.md` and configured through `src/config.py`.

## Development checks

Use the environment's Python in these commands. On Windows replace `.venv/bin/python` with `.\.venv\Scripts\python.exe`.

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m scripts.openapi_schema
.venv/bin/python -m pip install -r requirements-visual-qa.txt
cd web
npm ci
npm run api
npm run build
```

For browser tests, Windows projects use Microsoft Edge. Install it if unavailable, or run `npx playwright install msedge` with appropriate installation permissions. On macOS/Linux run `npx playwright install chromium`. Linux may also require Playwright's system dependencies through `npx playwright install --with-deps chromium`.

```bash
npm test -- e2e/workflow.spec.ts e2e/measurement.spec.ts --project=light-1366
npm run shots
```

Playwright starts localhost services if needed and reuses existing ones. Screenshots live in `docs/screenshots/`, and the PDF sample is `output/pdf/patient-prescreen.pdf`. Review intended image changes before committing them.

The plain-language [user guide PDF](../output/pdf/trialbridge-user-guide.pdf) covers each screen and the live/replay distinction. Regenerate it from the repository root after installing `requirements-visual-qa.txt`.

```bash
python -m scripts.build_user_guide
```

## Reproduce fixture measurements

Run from the repository root using the environment's Python.

```bash
python -m scripts.evaluate --provider fixture --embeddings keyword --screen-all --retrieval-ablation
python -m scripts.rule_coverage
```

These create local audit runs and refresh `reports/fixture/`. Clinical accuracy and time-saving KPIs need real independent labels and paired sessions. Blank observations remain unmeasured.

## Troubleshooting

- If Python is missing, verify `py -3.11 --version` on Windows or `python3.11 --version` elsewhere.
- If Node or npm is missing, install Node and reopen the terminal. Verify `node --version` and `npm --version`.
- If port 5173 is occupied, use `python -m scripts.start_workspace --port 5174`. The backend uses port 8000. Close the conflicting application or restart the intended TrialBridge API.
- If the UI loads old backend behavior, restart the API. Vite refreshes frontend changes during development.
- If packages are missing, install requirements into the same Python environment used to launch the app. Run `npm ci` inside `web/` for frontend dependencies.

## Rebuild the synthetic charts

Run `python -m scripts.generate_patients` from the root. The fixed-seed source is `data/patient_histories.json`. It preserves the original demonstration records and renders additional charts with 12-16 dated documents each. Generated source quotes are validated. To append only missing blank pair rows to labels.csv, add `--update-blank-labels`. Reviewers' existing observations are preserved.

`data/authored_expectations.json` contains authored expectations for selected checks. The fixture evaluator reports agreement with these separately from clinical reviewer accuracy.
