"""Fail before an image build if the pinned COPY/context contract is broken."""

import json
from pathlib import Path
import sys
from container_inputs import validate

result = validate()
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(json.dumps(result, indent=2) + "\n")
print(
    "PASS: static COPY/context preflight; exactly one public docs artifact included; secret/build/evidence probes excluded. Actual Docker build remains required."
)
