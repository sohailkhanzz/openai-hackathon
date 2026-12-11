import json
from src.config import ROOT
from src.web.api import app

if __name__ == "__main__":
    (ROOT / "web/openapi.json").write_text(json.dumps(app.openapi(), indent=2), encoding="utf-8")
