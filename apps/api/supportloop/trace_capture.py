"""Metadata on the existing durable event, bounded to 24 process-local spans."""

import re
import time
from uuid import uuid4, uuid5

from .trace_models import TraceStamp

CLOCK_ID = str(uuid4())
SOURCE_ID = re.compile(r"[A-Z][A-Z0-9-]{0,39}\Z")
DECISIONS = {
    "answer",
    "clarify",
    "escalate",
    "ACTION_COMMITTED",
    "REVIEW_CREATED",
    "VERIFY_REQUIRED",
    "NEEDS_REFERENCE",
    "PROPOSAL_CREATED",
    "WAIT_CONFIRM",
    "ACTION_ALREADY_COMMITTED",
    "CLARIFY_SPEECH",
    "STOP",
    "MAX_TOKENS",
    "OUTPUT_LIMIT",
}


def capture(run, kind, payload):
    clock = dict(run.get("trace_clock") or {})
    now = time.monotonic_ns()
    if not clock:
        clock = {
            "clock_id": CLOCK_ID,
            "valid": kind == "run.started",
            "origin": now,
            "last_ms": 0,
            "spans": {},
            "execution_mode": run.get("trace_execution_mode", "runtime"),
        }
    if clock.get("clock_id") != CLOCK_ID:
        clock["valid"] = False
    elapsed = (
        max(clock.get("last_ms", 0), (now - clock["origin"]) // 1_000_000)
        if clock["valid"]
        else None
    )
    root = run["id"]
    parent = root
    if kind.startswith("run."):
        key, span, parent = "run", root, None
    elif kind.startswith("tool."):
        key = f"tool:{payload['name']}:{payload['attempt']}"
        span = uuid5(root, key)
        if "step:answer" in clock["spans"]:
            parent = uuid5(root, "step:answer")
    elif kind.startswith("step."):
        key = "step:" + payload["step_id"]
        span = uuid5(root, key)
    else:
        key, span = "step:answer", uuid5(root, "step:answer")
    if kind.endswith(".started") and len(clock["spans"]) < 24 and clock["valid"]:
        clock["spans"].setdefault(key, now)
    duration = None
    if (
        kind.endswith((".completed", ".failed", ".cancelled"))
        and clock["valid"]
        and key in clock["spans"]
    ):
        duration = max(0, (now - clock["spans"][key]) // 1_000_000)
    if elapsed is not None:
        clock["last_ms"] = elapsed
    if kind in {"run.completed", "run.failed", "run.cancelled"}:
        clock["duration_ms"] = duration
    run["trace_clock"] = clock
    plan = run.get("grounding") or {}
    decision = plan.get("decision") or run.get("finish_reason")
    sources = {
        c["id"]
        for c in plan.get("citations", [])
        if SOURCE_ID.fullmatch(c.get("id", ""))
    }
    sources.update(x for x in payload.get("source_ids", []) if SOURCE_ID.fullmatch(x))
    sources.update(x for x in payload.get("provenance", []) if SOURCE_ID.fullmatch(x))
    return TraceStamp(
        trace_id=root,
        span_id=span,
        parent_span_id=parent,
        elapsed_ms=elapsed,
        duration_ms=duration,
        timing_source="monotonic" if elapsed is not None else "unavailable",
        execution_mode=clock.get("execution_mode", "historical"),
        decision=decision if decision in DECISIONS else None,
        source_ids=sorted(sources)[:24],
        authorization="exact_confirmation_checked"
        if run.get("finish_reason") == "ACTION_COMMITTED"
        else "canonical_sources_checked"
        if plan.get("citations")
        else "owner_scoped",
        provider_status="not_used"
        if run["response_kind"] != "model"
        or run.get("failure_mode")
        or run.get("error_code") in {"configuration", "quota"}
        else kind.split(".")[1]
        if kind in {"run.completed", "run.failed", "run.cancelled"}
        else "not_recorded",
    )
