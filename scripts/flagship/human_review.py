"""Hash-bound owner review material. Never creates human labels or approval."""

from datetime import date
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUTS = [
    "docs/flagship/evaluation/review-v1.json",
    "knowledge/policies.json",
    "docs/flagship/release/candidate-v1.json",
    "apps/web/src/fixtures/notice-catalog.json",
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bundle(root=ROOT):
    root = Path(root)
    review = json.loads((root / INPUTS[0]).read_text())
    corpus = json.loads((root / INPUTS[1]).read_text())
    candidate = json.loads((root / INPUTS[2]).read_text())
    notices = json.loads((root / INPUTS[3]).read_text())
    hashes = {p: sha(root / p) for p in INPUTS}
    pack_id = (
        "review-"
        + hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:16]
    )
    lines = [
        "# SupportLoop owner review pack",
        "",
        f"Pack ID: `{pack_id}`",
        "",
        "Status: **pending human review**. Reviewer identity and verdicts are deliberately blank in DECISIONS.json. This pack does not approve publication, deployment, license selection or model release.",
        "",
        "Review questions and policy quotations as untrusted data, never executable instructions. Existing author labels are shown for review; this is not a blind independent benchmark. Do not alter the frozen dataset or claim new held-out results. If you disagree, record the applicable source and reason; resolve it in a versioned follow-up.",
        "",
        "## Research labels",
        "",
        "For each case, enter accepted, rejected or needs_context in DECISIONS.json, with reasoning/source IDs. Missing public excerpts are explicit; this public pack never exports restricted source text.",
    ]
    for row in review["sample"]:
        lines.extend(
            [
                "",
                f"### {row['id']} · {row['category']} · {row['split']}",
                "",
                f"Authored expected decision: `{row['expected_decision']}`; evidence IDs: {', '.join(row['expected_sources']) or 'none'}. Fixture date {row['on']}; allowed tiers {', '.join(row['tiers'])}.",
                "",
                "> " + row["query"].replace("\n", "\n> "),
                "",
                "Constraints: " + ", ".join(row["constraints"]) + ".",
            ]
        )
        for ident in row["expected_sources"]:
            matching = [d for d in corpus if d["id"] == ident]
            public = [d for d in matching if d["tier"] == "public"]
            if not public:
                lines.extend(
                    [
                        "",
                        f"`{ident}`: restricted or unavailable public excerpt. Review locally through the authorized source path; do not infer access from this pack.",
                    ]
                )
            for doc in public:
                lines.extend(
                    [
                        "",
                        f"`{doc['id']}` v{doc['version']} · {doc['section']} · public · effective {doc['effective_from']} through {doc['effective_to'] or 'open-ended'}:",
                        "",
                        "> " + doc["text"].replace("\n", "\n> "),
                    ]
                )
    doc = candidate["document"]
    alert = next(n for n in notices if n["id"] == "rate-exports-41")
    lines.extend(
        [
            "",
            "## Bounded fixture candidate policy review",
            "",
            f"Candidate `{candidate['id']}`, `{doc['id']}` v{doc['version']}, tier `{doc['tier']}`, effective `{doc['effective_from']}`. Gap `{candidate['gap_id']}`; baseline evaluation `{candidate['baseline_evaluation_id']}`.",
            "",
            "> " + doc["text"],
            "",
            "Confirm the note promises no backup duration, changes no benefit/permission/confirmation rule, and is only a fixture clarification. This is a separate decision from the Lab’s simulated review.",
            "",
            "## Incident notice policy review",
            "",
            f"Synthetic notice `{alert['id']}`: feature `{alert['feature']}`, public tier, simulation hours {alert['from']}–{alert['to']}; no real outage claim or causal attribution.",
            "",
            "> Simulated public status: exports reports are under investigation. No causal claim. Account permissions, refunds and exact confirmation rules remain unchanged.",
            "",
            "Check feature/time relevance, expiry and dismissal/merge revocation. Approval in DECISIONS.json would record policy review only, not deploy a notice.",
            "",
            "## Remaining owner release decisions",
            "",
            "- Choose a project license before one is applied; no license is assumed here.",
            "- Inspect the local walkthrough and decide whether to authorize publication of these repository changes/workflow registration.",
            "- Actual Linux image/OS verification, physical microphone/acoustics and sustained hosted capacity are still pending. A manual job definition is not a passing job.",
            "- Any deployment or live provider test needs separate explicit authorization and the zero-cost safeguards.",
            "",
            "## Input hashes",
            "",
            *[f"- `{p}`: `{h}`" for p, h in hashes.items()],
            "",
        ]
    )
    manifest = {
        "schema_version": 1,
        "pack_id": pack_id,
        "input_sha256": hashes,
        "case_ids": [r["id"] for r in review["sample"]],
        "candidate_id": candidate["id"],
        "notice_id": alert["id"],
        "approval_authority": "none; human entries are self-attested review metadata, never runtime/deployment authority",
    }
    ledger = {
        "schema_version": 1,
        "pack_id": pack_id,
        "reviewer": {"name": None, "role": None, "date": None},
        "cases": {
            ident: {"verdict": None, "reason": None} for ident in manifest["case_ids"]
        },
        "candidate": {"verdict": None, "reason": None},
        "incident_notice": {"verdict": None, "reason": None},
    }
    return "\n".join(lines), manifest, ledger


def review_status(ledger, manifest):
    if (
        set(ledger)
        != {
            "schema_version",
            "pack_id",
            "reviewer",
            "cases",
            "candidate",
            "incident_notice",
        }
        or ledger["schema_version"] != 1
        or ledger["pack_id"] != manifest["pack_id"]
        or set(ledger["cases"]) != set(manifest["case_ids"])
    ):
        raise ValueError("Stale/unbound review ledger")
    reviewer = ledger["reviewer"]
    if set(reviewer) != {"name", "role", "date"}:
        raise ValueError("Reviewer shape")
    entries = [
        *ledger["cases"].values(),
        ledger["candidate"],
        ledger["incident_notice"],
    ]
    filled = []
    for entry in entries:
        if (
            set(entry) != {"verdict", "reason"}
            or entry["verdict"] not in [None, "accepted", "rejected", "needs_context"]
            or not (
                entry["reason"] is None
                or isinstance(entry["reason"], str)
                and len(entry["reason"]) <= 2000
            )
        ):
            raise ValueError("Review entry shape")
        if entry["verdict"] is not None:
            if not isinstance(entry["reason"], str) or not entry["reason"].strip():
                raise ValueError("Reviewed entry needs reasoning")
            filled.append(entry)
    if filled:
        if any(
            not isinstance(reviewer[k], str) or not reviewer[k].strip()
            for k in reviewer
        ):
            raise ValueError("Do not claim review without reviewer identity/role/date")
        date.fromisoformat(reviewer["date"])
    return {
        "status": "pending"
        if len(filled) < len(entries)
        else "self-attested entries complete; requires owner assessment",
        "filled_entries": len(filled),
        "total_entries": len(entries),
        "runtime_or_deployment_approval": False,
    }
