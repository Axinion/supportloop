"""Provider-free exploratory shadow comparison; no operational write path."""

import json
import sys
from pathlib import Path
import hashlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.uncertainty import features, decide_shadow, VERSION  # noqa: E402


def evaluate(rows, threshold):
    decisions = [
        decide_shadow(
            baseline=r["baseline"],
            canonical=r["canonical"],
            permitted=True,
            conflict=r["baseline"] == "escalate",
            provider_failed=False,
            lexical_coverage=r["features"]["lexical_coverage"],
            threshold=threshold,
        )
        for r in rows
    ]
    answers = [
        r for r, d in zip(rows, decisions, strict=True) if d["outcome"] == "answer"
    ]
    errors = sum(not r["correct"] for r in answers)
    return {
        "n": len(rows),
        "answers": len(answers),
        "coverage": len(answers) / len(rows) if rows else None,
        "incorrect_answers": errors,
        "selective_risk": errors / len(answers) if answers else None,
        "escalations": sum(d["outcome"] == "escalate" for d in decisions),
        "clarifications": sum(d["outcome"] == "ask_clarification" for d in decisions),
        "decisions": decisions,
    }


def main():
    source = ROOT / "apps/web/src/fixtures/evaluation-v1.json"
    data = json.loads(source.read_text())
    corpus = json.loads((ROOT / "knowledge/policies.json").read_text())
    cases = {r["id"]: r for r in data["cases"]}
    rows = []
    for result in data["results"]:
        if result["method"] != "rrf":
            continue
        case = cases[result["case_id"]]
        # Evidence text is local only; emitted features contain no raw passage.
        evidence = " ".join(
            d["text"]
            for d in corpus
            if d["id"] in result["actual_sources"] and d["tier"] in case["tiers"]
        )
        rows.append(
            {
                "id": case["id"],
                "split": case["split"],
                "family": case["family"],
                "baseline": result["decision"],
                "canonical": result["canonical"],
                "features": features(case["query"], result["ranking"], evidence),
                "correct": result["passed"],
            }
        )
    grid = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1]
    calibration = [r for r in rows if r["split"] == "calibration"]
    candidates = [{"threshold": t, **evaluate(calibration, t)} for t in grid]
    # Predeclared exploratory objective: maximize coverage with observed risk <=10%,
    # at least three answers; failure to qualify is explicitly unavailable.
    eligible = [
        r for r in candidates if r["answers"] >= 3 and r["selective_risk"] <= 0.1
    ]
    chosen = (
        max(eligible, key=lambda r: (r["coverage"], -r["threshold"]))["threshold"]
        if eligible
        else None
    )
    comparisons = {}
    for split in ["development", "calibration", "test"]:
        subset = [r for r in rows if r["split"] == split]
        comparisons[split] = {
            "baseline": evaluate(subset, 0),
            "candidate": evaluate(subset, chosen) if chosen is not None else None,
            "curve": [
                {k: v for k, v in evaluate(subset, t).items() if k != "decisions"}
                | {"threshold": t}
                for t in grid
            ],
        }
    artifact = {
        "version": VERSION,
        "mode": "offline shadow only; no runtime activation",
        "target": "Exact decision/evidence correctness among existing RRF answer-eligible queries; not generated-answer correctness",
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "features": rows,
        "threshold": chosen,
        "selection": "Calibration only: highest coverage at <=10% observed error with >=3 answers; fixed grid; no threshold if none qualifies.",
        "calibration_candidates": candidates,
        "comparisons": comparisons,
        "brier": None,
        "ece": None,
        "calibration_plot": None,
        "probability_status": "No probabilistic model fitted: 48 dev cases, correlated families and pending human labels are insufficient for a release claim.",
        "test_status": "Previously inspected Phase 04 test reused descriptively; not a new untouched holdout. No tuning from these test results.",
        "release_enabled": False,
        "provider_requests": 0,
        "operational_ticket_writes": 0,
        "limitations": [
            "Features derive from lexical-control artifacts, not Gemini embeddings.",
            "No independent label review.",
            "Reasons map to existing ticket categories but create no ticket or operational trace.",
            "Brier/ECE require probability forecasts; unavailable rather than fabricated.",
        ],
    }
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    assert not target.exists(), "Preserve prior evidence"
    target.write_text(json.dumps(artifact, sort_keys=True, indent=2) + "\n")
    print(
        json.dumps(
            {
                "threshold": chosen,
                "test": comparisons["test"]["candidate"],
                "release_enabled": False,
            }
        )
    )


if __name__ == "__main__":
    main()
