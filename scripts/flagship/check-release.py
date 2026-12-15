"""Verify bounded public release/journey artifacts without any DB/provider access."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "fixture_release", ROOT / "scripts/flagship/fixture-release.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
payload = json.loads(module.CANDIDATE.read_text())
gate = module.gate(payload)
receipt = json.loads((ROOT / "apps/web/src/fixtures/release-v1.json").read_text())
for key in ("evaluation_id", "candidate_id", "candidate_sha256", "checks"):
    assert receipt[key] == gate[key], key
assert receipt["document"] == {
    **module.validate(payload).model_dump(mode="json"),
    "checksum": module.validate(payload).checksum(),
}
assert receipt["provider_requests"] == 0 and receipt["post_transaction_restored"]
assert receipt["prior_snapshot_sha256"] == receipt["restored_snapshot_sha256"]
assert receipt["real_human_review"] == "pending"
incidents = json.loads((ROOT / "apps/web/src/fixtures/incidents-v1.json").read_text())
notices = [
    {"id": a["id"], "feature": a["feature"], "from": a["hour"], "to": a["hour"] + 6}
    for m in ["rate", "fixed"]
    for a in incidents["methods"][m]["alerts"]
]
assert notices == json.loads(
    (ROOT / "apps/web/src/fixtures/notice-catalog.json").read_text()
)
journey = json.loads((ROOT / "apps/web/src/fixtures/journey-v1.json").read_text())
assert set(journey) == {
    "provenance",
    "trace_id",
    "ticket_id",
    "reason",
    "decision",
    "new_case",
    "linked_gap",
    "link_scope",
    "provider_calls",
    "actions",
}
assert (
    journey["linked_gap"] == payload["gap_id"]
    and journey["reason"] == "missing_evidence"
    and journey["decision"] == "clarify"
)
assert journey["provider_calls"] == journey["actions"] == 0
assert journey["new_case"]["id"] not in {
    c["id"]
    for c in json.loads((ROOT / "docs/flagship/evaluation/cases-v1.json").read_text())
}
assert journey["new_case"]["human_review"] == "pending"
print(
    "PASS: release candidate/evaluation hash, public document, incident catalog and unevaluated synthetic journey provenance match; no API/DB/model."
)
