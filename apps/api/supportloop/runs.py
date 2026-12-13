"""Durable run ownership, replay, bounded generation and cancellation."""

import asyncio
import json
import os
import re
import time
from contextlib import aclosing
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from psycopg.types.json import Jsonb
from pydantic import TypeAdapter

from .models import RunEvent, RunView
from .provider import (
    Delta,
    ERRORS,
    Finished,
    GeminiProvider,
    PROMPT_VERSION,
    SYSTEM,
    ProviderFailure,
    Usage,
    needs_policy,
    redact,
)
from .grounding import embed, search, decide, verify, render
from .sessions import fingerprint, owned, record, replay, updated

ACTIVE = ("pending", "running")
EVENT = TypeAdapter(RunEvent)


def view(row):
    return RunView.model_validate({key: row[key] for key in RunView.model_fields})


def event(db, run, kind, payload):
    run["last_sequence"] += 1
    from .trace_capture import capture

    stamp = None if kind == "answer.delta" else capture(run, kind, payload)
    envelope = EVENT.validate_python(
        {
            "trace": stamp,
            "schemaVersion": 1,
            "sessionId": run["session_id"],
            "runId": run["id"],
            "turnId": run["turn_id"],
            "sequence": run["last_sequence"],
            "timestamp": datetime.now(timezone.utc),
            "type": kind,
            "payload": payload,
        }
    )
    db.execute(
        "INSERT INTO supportloop.run_events(run_id,sequence,type,payload) VALUES (%s,%s,%s,%s)",
        (
            run["id"],
            run["last_sequence"],
            kind,
            Jsonb(envelope.model_dump(mode="json")),
        ),
    )
    db.execute(
        "UPDATE supportloop.runs SET last_sequence=%s,lease_at=now(),trace_clock=%s WHERE id=%s",
        (run["last_sequence"], Jsonb(run["trace_clock"]), run["id"]),
    )


def finish_locked(db, session, run, status, code=None, reason=None):
    """Caller owns the session lock. Completion and assistant persistence are atomic."""
    if run["status"] not in ACTIVE:
        return
    current = (
        session["version"] == run["version"]
        and session["generation"] == run["generation"]
        and session["mode"] == run["mode"]
    )
    if run["output_text"] and current:
        db.execute(
            """INSERT INTO supportloop.messages(id,session_id,generation,ordinal,role,text,mode,status,run_id,citations)
               VALUES (%s,%s,%s,%s,'assistant',%s,%s,%s,%s,%s) ON CONFLICT (id) DO NOTHING""",
            (
                run["assistant_id"],
                run["session_id"],
                run["generation"],
                session["version"] + 1,
                run["output_text"],
                run["mode"],
                "completed" if status == "completed" else "interrupted",
                run["id"],
                Jsonb(run.get("grounding", {}).get("citations", [])),
            ),
        )
    detail = ERRORS.get(code)
    db.execute(
        """UPDATE supportloop.runs SET status=%s,error_code=%s,error_detail=%s,finish_reason=%s,
           completed_at=now(),total_ms=(extract(epoch FROM (now()-created_at))*1000)::int WHERE id=%s""",
        (status, code, detail, reason, run["id"]),
    )
    if status != "completed":
        db.execute(
            "UPDATE supportloop.action_proposals SET status='cancelled' WHERE run_id=%s AND status='pending'",
            (run["id"],),
        )
    run["finish_reason"] = reason
    run["error_code"] = code
    if status == "completed":
        event(db, run, "step.completed", {"step_id": "answer", "label": "Answer ready"})
        event(
            db,
            run,
            "answer.completed",
            {
                "text": run["output_text"],
                "source_ids": [
                    c["id"] for c in run.get("grounding", {}).get("citations", [])
                ],
            },
        )
    elif status == "failed":
        event(db, run, "step.failed", {"step_id": "answer", "label": detail})
    event(db, run, "run." + status, {"detail": detail})
    if current:
        from .tickets import from_run

        from_run(db, session, run, status, reason, code)
        updated(db, session["id"])


def cancel_active(db, session, code=None):
    run = db.execute(
        "SELECT * FROM supportloop.runs WHERE session_id=%s AND status IN ('pending','running') FOR UPDATE",
        (session["id"],),
    ).fetchone()
    if run:
        finish_locked(db, session, run, "cancelled", code)
    return run["id"] if run else None


class RunEngine:
    def __init__(self, pool, provider=None):
        self.pool = pool
        self.provider = provider or GeminiProvider()
        self.trace_execution_mode = (
            "runtime"
            if isinstance(self.provider, GeminiProvider)
            else "controlled_test"
        )
        self.loop = asyncio.get_running_loop()
        self.worker_id = uuid4()
        self.tasks = {}
        self.daily_limit = min(
            100, max(1, int(os.getenv("MODEL_REQUESTS_PER_DAY", "100")))
        )

    @property
    def failure_controls(self):
        return (
            os.getenv("APP_ENV") != "production"
            and os.getenv("ENABLE_DEMO_FAILURES") == "yes"
        )

    def start(self, run_id):
        self.loop.call_soon_threadsafe(self._start, run_id)

    def _start(self, run_id):
        if run_id in self.tasks:
            return
        task = self.loop.create_task(self.generate(run_id))
        self.tasks[run_id] = task
        task.add_done_callback(lambda _: self.tasks.pop(run_id, None))

    def signal_cancel(self, run_id):
        if run_id:

            def cancel():
                task = self.tasks.get(run_id)
                if task:
                    task.cancel()

            self.loop.call_soon_threadsafe(cancel)

    async def close(self):
        tasks = list(self.tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def recover_stale(self):
        with self.pool.connection() as db:
            ids = db.execute(
                """SELECT session_id FROM supportloop.runs WHERE status IN ('pending','running')
                   AND lease_at < now()-interval '90 seconds' ORDER BY session_id"""
            ).fetchall()
            for item in ids:
                session = db.execute(
                    "SELECT * FROM supportloop.sessions WHERE id=%s FOR UPDATE",
                    (item["session_id"],),
                ).fetchone()
                run = db.execute(
                    """SELECT * FROM supportloop.runs WHERE session_id=%s AND status IN ('pending','running')
                       AND lease_at<now()-interval '90 seconds' FOR UPDATE""",
                    (item["session_id"],),
                ).fetchone()
                if session and run:
                    finish_locked(db, session, run, "failed", "interrupted")

    def reserve(
        self,
        session_id,
        owner,
        body,
        retry_id=None,
        *,
        voice=False,
        voice_turn_id=None,
        voice_epoch=None,
    ):
        self.recover_stale()
        kind = "retry" if retry_id else "run"
        if (
            getattr(body, "failure_mode", None) or getattr(body, "tool_failure", None)
        ) and not self.failure_controls:
            raise HTTPException(403, "Failure controls are disabled.")
        with self.pool.connection() as db:
            # Global admission and session mutations always take locks in this order.
            db.execute("SELECT pg_advisory_xact_lock(904802)")
            session = owned(db, session_id, owner, lock=True)
            previous = db.execute(
                "SELECT * FROM supportloop.operations WHERE session_id=%s AND request_id=%s",
                (session_id, body.request_id),
            ).fetchone()
            if previous:
                expected = fingerprint(body)
                if previous["kind"] != kind or previous["fingerprint"] != expected:
                    raise HTTPException(
                        409, "This request ID was used for another operation."
                    )
                run = db.execute(
                    "SELECT * FROM supportloop.runs WHERE id=%s AND session_id=%s",
                    (previous["result"]["run_id"], session_id),
                ).fetchone()
                if not run:
                    raise HTTPException(410, "This run was cleared by a session reset.")
                if retry_id and str(run["retry_of"]) != str(retry_id):
                    raise HTTPException(409, "The retry refers to another run.")
                return run
            replay(db, session, body, kind)
            if session["control_mode"] != "ai":
                raise HTTPException(
                    409,
                    "A simulated human agent controls this conversation. Send a ticket message or wait for return to AI.",
                )
            if voice_epoch is not None and session["voice_epoch"] != voice_epoch:
                raise HTTPException(409, "This voice connection is obsolete.")
            if session["mode"] != ("voice" if voice else "chat"):
                raise HTTPException(
                    409, "Return to chat before starting a model response."
                )
            if db.execute(
                "SELECT id FROM supportloop.runs WHERE session_id=%s AND status IN ('pending','running')",
                (session_id,),
            ).fetchone():
                raise HTTPException(
                    409, "Stop the current answer before starting another."
                )
            if (
                db.execute(
                    "SELECT count(*) AS n FROM supportloop.runs WHERE status IN ('pending','running')"
                ).fetchone()["n"]
                >= 2
            ):
                raise HTTPException(
                    429, "Both demo model slots are busy. Try again shortly."
                )
            if retry_id:
                old = db.execute(
                    "SELECT * FROM supportloop.runs WHERE id=%s AND session_id=%s",
                    (retry_id, session_id),
                ).fetchone()
                if (
                    not old
                    or (
                        old["status"] not in ("failed", "cancelled")
                        and old["finish_reason"]
                        not in ("VERIFY_REQUIRED", "NEEDS_REFERENCE")
                    )
                    or old["generation"] != session["generation"]
                ):
                    raise HTTPException(409, "This answer is not available for retry.")
                latest = db.execute(
                    "SELECT id FROM supportloop.runs WHERE session_id=%s ORDER BY version DESC LIMIT 1",
                    (session_id,),
                ).fetchone()
                if latest["id"] != retry_id:
                    raise HTTPException(
                        409,
                        "A later response exists. Retry the latest failed answer or send a new question.",
                    )
                turn_id = old["turn_id"]
            else:
                if not body.text.strip() or body.mode != session["mode"]:
                    raise HTTPException(422, "Write a message in the current mode.")
                count = db.execute(
                    "SELECT count(*) AS n FROM supportloop.messages WHERE session_id=%s AND role='user'",
                    (session_id,),
                ).fetchone()["n"]
                if count >= 20:
                    raise HTTPException(
                        429, "This demo has 20 questions. Reset it to continue."
                    )
                turn_id = voice_turn_id or uuid4()
                db.execute(
                    """INSERT INTO supportloop.messages(id,session_id,generation,ordinal,role,text,mode,status)
                       VALUES (%s,%s,%s,%s,'user',%s,%s,'saved')""",
                    (
                        turn_id,
                        session_id,
                        session["generation"],
                        session["version"] + 1,
                        body.text,
                        session["mode"],
                    ),
                )
            messages = db.execute(
                """SELECT role,text FROM supportloop.messages WHERE session_id=%s
                   AND (status='completed' OR id=%s OR role='user') ORDER BY ordinal DESC LIMIT 12""",
                (session_id, turn_id),
            ).fetchall()[::-1]
            prompt = [
                {
                    "role": "model" if m["role"] == "assistant" else "user",
                    "parts": [{"text": redact(m["text"][:2000])}],
                }
                for m in messages
            ]
            prompt.insert(0, {"role": "system", "parts": [{"text": redact(SYSTEM)}]})
            # Retry context must end at the original user question, not a previous assistant reply.
            if retry_id:
                original = db.execute(
                    "SELECT text FROM supportloop.messages WHERE id=%s", (turn_id,)
                ).fetchone()
                messages.append({"role": "user", "text": original["text"]})
                prompt.append(
                    {
                        "role": "user",
                        "parts": [{"text": redact(original["text"][:2000])}],
                    }
                )
            latest = messages[-1]["text"]
            earlier = [m["text"] for m in messages[:-1] if m["role"] == "user"]
            followup = bool(
                re.search(
                    r"\b(that|those|same|what about|how about)\b",
                    latest,
                    re.I,
                )
            )
            grounding_query = latest
            if (
                not needs_policy(latest)
                and followup
                and earlier
                and needs_policy(earlier[-1])
            ):
                grounding_query = earlier[-1] + "\nFollow-up: " + latest
            # Route only the current topic and explicit contextual follow-ups.
            response_kind = "grounded" if needs_policy(grounding_query) else "model"
            from .account_tools import workflow_requested, invalidate

            if workflow_requested(latest):
                response_kind = "tools"
            if voice and response_kind == "model":
                response_kind = "grounded"
            invalidate(db, session_id)
            session = updated(db, session_id)
            run = db.execute(
                """INSERT INTO supportloop.runs(id,session_id,turn_id,version,generation,mode,status,model,prompt,
                   response_kind,retry_of,failure_mode,prompt_version)
                   VALUES (%s,%s,%s,%s,%s,%s,'pending',%s,%s,%s,%s,%s,%s) RETURNING *""",
                (
                    uuid4(),
                    session_id,
                    turn_id,
                    session["version"],
                    session["generation"],
                    session["mode"],
                    self.provider.model if response_kind == "model" else None,
                    Jsonb(prompt),
                    response_kind,
                    retry_id,
                    getattr(body, "failure_mode", None),
                    PROMPT_VERSION,
                ),
            ).fetchone()
            if getattr(body, "tool_failure", None):
                db.execute(
                    "UPDATE supportloop.runs SET tool_failure=%s WHERE id=%s",
                    (body.tool_failure, run["id"]),
                )
            if response_kind == "grounded":
                db.execute(
                    "UPDATE supportloop.runs SET grounding=%s WHERE id=%s",
                    (
                        Jsonb(
                            {
                                "query": redact(grounding_query[:2000]),
                                "clarify_only": voice
                                and not needs_policy(grounding_query),
                            }
                        ),
                        run["id"],
                    ),
                )
            record(db, session_id, body, kind, {"run_id": str(run["id"])})
            return run

    def get(self, run_id, owner):
        with self.pool.connection() as db:
            row = db.execute(
                """SELECT r.* FROM supportloop.runs r JOIN supportloop.sessions s ON s.id=r.session_id
                   WHERE r.id=%s AND s.owner_hash=%s AND s.expires_at>now() AND s.created_at>now()-interval '7 days'""",
                (run_id, owner),
            ).fetchone()
        if not row:
            raise HTTPException(404, "Run unavailable.")
        if (
            row["status"] in ACTIVE
            and (datetime.now(timezone.utc) - row["lease_at"]).total_seconds() > 90
        ):
            self.recover_stale()
            return self.get(run_id, owner)
        return row

    def claim(self, run_id):
        with self.pool.connection() as db:
            hint = db.execute(
                "SELECT session_id FROM supportloop.runs WHERE id=%s", (run_id,)
            ).fetchone()
            if not hint:
                return None
            session = db.execute(
                "SELECT * FROM supportloop.sessions WHERE id=%s FOR UPDATE",
                (hint["session_id"],),
            ).fetchone()
            run = db.execute(
                "SELECT * FROM supportloop.runs WHERE id=%s FOR UPDATE", (run_id,)
            ).fetchone()
            if run["status"] != "pending":
                return None
            if (
                session["control_mode"] != "ai"
                or session["version"] != run["version"]
                or session["generation"] != run["generation"]
                or session["expires_at"] <= datetime.now(timezone.utc)
                or session["created_at"]
                <= datetime.now(timezone.utc) - timedelta(days=7)
            ):
                finish_locked(db, session, run, "cancelled")
                return None
            db.execute(
                "UPDATE supportloop.runs SET status='running',worker_id=%s,lease_at=now() WHERE id=%s",
                (self.worker_id, run_id),
            )
            run["trace_execution_mode"] = self.trace_execution_mode
            event(db, run, "run.started", {"detail": None})
            event(
                db,
                run,
                "step.started",
                {"step_id": "context", "label": "Restoring conversation context"},
            )
            event(
                db,
                run,
                "step.completed",
                {"step_id": "context", "label": "Conversation context ready"},
            )
            event(
                db,
                run,
                "step.started",
                {
                    "step_id": "answer",
                    "label": (
                        f"Simulating a model {run['failure_mode']}"
                        if run["failure_mode"]
                        else "Retrieving applicable public policy evidence"
                        if run["response_kind"] == "grounded"
                        else "Running verified fictional account tools"
                        if run["response_kind"] == "tools"
                        else f"Generating with {self.provider.model}"
                    ),
                },
            )
            return run

    def reserve_budget(self):
        with self.pool.connection() as db:
            from .resilience import reserve_dispatch

            return reserve_dispatch(db, "text", limit=self.daily_limit)

    def write(
        self,
        run_id,
        text="",
        ttft=None,
        usage=None,
        final=None,
        code=None,
        reason=None,
        grounding=None,
    ):
        with self.pool.connection() as db:
            hint = db.execute(
                "SELECT session_id FROM supportloop.runs WHERE id=%s", (run_id,)
            ).fetchone()
            if not hint:
                return False
            session = db.execute(
                "SELECT * FROM supportloop.sessions WHERE id=%s FOR UPDATE",
                (hint["session_id"],),
            ).fetchone()
            run = db.execute(
                "SELECT * FROM supportloop.runs WHERE id=%s FOR UPDATE", (run_id,)
            ).fetchone()
            if run["status"] not in ACTIVE:
                return False
            if (
                session["control_mode"] != "ai"
                or session["version"] != run["version"]
                or session["generation"] != run["generation"]
                or session["mode"] != run["mode"]
                or session["expires_at"] <= datetime.now(timezone.utc)
                or session["created_at"]
                <= datetime.now(timezone.utc) - timedelta(days=7)
            ):
                finish_locked(db, session, run, "cancelled")
                return False
            if grounding is not None:
                event(
                    db,
                    run,
                    "step.started",
                    {
                        "step_id": "verification",
                        "label": "Checking canonical passages and public access",
                    },
                )
                from .account_tools import access_tiers

                if (
                    grounding.get("private")
                    and len(access_tiers(db, run["session_id"])) == 1
                    and not db.execute(
                        "SELECT verified FROM supportloop.customer_snapshots WHERE session_id=%s",
                        (run["session_id"],),
                    ).fetchone()["verified"]
                ) or not verify(db, grounding, access_tiers(db, run["session_id"])):
                    grounding = {
                        "decision": "escalate",
                        "detail": "The policy evidence changed before release. Please retry or request simulated specialist review.",
                        "citations": [],
                    }
                text = render(grounding)
                run["grounding"] = grounding
                db.execute(
                    "UPDATE supportloop.runs SET grounding=%s WHERE id=%s",
                    (Jsonb(grounding), run_id),
                )
                event(
                    db,
                    run,
                    "step.completed",
                    {
                        "step_id": "verification",
                        "label": "Canonical passages and access verified"
                        if grounding["citations"]
                        else "Withholding unsupported policy claims",
                    },
                )
            if text:
                text = text[: 4000 - len(run["output_text"])]
                run["output_text"] += text
                db.execute(
                    """UPDATE supportloop.runs SET output_text=%s,provider_ttft_ms=coalesce(provider_ttft_ms,%s),
                       release_ms=coalesce(release_ms,(extract(epoch FROM (now()-created_at))*1000)::int)
                       WHERE id=%s""",
                    (run["output_text"], ttft, run_id),
                )
                event(
                    db,
                    run,
                    "answer.delta",
                    {
                        "text": text,
                        "source_ids": [
                            c["id"]
                            for c in run.get("grounding", {}).get("citations", [])
                        ],
                    },
                )
            if usage:
                estimate = None
                if usage.input_tokens is not None and usage.total_tokens is not None:
                    estimate = (
                        usage.input_tokens * 0.25
                        + max(0, usage.total_tokens - usage.input_tokens) * 1.5
                    ) / 1_000_000
                db.execute(
                    """UPDATE supportloop.runs SET input_tokens=%s,output_tokens=%s,total_tokens=%s,
                       paid_estimate_usd=%s,usage_source='provider' WHERE id=%s""",
                    (
                        usage.input_tokens,
                        usage.output_tokens,
                        usage.total_tokens,
                        estimate,
                        run_id,
                    ),
                )
                event(
                    db,
                    run,
                    "usage.updated",
                    {
                        "input_tokens": usage.input_tokens,
                        "output_tokens": usage.output_tokens,
                        "total_tokens": usage.total_tokens,
                        "paid_estimate_usd": estimate,
                        "source": "provider",
                    },
                )
            if final:
                finish_locked(db, session, run, final, code, reason)
            return True

    async def generate(self, run_id):
        try:
            run = await asyncio.to_thread(self.claim, run_id)
            if not run:
                return
            if run["failure_mode"]:
                await asyncio.sleep(0.2)
                raise ProviderFailure(run["failure_mode"])
            if run["response_kind"] == "tools":
                from .account_tools import Workflow

                async with asyncio.timeout(35):
                    plan, reason = await Workflow(self, run).run_flow()
                    await asyncio.to_thread(
                        self.write,
                        run_id,
                        grounding=plan,
                        final="completed",
                        reason=reason,
                    )
                return
            if run["response_kind"] == "grounded":
                if run["grounding"].get("clarify_only"):
                    plan = {
                        "decision": "clarify",
                        "detail": "I could not match that speech to a supported LoopDesk topic. Please repeat the policy name, or return to chat to type your question. No account action was taken.",
                        "citations": [],
                    }
                    await asyncio.to_thread(
                        self.write,
                        run_id,
                        grounding=plan,
                        final="completed",
                        reason="CLARIFY_SPEECH",
                    )
                    return
                query = (
                    run["grounding"].get("query")
                    or run["prompt"][-1]["parts"][0]["text"]
                )
                async with asyncio.timeout(35):
                    vectors = await embed(self.pool, [query], "RETRIEVAL_QUERY")

                    def retrieve():
                        with self.pool.connection() as db:
                            from .account_tools import access_tiers

                            return decide(
                                query,
                                search(
                                    db,
                                    query,
                                    vectors[0],
                                    access_tiers(db, run["session_id"]),
                                ),
                            )

                    plan = await asyncio.to_thread(retrieve)
                    await asyncio.to_thread(
                        self.write,
                        run_id,
                        grounding=plan,
                        final="completed",
                        reason=plan["decision"].upper(),
                    )
                return
            if not self.provider.configured:
                raise ProviderFailure("configuration")
            if self.provider.counts_quota and not await asyncio.to_thread(
                self.reserve_budget
            ):
                raise ProviderFailure("quota")
            start = time.perf_counter()
            pending, accumulated, ttft, usage, reason = "", "", None, None, None
            last_flush = start
            async with asyncio.timeout(40):
                async with aclosing(self.provider.stream(run["prompt"])) as stream:
                    async for item in stream:
                        if isinstance(item, Delta):
                            if ttft is None:
                                ttft = round((time.perf_counter() - start) * 1000)
                            chunk = item.text[: 4000 - len(accumulated)]
                            accumulated += chunk
                            pending += chunk
                            if not chunk:
                                reason = "OUTPUT_LIMIT"
                                break
                            if (
                                len(pending) >= 64
                                or time.perf_counter() - last_flush >= 0.12
                                or len(accumulated) == len(chunk)
                            ):
                                if not await asyncio.to_thread(
                                    self.write, run_id, text=pending, ttft=ttft
                                ):
                                    return
                                pending = ""
                                last_flush = time.perf_counter()
                        elif isinstance(item, Usage):
                            usage = item
                        elif isinstance(item, Finished):
                            reason = item.reason
            if reason is None or not accumulated.strip():
                raise ProviderFailure("blocked")
            await asyncio.to_thread(
                self.write,
                run_id,
                text=pending,
                ttft=ttft,
                usage=usage,
                final="completed",
                reason=reason,
            )
        except asyncio.CancelledError:
            await self._finish_safely(run_id, "cancelled")
        except TimeoutError:
            await self._finish_safely(run_id, "failed", "timeout")
        except ProviderFailure as exc:
            await self._finish_safely(run_id, "failed", exc.code)
        except Exception:
            # Transport/database exception text may contain credentials. Never log it.
            await self._finish_safely(run_id, "failed", "unavailable")

    async def _finish_safely(self, run_id, status, code=None):
        try:
            await asyncio.to_thread(self.write, run_id, final=status, code=code)
        except Exception:
            # Lazy recovery marks expired leases after storage becomes reachable again.
            pass

    def events(self, run_id, owner, after):
        run = self.get(run_id, owner)
        with self.pool.connection() as db:
            rows = db.execute(
                "SELECT payload FROM supportloop.run_events WHERE run_id=%s AND sequence>%s ORDER BY sequence LIMIT 100",
                (run_id, after),
            ).fetchall()
        return run, [row["payload"] for row in rows]

    def response(self, run, owner, after=0):
        if after > run["last_sequence"]:
            raise HTTPException(409, "The replay cursor is beyond this run.")

        async def stream():
            cursor = after
            heartbeat = time.monotonic()
            while True:
                try:
                    current, events = await asyncio.to_thread(
                        self.events, run["id"], owner, cursor
                    )
                except Exception:
                    return
                for item in events:
                    cursor = item["sequence"]
                    yield f"id: {run['id']}:{cursor}\ndata: {json.dumps(item)}\n\n"
                if (
                    current["status"] not in ACTIVE
                    and cursor >= current["last_sequence"]
                ):
                    break
                if time.monotonic() - heartbeat > 10:
                    yield ": heartbeat\n\n"
                    heartbeat = time.monotonic()
                await asyncio.sleep(0.2)

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-store, no-transform",
                "X-Accel-Buffering": "no",
                "X-Run-Id": str(run["id"]),
                "X-Run-Status": run["status"],
            },
        )
