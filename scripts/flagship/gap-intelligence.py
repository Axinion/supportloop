"""Small synthetic gap benchmark. No operational data, model or knowledge writes."""

from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]


def tokens(text):
    return set(re.findall(r"[a-z]+", text.lower()))


def vectors(texts):
    counts = [Counter(re.findall(r"[a-z]+", s.lower())) for s in texts]
    df = Counter(t for c in counts for t in c)
    result = []
    for c in counts:
        v = {
            t: n * (math.log((1 + len(texts)) / (1 + df[t])) + 1) for t, n in c.items()
        }
        norm = math.sqrt(sum(x * x for x in v.values()))
        result.append({t: x / norm for t, x in v.items()} if norm else {})
    return result


def cosine(a, b):
    return sum(x * b.get(t, 0) for t, x in a.items())


def analyze(records, complete=False):
    assert len(records) <= 200
    unique = []
    duplicates = 0
    for r in sorted(records, key=lambda r: r["id"]):
        assert set(r) == {
            "id",
            "summary",
            "reason",
            "day",
            "severity",
            "evidence_quality",
            "synthetic",
            "label_family",
            "label_gap",
        }
        assert r["synthetic"] is True and len(r["summary"]) <= 500
        if any(
            len(tokens(r["summary"]) & tokens(n["summary"]))
            / max(1, len(tokens(r["summary"]) | tokens(n["summary"])))
            >= 0.9
            for n in unique
        ):
            duplicates += 1
        else:
            unique.append(r)
    # Labels are never consulted by the decision or clustering path.
    rows = [r for r in unique if r["reason"] == "missing_evidence"]
    vec = vectors([r["summary"] for r in rows])
    groups = []
    for i in range(len(rows)):
        matches = [
            g
            for g in groups
            if (min if complete else max)(cosine(vec[i], vec[j]) for j in g) >= 0.22
        ]
        if matches:
            matches[0].append(i)
        else:
            groups.append([i])
    policies = json.loads(
        (ROOT / "apps/web/src/fixtures/public-demo.json").read_text()
    )["sources"]
    clusters = []
    for group in groups:
        members = [rows[i] for i in group]
        query = " ".join(r["summary"] for r in members)
        combined = vectors([query] + [p["text"] for p in policies])
        nearest = sorted(
            [
                {
                    "id": p["id"],
                    "version": p["version"],
                    "similarity": round(cosine(combined[0], v), 4),
                }
                for p, v in zip(policies, combined[1:], strict=True)
            ],
            key=lambda x: (-x["similarity"], x["id"]),
        )[:3]
        cid = (
            "gap-"
            + hashlib.sha256(
                "|".join(sorted(r["id"] for r in members)).encode()
            ).hexdigest()[:12]
        )
        # Ranking formula is explicit and uses the fixed synthetic clock/window.
        rank = (
            len(members)
            * sum(
                r["severity"]
                * r["evidence_quality"]
                * 0.8
                ** max(0, (date(2026, 11, 28) - date.fromisoformat(r["day"])).days)
                for r in members
            )
            / len(members)
        )
        clusters.append(
            {
                "id": cid,
                "members": [r["id"] for r in members],
                "count": len(members),
                "queries": [r["summary"] for r in members],
                "reason": "missing_evidence",
                "window": "2026-11-21 through 2026-11-28 (synthetic)",
                "rank": round(rank, 3),
                "nearest_sources": nearest,
                "suggested_action": "Review whether documentation is missing or retrieval failed; draft only after review.",
                "singleton": len(members) == 1,
            }
        )
    predicted = {r["id"] for r in rows}
    truth = {r["id"] for r in unique if r["label_gap"]}
    pairs = [(a, b) for i, a in enumerate(rows) for b in rows[i + 1 :]]
    membership = {rows[i]["id"]: g for g, group in enumerate(groups) for i in group}
    tp = sum(
        membership[a["id"]] == membership[b["id"]]
        and a["label_family"] == b["label_family"]
        for a, b in pairs
    )
    pp = sum(membership[a["id"]] == membership[b["id"]] for a, b in pairs)
    positive = sum(a["label_family"] == b["label_family"] for a, b in pairs)
    return {
        "clusters": sorted(clusters, key=lambda c: (-c["rank"], c["id"])),
        "raw_n": len(records),
        "unique_n": len(unique),
        "deduplicated": duplicates,
        "metrics": {
            "gap_predicted_n": len(predicted),
            "gap_truth_n": len(truth),
            "gap_true_positive_n": len(predicted & truth),
            "pair_predicted_n": pp,
            "pair_truth_n": positive,
            "pair_true_positive_n": tp,
            "gap_precision": len(predicted & truth) / len(predicted)
            if predicted
            else None,
            "gap_recall": len(predicted & truth) / len(truth) if truth else None,
            "pairwise_precision": tp / pp if pp else None,
            "pairwise_recall": tp / positive if positive else None,
            "singleton_rate": sum(c["singleton"] for c in clusters) / len(clusters)
            if clusters
            else None,
            "false_positive_ids": sorted(predicted - truth),
            "pair_domain": "unique missing-evidence records only; pair precision/recall use same-family labels",
            "human_review": "pending; synthetic same-agent labels",
        },
    }


def main():
    path = ROOT / "docs/flagship/gaps/records-v1.json"
    records = json.loads(path.read_text())
    data = {
        "version": 1,
        "provenance": "synthetic sanitized summaries; no private sessions/notes/tokens; author labels, not independent research",
        "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "parameters": {
            "cosine_cutoff": 0.22,
            "dedup_jaccard": 0.9,
            "max_records": 200,
            "clock": "2026-11-28",
            "rank": "sum(severity × evidence_quality × 0.8^age_days); synthetic clock, unique summaries only",
        },
        "baseline": analyze(records),
        "candidate": analyze(records, True),
        "embedding_comparison": "Real semantic embeddings unavailable; complete-link vs single-link lexical TF-IDF controls only.",
        "operational_writes": 0,
        "provider_calls": 0,
        "review_status": "Human review pending; UI actions are local simulated review, never publication.",
    }
    p = Path(sys.argv[1])
    assert not p.exists()
    p.parent.mkdir(exist_ok=True, parents=True)
    p.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    print(json.dumps({m: data[m]["metrics"] for m in ["baseline", "candidate"]}))


if __name__ == "__main__":
    main()
