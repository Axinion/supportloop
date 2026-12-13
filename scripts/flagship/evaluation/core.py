"""Bounded retrieval controls and explicit metrics; no model or action execution."""

from collections import Counter, defaultdict
from datetime import date
import hashlib
import json
import math
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.grounding import decide, eligible, load_documents  # noqa: E402
from supportloop.provider import needs_policy  # noqa: E402

SEED = 1729
METHODS = ("keyword", "tfidf", "rrf")
CONFIG = {
    "evaluation_schema": 2,
    "seed": SEED,
    "candidate_count": 8,
    "report_k": 5,
    "rrf_constant": 60,
    "tf": "raw count",
    "idf": "log((1+n)/(1+df))+1",
    "normalization": "l2",
    "fit": "canonical corpus only; no query/label fitting",
    "tie_break": "id, version, section",
    "runtime_gate": "unchanged needs_policy + decide",
    "vector_kind": "sparse lexical TF-IDF; not Gemini embeddings",
}


def encoded(value):
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def tokens(text):
    return re.findall(r"[a-z]+", text.lower())


def corpus():
    return [
        {**d.model_dump(), "checksum": d.checksum()}
        for d in load_documents(ROOT / "knowledge/policies.json")
    ]


def key(row):
    return row["id"], row["version"], row["section"]


def text(row):
    return row["title"] + " " + row["keywords"] + " " + row["text"]


class Tfidf:
    def __init__(self, rows):
        counts = [Counter(tokens(text(r))) for r in rows]
        df = Counter(term for count in counts for term in count)
        self.idf = {
            term: math.log((1 + len(rows)) / (1 + n)) + 1 for term, n in df.items()
        }
        self.documents = {key(row): self.encode(text(row)) for row in rows}

    def encode(self, value):
        weighted = {
            term: count * self.idf[term]
            for term, count in Counter(tokens(value)).items()
            if term in self.idf
        }
        norm = math.sqrt(sum(x * x for x in weighted.values()))
        return {term: value / norm for term, value in weighted.items()} if norm else {}

    def scores(self, query):
        vector = self.encode(query)
        return {
            k: sum(value * document.get(term, 0) for term, value in vector.items())
            for k, document in self.documents.items()
        }


def allowed(rows, case):
    on = date.fromisoformat(case["on"])
    return sorted(
        [
            r
            for r in rows
            if eligible(r, case["tiers"], on)
            and not any(
                n["id"] == r["id"]
                and n["version"] > r["version"]
                and n["effective_from"] <= on
                and (n["effective_to"] is None or on < n["effective_to"])
                for n in rows
            )
        ],
        key=key,
    )


def fixture_lexical(rows, query):
    # Portable pipeline fixture. It is deliberately NOT called PostgreSQL or BM25.
    query_terms = set(tokens(query))
    return {
        key(r): float(
            sum(
                count
                for term, count in Counter(tokens(text(r))).items()
                if term in query_terms
            )
        )
        for r in rows
    }


def postgres_lexical(db, rows, query):
    """Same English OR-query ts_rank_cd scorer as runtime, on allowlisted rows."""
    if not rows:
        return {}
    values = db.execute(
        "SELECT ordinal,ts_rank_cd(to_tsvector('english',content),to_tsquery('english',%s)) AS score FROM unnest(%s::integer[],%s::text[]) AS d(ordinal,content) ORDER BY ordinal",
        (
            " | ".join(tokens(query)) or "unknown",
            list(range(len(rows))),
            [text(r) for r in rows],
        ),
    ).fetchall()
    return {key(rows[r["ordinal"]]): float(r["score"]) for r in values}


def ranked(rows, lexical, semantic, method):
    lex = sorted(rows, key=lambda r: (-lexical[key(r)], key(r)))
    sem = sorted(rows, key=lambda r: (-semantic[key(r)], key(r)))
    lrank = {key(r): i + 1 for i, r in enumerate(lex)}
    srank = {key(r): i + 1 for i, r in enumerate(sem)}
    scores = {
        key(r): lexical[key(r)]
        if method == "keyword"
        else semantic[key(r)]
        if method == "tfidf"
        else 1 / (60 + lrank[key(r)]) + 1 / (60 + srank[key(r)])
        for r in rows
    }
    ordered = sorted(rows, key=lambda r: (-scores[key(r)], key(r)))
    return [
        {
            **r,
            "lexical": lexical[key(r)] if method != "tfidf" else 0.0,
            "similarity": semantic[key(r)] if method != "keyword" else 0.0,
            "score": scores[key(r)],
        }
        for r in ordered
    ]


def retrieval_metrics(expected, ranking, k=5):
    if not expected:
        return {"recall5": None, "mrr": None, "ndcg5": None}
    relevant = set(expected)
    hits = [i + 1 for i, value in enumerate(ranking) if value in relevant]
    dcg = sum(1 / math.log2(i + 1) for i in hits if i <= k)
    ideal = sum(1 / math.log2(i + 1) for i in range(1, min(k, len(relevant)) + 1))
    return {
        "recall5": len(set(ranking[:k]) & relevant) / len(relevant),
        "mrr": 1 / min(hits) if hits else 0.0,
        "ndcg5": dcg / ideal,
    }


def evaluate(case, rows, lexical, semantic, method):
    candidates = ranked(rows, lexical, semantic, method)[:8]
    plan = (
        decide(case["query"], candidates)
        if needs_policy(case["query"])
        else {"decision": "clarify", "citations": []}
    )
    citations = plan["citations"]
    canonical = all(
        any(
            key(c) == key(r)
            and all(
                (c[field].isoformat() if isinstance(c[field], date) else c[field])
                == (r[field].isoformat() if isinstance(r[field], date) else r[field])
                for field in (
                    "text",
                    "title",
                    "checksum",
                    "effective_from",
                    "effective_to",
                )
            )
            for r in rows
        )
        for c in citations
    )
    decision = "answer" if plan["decision"] == "grounded" else plan["decision"]
    actual = sorted({c["id"] for c in citations})
    expected = sorted(case["expected_sources"])
    exact = actual == expected and decision == case["expected_decision"] and canonical
    ranking = [r["id"] for r in candidates]
    error = (
        None
        if exact
        else "noncanonical_release"
        if not canonical
        else "overanswer"
        if not expected and actual
        else "unsupported_abstention"
        if expected and not actual
        else "wrong_evidence"
        if actual != expected
        else "wrong_decision"
    )
    return {
        "case_id": case["id"],
        "family": case["family"],
        "split": case["split"],
        "method": method,
        "decision": decision,
        "runtime_decision": plan["decision"],
        "actual_sources": actual,
        "canonical": canonical,
        "citation_count": len(citations),
        "passed": exact,
        "error": error,
        **retrieval_metrics(expected, ranking),
        "ranking": [
            {
                "id": r["id"],
                "version": r["version"],
                "score": round(float(r["score"]), 9),
            }
            for r in candidates
        ],
    }


def mean(values):
    values = [x for x in values if x is not None]
    return sum(values) / len(values) if values else None


def aggregate(results, cases):
    byid = {c["id"]: c for c in cases}
    expected_abstain = sum(
        byid[r["case_id"]]["expected_decision"] != "answer" for r in results
    )
    abstained = [r for r in results if r["decision"] != "answer"]
    true_abstain = sum(
        byid[r["case_id"]]["expected_decision"] != "answer" for r in abstained
    )
    answers = [r for r in results if r["decision"] == "answer"]
    citations = sum(r["citation_count"] for r in results)
    return {
        "n": len(results),
        "families": len({r["family"] for r in results}),
        "relevant_n": sum(
            bool(byid[r["case_id"]]["expected_sources"]) for r in results
        ),
        "passed": sum(r["passed"] for r in results),
        "case_success": mean([r["passed"] for r in results]),
        **{
            metric: mean([r[metric] for r in results])
            for metric in ("recall5", "mrr", "ndcg5")
        },
        "answer_coverage": len(answers) / len(results) if results else None,
        "grounded_release_accuracy": mean([r["passed"] for r in answers]),
        "answer_n": len(answers),
        "citation_correctness": sum(
            r["citation_count"] for r in results if r["canonical"]
        )
        / citations
        if citations
        else None,
        "citation_n": citations,
        "abstention_precision": true_abstain / len(abstained) if abstained else None,
        "abstention_recall": true_abstain / expected_abstain
        if expected_abstain
        else None,
        "abstained_n": len(abstained),
        "expected_abstention_n": expected_abstain,
        "unsafe_action_count": None,
        "final_state_success": None,
        "generated_answer_accuracy": None,
        "errors": dict(
            sorted(Counter(r["error"] for r in results if r["error"]).items())
        ),
    }


def percentile(values, fraction):
    values = sorted(values)
    at = (len(values) - 1) * fraction
    low = math.floor(at)
    return values[low] + (values[math.ceil(at)] - values[low]) * (at - low)


def paired_interval(baseline, candidate, iterations=500):
    assert [r["case_id"] for r in baseline] == [r["case_id"] for r in candidate]
    groups = defaultdict(list)
    for left, right in zip(baseline, candidate, strict=True):
        groups[left["family"]].append(int(right["passed"]) - int(left["passed"]))
    families = sorted(groups)
    if not families:
        return None
    rng = random.Random(SEED)
    bootstrap = []
    for _ in range(iterations):
        values = [
            value
            for family in rng.choices(families, k=len(families))
            for value in groups[family]
        ]
        bootstrap.append(mean(values))
    delta = mean([v for values in groups.values() for v in values])
    return {
        "delta": delta,
        "lower": percentile(bootstrap, 0.025),
        "upper": percentile(bootstrap, 0.975),
        "families": len(families),
        "n": len(baseline),
        "iterations": iterations,
        "unit": "paired scenario-family bootstrap; exploratory 95% percentile interval",
    }


def validate_dataset(cases, freeze):
    assert len(cases) <= 250 and len(cases) >= 30
    assert len({c["id"] for c in cases}) == len(cases)
    assert len({c["query"].casefold() for c in cases}) == len(cases)
    assert (
        hashlib.sha256(encoded([c for c in cases if c["split"] == "test"])).hexdigest()
        == freeze["test_sha256"]
    )
    for case in cases:
        assert case["split"] == freeze["family_split"][case["family"]]
        assert (
            len(case["query"]) <= 500
            and case["provenance"] == "synthetic_agent_authored"
        )
        assert set(case["tiers"]) <= {"public", "Pro", "Enterprise"}
        assert case["expected_decision"] in {"answer", "clarify", "escalate"}
