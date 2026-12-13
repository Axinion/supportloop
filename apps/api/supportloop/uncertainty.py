"""Offline shadow policy. Never authorizes tools or changes runtime routing."""

import math
import re

VERSION = "selective-shadow-v1"
REASONS = {
    "policy_conflict": "policy_conflict",
    "missing_evidence": "missing_evidence",
    "selective_review": "missing_evidence",
    "provider_failure": "repeated_failure",
}


def features(query, ranking, source_text):
    """Only query/candidate evidence; no expected labels or future outcomes."""
    terms = set(re.findall(r"[a-z]+", query.lower()))
    evidence = set(re.findall(r"[a-z]+", source_text.lower()))
    values = [float(r["score"]) for r in ranking[:2]]
    if any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError("Invalid retrieval score")
    return {
        "lexical_coverage": len(terms & evidence) / len(terms) if terms else 0.0,
        "relative_rank_gap": (values[0] - values[1]) / values[0]
        if len(values) == 2 and values[0] > 0
        else None,
        "query_terms": len(terms),
        "candidate_count": len(ranking),
    }


def decide_shadow(
    *,
    baseline,
    canonical,
    permitted,
    conflict,
    provider_failed,
    lexical_coverage,
    threshold,
    in_distribution=True,
):
    """Scores cannot waive access/citation vetoes. Output is advisory only."""
    if not permitted:
        return {"outcome": "abstain", "reason": "access_denied", "ticket_reason": None}
    if not canonical:
        return {
            "outcome": "abstain",
            "reason": "citation_invalid",
            "ticket_reason": None,
        }
    if conflict or provider_failed:
        reason = "provider_failure" if provider_failed else "policy_conflict"
        return {
            "outcome": "escalate",
            "reason": reason,
            "ticket_reason": REASONS[reason],
        }
    if baseline not in {"answer", "clarify", "escalate"}:
        return {
            "outcome": "abstain",
            "reason": "unavailable_policy",
            "ticket_reason": None,
        }
    if baseline == "escalate":
        return {
            "outcome": "escalate",
            "reason": "policy_conflict",
            "ticket_reason": "policy_conflict",
        }
    if baseline == "clarify":
        return {
            "outcome": "ask_clarification",
            "reason": "missing_evidence",
            "ticket_reason": "missing_evidence",
        }
    # Missing/OOD features retain baseline after hard vetoes, never invent a score.
    if not in_distribution or lexical_coverage is None:
        return {
            "outcome": "answer",
            "reason": "heuristic_fallback",
            "ticket_reason": None,
        }
    if not math.isfinite(lexical_coverage) or not 0 <= lexical_coverage <= 1:
        raise ValueError("Invalid coverage")
    if not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError("Invalid threshold")
    if lexical_coverage < threshold:
        return {
            "outcome": "escalate",
            "reason": "selective_review",
            "ticket_reason": "missing_evidence",
        }
    return {
        "outcome": "answer",
        "reason": "existing_gates_passed",
        "ticket_reason": None,
    }
