"""Derive bounded public summaries from a frozen experiment; never rescore."""

import argparse
import csv
from io import StringIO
import json
from pathlib import Path

from core import encoded, sha
from supportloop.grounding import CORPUS_VERSION


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    artifact = json.loads(args.run.read_text())
    assert len(artifact["cases"]) <= 250 and len(artifact["results"]) <= 750
    assert artifact["provider_requests"] == 0 and not artifact["generated_answers"]
    args.output.mkdir(parents=True, exist_ok=True)
    for name in ("aggregate.json", "aggregate.csv", "manifest.json"):
        assert not (args.output / name).exists(), "Preserve prior published evidence"
    aggregate = {
        "experiment_id": artifact["id"],
        "provenance": artifact["provenance"],
        "summaries": artifact["summaries"],
        "comparisons": artifact["comparisons"],
    }
    (args.output / "aggregate.json").write_bytes(encoded(aggregate) + b"\n")
    rows = [
        {
            "method": method,
            "split": split,
            **{k: v for k, v in metrics.items() if k != "errors"},
        }
        for method, groups in artifact["summaries"].items()
        for split, metrics in groups.items()
    ]
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    (args.output / "aggregate.csv").write_text(buffer.getvalue())
    manifest = {
        "schema_version": 1,
        "experiment_id": artifact["id"],
        "date": "2026-12-12",
        "timezone": "America/Chicago",
        "source_artifact_sha256": sha(args.run),
        "corpus_version": CORPUS_VERSION,
        "dataset_version": "loopdesk-controls-v1",
        "evaluator_schema": artifact["protocol"]["config"]["evaluation_schema"],
        "baseline_commit": artifact["baseline_commit"],
        "source_state": artifact["source_state"],
        "protocol": artifact["protocol"],
        "provider_mode": "none; lexical retrieval controls only",
        "human_review": artifact["human_review"],
        "files_sha256": {
            name: sha(args.output / name)
            for name in ("aggregate.json", "aggregate.csv")
        },
        "excluded": "Generated model answers, operational account actions, private text and live Gemini embeddings are not measured.",
    }
    (args.output / "manifest.json").write_bytes(encoded(manifest) + b"\n")
    print(
        "Published deterministic aggregate JSON/CSV and versioned provenance manifest; no scoring or provider execution."
    )


if __name__ == "__main__":
    main()
