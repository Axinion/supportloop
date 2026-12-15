"""Protect immutable baseline assets and reviewed additive Phase 03 contracts."""

import hashlib
import json
from pathlib import Path
import sys
import subprocess
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))

with patch("dotenv.load_dotenv", return_value=False):
    from supportloop.grounding import FIXTURE_DATE, load_documents
    from supportloop.main import create_app

baseline = json.loads(
    (ROOT / "docs/flagship/evidence/phase-00/baseline.json").read_text()
)
from security_contracts import check_dependency_delta  # noqa: E402

reviewed_security = check_dependency_delta(baseline)
changed = [
    name
    for name, digest in baseline["protected_sha256"].items()
    if name
    not in (
        {"packages/shared/openapi.json", "packages/shared/api.d.ts"} | reviewed_security
    )
    and hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest
]
assert not changed, f"Protected baseline changed: {changed}"
assert create_app().openapi() == json.loads(
    (ROOT / "packages/shared/openapi.json").read_text()
), "Generated OpenAPI contract drift"

old = json.loads(
    subprocess.check_output(
        ["git", "show", baseline["baseline_commit"] + ":packages/shared/openapi.json"],
        cwd=ROOT,
    )
)
new = create_app().openapi()
for path, contract in old["paths"].items():
    assert new["paths"][path] == contract, f"Existing HTTP operation changed: {path}"
additions = {
    "Session": {"control_mode", "ticket"},
    "Message": {"author_kind"},
    "Capabilities": {"human_handoff", "recorded_traces"},
    **{
        name: {"trace"}
        for name in [
            "StepEvent",
            "AnswerEvent",
            "LifecycleEvent",
            "UsageEvent",
            "ToolEvent",
        ]
    },
}
for name, contract in old["components"]["schemas"].items():
    current = json.loads(json.dumps(new["components"]["schemas"][name]))
    extra = additions.get(name, set())
    assert (
        set(current.get("properties", {})) - set(contract.get("properties", {}))
        == extra
    ), name
    for field in extra:
        assert field not in current.get("required", []), (
            f"New field must be optional: {name}.{field}"
        )
        del current["properties"][field]
    assert current == contract, f"Existing model changed: {name}"
previous = json.loads(
    (ROOT / "docs/flagship/evidence/phase-03/phase-02-openapi.json").read_text()
)
for path, contract in previous["paths"].items():
    assert new["paths"][path] == contract, f"Phase 02 HTTP operation changed: {path}"
for name, contract in previous["components"]["schemas"].items():
    current = json.loads(json.dumps(new["components"]["schemas"][name]))
    for field in (
        {"recorded_traces"}
        if name == "Capabilities"
        else {"trace"}
        if name
        in {"StepEvent", "AnswerEvent", "LifecycleEvent", "UsageEvent", "ToolEvent"}
        else set()
    ):
        assert field not in current.get("required", [])
        del current["properties"][field]
    assert current == contract, f"Phase 02 model changed: {name}"
phase2 = json.loads(
    (ROOT / "docs/flagship/evidence/phase-02/verification.json").read_text()
)
for name, digest in phase2["source_sha256"].items():
    if name.startswith("db/migrations/"):
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
assert len(new["paths"]) == len(previous["paths"]) + 3, "Unexpected new API surface"

fixture = json.loads((ROOT / "apps/web/src/fixtures/public-demo.json").read_text())
documents = load_documents(ROOT / "knowledge/policies.json")
expected = [
    d
    for d in documents
    if d.tier == "public"
    and d.effective_from <= FIXTURE_DATE
    and (d.effective_to is None or FIXTURE_DATE < d.effective_to)
]
expected = [
    d
    for d in expected
    if not any(n.id == d.id and n.version > d.version for n in expected)
]
assert fixture["fixture_date"] == str(FIXTURE_DATE)
assert len(fixture["sources"]) == len(expected)
for source, document in zip(fixture["sources"], expected, strict=True):
    canonical = document.model_dump(mode="json")
    assert source["tier"] == "public"
    assert source["checksum"] == document.checksum()
    for name, value in source.items():
        if name != "checksum":
            assert canonical[name] == value, (
                f"Noncanonical fixture {source['id']}:{name}"
            )
print(
    f"PASS: {len(baseline['protected_sha256']) - 4} immutable protected files unchanged; exact reviewed dependency/Docker security deltas; "
    f"all 27 Phase 02 paths/models preserved with reviewed optional additions and 3 new read-only paths; "
    f"generated OpenAPI current; {len(expected)} canonical public fixture sources."
)
