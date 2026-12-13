"""Owner/generation-scoped SELECT-only views of existing durable events.

Do not import the run engine: SSE recovery can start pending work; this cannot.
"""

import csv
import io

from fastapi import HTTPException

from .sessions import owned
from .trace_capture import DECISIONS, SOURCE_ID
from .trace_models import (
    RecordedEvent,
    SourceRef,
    TracePage,
    TraceRecording,
    TraceStamp,
    TraceStats,
    TraceSummary,
)

ERROR_HINTS = {
    "quota": "Free dispatch allowance exhausted. Wait for the quota window; no paid fallback is used.",
    "timeout": "Request timed out. Reload saved state, then deliberately retry the existing failed turn.",
    "rate_limit": "Provider throttled the request. Wait before retrying the same turn.",
    "unavailable": "Service or storage unavailable. Reload canonical state before retrying.",
    "interrupted": "A stale lease was reconciled. Review saved state before retrying.",
    "configuration": "Provider is not configured. Use offline fixtures or simulated agent support.",
    "blocked": "No approved model completion was returned. Revise the fictional question or request review.",
}
TOOLS = {
    "verify_identity",
    "get_subscription",
    "get_contract",
    "search_support_docs",
    "propose_refund",
    "execute_support_action",
    "create_escalation",
}
KINDS = {
    "run.started",
    "run.completed",
    "run.failed",
    "run.cancelled",
    "step.started",
    "step.completed",
    "step.failed",
    "tool.started",
    "tool.completed",
    "tool.failed",
    "answer.delta",
    "answer.completed",
    "usage.updated",
}

SELECT = """SELECT r.id,r.session_id,r.turn_id,r.retry_of,r.status,r.response_kind,r.mode,
r.created_at,r.completed_at,r.total_ms,r.last_sequence,r.error_code,r.finish_reason,
r.input_tokens,r.output_tokens,r.total_tokens,r.usage_source,r.paid_estimate_usd,
r.trace_clock->>'execution_mode' AS execution_mode,
CASE WHEN r.trace_clock->>'valid'='true' THEN (r.trace_clock->>'duration_ms')::integer END AS duration_ms,
r.grounding->'citations' AS citations,r.grounding->>'decision' AS ground_decision
FROM supportloop.runs r """


def permitted_sources(db, session):
    from .account_tools import access_tiers
    from .grounding import current_rows

    return {
        (r["id"], r["version"]): r["checksum"]
        for r in current_rows(db, access_tiers(db, session["id"]))
    }


def summary(row, allowed):
    refs = [
        SourceRef(id=c["id"], version=c["version"], checksum=c["checksum"])
        for c in (row["citations"] or [])
        if allowed.get((c.get("id"), c.get("version"))) == c.get("checksum")
        and c.get("checksum") is not None
    ][:24]
    reason = row["finish_reason"]
    decision = (
        reason
        if reason
        in {
            "ACTION_COMMITTED",
            "ACTION_ALREADY_COMMITTED",
            "REVIEW_CREATED",
            "WAIT_CONFIRM",
        }
        else row["ground_decision"] or reason
    )
    usage = row["usage_source"] == "provider"
    return TraceSummary(
        trace_id=row["id"],
        session_id=row["session_id"],
        turn_id=row["turn_id"],
        retry_of=row["retry_of"],
        status=row["status"],
        response_kind=row["response_kind"],
        mode=row["mode"],
        created_at=row["created_at"],
        completed_at=row["completed_at"],
        execution_mode=row["execution_mode"]
        if row["execution_mode"] in {"runtime", "controlled_test"}
        else "historical",
        duration_ms=row["duration_ms"],
        timing_source="monotonic" if row["duration_ms"] is not None else "unavailable",
        legacy_wall_ms=row["total_ms"],
        decision=decision if decision in DECISIONS else None,
        error_class=row["error_code"]
        if row["error_code"] in ERROR_HINTS
        else "other"
        if row["error_code"]
        else None,
        recovery_hint=ERROR_HINTS.get(row["error_code"]),
        last_sequence=row["last_sequence"],
        sources=refs,
        usage_source="provider" if usage else "unavailable",
        input_tokens=row["input_tokens"] if usage else None,
        output_tokens=row["output_tokens"] if usage else None,
        total_tokens=row["total_tokens"] if usage else None,
        paid_rate_estimate_usd=row["paid_estimate_usd"] if usage else None,
    )


def scope(db, session_id, owner):
    # Database enforcement protects against accidental future writes in this reader.
    db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    return owned(db, session_id, owner)


def page(db, session_id, owner, limit=20, cursor=None, status=None, query=""):
    session = scope(db, session_id, owner)
    where = "r.session_id=%s AND r.generation=%s"
    args = [session_id, session["generation"]]
    if status:
        where += " AND r.status=%s"
        args.append(status)
    if query:
        where += " AND (r.id::text LIKE %s OR r.response_kind LIKE %s OR coalesce(r.error_code,'') LIKE %s)"
        escaped = (
            query.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        )
        args.extend(["%" + escaped + "%"] * 3)
    stats = db.execute(
        """SELECT count(*) AS sample_size,
        count(*) FILTER (WHERE status='completed') AS completed,
        count(*) FILTER (WHERE status='failed') AS failed,
        count(*) FILTER (WHERE status='cancelled') AS cancelled,
        count(*) FILTER (WHERE status IN ('pending','running')) AS active,
        count(*) FILTER (WHERE status='completed' AND trace_clock->>'valid'='true' AND trace_clock->>'duration_ms' IS NOT NULL) AS measured_count,
        percentile_cont(0.5) WITHIN GROUP (ORDER BY (trace_clock->>'duration_ms')::integer) FILTER (WHERE status='completed' AND trace_clock->>'valid'='true') AS p50_ms,
        percentile_cont(0.95) WITHIN GROUP (ORDER BY (trace_clock->>'duration_ms')::integer) FILTER (WHERE status='completed' AND trace_clock->>'valid'='true') AS p95_ms
        FROM supportloop.runs r WHERE """
        + where,
        args,
    ).fetchone()
    if cursor:
        position = db.execute(
            "SELECT created_at,id FROM supportloop.runs WHERE id=%s AND session_id=%s AND generation=%s",
            (cursor, session_id, session["generation"]),
        ).fetchone()
        if not position:
            raise HTTPException(404, "Trace cursor unavailable in this session.")
        where += " AND (r.created_at,r.id)<(%s,%s)"
        args.extend([position["created_at"], position["id"]])
    rows = db.execute(
        SELECT + "WHERE " + where + " ORDER BY r.created_at DESC,r.id DESC LIMIT %s",
        [*args, limit + 1],
    ).fetchall()
    allowed = permitted_sources(db, session)
    return TracePage(
        items=[summary(r, allowed) for r in rows[:limit]],
        next_cursor=rows[limit - 1]["id"] if len(rows) > limit else None,
        stats=TraceStats(**stats),
    )


def terminal(db, session, run_id):
    row = db.execute(
        SELECT + "WHERE r.id=%s AND r.session_id=%s AND r.generation=%s",
        (run_id, session["id"], session["generation"]),
    ).fetchone()
    if not row:
        raise HTTPException(404, "Recorded trace unavailable in this session.")
    if row["status"] in ("pending", "running"):
        raise HTTPException(
            409,
            "This run is active. Finish or stop it in the conversation, then open its recording.",
        )
    return row


def safe_event(envelope, run, allowed):
    kind, payload = envelope["type"], envelope["payload"]
    kind = kind if kind in KINDS else "unknown.recorded"
    # Never return raw token fragments, prompt text, tool details or provider errors.
    tool = payload.get("name") if kind.startswith("tool.") else None
    if tool and tool not in TOOLS:
        tool = "recorded_tool"
    allowed_ids = {ident for ident, _ in allowed}
    ids = sorted(
        {
            x
            for x in payload.get("source_ids", []) + payload.get("provenance", [])
            if SOURCE_ID.fullmatch(x) and x in allowed_ids
        }
    )[:24]
    try:
        trace = (
            TraceStamp.model_validate(envelope["trace"])
            if envelope.get("trace")
            else None
        )
        if trace and trace.trace_id != run["id"]:
            trace = None
    except ValueError:
        trace = None
    if trace:
        trace = trace.model_copy(
            update={
                "source_ids": [x for x in trace.source_ids if x in allowed_ids],
                "decision": trace.decision if trace.decision in DECISIONS else None,
            }
        )
    if kind.startswith("tool."):
        label = f"{tool.replace('_', ' ')} · {kind.split('.')[1]}"
    elif kind.startswith("step."):
        step = payload.get("step_id")
        step = (
            step if step in {"context", "answer", "verification"} else "recorded step"
        )
        label = step + " · " + kind.split(".")[1]
    elif kind.startswith("answer."):
        label = (
            "Answer progress recorded; text excluded"
            if kind == "answer.delta"
            else "Approved answer completed; text excluded"
        )
    elif kind == "usage.updated":
        label = (
            "Provider usage recorded"
            if payload.get("source") == "provider"
            else "Provider usage unavailable"
        )
    else:
        label = "Run " + kind.split(".")[-1]
    return RecordedEvent(
        sequence=envelope["sequence"],
        timestamp=envelope["timestamp"],
        type=kind,
        label=label,
        trace=trace,
        tool=tool,
        attempt=payload.get("attempt") if tool else None,
        source_ids=ids,
    )


def recording(db, session_id, owner, run_id, after=0, limit=100):
    session = scope(db, session_id, owner)
    row = terminal(db, session, run_id)
    if after > row["last_sequence"]:
        raise HTTPException(422, "Sequence is beyond this recording.")
    rows = db.execute(
        "SELECT payload FROM supportloop.run_events WHERE run_id=%s AND sequence>%s AND sequence<=%s ORDER BY sequence LIMIT %s",
        (run_id, after, row["last_sequence"], limit + 1),
    ).fetchall()
    allowed = permitted_sources(db, session)
    events = [safe_event(r["payload"], row, allowed) for r in rows[:limit]]
    return TraceRecording(
        summary=summary(row, allowed),
        events=events,
        next_after=events[-1].sequence if len(rows) > limit else None,
        snapshot_sequence=row["last_sequence"],
    )


def export_summary(db, session_id, owner, run_id, format):
    session = scope(db, session_id, owner)
    result = summary(terminal(db, session, run_id), permitted_sources(db, session))
    if format == "json":
        return result.model_dump_json(indent=2)
    data = result.model_dump(mode="json")
    columns = [
        "trace_id",
        "session_id",
        "status",
        "response_kind",
        "execution_mode",
        "created_at",
        "duration_ms",
        "timing_source",
        "decision",
        "error_class",
        "usage_source",
        "input_tokens",
        "output_tokens",
        "total_tokens",
    ]
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(columns)
    writer.writerow([data[k] for k in columns])
    return stream.getvalue()
