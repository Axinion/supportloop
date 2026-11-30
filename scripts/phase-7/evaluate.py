"""Frozen 50-case retrieval/release comparison, sharing live vectors across before/after."""

import argparse
import asyncio
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.database import make_pool  # noqa: E402
from supportloop.grounding import embed, search, decide, verify  # noqa: E402
from supportloop.provider import needs_policy  # noqa: E402


async def main():
    p = argparse.ArgumentParser()
    p.add_argument("--label", choices=("baseline", "final", "current"), required=True)
    p.add_argument("--output-directory", type=Path, default=ROOT / "docs/phase-7")
    args = p.parse_args()
    target = args.output_directory / f"evaluation-{args.label}.json"
    if target.exists():
        p.error(
            "Existing evidence is preserved. Use --label current --output-directory .local/phase7/new-check for a separate run."
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    path = ROOT / "docs/phase-7/cases.json"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    frozen = json.loads((ROOT / "docs/phase-7/case-freeze.json").read_text())
    if digest != frozen["sha256"]:
        raise ValueError("Frozen case file changed")
    rows = json.loads(path.read_text())
    cache = ROOT / ".local/phase7/embedding-cache.json"
    recorded = ROOT / "docs/phase-7/query-vectors.json"
    if args.label == "current" and recorded.exists():
        cache = recorded
    pool = make_pool()
    pool.open()
    try:
        calls = 0
        if cache.exists():
            saved = json.loads(cache.read_text())
            if saved["case_sha256"] != digest:
                raise ValueError("Cache belongs to another case set")
            vectors = saved["vectors"]
        else:
            if args.label == "final":
                raise ValueError("Run baseline before final")
            vectors = []
            for start in range(0, len(rows), 32):
                vectors += await embed(
                    pool,
                    [r["query"] for r in rows[start : start + 32]],
                    "RETRIEVAL_QUERY",
                )
                calls += 1
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps({"case_sha256": digest, "vectors": vectors}))
        results = []
        with pool.connection() as db:
            for row, vector in zip(rows, vectors, strict=True):
                # Scope: standalone public policy release, using the voice no-topic gate.
                # Account orchestration and typed general generation have separate integration checks.
                plan = (
                    decide(row["query"], search(db, row["query"], vector))
                    if needs_policy(row["query"])
                    else {"decision": "clarify", "citations": []}
                )
                ids = [c["id"] for c in plan["citations"]]
                expected = [row["expected_source"]] if row["expected_source"] else []
                results.append(
                    {
                        **row,
                        "actual_sources": ids,
                        "decision": plan["decision"],
                        "canonical_verification": verify(db, plan),
                        "passed": ids == expected and verify(db, plan),
                    }
                )
        groups = {}
        for key in ("split", "category"):
            groups[key] = {
                name: {
                    "passed": sum(r["passed"] for r in results if r[key] == name),
                    "total": count,
                }
                for name, count in Counter(r[key] for r in results).items()
            }
        output = {
            "label": args.label,
            "case_sha256": digest,
            "passed": sum(r["passed"] for r in results),
            "total": len(results),
            "groups": groups,
            "new_embedding_dispatches": calls,
            "scope": "Standalone public retrieval/release and unmatched-voice gate; not end-to-end task success or ASR accuracy. Same-author cases are not a blind independent benchmark. Canonical/access/effective/top-eight/evidence-score gates are unchanged.",
            "cases": results,
        }
        if target.exists():
            raise ValueError("Preserve existing evaluation artifact")
        target.write_text(json.dumps(output, indent=2) + "\n")
        print(json.dumps({k: v for k, v in output.items() if k != "cases"}))
    finally:
        pool.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(
            f"Evaluation failed ({type(exc).__name__}). No automatic provider retry."
        )
