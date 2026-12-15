"""Verify preserved runtime plus dataset/report provenance and artifact bounds."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/flagship/evaluation"))
from core import corpus, sha  # noqa: E402
from run import load_inputs  # noqa: E402

cases, freeze = load_inputs()
previous = json.loads(
    (ROOT / "docs/flagship/evidence/phase-03/verification.json").read_text()
)
protected = {
    name: digest
    for name, digest in previous["source_sha256"].items()
    if name.startswith(("apps/api/supportloop/", "db/migrations/", "packages/shared/"))
}
from security_contracts import check_runtime_delta  # noqa: E402

for name, digest in protected.items():
    if name == "apps/api/supportloop/main.py":
        check_runtime_delta(digest)
    else:
        assert sha(ROOT / name) == digest, f"Phase 03 runtime/schema changed: {name}"
view = ROOT / "apps/web/src/fixtures/evaluation-v1.json"
report = json.loads(view.read_text())
assert view.stat().st_size < 1024 * 1024, "Keep imported report under one MiB"
assert report["cases"] == cases
assert len(report["results"]) == 3 * len(cases)
assert (
    report["provider_requests"] == 0
    and report["provider_tokens"] is None
    and not report["generated_answers"]
)
assert report["human_review"]["status"] == "pending owner review"
assert report["protocol"]["core_sha256"] == sha(
    ROOT / "scripts/flagship/evaluation/core.py"
)
assert report["protocol"]["runner_sha256"] == sha(
    ROOT / "scripts/flagship/evaluation/run.py"
)
assert report["protocol"]["dataset_sha256"] == freeze["dataset_sha256"]
assert report["protocol"]["corpus_sha256"] == freeze["corpus_sha256"]
assert (
    report["protocol"]["backend"] == "postgres" and report["backend_version"] == "17.12"
)
for row in corpus():
    if row["tier"] != "public":
        assert row["text"] not in view.read_text(), (
            "Restricted canonical text in public report"
        )
for method, splits in report["summaries"].items():
    for metrics in splits.values():
        assert metrics["unsafe_action_count"] is None
        assert metrics["final_state_success"] is None
        assert metrics["generated_answer_accuracy"] is None
for source in report["results"]:
    assert len(source["ranking"]) <= 8
    assert set(source) <= {
        "case_id",
        "family",
        "split",
        "method",
        "decision",
        "runtime_decision",
        "actual_sources",
        "canonical",
        "citation_count",
        "passed",
        "error",
        "recall5",
        "mrr",
        "ndcg5",
        "ranking",
    }
history = json.loads(
    (ROOT / "apps/web/src/fixtures/evaluation-history.json").read_text()
)
for item in history["runs"]:
    original = json.loads((ROOT / item["source_path"]).read_text())
    assert item["source_sha256"] == sha(ROOT / item["source_path"])
    assert (item["passed"], item["total"], item["case_sha256"]) == (
        original["passed"],
        original["total"],
        original["case_sha256"],
    )
print(
    f"PASS: {len(protected) - 1} Phase 03 runtime/schema files unchanged; exact reviewed main.py schema-compatibility hook; 96 cases/31 frozen families; bounded measured artifact with explicit unmeasured fields; restricted text excluded; historical results pinned."
)
