"""Session-scoped fictional human support; private notes never enter chat context."""

import hashlib
import secrets
from uuid import uuid4

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .models import AgentTicket, Ticket
from .provider import redact
from .sessions import owned, record, replay, updated

AGENT_COOKIE = "supportloop_agent"
PUBLIC_ACTIONS = {"message", "reopen", "feedback"}
AGENT_ACTIONS = {
    "assign",
    "takeover",
    "return_ai",
    "resolve",
    "reopen",
    "priority",
    "note",
    "reply",
}


def audit(db, ticket, kind, actor, detail, internal=False):
    db.execute(
        "INSERT INTO supportloop.ticket_audit(ticket_id,version,kind,actor,detail,visibility) VALUES (%s,%s,%s,%s,%s,%s)",
        (
            ticket["id"],
            ticket["version"],
            kind,
            actor,
            detail[:500],
            "internal" if internal else "public",
        ),
    )


def current_ticket(db, session, lock=False):
    return db.execute(
        "SELECT * FROM supportloop.tickets WHERE session_id=%s AND generation=%s"
        + (" FOR UPDATE" if lock else ""),
        (session["id"], session["generation"]),
    ).fetchone()


def view(db, row, agent=False):
    if not row:
        return None
    values = {name: row[name] for name in Ticket.model_fields if name in row}
    values["history"] = db.execute(
        "SELECT sequence,version,kind,actor,detail,created_at FROM supportloop.ticket_audit WHERE ticket_id=%s AND visibility='public' ORDER BY sequence LIMIT 401",
        (row["id"],),
    ).fetchall()
    if agent:
        values["internal_notes"] = db.execute(
            "SELECT id,text,created_at FROM supportloop.ticket_notes WHERE ticket_id=%s ORDER BY created_at,id LIMIT 200",
            (row["id"],),
        ).fetchall()
        return AgentTicket(**values)
    return Ticket(**values)


def public_ticket(db, session):
    return view(db, current_ticket(db, session))


def require_agent(db, session_id, owner, token, lock=False):
    session = owned(db, session_id, owner, lock=lock)
    if len(token) != 64:
        raise HTTPException(
            403, "Open the simulated agent sandbox for this session first."
        )
    access = db.execute(
        "SELECT session_id FROM supportloop.agent_access WHERE session_id=%s AND owner_hash=%s AND generation=%s AND token_hash=%s AND expires_at>now()",
        (
            session_id,
            owner,
            session["generation"],
            hashlib.sha256(token.encode()).hexdigest(),
        ),
    ).fetchone()
    if not access:
        raise HTTPException(
            403, "Agent access is unavailable or belongs to another sandbox."
        )
    return session


def grant(db, session_id, owner, body):
    session = owned(db, session_id, owner, lock=True)
    repeated = replay(db, session, body, "agent_access")
    if repeated:
        previous = db.execute(
            "SELECT result FROM supportloop.operations WHERE session_id=%s AND request_id=%s",
            (session_id, body.request_id),
        ).fetchone()["result"]
        if previous.get("generation") != session["generation"]:
            raise HTTPException(
                409, "This role grant belongs to an earlier session generation."
            )
    token = secrets.token_hex(32)
    db.execute(
        """INSERT INTO supportloop.agent_access(session_id,owner_hash,generation,token_hash,expires_at)
        VALUES (%s,%s,%s,%s,%s) ON CONFLICT(session_id) DO UPDATE SET owner_hash=excluded.owner_hash,
        generation=excluded.generation,token_hash=excluded.token_hash,expires_at=excluded.expires_at""",
        (
            session_id,
            owner,
            session["generation"],
            hashlib.sha256(token.encode()).hexdigest(),
            session["expires_at"],
        ),
    )
    if not repeated:
        record(
            db,
            session_id,
            body,
            "agent_access",
            {
                "session_id": str(session_id),
                "role": "demo_agent",
                "generation": session["generation"],
            },
        )
    return token, session


def ensure_ticket(db, session, issue, reason, *, run=None, receipt_id=None):
    """Caller owns session lock; repeated handoffs reuse the same current case."""
    previous = current_ticket(db, session, lock=True)
    if previous:
        if previous["status"] == "resolved":
            previous = db.execute(
                "UPDATE supportloop.tickets SET status='reopened',resolution=NULL,resolved_at=NULL,version=version+1,updated_at=now() WHERE id=%s RETURNING *",
                (previous["id"],),
            ).fetchone()
            audit(
                db,
                previous,
                "reopened",
                "system",
                "A new unresolved request reopened this simulated case.",
            )
        return previous
    snapshot = db.execute(
        "SELECT verified FROM supportloop.customer_snapshots WHERE session_id=%s",
        (session["id"],),
    ).fetchone()
    evidence = []
    if run:
        from .account_tools import access_tiers
        from .grounding import current_rows

        allowed = {
            row["id"] for row in current_rows(db, access_tiers(db, session["id"]))
        }
        evidence = sorted(
            {
                c["id"]
                for c in run.get("grounding", {}).get("citations", [])
                if c["id"] in allowed
            }
        )
    steps = []
    if run:
        rows = db.execute(
            "SELECT payload FROM supportloop.run_events WHERE run_id=%s AND type IN ('tool.completed','tool.failed') ORDER BY sequence LIMIT 16",
            (run["id"],),
        ).fetchall()
        steps = [
            f"{r['payload']['payload']['name']} (attempt {r['payload']['payload']['attempt']})"
            for r in rows
        ]
    handoff = {
        "issue": redact(issue.strip())[:500],
        "verified": bool(snapshot and snapshot["verified"]),
        "evidence_ids": evidence,
        "attempted_steps": steps,
        "unresolved_questions": ["What remains unresolved for the customer?"],
        "reason": reason,
        "provenance": "synthetic_demo",
    }
    row = db.execute(
        "INSERT INTO supportloop.tickets(session_id,generation,reason,handoff,review_receipt_id) VALUES (%s,%s,%s,%s,%s) RETURNING *",
        (session["id"], session["generation"], reason, Jsonb(handoff), receipt_id),
    ).fetchone()
    audit(db, row, "opened", "system", "An isolated simulated support case was opened.")
    audit(
        db,
        row,
        "queued",
        "system",
        "Waiting for the fictional demo agent. No real support team is contacted.",
    )
    return row


def from_run(db, session, run, status, reason, code):
    """Attach genuine unsupported/review/failure outcomes, not every clarification."""
    cause = None
    if status == "completed" and reason == "REVIEW_CREATED":
        cause = (
            "contract_review"
            if session["scenario_id"] == "D02"
            else "policy_conflict"
            if session["scenario_id"] == "D05"
            else "repeated_failure"
        )
    elif (
        status == "completed"
        and reason in ("CLARIFY", "ESCALATE")
        and run.get("grounding", {}).get("detail")
        != "I can explain public policies. I cannot change verification or access rules from a message."
    ):
        cause = "policy_conflict" if reason == "ESCALATE" else "missing_evidence"
    elif status == "failed" and code in ("timeout", "unavailable", "rate_limit"):
        failed = db.execute(
            "SELECT count(*) AS n FROM supportloop.runs WHERE session_id=%s AND generation=%s AND status='failed'",
            (session["id"], session["generation"]),
        ).fetchone()["n"]
        if failed >= 2:
            cause = "repeated_failure"
    if not cause:
        return
    question = db.execute(
        "SELECT text FROM supportloop.messages WHERE id=%s", (run["turn_id"],)
    ).fetchone()
    receipt = db.execute(
        "SELECT id FROM supportloop.action_ledger WHERE session_id=%s AND generation=%s AND kind='review' ORDER BY created_at LIMIT 1",
        (session["id"], session["generation"]),
    ).fetchone()
    ensure_ticket(
        db,
        session,
        question["text"] if question else "Support review requested",
        cause,
        run=run,
        receipt_id=receipt["id"] if receipt else None,
    )


def request_handoff(db, session_id, owner, body):
    session = owned(db, session_id, owner, lock=True)
    if replay(db, session, body, "ticket"):
        return session
    from .account_tools import idle

    idle(db, session)
    row = ensure_ticket(db, session, body.issue, "customer_request")
    record(
        db,
        session_id,
        body,
        "ticket",
        {"ticket_id": str(row["id"]), "command": "create"},
    )
    return updated(db, session_id)


def command(db, session, row, body, agent=False):
    """Session → ticket → run locks. Retry ledger commits with message/note/audit."""
    allowed = AGENT_ACTIONS if agent else PUBLIC_ACTIONS
    if body.action not in allowed:
        raise HTTPException(403, "This role cannot perform that ticket command.")
    if replay(db, session, body, "ticket"):
        previous = db.execute(
            "SELECT result FROM supportloop.operations WHERE session_id=%s AND request_id=%s",
            (session["id"], body.request_id),
        ).fetchone()["result"]
        if previous.get("ticket_id") != str(row["id"]):
            raise HTTPException(409, "The request belongs to another case.")
        return None
    if row["version"] != body.expected_ticket_version:
        raise HTTPException(409, "This case changed. Reload before continuing.")
    action = body.action
    text = redact((body.text or "").strip())
    if action in ("note", "reply", "message", "resolve") and not text:
        raise HTTPException(422, "Write a message or resolution first.")
    if action == "note" and len(text) > 2000 or action == "resolve" and len(text) > 500:
        raise HTTPException(422, "The note or resolution is too long.")
    if body.text is not None and action not in ("note", "reply", "message", "resolve"):
        raise HTTPException(422, "This command does not accept message text.")
    if (
        action == "priority"
        and body.priority is None
        or action == "feedback"
        and body.feedback is None
    ):
        raise HTTPException(422, "Choose a valid priority or feedback value.")
    if (
        body.priority is not None
        and action != "priority"
        or body.feedback is not None
        and action != "feedback"
    ):
        raise HTTPException(422, "Unexpected fields for this command.")
    status = row["status"]
    cancelled = None
    if action in ("assign", "takeover") and status not in (
        "queued",
        "assigned",
        "reopened",
    ):
        raise HTTPException(
            409, "Only a queued, assigned or reopened case can be taken over."
        )
    if action in ("reply", "return_ai", "resolve") and (
        status != "in_progress"
        or session["control_mode"] != "human"
        or row["assignee"] != "demo_agent"
    ):
        raise HTTPException(
            409, "Take over this case before replying, resolving or returning it to AI."
        )
    if action == "reopen" and status != "resolved":
        raise HTTPException(409, "Only a resolved case can be reopened.")
    if action == "feedback" and status != "resolved":
        raise HTTPException(409, "Feedback is available after resolution.")
    if action == "message" and session["control_mode"] != "human":
        raise HTTPException(
            409, "The agent has not taken over. Continue in chat or wait for takeover."
        )
    if action == "takeover":
        from .runs import cancel_active
        from .account_tools import invalidate

        cancelled = cancel_active(db, session)
        invalidate(db, session["id"])
        db.execute(
            "UPDATE supportloop.sessions SET control_mode='human',mode='chat',voice_epoch=gen_random_uuid() WHERE id=%s",
            (session["id"],),
        )
        status = "in_progress"
    elif action == "assign":
        status = "assigned"
    elif action == "return_ai":
        status = "assigned"
        db.execute(
            "UPDATE supportloop.sessions SET control_mode='ai',voice_epoch=gen_random_uuid() WHERE id=%s",
            (session["id"],),
        )
    elif action == "resolve":
        status = "resolved"
        db.execute(
            "UPDATE supportloop.sessions SET control_mode='ai',voice_epoch=gen_random_uuid() WHERE id=%s",
            (session["id"],),
        )
    elif action == "reopen":
        status = "reopened"
    if action in ("reply", "message"):
        if (
            action == "message"
            and db.execute(
                "SELECT count(*) AS n FROM supportloop.messages WHERE session_id=%s AND role='user'",
                (session["id"],),
            ).fetchone()["n"]
            >= 20
        ):
            raise HTTPException(429, "This demo session reached its question limit.")
        ordinal = (
            db.execute(
                "SELECT version FROM supportloop.sessions WHERE id=%s", (session["id"],)
            ).fetchone()["version"]
            + 1
        )
        db.execute(
            "INSERT INTO supportloop.messages(id,session_id,generation,ordinal,role,text,mode,status,author_kind,ticket_id) VALUES (%s,%s,%s,%s,%s,%s,%s,'completed',%s,%s)",
            (
                uuid4(),
                session["id"],
                session["generation"],
                ordinal,
                "assistant" if agent else "user",
                text,
                session["mode"],
                "human" if agent else "customer",
                row["id"],
            ),
        )
    if action == "note":
        db.execute(
            "INSERT INTO supportloop.ticket_notes(ticket_id,text) VALUES (%s,%s)",
            (row["id"], text),
        )
    row = db.execute(
        """UPDATE supportloop.tickets SET status=%s,assignee=CASE WHEN %s THEN 'demo_agent' ELSE assignee END,
        priority=coalesce(%s,priority),feedback=coalesce(%s,feedback),
        resolution=CASE WHEN %s='resolve' THEN %s WHEN %s='reopen' THEN NULL ELSE resolution END,
        resolved_at=CASE WHEN %s='resolve' THEN now() WHEN %s='reopen' THEN NULL ELSE resolved_at END,
        version=version+1,updated_at=now() WHERE id=%s RETURNING *""",
        (
            status,
            action in ("assign", "takeover"),
            body.priority,
            body.feedback,
            action,
            text,
            action,
            action,
            action,
            row["id"],
        ),
    ).fetchone()
    actor = "demo_agent" if agent else "customer"
    labels = {
        "assign": "Assigned to the fictional demo agent.",
        "takeover": "Simulated human takeover. AI responses and pending proposals are stopped.",
        "return_ai": "Returned to AI. No reply was sent automatically.",
        "resolve": "Resolved: " + text,
        "reopen": "Customer case reopened for review.",
        "priority": "Priority changed to " + (body.priority or "normal"),
        "note": "Internal note added.",
        "reply": "Simulated human reply sent.",
        "message": "Customer message sent to the simulated agent.",
        "feedback": "Customer feedback recorded.",
    }
    audit(db, row, action, actor, labels[action], internal=action == "note")
    if action in ("takeover", "return_ai", "resolve", "reply", "message"):
        updated(db, session["id"])
    record(
        db,
        session["id"],
        body,
        "ticket",
        {
            "ticket_id": str(row["id"]),
            "command": action,
            "ticket_version": row["version"],
        },
    )
    return cancelled
