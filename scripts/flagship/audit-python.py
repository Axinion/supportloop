"""Read-only OSV audit of installed Python versions; no installation or updates.

Only package names and versions leave the machine. Advisory coverage is not a
proof of security; store failures explicitly rather than treating them as clean.
"""

import importlib.metadata
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen

packages = sorted(
    {(d.metadata["Name"], d.version) for d in importlib.metadata.distributions()}
)
queries = [
    {"package": {"name": name, "ecosystem": "PyPI"}, "version": version}
    for name, version in packages
]
report = {
    "source": "https://api.osv.dev/v1/querybatch",
    "scope": "installed environment, public names/versions only",
    "packages": [{"name": n, "version": v} for n, v in packages],
    "status": "incomplete",
}
try:
    req = Request(
        report["source"],
        data=json.dumps({"queries": queries}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=30) as response:
        result = json.load(response)
    assert len(result["results"]) == len(packages)
    report["findings"] = [
        {"name": n, "version": v, "advisories": [a["id"] for a in row.get("vulns", [])]}
        for (n, v), row in zip(packages, result["results"])
        if row.get("vulns")
    ]
    report["status"] = "completed"
except Exception as exc:
    report["error_class"] = type(exc).__name__  # No URL/env/error detail leakage.
Path(sys.argv[1]).write_text(json.dumps(report, indent=2) + "\n")
print(
    f"Python advisory audit: {report['status']}; {len(packages)} package versions; {len(report.get('findings', []))} affected packages."
)
if report["status"] != "completed":
    raise SystemExit(2)

if report["findings"]:
    raise SystemExit(1)
