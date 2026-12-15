import asyncio
import hashlib
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta
from uuid import UUID, uuid4
from typing import Literal

import psycopg
from pydantic import TypeAdapter
from fastapi import WebSocket, Depends, FastAPI, HTTPException, Request, Response, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from psycopg.types.json import Jsonb
from psycopg_pool import PoolTimeout
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .database import ROOT, make_pool
from .resilience import BodyLimitMiddleware, RequestLimiter, usage, retention_enabled
from .sessions import (
    COOKIE,
    COOKIE_SECONDS,
    FIXTURES,
    credential,
    owned,
    record,
    replay,
    scenario,
    state,
    updated,
)
from .runs import RunEngine, cancel_active, view
from .trace_models import TracePage, TraceRecording
from .models import (
    Capabilities,
    CreateSession,
    ResetSession,
    RunEvent,
    SaveMessage,
    Scenario,
    Session,
    SetMode,
    Trace,
    StartRun,
    RunView,
    Mutation,
    VerifyIdentity,
    ConfirmAction,
    ChallengeCard,
    ReferenceStatus,
    Ticket,
    RequestHandoff,
    AgentAccess,
    AgentAccessRequest,
    AgentWorkspace,
    TicketCommand,
)


def create_app(provider=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.pool = make_pool()
        app.state.pool.open()
        app.state.engine = RunEngine(app.state.pool, provider)
        from .voice import VoiceService

        app.state.voice = VoiceService(app.state.pool, app.state.engine)

        async def reconcile():
            while True:
                try:
                    await asyncio.to_thread(app.state.engine.recover_stale)
                    app.state.reconciliation = "healthy"
                except (psycopg.Error, PoolTimeout):
                    app.state.reconciliation = "storage unavailable"
                await asyncio.sleep(30)

        app.state.reconciliation = "starting"
        maintenance = asyncio.create_task(reconcile())
        try:
            yield
        finally:
            maintenance.cancel()
            await asyncio.gather(maintenance, return_exceptions=True)
            await app.state.voice.close()
            await app.state.engine.close()
            app.state.pool.close()

    app = FastAPI(
        title="SupportLoop API",
        version="0.7.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    from .schema_compat import preserve_validation_schema

    preserve_validation_schema(app)
    origin = (
        os.getenv("APP_ORIGIN")
        or os.getenv("RENDER_EXTERNAL_URL")
        or "http://127.0.0.1:48240"
    ).rstrip("/")
    from urllib.parse import urlsplit

    hostname = urlsplit(origin).hostname
    if not hostname or urlsplit(origin).scheme not in ("http", "https"):
        raise RuntimeError("APP_ORIGIN must be an HTTP(S) origin")
    production = os.getenv("APP_ENV") == "production"
    if production and not origin.startswith("https://"):
        raise RuntimeError("Production APP_ORIGIN must use HTTPS")
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=list({hostname, "localhost", "127.0.0.1"})
    )

    app.add_middleware(BodyLimitMiddleware)
    app.state.limiter = RequestLimiter()

    @app.middleware("http")
    async def security(request, call_next):
        if request.url.path.startswith("/api/") or request.url.path == "/ready":
            retry = app.state.limiter.check(
                request.client.host if request.client else None,
                request.cookies.get(COOKIE, ""),
            )
            if retry:
                return JSONResponse(
                    {"detail": f"This demo is busy. Retry in {retry} seconds."},
                    status_code=429,
                    headers={"Retry-After": str(retry), "Cache-Control": "no-store"},
                )
        if request.method in ("POST", "PATCH", "DELETE", "PUT"):
            allowed = {origin}
            if not production:
                allowed.update({"http://localhost:5173", "http://127.0.0.1:5173"})
            if (
                request.headers.get("origin")
                and request.headers["origin"] not in allowed
                or request.headers.get("x-supportloop-client") != "web"
            ):
                return JSONResponse(
                    {"detail": "Request origin rejected."}, status_code=403
                )
            if not request.headers.get("content-type", "").startswith(
                "application/json"
            ):
                return JSONResponse({"detail": "JSON is required."}, status_code=415)
            try:
                size = int(request.headers.get("content-length", "0"))
            except ValueError:
                size = 20001
            if size > 20000:
                return JSONResponse({"detail": "Request too large."}, status_code=413)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Permissions-Policy"] = (
            "microphone=(self), camera=(), geolocation=()"
        )
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
            "font-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
        )
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(psycopg.Error)
    @app.exception_handler(PoolTimeout)
    async def database_error(request, exc):
        return JSONResponse(
            {"detail": "Session storage is temporarily unavailable. Please retry."},
            status_code=503,
        )

    @app.exception_handler(psycopg.errors.UndefinedTable)
    async def missing_schema(request, exc):
        return JSONResponse(
            {"detail": "Database setup is incomplete. Apply the foundation migration."},
            status_code=503,
        )

    # Validation errors can include submitted text. Return only a safe, fixed message.
    from fastapi.exceptions import RequestValidationError

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request, exc):
        return JSONResponse(
            {
                "detail": "Invalid request. Check the message length and required fields."
            },
            status_code=422,
        )

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/ready")
    def ready(request: Request):
        with request.app.state.pool.connection() as db:
            db.execute(
                "SELECT output_text,last_sequence,grounding FROM supportloop.runs LIMIT 0"
            )
            db.execute("SELECT id FROM supportloop.knowledge_chunks LIMIT 0")
            db.execute("SELECT id FROM supportloop.action_ledger LIMIT 0")
            db.execute("SELECT total_calls FROM supportloop.dispatch_budget LIMIT 0")
            db.execute(
                "SELECT reserved_requests FROM supportloop.provider_budget LIMIT 0"
            )
            db.execute("SELECT id FROM supportloop.tickets LIMIT 0")
            db.execute("SELECT trace_clock FROM supportloop.runs LIMIT 0")
        return {"status": "ready"}

    @app.get("/api/capabilities", response_model=Capabilities)
    def capabilities(request: Request):
        return Capabilities(
            assistant=request.app.state.engine.provider.configured,
            failure_controls=request.app.state.engine.failure_controls,
            voice=request.app.state.voice.configured,
            speech_engine=request.app.state.voice.synth_name,
        )

    @app.get("/api/scenarios", response_model=list[Scenario])
    def scenarios():
        return [scenario(key) for key in FIXTURES]

    @app.post("/api/sessions", response_model=Session, status_code=201)
    def create(body: CreateSession, request: Request, response: Response):
        token = request.cookies.get(COOKIE, "")
        new_cookie = len(token) != 64
        if new_cookie:
            token = secrets.token_hex(32)
        owner = hashlib.sha256(token.encode()).hexdigest()
        with request.app.state.pool.connection() as db:
            # Serialize global admission, then owner retries, in a fixed lock order.
            db.execute("SELECT pg_advisory_xact_lock(904803)")
            db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (owner,))
            existing = db.execute(
                "SELECT * FROM supportloop.sessions WHERE owner_hash=%s AND creation_key=%s",
                (owner, body.request_id),
            ).fetchone()
            if existing:
                if existing["creation_scenario_id"] != body.scenario_id:
                    raise HTTPException(
                        409, "This request ID already created another scenario."
                    )
                if existing["expires_at"] <= datetime.now(timezone.utc) or existing[
                    "created_at"
                ] <= datetime.now(timezone.utc) - timedelta(days=7):
                    raise HTTPException(
                        410, "This demo session expired. Start a new session."
                    )
                result = state(db, existing)
            else:
                active = db.execute(
                    "SELECT count(*) AS n FROM supportloop.sessions WHERE expires_at>now() AND created_at>now()-interval '7 days'"
                ).fetchone()["n"]
                if active >= 100:
                    raise HTTPException(
                        429,
                        "This demo has reached its active session limit. Try again after a session expires.",
                    )
                count = db.execute(
                    "SELECT count(*) AS n FROM supportloop.sessions WHERE owner_hash=%s AND expires_at>now()",
                    (owner,),
                ).fetchone()["n"]
                if count >= 12:
                    raise HTTPException(
                        429, "This browser has reached its active demo session limit."
                    )
                row = db.execute(
                    """INSERT INTO supportloop.sessions(id,owner_hash,creation_key,scenario_id,creation_scenario_id)
                       VALUES (%s,%s,%s,%s,%s) RETURNING *""",
                    (
                        uuid4(),
                        owner,
                        body.request_id,
                        body.scenario_id,
                        body.scenario_id,
                    ),
                ).fetchone()
                db.execute(
                    "INSERT INTO supportloop.customer_snapshots(session_id,scenario_id,data) VALUES (%s,%s,%s)",
                    (
                        row["id"],
                        body.scenario_id,
                        Jsonb(FIXTURES[body.scenario_id]["facts"]),
                    ),
                )
                result = state(db, row)
        if new_cookie:
            response.set_cookie(
                COOKIE,
                token,
                httponly=True,
                secure=production,
                samesite="lax",
                max_age=COOKIE_SECONDS,
                path="/",
            )
        return result

    @app.get("/api/sessions/{session_id}", response_model=Session)
    def load(session_id: UUID, request: Request, owner=Depends(credential)):
        with request.app.state.pool.connection() as db:
            return state(db, owned(db, session_id, owner))

    @app.post("/api/sessions/{session_id}/messages", response_model=Session)
    def save(
        session_id: UUID, body: SaveMessage, request: Request, owner=Depends(credential)
    ):
        if not body.text.strip():
            raise HTTPException(422, "Write a message before saving.")
        with request.app.state.pool.connection() as db:
            row = owned(db, session_id, owner, lock=True)
            if replay(db, row, body, "message"):
                return state(db, row)
            if db.execute(
                "SELECT id FROM supportloop.runs WHERE session_id=%s AND status IN ('pending','running')",
                (session_id,),
            ).fetchone():
                raise HTTPException(
                    409, "Stop the current answer before saving another message."
                )
            count = db.execute(
                "SELECT count(*) AS n FROM supportloop.messages WHERE session_id=%s",
                (session_id,),
            ).fetchone()["n"]
            if count >= 20:
                raise HTTPException(
                    429, "This demo has 20 saved messages. Reset it to continue."
                )
            if body.mode != row["mode"]:
                raise HTTPException(
                    409, "The conversation mode changed. Reload before saving."
                )
            message_id = uuid4()
            db.execute(
                """INSERT INTO supportloop.messages(id,session_id,generation,ordinal,role,text,mode,status)
                   VALUES (%s,%s,%s,%s,'user',%s,%s,'saved')""",
                (
                    message_id,
                    session_id,
                    row["generation"],
                    row["version"] + 1,
                    body.text,
                    body.mode,
                ),
            )
            record(db, session_id, body, "message", {"message_id": str(message_id)})
            return state(db, updated(db, session_id))

    @app.post("/api/sessions/{session_id}/reset", response_model=Session)
    def reset(
        session_id: UUID,
        body: ResetSession,
        request: Request,
        owner=Depends(credential),
    ):
        with request.app.state.pool.connection() as db:
            row = owned(db, session_id, owner, lock=True)
            if replay(db, row, body, "reset"):
                return state(db, row)
            from .account_tools import invalidate

            invalidate(db, session_id)
            request.app.state.voice.invalidate(session_id)
            cancelled = cancel_active(db, row)
            request.app.state.engine.signal_cancel(cancelled)
            db.execute(
                "DELETE FROM supportloop.runs WHERE session_id=%s", (session_id,)
            )
            db.execute(
                "DELETE FROM supportloop.messages WHERE session_id=%s", (session_id,)
            )
            db.execute(
                """UPDATE supportloop.customer_snapshots SET data=%s, scenario_id=%s,verified=false
                   WHERE session_id=%s""",
                (
                    Jsonb(FIXTURES[body.scenario_id]["facts"]),
                    body.scenario_id,
                    session_id,
                ),
            )
            db.execute(
                """UPDATE supportloop.sessions SET scenario_id=%s,mode='chat',control_mode='ai',generation=generation+1,voice_epoch=gen_random_uuid()
                   WHERE id=%s""",
                (body.scenario_id, session_id),
            )
            db.execute(
                "DELETE FROM supportloop.agent_access WHERE session_id=%s",
                (session_id,),
            )
            row = updated(db, session_id)
            record(db, session_id, body, "reset", {"generation": row["generation"]})
            return state(db, row)

    @app.post("/api/sessions/{session_id}/mode", response_model=Session)
    def mode(
        session_id: UUID, body: SetMode, request: Request, owner=Depends(credential)
    ):
        with request.app.state.pool.connection() as db:
            row = owned(db, session_id, owner, lock=True)
            if replay(db, row, body, "mode"):
                return state(db, row)
            from .account_tools import rebind_proposals

            cancelled = cancel_active(db, row)
            request.app.state.engine.signal_cancel(cancelled)
            db.execute(
                "UPDATE supportloop.sessions SET mode=%s,voice_epoch=gen_random_uuid() WHERE id=%s",
                (body.mode, session_id),
            )
            record(db, session_id, body, "mode", {"mode": body.mode})
            row = updated(db, session_id)
            rebind_proposals(db, row)
            request.app.state.voice.invalidate(session_id)
            return state(db, row)

    @app.get("/api/sessions/{session_id}/traces", response_model=Trace)
    def traces(session_id: UUID, request: Request, owner=Depends(credential)):
        with request.app.state.pool.connection() as db:
            row = owned(db, session_id, owner)
            count = db.execute(
                "SELECT count(*) AS n FROM supportloop.messages WHERE session_id=%s",
                (session_id,),
            ).fetchone()["n"]
            from .sessions import latest_run

            latest = latest_run(db, session_id)
            prompt, prompt_version = [], None
            if latest:
                snapshot_row = db.execute(
                    "SELECT prompt,prompt_version FROM supportloop.runs WHERE id=%s",
                    (latest.id,),
                ).fetchone()
                prompt = snapshot_row["prompt"]
                prompt_version = snapshot_row["prompt_version"]
            snapshot = prompt[0] if prompt and prompt[0]["role"] == "system" else None
            return Trace(
                dispatch_budget=usage(db),
                reconciliation=request.app.state.reconciliation,
                retention_enabled=retention_enabled(db),
                tool_events=[
                    e["payload"]
                    for e in db.execute(
                        "SELECT e.payload FROM supportloop.run_events e JOIN supportloop.runs r ON r.id=e.run_id WHERE r.session_id=%s AND r.turn_id=%s AND e.type IN ('tool.started','tool.completed','tool.failed') ORDER BY r.created_at,e.sequence",
                        (session_id, latest.turn_id),
                    ).fetchall()
                ]
                if latest
                else [],
                session_version=row["version"],
                saved_messages=count,
                last_run=latest,
                model=latest.model if latest else None,
                input_tokens=latest.input_tokens if latest else None,
                output_tokens=latest.output_tokens if latest else None,
                estimated_cost_usd=latest.paid_estimate_usd if latest else None,
                prompt_version=prompt_version,
                prompt=prompt[1:] if snapshot else prompt,
                system_prompt=snapshot["parts"][0]["text"] if snapshot else None,
            )

    @app.get("/api/sessions/{session_id}/trace-runs", response_model=TracePage)
    def trace_page(
        session_id: UUID,
        request: Request,
        limit: int = Query(20, ge=1, le=50),
        cursor: UUID | None = None,
        status: Literal["pending", "running", "completed", "failed", "cancelled"]
        | None = None,
        q: str = Query("", max_length=64),
        owner=Depends(credential),
    ):
        from .trace_read import page

        with request.app.state.pool.connection() as db:
            return page(db, session_id, owner, limit, cursor, status, q)

    @app.get(
        "/api/sessions/{session_id}/trace-runs/{run_id}", response_model=TraceRecording
    )
    def trace_recording(
        session_id: UUID,
        run_id: UUID,
        request: Request,
        after: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=100),
        owner=Depends(credential),
    ):
        from .trace_read import recording

        with request.app.state.pool.connection() as db:
            return recording(db, session_id, owner, run_id, after, limit)

    @app.get("/api/sessions/{session_id}/trace-runs/{run_id}/export")
    def trace_export(
        session_id: UUID,
        run_id: UUID,
        request: Request,
        format: Literal["json", "csv"] = "json",
        owner=Depends(credential),
    ):
        from .trace_read import export_summary

        with request.app.state.pool.connection() as db:
            body = export_summary(db, session_id, owner, run_id, format)
        return Response(
            content=body,
            media_type="application/json" if format == "json" else "text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="supportloop-trace-{run_id}.{format}"'
            },
        )

    @app.post("/api/sessions/{session_id}/runs")
    def start_run(
        session_id: UUID, body: StartRun, request: Request, owner=Depends(credential)
    ):
        engine = request.app.state.engine
        run = engine.reserve(session_id, owner, body)
        engine.start(run["id"])
        return engine.response(run, owner)

    @app.get("/api/runs/{run_id}", response_model=RunView)
    def get_run(run_id: UUID, request: Request, owner=Depends(credential)):
        return view(request.app.state.engine.get(run_id, owner))

    @app.get("/api/runs/{run_id}/events")
    def run_events(
        run_id: UUID, request: Request, after: int = 0, owner=Depends(credential)
    ):
        if after < 0:
            raise HTTPException(422, "Replay sequence must be non-negative.")
        engine = request.app.state.engine
        run = engine.get(run_id, owner)
        if run["status"] == "pending":
            engine.start(run_id)
        return engine.response(run, owner, after)

    @app.post("/api/runs/{run_id}/cancel", response_model=RunView)
    def cancel_run(
        run_id: UUID, body: Mutation, request: Request, owner=Depends(credential)
    ):
        engine = request.app.state.engine
        run = engine.get(run_id, owner)
        with request.app.state.pool.connection() as db:
            session = owned(db, run["session_id"], owner, lock=True)
            # A run ID is an immutable cancellation target. A stale observed session
            # version must not prevent Stop from cancelling that exact owned run.
            checked = body.model_copy(update={"expected_version": session["version"]})
            if not replay(db, session, checked, "cancel"):
                # Cancel only the requested run, never a later run in the session.
                current = db.execute(
                    "SELECT * FROM supportloop.runs WHERE id=%s FOR UPDATE", (run_id,)
                ).fetchone()
                if current is None:
                    raise HTTPException(410, "This run was cleared by a session reset.")
                if current["status"] in ("pending", "running"):
                    from .runs import finish_locked

                    finish_locked(db, session, current, "cancelled")
                record(db, session["id"], body, "cancel", {"run_id": str(run_id)})
            else:
                previous = db.execute(
                    "SELECT result FROM supportloop.operations WHERE session_id=%s AND request_id=%s",
                    (session["id"], body.request_id),
                ).fetchone()
                if previous["result"]["run_id"] != str(run_id):
                    raise HTTPException(409, "Cancellation belongs to another run.")
        engine.signal_cancel(run_id)
        return view(engine.get(run_id, owner))

    @app.post("/api/runs/{run_id}/retry")
    def retry_run(
        run_id: UUID, body: Mutation, request: Request, owner=Depends(credential)
    ):
        engine = request.app.state.engine
        previous = engine.get(run_id, owner)
        with request.app.state.pool.connection() as db:
            current = owned(db, previous["session_id"], owner)
        run = engine.reserve(
            previous["session_id"],
            owner,
            body,
            retry_id=run_id,
            voice=current["mode"] == "voice",
        )
        engine.start(run["id"])
        return engine.response(run, owner)

    @app.post("/api/sessions/{session_id}/challenge", response_model=ChallengeCard)
    def issue_challenge(
        session_id: UUID, body: Mutation, request: Request, owner=Depends(credential)
    ):
        from .account_tools import challenge

        return challenge(request.app.state.pool, session_id, owner, body)

    @app.post("/api/sessions/{session_id}/verify", response_model=Session)
    def verify_demo(
        session_id: UUID,
        body: VerifyIdentity,
        request: Request,
        owner=Depends(credential),
    ):
        from .account_tools import verify_identity

        return verify_identity(request.app.state.pool, session_id, owner, body)

    @app.post("/api/sessions/{session_id}/reference", response_model=Session)
    def unresolved_reference(
        session_id: UUID,
        body: ReferenceStatus,
        request: Request,
        owner=Depends(credential),
    ):
        from .account_tools import idle

        with request.app.state.pool.connection() as db:
            s = owned(db, session_id, owner, lock=True)
            if replay(db, s, body, "reference"):
                return state(db, s)
            idle(db, s)
            snap = db.execute(
                "SELECT * FROM supportloop.customer_snapshots WHERE session_id=%s",
                (session_id,),
            ).fetchone()
            if not snap["verified"] or not snap["data"].get("cancellation_candidates"):
                raise HTTPException(
                    409, "No unresolved cancellation reference is awaiting review."
                )
            data = snap["data"]
            data["review_requested"] = True
            db.execute(
                "UPDATE supportloop.customer_snapshots SET data=%s WHERE session_id=%s",
                (Jsonb(data), session_id),
            )
            record(db, session_id, body, "reference", {})
            return state(db, updated(db, session_id))

    @app.post("/api/sessions/{session_id}/confirm")
    def confirm_action(
        session_id: UUID,
        body: ConfirmAction,
        request: Request,
        owner=Depends(credential),
    ):
        from .account_tools import confirm

        engine = request.app.state.engine
        if body.failure_mode and not engine.failure_controls:
            raise HTTPException(403, "Failure controls are disabled.")
        run, fresh = confirm(engine, session_id, owner, body)
        if fresh and body.failure_mode == "lost_response":
            raise HTTPException(
                503,
                "The simulated response was lost after commit. Repeat this exact confirmation to reconcile the receipt.",
            )
        return engine.response(run, owner)

    @app.get("/api/voice-fixture")
    async def voice_fixture(request: Request):
        if not request.app.state.engine.failure_controls:
            raise HTTPException(404, "Fixture unavailable.")
        from .voice import synthesize
        import io
        import wave

        rate, pcm = await synthesize("What is the refund window?")
        output = io.BytesIO()
        with wave.open(output, "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(rate)
            audio.writeframes(pcm)
        return Response(
            output.getvalue(),
            media_type="audio/wav",
            headers={"Cache-Control": "no-store"},
        )

    @app.websocket("/api/sessions/{session_id}/voice")
    async def voice_socket(websocket: WebSocket, session_id: UUID):
        retry = app.state.limiter.check(
            websocket.client.host if websocket.client else None,
            websocket.cookies.get(COOKIE, ""),
            voice=True,
        )
        if retry:
            await websocket.close(
                code=1013,
                reason="Demo connection limit. Wait one minute before reconnecting.",
            )
            return
        await app.state.voice.connect(websocket, session_id, origin, production)

    @app.get("/api/sessions/{session_id}/ticket", response_model=Ticket | None)
    def customer_ticket(session_id: UUID, request: Request, owner=Depends(credential)):
        from .tickets import public_ticket

        with request.app.state.pool.connection() as db:
            session = owned(db, session_id, owner)
            return public_ticket(db, session)

    @app.post("/api/sessions/{session_id}/handoff", response_model=Session)
    def handoff(
        session_id: UUID,
        body: RequestHandoff,
        request: Request,
        owner=Depends(credential),
    ):
        from .tickets import request_handoff

        with request.app.state.pool.connection() as db:
            row = request_handoff(db, session_id, owner, body)
            return state(db, row)

    @app.post("/api/sessions/{session_id}/agent-access", response_model=AgentAccess)
    def agent_access(
        session_id: UUID,
        body: AgentAccessRequest,
        request: Request,
        response: Response,
        owner=Depends(credential),
    ):
        from .tickets import AGENT_COOKIE, grant

        with request.app.state.pool.connection() as db:
            token, session = grant(db, session_id, owner, body)
            result = AgentAccess(
                session_id=session_id, expires_at=session["expires_at"]
            )
        response.set_cookie(
            AGENT_COOKIE,
            token,
            max_age=max(
                0,
                min(
                    COOKIE_SECONDS,
                    int(
                        (result.expires_at - datetime.now(timezone.utc)).total_seconds()
                    ),
                ),
            ),
            httponly=True,
            secure=production,
            samesite="lax",
            path="/api/",
        )
        return result

    def agent_state(db, session):
        from .tickets import current_ticket, view

        ticket = view(db, current_ticket(db, session), agent=True)
        return AgentWorkspace(
            session=state(db, session),
            tickets=[ticket] if ticket else [],
            access=AgentAccess(
                session_id=session["id"], expires_at=session["expires_at"]
            ),
        )

    @app.get("/api/agent/sessions/{session_id}", response_model=AgentWorkspace)
    def agent_workspace(session_id: UUID, request: Request, owner=Depends(credential)):
        from .tickets import AGENT_COOKIE, require_agent

        with request.app.state.pool.connection() as db:
            session = require_agent(
                db, session_id, owner, request.cookies.get(AGENT_COOKIE, "")
            )
            return agent_state(db, session)

    @app.post(
        "/api/agent/sessions/{session_id}/tickets/{ticket_id}/commands",
        response_model=AgentWorkspace,
    )
    def agent_command(
        session_id: UUID,
        ticket_id: UUID,
        body: TicketCommand,
        request: Request,
        owner=Depends(credential),
    ):
        from .tickets import AGENT_COOKIE, require_agent, current_ticket, command

        with request.app.state.pool.connection() as db:
            session = require_agent(
                db, session_id, owner, request.cookies.get(AGENT_COOKIE, ""), lock=True
            )
            ticket = current_ticket(db, session, lock=True)
            if not ticket or ticket["id"] != ticket_id:
                raise HTTPException(404, "Case unavailable in this sandbox.")
            cancelled = command(db, session, ticket, body, agent=True)
            result = agent_state(db, owned(db, session_id, owner))
        if cancelled:
            request.app.state.engine.signal_cancel(cancelled)
        if body.action in ("takeover", "return_ai", "resolve"):
            request.app.state.voice.invalidate(session_id)
        return result

    @app.post("/api/sessions/{session_id}/ticket/commands", response_model=Session)
    def customer_ticket_command(
        session_id: UUID,
        body: TicketCommand,
        request: Request,
        owner=Depends(credential),
    ):
        from .tickets import current_ticket, command

        with request.app.state.pool.connection() as db:
            session = owned(db, session_id, owner, lock=True)
            ticket = current_ticket(db, session, lock=True)
            if not ticket:
                raise HTTPException(404, "Case unavailable.")
            command(db, session, ticket, body)
            return state(db, owned(db, session_id, owner))

    @app.get("/api/sources/{source_id}")
    def source(
        source_id: str,
        request: Request,
        version: int | None = None,
        session_id: UUID | None = None,
    ):
        from .grounding import current_rows

        with request.app.state.pool.connection() as db:
            from .account_tools import access_tiers

            if session_id:
                owned(db, session_id, credential(request))
            rows = [
                r
                for r in current_rows(db, access_tiers(db, session_id))
                if r["id"] == source_id and (version is None or r["version"] == version)
            ]
        if len(rows) != 1:
            raise HTTPException(404, "Source unavailable.")
        return {
            k: rows[0][k]
            for k in (
                "id",
                "version",
                "title",
                "section",
                "text",
                "tier",
                "effective_from",
                "effective_to",
            )
        }

    # Keep the event schema in OpenAPI for generated frontend contracts.
    original_openapi = app.openapi

    def openapi():
        schema = original_openapi()
        schema["components"]["schemas"]["RunEvent"] = TypeAdapter(RunEvent).json_schema(
            ref_template="#/components/schemas/{model}"
        )
        definitions = schema["components"]["schemas"]["RunEvent"].pop("$defs", {})
        schema["components"]["schemas"].update(definitions)
        return schema

    app.openapi = openapi

    dist = ROOT / "apps/web/dist"
    if dist.is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

        @app.get("/voice-capture.js", include_in_schema=False)
        def capture_worklet():
            return FileResponse(
                dist / "voice-capture.js",
                media_type="application/javascript",
                headers={"Cache-Control": "no-cache"},
            )

        @app.get("/", include_in_schema=False)
        def index():
            return FileResponse(dist / "index.html")

    return app


app = create_app()
