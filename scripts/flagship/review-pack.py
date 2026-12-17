"""Create a fresh public human-review pack or verify its immutable inputs."""

import json
from pathlib import Path
import sys
from human_review import bundle, review_status

mode = sys.argv[1] if len(sys.argv) > 1 else "--check"
folder = Path(sys.argv[2] if len(sys.argv) > 2 else "docs/flagship/review")
text, manifest, ledger = bundle()
if mode == "--create":
    if folder.exists():
        raise SystemExit("Use a fresh folder; never overwrite human decisions")
    folder.mkdir(parents=True)
    (folder / "PACK.md").write_text(text)
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (folder / "DECISIONS.json").write_text(json.dumps(ledger, indent=2) + "\n")
elif mode != "--check":
    raise SystemExit("Use --create FRESH_FOLDER or --check FOLDER")
assert (folder / "PACK.md").read_text() == text, (
    "Review content drift; create a versioned pack"
)
assert json.loads((folder / "manifest.json").read_text()) == manifest, (
    "Review inputs drift"
)
status = review_status(json.loads((folder / "DECISIONS.json").read_text()), manifest)
print(json.dumps(status))
