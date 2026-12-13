import hashlib
import json

from fastapi import HTTPException, Request
from psycopg.types.json import Jsonb

from .database import ROOT
from .models import Scenario, Session, RunView

FIXTURES = {
    item["id"]: item
    for item in json.loads((ROOT / "fixtures/customers.json").read_text())
}
COOKIE = "supportloop_owner"
COOKIE_SECONDS = 86400


def scenario(scenario_id):
    return Scenario.model_validate(
        {key: value for key, value in FIXTURES[scenario_id].items() if key != "facts"}
    )


def credential(request: Request):
    value = request.cookies.get(COOKIE, "")
    if len(value) != 64:
        raise HTTPException(404, "Session unavailable. Start a new demo session.")
    return hashlib.sha256(value.encode()).hexdigest()


def owned(db, session_id, owner, lock=False):
    query = """SELECT * FROM supportloop.sessions
               WHERE id=%s AND owner_hash=%s AND expires_at > now() AND created_at > now()-interval '7 days'"""
    if lock:
        query += " FOR UPDATE"
    row = db.execute(query, (session_id, owner)).fetchone()
    if row is None:
        raise HTTPException(404, "Session unavailable. Start a new demo session.")
    return row


def state(db, row):
    messages = db.execute(
        """SELECT id,text,role,mode,status,created_at,run_id,citations,author_kind FROM supportloop.messages
           WHERE session_id=%s ORDER BY ordinal""",
        (row["id"],),
    ).fetchall()
    snapshot = db.execute(
        "SELECT verified FROM supportloop.customer_snapshots WHERE session_id=%s",
        (row["id"],),
    ).fetchone()
    proposal = db.execute(
        "SELECT payload FROM supportloop.action_proposals WHERE session_id=%s AND generation=%s AND status='pending' AND expires_at>now() ORDER BY expires_at DESC LIMIT 1",
        (row["id"], row["generation"]),
    ).fetchone()
    actions = db.execute(
        "SELECT payload FROM supportloop.action_ledger WHERE session_id=%s AND generation=%s ORDER BY created_at",
        (row["id"], row["generation"]),
    ).fetchall()
    from .tickets import public_ticket

    return Session(
        control_mode=row["control_mode"],
        ticket=public_ticket(db, row),
        verified=bool(snapshot and snapshot["verified"]),
        proposal=proposal["payload"] if proposal else None,
        actions=[a["payload"] for a in actions],
        **{
            key: row[key]
            for key in (
                "id",
                "mode",
                "version",
                "generation",
                "created_at",
                "updated_at",
                "expires_at",
            )
        },
        scenario=scenario(row["scenario_id"]),
        messages=messages,
        last_run=latest_run(db, row["id"]),
    )


def fingerprint(body):
    # Store only a hash of request content in the retry ledger.
    return hashlib.sha256(
        body.model_dump_json(
            exclude={"expected_version", "expected_ticket_version"}
        ).encode()
    ).hexdigest()


def replay(db, row, body, kind):
    previous = db.execute(
        "SELECT fingerprint,kind FROM supportloop.operations WHERE session_id=%s AND request_id=%s",
        (row["id"], body.request_id),
    ).fetchone()
    if previous:
        if previous["fingerprint"] != fingerprint(body) or previous["kind"] != kind:
            raise HTTPException(
                409, "This request ID was already used for a different operation."
            )
        return True
    if row["version"] != body.expected_version:
        raise HTTPException(409, "This session changed. Reload it before continuing.")
    count = db.execute(
        "SELECT count(*) AS n FROM supportloop.operations WHERE session_id=%s",
        (row["id"],),
    ).fetchone()["n"]
    if count >= 200:
        raise HTTPException(
            429, "This demo session reached its operation limit. Start a new session."
        )
    return False


def record(db, session_id, body, kind, result):
    db.execute(
        "INSERT INTO supportloop.operations(session_id,request_id,fingerprint,kind,result) VALUES (%s,%s,%s,%s,%s)",
        (session_id, body.request_id, fingerprint(body), kind, Jsonb(result)),
    )


def updated(db, session_id):
    return db.execute(
        """UPDATE supportloop.sessions SET version=version+1,updated_at=now()
           WHERE id=%s RETURNING *""",
        (session_id,),
    ).fetchone()


def latest_run(db, session_id):
    row = db.execute(
        "SELECT * FROM supportloop.runs WHERE session_id=%s ORDER BY created_at DESC,id DESC LIMIT 1",
        (session_id,),
    ).fetchone()
    return (
        RunView.model_validate({k: row[k] for k in RunView.model_fields})
        if row
        else None
    )
