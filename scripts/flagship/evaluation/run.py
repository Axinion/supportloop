"""Sequential, provider-free evaluation. See --help and the dataset card."""

import argparse
import csv
from io import StringIO
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.parse import urlparse

from core import (
    CONFIG,
    METHODS,
    ROOT,
    Tfidf,
    aggregate,
    allowed,
    corpus,
    encoded,
    evaluate,
    fixture_lexical,
    paired_interval,
    postgres_lexical,
    sha,
    validate_dataset,
)

DATA = ROOT / "docs/flagship/evaluation"


def load_inputs():
    cases = json.loads((DATA / "cases-v1.json").read_text())
    freeze = json.loads((DATA / "freeze-v1.json").read_text())
    assert sha(DATA / "cases-v1.json") == freeze["dataset_sha256"], (
        "Frozen dataset changed"
    )
    assert sha(ROOT / "knowledge/policies.json") == freeze["corpus_sha256"], (
        "Corpus changed"
    )
    validate_dataset(cases, freeze)
    return cases, freeze


def protocol(backend):
    return {
        "schema_version": 1,
        "config": CONFIG,
        "backend": backend,
        "scorer": "PostgreSQL English OR ts_rank_cd"
        if backend == "postgres"
        else "raw token-overlap fixture; not PostgreSQL/BM25",
        "dataset_sha256": sha(DATA / "cases-v1.json"),
        "corpus_sha256": sha(ROOT / "knowledge/policies.json"),
        "core_sha256": sha(Path(__file__).with_name("core.py")),
        "runner_sha256": sha(__file__),
        "policy_sha256": sha(ROOT / "apps/api/supportloop/grounding.py"),
        "topic_gate_sha256": sha(ROOT / "apps/api/supportloop/provider.py"),
    }


def csv_safe(value):
    value = str(value)
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("freeze", "run"))
    parser.add_argument("--backend", choices=("fixture", "postgres"), default="fixture")
    parser.add_argument(
        "--stage",
        choices=("development", "calibration", "final"),
        default="development",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cases, frozen = load_inputs()
    locked = protocol(args.backend)
    args.output.mkdir(parents=True, exist_ok=True)
    protocol_path = args.output / "protocol.json"
    if args.command == "freeze":
        assert not protocol_path.exists(), "Never overwrite a frozen protocol"
        protocol_path.write_bytes(encoded(locked) + b"\n")
        print("Protocol frozen before development/calibration/test scoring.")
        return
    assert json.loads(protocol_path.read_text()) == locked, (
        "Source/config changed since protocol freeze; preserve evidence and version a new protocol"
    )
    if args.stage == "final":
        for stage in ("development", "calibration"):
            assert (args.output / f"{stage}.json").exists(), (
                "Evaluate development/calibration before final test"
            )
        selected = cases
    else:
        selected = [c for c in cases if c["split"] == args.stage]
    target = args.output / f"{args.stage}.json"
    assert not target.exists(), (
        "Preserve prior results; reproduce in a fresh directory with identical protocol"
    )
    rows = corpus()
    encoder = Tfidf(rows)
    results = []
    timing = []
    connection = None
    backend_version = "portable token-count fixture v1"
    try:
        if args.backend == "postgres":
            import psycopg
            from psycopg.rows import dict_row

            parsed = urlparse(os.environ.get("DATABASE_URL", ""))
            assert (parsed.hostname, parsed.port, parsed.path) == (
                "127.0.0.1",
                55432,
                "/supportloop_test",
            ), "Only disposable loopback DB permitted"
            connection = psycopg.connect(
                os.environ["DATABASE_URL"],
                sslmode="verify-full",
                sslrootcert=os.environ["PGSSLROOTCERT"],
                row_factory=dict_row,
                autocommit=True,
            )
            connection.execute(
                "BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
            )
            connection.execute("SET LOCAL statement_timeout='3s'")
            backend_version = connection.execute("SHOW server_version").fetchone()[
                "server_version"
            ]
            actual = {
                (r["id"], r["version"], r["section"]): r["checksum"]
                for r in connection.execute(
                    "SELECT id,version,section,checksum FROM supportloop.knowledge_chunks"
                ).fetchall()
            }
            assert actual == {
                (r["id"], r["version"], r["section"]): r["checksum"] for r in rows
            }, "Local canonical corpus mismatch"
        for case in selected:
            eligible_rows = allowed(rows, case)
            start = time.perf_counter_ns()
            lexical = (
                postgres_lexical(connection, eligible_rows, case["query"])
                if connection
                else fixture_lexical(eligible_rows, case["query"])
            )
            lexical_ms = (time.perf_counter_ns() - start) / 1e6
            start = time.perf_counter_ns()
            semantic = encoder.scores(case["query"])
            vector_ms = (time.perf_counter_ns() - start) / 1e6
            for method in METHODS:
                start = time.perf_counter_ns()
                results.append(evaluate(case, eligible_rows, lexical, semantic, method))
                timing.append(
                    {
                        "case_id": case["id"],
                        "method": method,
                        "retrieval_and_gate_ms": (time.perf_counter_ns() - start) / 1e6
                        + (lexical_ms if method != "tfidf" else 0)
                        + (vector_ms if method != "keyword" else 0),
                    }
                )
    finally:
        if connection:
            connection.rollback()
            connection.close()
    summaries = {
        method: {
            split: aggregate(
                [
                    r
                    for r in results
                    if r["method"] == method and (split == "all" or r["split"] == split)
                ],
                cases,
            )
            for split in ("all", "development", "calibration", "test")
        }
        for method in METHODS
    }
    comparisons = {
        method: {
            split: paired_interval(
                [
                    r
                    for r in results
                    if r["method"] == "keyword" and r["split"] == split
                ],
                [r for r in results if r["method"] == method and r["split"] == split],
            )
            for split in ("development", "calibration", "test")
        }
        for method in ("tfidf", "rrf")
    }
    artifact = {
        "schema_version": 1,
        "id": f"sl04-v1-{args.backend}-{args.stage}-{locked['core_sha256'][:8]}",
        "protocol": locked,
        "backend_version": backend_version,
        "python_runtime": sys.version.split()[0],
        "baseline_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "source_state": "local uncommitted flagship changes; source hashes in protocol",
        "provenance": "measured local retrieval controls; synthetic agent-authored queries and labels; no independent human review or model-quality claim",
        "human_review": frozen["human_review"],
        "provider_requests": 0,
        "provider_tokens": None,
        "generated_answers": False,
        "cases": selected,
        "results": results,
        "summaries": summaries,
        "comparisons": comparisons,
        "limitations": [
            "TF-IDF is lexical, not real Gemini document embeddings; production semantic hybrid is unmeasured.",
            "96 small same-agent cases; held-out families are internal workflow holdout, not independent evaluation.",
            "Existing runtime policy/topic gates were developed previously on related policies; not a blind agent benchmark.",
            "Retrieval/release only: no account mutation, task final-state, generated answer or acoustic score.",
            "Human review pack is pending owner review; no reviewer or agreement is fabricated.",
        ],
    }
    target.write_bytes(encoded(artifact) + b"\n")
    (args.output / f"{args.stage}.jsonl").write_bytes(
        b"".join(encoded(row) + b"\n" for row in results)
    )
    buffer = StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "case_id",
            "family",
            "split",
            "method",
            "decision",
            "sources",
            "passed",
            "error",
        ]
    )
    for r in results:
        writer.writerow(
            [
                csv_safe(r[k])
                for k in ("case_id", "family", "split", "method", "decision")
            ]
            + [";".join(r["actual_sources"]), r["passed"], r["error"] or ""]
        )
    (args.output / f"{args.stage}.csv").write_text(buffer.getvalue())
    (args.output / f"{args.stage}-timings.json").write_text(
        json.dumps(
            {
                "scope": "local retrieval/gate; cache/fit/startup excluded; one sample per case/method, shared scores charged to each eligible method; not E2E provider latency",
                "measurements": timing,
            },
            indent=2,
        )
        + "\n"
    )
    print(
        json.dumps(
            {
                "stage": args.stage,
                "cases": len(selected),
                "results": len(results),
                "core_sha256": sha(target),
                "success": {m: summaries[m]["all"]["passed"] for m in METHODS},
            }
        )
    )


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(130))
    main()
