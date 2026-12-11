"""Create a candidate ZIP after recording a verified OpenAI run."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from src.config import ROOT, Settings
from src.data.ctgov_client import load_snapshot
from scripts.evaluate import latest_runs

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--team", required=True)
    args = parser.parse_args()
    import re
    if not re.fullmatch(r"[\w][\w -]{0,69}", args.team):
        parser.error("Use a simple team name for the ZIP filename")
    settings = Settings.load("openai", "openai")
    snapshot = load_snapshot(ROOT / "data/snapshots")
    proof = [run for run in latest_runs(settings.state, "openai", snapshot["snapshot_id"])
             if run["embedding_provider"] in {"openai", "keyword"}
             and any(call.get("input_tokens", 0) for call in run["calls"] if not call.get("error"))]
    kpis = ROOT / "reports/kpi_report.json"
    if not proof or not kpis.exists():
        parser.error("Record a successful OpenAI run and regenerate the OpenAI KPI report first")
    report = json.loads(kpis.read_text(encoding="utf-8"))
    if report["provider"] != "openai" or report["snapshot_id"] != snapshot["snapshot_id"] or not set(
        report["run_ids"]
    ).intersection(run["run_id"] for run in proof):
        parser.error("The KPI report must use the recorded OpenAI runs on the current frozen snapshot")
    destination = settings.state / "submission" / f"{args.team}.zip"
    destination.parent.mkdir(parents=True, exist_ok=True)
    roots = ("data", "docs", "evidence", "reports", "scripts", "src", "tests")
    files = [ROOT / name for name in (".env.example", ".gitignore", "README.md", "AGENTS.md", "requirements.txt", "requirements-web.txt", "requirements-visual-qa.txt")]
    files.extend(path for name in roots for path in (ROOT / name).rglob("*") if path.is_file())
    web = ROOT / "web"
    files.extend(web / name for name in (
        "package.json", "package-lock.json", "tsconfig.json", "vite.config.ts",
        "playwright.config.ts", "index.html", "openapi.json",
    ))
    files.extend(path for name in ("src", "public", "scripts", "e2e")
                 for path in (web / name).rglob("*") if path.is_file())
    files.extend(path for path in (ROOT / "output/pdf").glob("*.pdf") if path.is_file())
    with ZipFile(destination, mode="x", compression=ZIP_DEFLATED) as archive:
        for path in sorted(files):
            relative = path.relative_to(ROOT)
            if relative.name == "retrieval_development.json" or relative.name.startswith("development-gemini"):
                continue
            if path.is_symlink() or "__pycache__" in relative.parts or path.suffix in {".pyc", ".zip"}:
                continue
            if any(part.startswith(".env") and part != ".env.example" for part in relative.parts):
                continue
            archive.write(path, relative.as_posix())
        for run in proof:
            archive.writestr(f"evidence/openai/{run['run_id']}.json", json.dumps({
                key: run[key] for key in ("run_id", "snapshot_id", "llm_provider", "llm_model",
                                          "embedding_provider", "embedding_model", "prompt_version",
                                          "calls", "embedding_events", "results")
            }, ensure_ascii=False))
    print(destination)

if __name__ == "__main__":
    main()
