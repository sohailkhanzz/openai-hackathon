"""Run the local coordinator UI with the current Python and Node runtimes."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.error import URLError
from urllib.request import urlopen

from src.config import ROOT, STATE

def local_node() -> Path:
    executable = shutil.which("node")
    if executable:
        return Path(executable)
    paths = sorted((STATE / "tools").glob("node-v24*/node.exe"), reverse=True)
    if paths:
        return paths[0]
    raise SystemExit("Install Node.js LTS or use the workspace's portable Node.js runtime.")

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5173)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a local port between 1024 and 65535")
    node = local_node()
    web = ROOT / "web"
    vite = web / "node_modules/vite/bin/vite.js"
    if not vite.is_file():
        npm_cli = node.parent / "node_modules/npm/bin/npm-cli.js"
        npm = shutil.which("npm")
        command = [str(node), str(npm_cli)] if npm_cli.is_file() else [npm] if npm else None
        if command is None:
            raise SystemExit("Install npm with Node.js before starting the workspace.")
        subprocess.run([*command, "ci", "--no-fund"], cwd=web, check=True)
    try:
        with urlopen("http://127.0.0.1:8000/api/workspace", timeout=2) as response:
            if response.status != 200:
                raise URLError("Local API is unavailable")
        process = None
    except (URLError, TimeoutError):
        logs = STATE / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        with (logs / "api.log").open("a", encoding="utf-8") as stream:
            process = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "src.web.api:app", "--host", "127.0.0.1", "--port", "8000"],
                cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
    try:
        subprocess.run([str(node), str(vite), "--host", "127.0.0.1", "--port", str(args.port), "--strictPort"],
                       cwd=web, check=True)
    except KeyboardInterrupt:
        pass
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            process.wait(timeout=10)

if __name__ == "__main__":
    main()
