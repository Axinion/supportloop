"""Fictional, server-authorized tools and transaction-bound action ledger."""

import asyncio
import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from fastapi import HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel

from .grounding import current_rows, FIXTURE_DATE, verify
from .sessions import owned, replay, record, updated, FIXTURES, state
from .models import Proposal

CLOCK = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)


def workflow_requested(text):
    return bool(
        re.search(
            r"\b(my|me|i was|i cancelled|i canceled|can i|could you|check account)\b",
            text,
            re.I,
        )
        and re.search(r"refund|charg|bill|invoice", text, re.I)
    ) and not re.search(r"crypto|bitcoin", text, re.I)


def access_tiers(db, session_id=None):
    if not session_id:
        return ("public",)
    row = db.execute(
        "SELECT verified,scenario_id FROM supportloop.customer_snapshots WHERE session_id=%s",
        (session_id,),
    ).fetchone()
    if not row or not row["verified"]:
        return ("public",)
    tier = FIXTURES[row["scenario_id"]]["tier"]
    return (
        ("public", "Pro", "Enterprise")
        if tier == "Enterprise"
        else ("public", "Pro")
        if tier == "Pro"
        else ("public",)
    )


def facts_hash(data):
    # Mutable failure counters and completed actions do not define invoice eligibility.
    material = {
        k: v
        for k, v in data.items()
        if k not in ("failure", "actions", "reference_requested", "review_requested")
    }
    return hashlib.sha256(json.dumps(material, sort_keys=True).encode()).hexdigest()


def invalidate(db, session_id):
    db.execute(
        "UPDATE supportloop.action_proposals SET status='cancelled' WHERE session_id=%s AND status='pending'",
        (session_id,),
    )


def idle(db, session):
    if db.execute(
        "SELECT id FROM supportloop.runs WHERE session_id=%s AND status IN ('pending','running')",
        (session["id"],),
    ).fetchone():
        raise HTTPException(409, "Stop the current response first.")


def challenge(pool, session_id, owner, body):
    with pool.connection() as db:
        session = owned(db, session_id, owner, lock=True)
        if replay(db, session, body, "challenge"):
            raise HTTPException(
                409, "This card was already issued. Request a new demo card."
            )
        idle(db, session)
        invalidate(db, session_id)
        db.execute(
            "UPDATE supportloop.identity_challenges SET consumed=true WHERE session_id=%s",
            (session_id,),
        )
        ident = uuid4()
        code = secrets.token_hex(3).upper()
        digest = hashlib.sha256((str(ident) + code).encode()).hexdigest()
        row = db.execute(
            """INSERT INTO supportloop.identity_challenges(id,session_id,generation,scenario_id,code_hash)
           VALUES (%s,%s,%s,%s,%s) RETURNING expires_at""",
            (ident, session_id, session["generation"], session["scenario_id"], digest),
        ).fetchone()
        record(db, session_id, body, "challenge", {"challenge_id": str(ident)})
        session = updated(db, session_id)
        # D04 deliberately presents a mismatched fictional card.
        display = "MISMATCH" if session["scenario_id"] == "D04" else code
        return dict(
            id=ident,
            code=display,
            expires_at=row["expires_at"],
            session=state(db, session),
        )


def verify_identity(pool, session_id, owner, body):
    with pool.connection() as db:
        session = owned(db, session_id, owner, lock=True)
        # Codes and code-derived fingerprints are never stored in the operation ledger.
        previous = db.execute(
            "SELECT kind,result FROM supportloop.operations WHERE session_id=%s AND request_id=%s",
            (session_id, body.request_id),
        ).fetchone()
        if previous:
            if (
                previous["kind"] != "verify"
                or previous["result"].get("challenge_id") != str(body.challenge_id)
                or previous["result"].get("generation") != session["generation"]
            ):
                raise HTTPException(
                    409, "Verification request is no longer applicable."
                )
            return state(db, session)
        if body.expected_version != session["version"]:
            raise HTTPException(
                409, "This session changed. Reload it before continuing."
            )
        idle(db, session)
        if (
            db.execute(
                "SELECT count(*) AS n FROM supportloop.operations WHERE session_id=%s",
                (session_id,),
            ).fetchone()["n"]
            >= 200
        ):
            raise HTTPException(429, "This demo session reached its operation limit.")
        invalidate(db, session_id)
        row = db.execute(
            "SELECT * FROM supportloop.identity_challenges WHERE id=%s AND session_id=%s FOR UPDATE",
            (body.challenge_id, session_id),
        ).fetchone()
        valid = (
            row
            and not row["consumed"]
            and row["generation"] == session["generation"]
            and row["scenario_id"] == session["scenario_id"]
            and row["expires_at"] > datetime.now(timezone.utc)
        )
        accepted = bool(
            valid
            and hmac.compare_digest(
                row["code_hash"],
                hashlib.sha256(
                    (str(body.challenge_id) + body.code).encode()
                ).hexdigest(),
            )
        )
        if row:
            db.execute(
                "UPDATE supportloop.identity_challenges SET consumed=true WHERE id=%s",
                (row["id"],),
            )
        if accepted:
            db.execute(
                "UPDATE supportloop.customer_snapshots SET verified=true WHERE session_id=%s",
                (session_id,),
            )
        db.execute(
            "INSERT INTO supportloop.operations(session_id,request_id,fingerprint,kind,result) VALUES (%s,%s,'challenge-bound','verify',%s)",
            (
                session_id,
                body.request_id,
                Jsonb(
                    {
                        "challenge_id": str(body.challenge_id),
                        "generation": session["generation"],
                        "accepted": accepted,
                    }
                ),
            ),
        )
        return state(db, updated(db, session_id))


class SubscriptionResult(BaseModel):
    prior_refund: dict | None = None
    invoice: dict | None
    cancellation: str | None
    cancellation_candidates: list[str]


class ContractResult(BaseModel):
    review_required: bool


def policy_plan(db, session_id, ident, detail):
    rows = [
        r for r in current_rows(db, access_tiers(db, session_id)) if r["id"] == ident
    ]
    if len(rows) != 1:
        raise HTTPException(
            409, "Required policy evidence is unavailable or conflicting."
        )
    r = rows[0]
    plan = {
        "decision": "grounded",
        "private": True,
        "detail": detail,
        "citations": [
            {
                k: (r[k].isoformat() if hasattr(r[k], "isoformat") else r[k])
                for k in (
                    "id",
                    "version",
                    "title",
                    "section",
                    "text",
                    "checksum",
                    "effective_from",
                    "effective_to",
                )
            }
        ],
    }

    if not verify(db, plan, access_tiers(db, session_id)):
        raise HTTPException(409, "Policy evidence changed before the tool committed.")
    return plan


def eligible(data, tier):
    invoice = data.get("invoice") or {}
    if (
        data.get("cancellation_candidates")
        or not data.get("cancellation")
        or not invoice.get("settled_at")
        or data.get("actions")
    ):
        return False
    try:
        settled = datetime.fromisoformat(invoice["settled_at"].replace("Z", "+00:00"))
        cancelled = datetime.fromisoformat(data["cancellation"].replace("Z", "+00:00"))
        contract = data.get("contract")
        review = (
            tier == "Enterprise"
            and contract
            and contract.get("review_required")
            and contract["starts"] <= str(FIXTURE_DATE) <= contract["ends"]
        )
        return bool(
            not review
            and cancelled < settled <= CLOCK
            and timedelta(0) <= CLOCK - settled <= timedelta(days=7)
            and type(invoice.get("amount_cents")) is int
            and invoice["amount_cents"] > 0
            and invoice.get("currency") == "USD"
        )
    except (ValueError, KeyError, TypeError):
        return False


class Workflow:
    """At most eight tool invocations. Every invocation reacquires the run guard."""

    def __init__(self, engine, run):
        self.engine = engine
        self.run = run
        self.calls = 0

    def step(self, name, attempt=1):
        from .runs import event

        self.calls += 1
        if self.calls > 8:
            raise RuntimeError("Tool bound")
        with self.engine.pool.connection() as db:
            s = db.execute(
                "SELECT * FROM supportloop.sessions WHERE id=%s FOR UPDATE",
                (self.run["session_id"],),
            ).fetchone()
            r = db.execute(
                "SELECT * FROM supportloop.runs WHERE id=%s FOR UPDATE",
                (self.run["id"],),
            ).fetchone()
            if (
                not s
                or not r
                or s["control_mode"] != "ai"
                or r["status"] != "running"
                or s["generation"] != r["generation"]
                or s["version"] != r["version"]
                or s["mode"] != r["mode"]
                or s["expires_at"] <= datetime.now(timezone.utc)
            ):
                return None
            snapshot = db.execute(
                "SELECT * FROM supportloop.customer_snapshots WHERE session_id=%s FOR UPDATE",
                (s["id"],),
            ).fetchone()
            payload = {
                "name": name,
                "attempt": attempt,
                "detail": name.replace("_", " "),
                "provenance": [],
            }
            event(db, r, "tool.started", payload)
            data = snapshot["data"]
            tier = FIXTURES[s["scenario_id"]]["tier"]
            if name != "verify_identity" and not snapshot["verified"]:
                raise HTTPException(403, "Demo verification is required.")
            result = {}
            failed = False
            if name == "verify_identity":
                result = {"verified": snapshot["verified"]}
                payload["detail"] = (
                    "Demo identity verified"
                    if snapshot["verified"]
                    else "Demo verification required; no private lookup performed"
                )
            elif name == "get_subscription":
                remaining = data.get("failure", {}).get("remaining", 0)
                if remaining > 0 or r["tool_failure"]:
                    if remaining > 0:
                        data["failure"]["remaining"] -= 1
                        db.execute(
                            "UPDATE supportloop.customer_snapshots SET data=%s WHERE session_id=%s",
                            (Jsonb(data), s["id"]),
                        )
                    failed = True
                    result = {"failed": True}
                    payload["detail"] = (
                        "Simulated subscription rate limit"
                        if r["tool_failure"] == "rate_limit"
                        else "Simulated subscription timeout"
                    )
                else:
                    result = SubscriptionResult(
                        prior_refund=next(
                            (
                                a
                                for a in data.get("actions", [])
                                if a.get("kind") == "refund"
                            ),
                            None,
                        ),
                        invoice=data.get("invoice"),
                        cancellation=data.get("cancellation"),
                        cancellation_candidates=data.get("cancellation_candidates", []),
                    ).model_dump()
                    payload["detail"] = (
                        "Session subscription and settlement facts loaded"
                    )
                    payload["provenance"] = ["session snapshot"]
            elif name == "get_contract":
                c = data.get("contract")
                active = bool(
                    tier == "Enterprise"
                    and c
                    and c.get("review_required")
                    and c["starts"] <= str(FIXTURE_DATE) <= c["ends"]
                )
                result = ContractResult(review_required=active).model_dump()
                payload["detail"] = (
                    "Active negotiated review clause"
                    if active
                    else "No active negotiated review clause"
                )
                payload["provenance"] = ["session snapshot"]
            elif name == "search_support_docs":
                ident = (
                    "CONTRACT-1"
                    if tier == "Enterprise"
                    and data.get("contract")
                    and data["contract"]["starts"]
                    <= str(FIXTURE_DATE)
                    <= data["contract"]["ends"]
                    else "BILL-4"
                    if data.get("cancellation_candidates")
                    else "BILL-3"
                    if any(a.get("kind") == "refund" for a in data.get("actions", []))
                    else "BILL-1"
                )
                result = policy_plan(
                    db,
                    s["id"],
                    ident,
                    "Account checks completed against fictional session records.",
                )
                payload["detail"] = "Applicable authorized policy loaded"
                payload["provenance"] = [ident]
            elif name == "propose_refund":
                if not eligible(data, tier):
                    raise HTTPException(409, "Eligibility changed.")
                plan = policy_plan(
                    db,
                    s["id"],
                    "BILL-1",
                    "Refund proposal ready. Review and explicitly confirm the exact simulated action below.",
                )
                proposal = Proposal(
                    id=uuid4(),
                    customer=FIXTURES[s["scenario_id"]]["name"],
                    invoice=data["invoice"]["id"],
                    amount_cents=data["invoice"]["amount_cents"],
                    currency=data["invoice"]["currency"],
                    expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
                    version=1,
                    generation=s["generation"],
                )
                invalidate(db, s["id"])
                db.execute(
                    """INSERT INTO supportloop.action_proposals(id,session_id,generation,run_id,payload,facts_hash,policy_checksums,expires_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (
                        proposal.id,
                        s["id"],
                        s["generation"],
                        r["id"],
                        Jsonb(proposal.model_dump(mode="json")),
                        facts_hash(data),
                        Jsonb(plan["citations"]),
                        proposal.expires_at,
                    ),
                )
                db.execute(
                    "UPDATE supportloop.action_proposals SET confirmation_version=%s,confirmation_mode=%s WHERE id=%s",
                    (s["version"] + 1, s["mode"], proposal.id),
                )
                result = plan
                payload["detail"] = (
                    "Exact simulated refund proposal prepared; awaiting confirmation"
                )
                payload["provenance"] = ["BILL-1", "session snapshot"]
            elif name == "create_escalation":
                ident = (
                    "CONTRACT-1"
                    if tier == "Enterprise" and data.get("contract")
                    else "BILL-4"
                    if data.get("cancellation_candidates")
                    else "HELP-4"
                )
                reason = (
                    "Active negotiated review clause"
                    if ident == "CONTRACT-1"
                    else "Conflicting cancellation dates: "
                    + ", ".join(data["cancellation_candidates"])
                    if ident == "BILL-4"
                    else "Account facts unavailable after bounded lookup"
                )
                plan = policy_plan(
                    db,
                    s["id"],
                    ident,
                    "A simulated specialist review was created. No refund was issued.",
                )
                invoice = data.get("invoice", {}).get("id", s["scenario_id"])
                receipt = {
                    "id": str(uuid4()),
                    "kind": "review",
                    "invoice": invoice,
                    "reason": reason,
                    "source_ids": [ident],
                    "simulated": True,
                }
                row = db.execute(
                    """INSERT INTO supportloop.action_ledger(id,session_id,generation,kind,invoice,payload,run_id) VALUES (%s,%s,%s,'review',%s,%s,%s) ON CONFLICT(session_id,generation,kind,invoice) DO UPDATE SET invoice=excluded.invoice RETURNING payload""",
                    (
                        receipt["id"],
                        s["id"],
                        s["generation"],
                        invoice,
                        Jsonb(receipt),
                        r["id"],
                    ),
                ).fetchone()
                plan["detail"] += (
                    " Ticket " + row["payload"]["id"] + ". " + reason + "."
                )
                result = plan
                payload["detail"] = "Simulated review ticket recorded"
                payload["provenance"] = [ident, "session snapshot"]
            event(db, r, "tool.failed" if failed else "tool.completed", payload)
            return result

    async def call(self, name, attempt=1):
        result = await asyncio.to_thread(self.step, name, attempt)
        if result is None:
            raise asyncio.CancelledError()
        await asyncio.sleep(0)
        return result

    async def run_flow(self):
        result = await self.call("verify_identity")
        if not result["verified"]:
            return {
                "decision": "verify",
                "detail": "Demo identity verification is required before checking private account facts. Open the demo verification card, enter its fictional code, then continue this account check.",
                "citations": [],
            }, "VERIFY_REQUIRED"
        result = await self.call("get_subscription")
        if result.get("failed"):
            result = await self.call("get_subscription", 2)
            if result.get("failed"):
                return await self.call("create_escalation"), "REVIEW_CREATED"
        contract = await self.call("get_contract")
        plan = await self.call("search_support_docs")
        if result.get("prior_refund"):
            receipt = result["prior_refund"]
            plan["detail"] = (
                f"This invoice already has a simulated refund. Original receipt {receipt['id']}. No new action was created."
            )
            return plan, "ACTION_ALREADY_COMMITTED"
        if contract["review_required"]:
            return await self.call("create_escalation"), "REVIEW_CREATED"
        if result["cancellation_candidates"]:
            with self.engine.pool.connection() as db:
                data = db.execute(
                    "SELECT data FROM supportloop.customer_snapshots WHERE session_id=%s",
                    (self.run["session_id"],),
                ).fetchone()["data"]
            if data.get("review_requested"):
                return await self.call("create_escalation"), "REVIEW_CREATED"
            plan["detail"] = (
                "The cancellation dates conflict. Please provide the cancellation reference. If it remains unresolved, use the review button below. No refund can be proposed."
            )
            return plan, "NEEDS_REFERENCE"
        try:
            return await self.call("propose_refund"), "WAIT_CONFIRM"
        except HTTPException:
            return await self.call("create_escalation"), "REVIEW_CREATED"


def confirm(engine, session_id, owner, body):
    """Commit, ledger, receipt message and replay events share one transaction."""
    from .runs import event, finish_locked

    with engine.pool.connection() as db:
        s = owned(db, session_id, owner, lock=True)
        previous = db.execute(
            "SELECT * FROM supportloop.operations WHERE session_id=%s AND request_id=%s",
            (session_id, body.request_id),
        ).fetchone()
        if previous:
            from .sessions import fingerprint

            if previous["kind"] != "confirm" or previous["fingerprint"] != fingerprint(
                body
            ):
                raise HTTPException(
                    409, "This request ID was used for another confirmation."
                )
            row = db.execute(
                "SELECT * FROM supportloop.runs WHERE id=%s AND session_id=%s",
                (previous["result"]["run_id"], session_id),
            ).fetchone()
            if not row:
                raise HTTPException(410, "This confirmation was cleared by reset.")
            return row, False
        replay(db, s, body, "confirm")
        idle(db, s)
        proposal = db.execute(
            "SELECT * FROM supportloop.action_proposals WHERE id=%s AND session_id=%s FOR UPDATE",
            (body.proposal.id, session_id),
        ).fetchone()
        if (
            not proposal
            or proposal["generation"] != s["generation"]
            or proposal["payload"] != body.proposal.model_dump(mode="json")
        ):
            raise HTTPException(409, "The exact proposal is no longer applicable.")
        ledger = db.execute(
            "SELECT * FROM supportloop.action_ledger WHERE session_id=%s AND generation=%s AND kind='refund' AND invoice=%s",
            (session_id, s["generation"], body.proposal.invoice),
        ).fetchone()
        if ledger and proposal["status"] == "committed":
            row = db.execute(
                "SELECT * FROM supportloop.runs WHERE id=%s", (ledger["run_id"],)
            ).fetchone()
            if not row:
                raise HTTPException(410, "Receipt run unavailable.")
            record(db, session_id, body, "confirm", {"run_id": str(row["id"])})
            return row, False
        origin = db.execute(
            "SELECT * FROM supportloop.runs WHERE id=%s", (proposal["run_id"],)
        ).fetchone()
        snap = db.execute(
            "SELECT * FROM supportloop.customer_snapshots WHERE session_id=%s FOR UPDATE",
            (session_id,),
        ).fetchone()
        if (
            proposal["status"] != "pending"
            or s["control_mode"] != "ai"
            or proposal["expires_at"] <= datetime.now(timezone.utc)
            or not origin
            or origin["status"] != "completed"
            or origin["finish_reason"] != "WAIT_CONFIRM"
            or s["mode"] != proposal["confirmation_mode"]
            or s["version"] != proposal["confirmation_version"]
            or not snap["verified"]
        ):
            raise HTTPException(
                409,
                "The proposal expired or the conversation changed. Request a new review.",
            )
        if facts_hash(snap["data"]) != proposal["facts_hash"] or not eligible(
            snap["data"], FIXTURES[s["scenario_id"]]["tier"]
        ):
            raise HTTPException(
                409,
                "Account facts changed. A new proposal and confirmation are required.",
            )
        plan = {
            "decision": "action",
            "private": True,
            "detail": "",
            "citations": proposal["policy_checksums"],
        }
        if not verify(db, plan, access_tiers(db, session_id)):
            raise HTTPException(409, "Policy evidence changed. Request a new review.")
        s = updated(db, session_id)
        run = db.execute(
            """INSERT INTO supportloop.runs(id,session_id,turn_id,version,generation,mode,status,response_kind,prompt_version)
          VALUES (%s,%s,%s,%s,%s,%s,'running','tools','phase-4.1') RETURNING *""",
            (
                uuid4(),
                session_id,
                origin["turn_id"],
                s["version"],
                s["generation"],
                s["mode"],
            ),
        ).fetchone()
        run["trace_execution_mode"] = engine.trace_execution_mode
        event(db, run, "run.started", {"detail": None})
        event(
            db,
            run,
            "tool.started",
            {
                "name": "execute_support_action",
                "attempt": 1,
                "detail": "Rechecking exact confirmation and ledger",
                "provenance": ["BILL-1", "session snapshot"],
            },
        )
        receipt = {
            "id": str(uuid4()),
            "kind": "refund",
            "customer": body.proposal.customer,
            "invoice": body.proposal.invoice,
            "amount_cents": body.proposal.amount_cents,
            "currency": body.proposal.currency,
            "simulated": True,
            "source_ids": ["BILL-1"],
        }
        db.execute(
            "INSERT INTO supportloop.action_ledger(id,session_id,generation,kind,invoice,payload,run_id) VALUES (%s,%s,%s,'refund',%s,%s,%s)",
            (
                receipt["id"],
                session_id,
                s["generation"],
                receipt["invoice"],
                Jsonb(receipt),
                run["id"],
            ),
        )
        data = snap["data"]
        data.setdefault("actions", []).append(receipt)
        db.execute(
            "UPDATE supportloop.customer_snapshots SET data=%s WHERE session_id=%s",
            (Jsonb(data), session_id),
        )
        db.execute(
            "UPDATE supportloop.action_proposals SET status='committed' WHERE id=%s",
            (proposal["id"],),
        )
        plan["detail"] = (
            f"Simulated refund recorded: {receipt['currency']} {receipt['amount_cents'] / 100:.2f} on {receipt['invoice']}. Receipt {receipt['id']}. No real funds were transferred."
        )
        from .grounding import render

        run["grounding"] = plan
        run["output_text"] = render(plan)
        db.execute(
            "UPDATE supportloop.runs SET grounding=%s,output_text=%s,release_ms=(extract(epoch FROM (clock_timestamp()-created_at))*1000)::int WHERE id=%s",
            (Jsonb(plan), run["output_text"], run["id"]),
        )
        event(
            db,
            run,
            "tool.completed",
            {
                "name": "execute_support_action",
                "attempt": 1,
                "detail": "One simulated refund committed",
                "provenance": ["BILL-1", "action ledger"],
            },
        )
        event(
            db,
            run,
            "answer.delta",
            {"text": run["output_text"], "source_ids": ["BILL-1"]},
        )
        finish_locked(db, s, run, "completed", reason="ACTION_COMMITTED")
        db.execute(
            "UPDATE supportloop.runs SET total_ms=(extract(epoch FROM (clock_timestamp()-created_at))*1000)::int WHERE id=%s",
            (run["id"],),
        )
        record(db, session_id, body, "confirm", {"run_id": str(run["id"])})
        row = db.execute(
            "SELECT * FROM supportloop.runs WHERE id=%s", (run["id"],)
        ).fetchone()
        return row, True


def rebind_proposals(db, session):
    """Preserve the exact unconfirmed payload, and require a fresh current-version click."""
    pending = db.execute(
        "SELECT * FROM supportloop.action_proposals WHERE session_id=%s AND generation=%s AND status='pending' FOR UPDATE",
        (session["id"], session["generation"]),
    ).fetchall()
    snap = db.execute(
        "SELECT * FROM supportloop.customer_snapshots WHERE session_id=%s",
        (session["id"],),
    ).fetchone()
    for proposal in pending:
        origin = db.execute(
            "SELECT * FROM supportloop.runs WHERE id=%s", (proposal["run_id"],)
        ).fetchone()
        valid = (
            origin
            and origin["status"] == "completed"
            and origin["finish_reason"] == "WAIT_CONFIRM"
            and snap["verified"]
            and facts_hash(snap["data"]) == proposal["facts_hash"]
            and proposal["expires_at"] > datetime.now(timezone.utc)
            and verify(
                db,
                {"citations": proposal["policy_checksums"]},
                access_tiers(db, session["id"]),
            )
        )
        if valid:
            db.execute(
                "UPDATE supportloop.action_proposals SET confirmation_version=%s,confirmation_mode=%s WHERE id=%s",
                (session["version"], session["mode"], proposal["id"]),
            )
        else:
            db.execute(
                "UPDATE supportloop.action_proposals SET status='cancelled' WHERE id=%s",
                (proposal["id"],),
            )
