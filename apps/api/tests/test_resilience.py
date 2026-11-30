"""Phase 6 admission, quota, outage, stale-lease and recovery regressions."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from types import SimpleNamespace
from datetime import datetime, timezone
import threading
import unittest
from unittest.mock import patch, AsyncMock
from uuid import uuid4

import psycopg
import test_runs
import test_account_tools as accounts
from supportloop.database import make_pool
from supportloop.resilience import RequestLimiter, BodyLimitMiddleware
from supportloop.voice import speech_text, VoiceConnection
from supportloop.models import StartRun


class AdmissionBounds(unittest.TestCase):
    def test_concurrent_requests_cannot_overrun_and_rollover_releases(self):
        clock = [10]
        limit = RequestLimiter(
            clock=lambda: clock[0], global_limit=100, network_limit=7
        )
        with ThreadPoolExecutor(max_workers=20) as threads:
            results = list(
                threads.map(lambda _: limit.check("example", "a" * 64), range(30))
            )
        self.assertEqual(results.count(0), 7)
        self.assertEqual(len(limit.buckets), 3)
        self.assertNotIn("example", str(limit.buckets))
        clock[0] = 60
        self.assertEqual(limit.check("example", "a" * 64), 0)

    def test_owner_global_voice_and_key_capacity_are_independent(self):
        limit = RequestLimiter(owner_limit=2)
        self.assertEqual(limit.check("a", "x" * 64), 0)
        self.assertEqual(limit.check("b", "x" * 64), 0)
        self.assertGreater(limit.check("c", "x" * 64), 0)
        limit = RequestLimiter(global_limit=2)
        self.assertEqual(limit.check("a", ""), 0)
        self.assertEqual(limit.check("b", ""), 0)
        self.assertGreater(limit.check("c", ""), 0)
        limit = RequestLimiter()
        for _ in range(4):
            self.assertEqual(limit.check("a", "x" * 64, voice=True), 0)
        self.assertGreater(limit.check("b", "x" * 64, voice=True), 0)
        limit = RequestLimiter(capacity=3)
        limit.check("a", "x" * 64)
        self.assertGreater(limit.check("b", "z" * 64), 0)
        self.assertEqual(len(limit.buckets), 3)

    def test_chunked_body_rejects_actual_bytes_and_preserves_small_body(self):
        async def exercise(chunks):
            sent, received = [], []

            async def inner(scope, receive, send):
                received.append((await receive())["body"])

            messages = iter(
                [
                    {
                        "type": "http.request",
                        "body": c,
                        "more_body": i < len(chunks) - 1,
                    }
                    for i, c in enumerate(chunks)
                ]
            )

            async def receive():
                return next(messages)

            async def send(message):
                sent.append(message)

            await BodyLimitMiddleware(inner)(
                {"type": "http", "method": "POST", "headers": []}, receive, send
            )
            return sent, received

        sent, received = asyncio.run(exercise([b"a" * 12000, b"b" * 8001]))
        self.assertEqual(sent[0]["status"], 413)
        self.assertFalse(received)
        _, received = asyncio.run(exercise([b"{", b"}"]))
        self.assertEqual(received, [b"{}"])

    def test_long_verified_answer_uses_safe_notice_without_partial_rules(self):
        output = "Canonical conditions and exceptions. " * 60
        text = speech_text(
            {"status": "completed", "response_kind": "tools", "output_text": output}
        )
        self.assertLess(len(text), 200)
        self.assertNotIn("Canonical", text)
        self.assertIn("complete details", text)

    def test_obsolete_synthesis_failure_cannot_overwrite_new_turn(self):
        async def exercise():
            connection = object.__new__(VoiceConnection)
            old, new = uuid4(), uuid4()
            connection.closed, connection.epoch, connection.run_id = False, 0, old
            connection.send = AsyncMock()

            def approved(run_id):
                return {"turn_id": uuid4()}, "Approved text"

            connection.approved = approved

            async def fail(text):
                connection.run_id = new
                raise ValueError("simulated unavailable")

            with patch("supportloop.voice.synthesize", fail):
                await connection.speak(old, 0)
            connection.send.assert_not_awaited()

        asyncio.run(exercise())


class DurableBudget(unittest.TestCase):
    def setUp(self):
        self.pool = make_pool()
        self.pool.open()
        # Separate from live quotas. All changes are transaction-rolled back.
        self.when = datetime(2099, 5, 17, 18, tzinfo=timezone.utc)

    def tearDown(self):
        self.pool.close()

    def reserve(self, db, kind="text", limit=100, items=0, when=None):
        return db.execute(
            "SELECT supportloop.reserve_dispatch(%s,%s,%s,%s,%s) AS value",
            (kind, limit, limit, items, when or self.when),
        ).fetchone()["value"]

    def test_combined_daily_limit_covers_text_embeddings_and_preserves_history(self):
        with self.pool.connection() as db:
            db.execute(
                "INSERT INTO supportloop.dispatch_budget(day,total_calls,text_calls,embedding_calls,legacy_embedding_calls) VALUES ('2099-05-17',98,48,50,50)"
            )
            self.assertEqual(self.reserve(db), "reserved")
            self.assertEqual(self.reserve(db, "embedding", items=3), "reserved")
            self.assertEqual(self.reserve(db), "day_limit")
            row = db.execute(
                "SELECT * FROM supportloop.dispatch_budget WHERE day='2099-05-17'"
            ).fetchone()
            self.assertEqual(
                (
                    row["total_calls"],
                    row["known"] if "known" in row else row["embedding_items_known"],
                    row["legacy_embedding_calls"],
                ),
                (100, 3, 50),
            )
            db.rollback()

    def test_minute_rate_and_pacific_day_rollover(self):
        with self.pool.connection() as db:
            for _ in range(6):
                self.assertEqual(self.reserve(db), "reserved")
            self.assertEqual(self.reserve(db, "embedding", items=2), "minute_limit")
            before = datetime(2099, 5, 18, 6, 59, tzinfo=timezone.utc)
            after = datetime(2099, 5, 18, 7, 0, tzinfo=timezone.utc)
            self.assertEqual(self.reserve(db, limit=6, when=before), "day_limit")
            self.assertEqual(self.reserve(db, limit=6, when=after), "reserved")
            db.rollback()

    def test_concurrent_reservations_cannot_cross_daily_limit(self):
        # Commit only this isolated synthetic future day so independent transactions contend.
        when = datetime(2099, 5, 19, 18, tzinfo=timezone.utc)
        barrier = threading.Barrier(4)

        def attempt(_):
            barrier.wait()
            with self.pool.connection() as db:
                return self.reserve(db, limit=2, when=when)

        try:
            with ThreadPoolExecutor(max_workers=4) as threads:
                values = list(threads.map(attempt, range(4)))
            self.assertEqual(values.count("reserved"), 2)
            self.assertEqual(values.count("day_limit"), 2)
        finally:
            with self.pool.connection() as db:
                for table in ("dispatch_budget", "provider_budget", "embedding_budget"):
                    db.execute(
                        f"DELETE FROM supportloop.{table} WHERE day='2099-05-19'"
                    )
                db.execute(
                    "DELETE FROM supportloop.dispatch_minutes WHERE window_start=%s",
                    (when,),
                )


class RecoveryAcceptance(unittest.TestCase):
    setUp = accounts.AccountAcceptance.setUp
    tearDown = accounts.AccountAcceptance.tearDown
    create = accounts.AccountAcceptance.create
    body = accounts.AccountAcceptance.body
    load = accounts.AccountAcceptance.load
    mutation = accounts.AccountAcceptance.mutation
    verify = accounts.AccountAcceptance.verify
    run_flow = accounts.AccountAcceptance.run_flow
    confirm = accounts.AccountAcceptance.confirm

    def test_global_session_cap_and_maximum_age_before_scheduled_cleanup(self):
        pool = self.app.state.pool
        with pool.connection() as db:
            self.app.state.pool = SimpleNamespace(connection=lambda: nullcontext(db))
            try:
                # Endpoint sees this transaction; no other visitor is denied by these fixtures.
                db.execute(
                    "INSERT INTO supportloop.sessions(id,owner_hash,creation_key,scenario_id,creation_scenario_id) SELECT gen_random_uuid(),'synthetic-global-limit',gen_random_uuid(),'D01','D01' FROM generate_series(1,100)"
                )
                response = self.client.post(
                    "/api/sessions",
                    json={"scenario_id": "D01", "request_id": str(uuid4())},
                )
                self.assertEqual(response.status_code, 429)
                self.assertIn("active session limit", response.json()["detail"])
                db.rollback()
                key = db.execute(
                    "UPDATE supportloop.sessions SET created_at=now()-interval '8 days',expires_at=now()+interval '1 day' WHERE id=%s RETURNING creation_key",
                    (self.session["id"],),
                ).fetchone()["creation_key"]
                self.assertEqual(
                    self.client.get(f"/api/sessions/{self.session['id']}").status_code,
                    404,
                )
                response = self.client.post(
                    "/api/sessions", json={"scenario_id": "D01", "request_id": str(key)}
                )
                self.assertEqual(response.status_code, 410)
            finally:
                db.rollback()
                self.app.state.pool = pool

    def test_database_outage_is_sanitized_and_health_survives(self):
        with patch.object(
            self.app.state.pool,
            "connection",
            side_effect=psycopg.OperationalError("secret simulated database address"),
        ):
            self.assertEqual(self.client.get("/health").status_code, 200)
            for path in ("/ready", f"/api/sessions/{self.session['id']}"):
                r = self.client.get(path)
                self.assertEqual(r.status_code, 503)
                self.assertNotIn("secret", r.text)
        self.assertEqual(self.client.get("/ready").status_code, 200)
        self.assertEqual(self.load()["id"], self.session["id"])

    def test_http_rate_limit_returns_cooldown_and_keeps_health_usable(self):
        self.app.state.limiter = RequestLimiter(global_limit=1)
        self.assertEqual(self.client.get("/api/scenarios").status_code, 200)
        r = self.client.get("/api/scenarios")
        self.assertEqual(r.status_code, 429)
        self.assertGreater(int(r.headers["Retry-After"]), 0)
        self.assertEqual(self.client.get("/health").status_code, 200)

    def test_abandoned_process_lease_recovers_partial_and_replays_once(self):
        engine = self.app.state.engine
        run = engine.reserve(
            self.session["id"], self.owner, StartRun.model_validate(self.body())
        )
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.runs SET lease_at=now()-interval '3 minutes' WHERE id=%s",
                (run["id"],),
            )
        engine.recover_stale()
        engine.recover_stale()
        restored = self.load()
        self.assertEqual(restored["last_run"]["status"], "failed")
        self.assertEqual(restored["last_run"]["error_code"], "interrupted")
        replay = self.client.get(f"/api/runs/{run['id']}/events")
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(
            sum(e["type"] == "run.failed" for e in test_runs.events(replay)), 1
        )
        self.assertEqual(
            len([m for m in restored["messages"] if m["role"] == "user"]), 1
        )

    def test_trace_budget_and_evidence_do_not_disclose_verification(self):
        card = self.verify()
        self.run_flow()
        r = self.client.get(f"/api/sessions/{self.session['id']}/traces")
        self.assertEqual(r.status_code, 200)
        trace = r.json()
        self.assertIn("legacy_embedding_batches", trace["dispatch_budget"])
        self.assertIn("outbound provider", trace["dispatch_budget"]["unit"])
        self.assertNotIn(card["code"], r.text)
        self.assertNotIn("code_hash", r.text)
        self.assertTrue(trace["last_run"]["grounding"])
