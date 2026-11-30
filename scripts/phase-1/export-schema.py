"""Export the backend's schemas without opening a database connection."""

import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "apps/api"))
from supportloop.main import app  # noqa: E402

target = root / "packages/shared/openapi.json"
target.write_text(json.dumps(app.openapi(), indent=2) + "\n")
print("Exported packages/shared/openapi.json")
