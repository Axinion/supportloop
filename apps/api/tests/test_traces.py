"""SELECT-only replay, bounded metadata, real isolated PostgreSQL. No live quota."""

import json
import statistics
import time
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from psycopg.types.json import Jsonb
import psycopg
import test_account_tools as accounts


class TraceAcceptance(unittest.TestCase):
    setUp = accounts.AccountAcceptance.setUp
    tearDown = accounts.AccountAcceptance.tearDown
    create = accounts.AccountAcceptance.create
    create_scenario = accounts.AccountAcceptance.create_scenario
    body = accounts.AccountAcceptance.body
    load = accounts.AccountAcceptance.load
    mutation = accounts.AccountAcceptance.mutation
    verify = accounts.AccountAcceptance.verify
    run_flow = accounts.AccountAcceptance.run_flow
    confirm = accounts.AccountAcceptance.confirm

    def base(self, session=None):
        return f"/api/sessions/{(session or self.session)['id']}/trace-runs"

    def model_run(self, text="Write a fictional welcome", retry=None):
        response = self.client.post(
            f"/api/runs/{retry}/retry"
            if retry
            else f"/api/sessions/{self.session['id']}/runs",
            json=self.mutation() if retry else self.body(text, self.load()),
        )
        self.assertEqual(response.status_code, 200, response.text)
        return self.load()["last_run"]["id"]

    def recording(self, run_id):
        response = self.client.get(self.base() + "/" + str(run_id))
        self.assertEqual(response.status_code, 200, response.text)
        value = response.json()
        names = {
            "test_grounded_trace_has_exact_sources_and_no_text_provider": "grounded",
            "test_exact_action_recording_cannot_repeat_a_receipt_or_execute_anything": "action",
            "test_escalation_trace_links_structured_case_without_exposing_note": "escalation",
            "test_timeout_recovery_and_usage_have_distinct_trace_ids": "recovered"
            if value["summary"]["retry_of"]
            else "timeout",
            "test_quota_exhaustion_is_recorded_without_provider_dispatch": "quota",
            "test_controlled_voice_interruption_is_a_cancelled_voice_trace": "voice-interruption",
            "test_lost_action_response_reconciles_one_receipt_and_original_trace": "lost-action-response",
        }
        if self._testMethodName in names:
            target = Path(__file__).resolve().parents[3] / ".local/phase03/recordings"
            target.mkdir(parents=True, exist_ok=True)
            (target / (names[self._testMethodName] + ".json")).write_text(
                json.dumps(value, indent=2) + "\n"
            )
        return value

    def database_snapshot(self):
        with self.app.state.pool.connection() as db:
            return {
                name: db.execute(query, (self.session["id"],)).fetchall()
                for name, query in {
                    "session": "SELECT * FROM supportloop.sessions WHERE id=%s",
                    "runs": "SELECT * FROM supportloop.runs WHERE session_id=%s ORDER BY id",
                    "messages": "SELECT * FROM supportloop.messages WHERE session_id=%s ORDER BY ordinal",
                    "operations": "SELECT * FROM supportloop.operations WHERE session_id=%s ORDER BY request_id",
                    "receipts": "SELECT * FROM supportloop.action_ledger WHERE session_id=%s ORDER BY id",
                    "events": "SELECT e.* FROM supportloop.run_events e JOIN supportloop.runs r ON r.id=e.run_id WHERE r.session_id=%s ORDER BY e.run_id,e.sequence",
                }.items()
            }

    def test_grounded_trace_has_exact_sources_and_no_text_provider(self):
        with self.app.state.pool.connection() as db:
            vector = json.loads(
                db.execute(
                    "SELECT embedding::text AS v FROM supportloop.knowledge_chunks WHERE id='BILL-5'"
                ).fetchone()["v"]
            )
        with patch("supportloop.runs.embed", new=AsyncMock(return_value=[vector])):
            run_id = self.model_run("How long do I have to ask for a refund?")
        recording = self.recording(run_id)
        self.assertEqual(recording["summary"]["sources"][0]["id"], "BILL-5")
        self.assertEqual(recording["summary"]["timing_source"], "monotonic")
        self.assertEqual(self.provider.calls, 0)
        self.assertTrue(
            any(
                e["trace"]
                and e["trace"]["authorization"] == "canonical_sources_checked"
                for e in recording["events"]
            )
        )

    def test_exact_action_recording_cannot_repeat_a_receipt_or_execute_anything(self):
        self.verify()
        self.run_flow()
        response = self.confirm()
        self.assertEqual(response.status_code, 200, response.text)
        run_id = self.load()["last_run"]["id"]
        before = self.database_snapshot()
        with (
            patch.object(
                self.app.state.engine,
                "start",
                side_effect=AssertionError("Replay started work"),
            ),
            patch.object(
                self.app.state.engine,
                "get",
                side_effect=AssertionError("Replay used recovery reader"),
            ),
            patch.object(
                self.app.state.engine,
                "write",
                side_effect=AssertionError("Replay wrote state"),
            ),
            patch.object(
                self.provider,
                "stream",
                side_effect=AssertionError("Replay called provider"),
            ),
            patch(
                "supportloop.account_tools.Workflow.step",
                side_effect=AssertionError("Replay called tool"),
            ),
        ):
            recording = self.recording(run_id)
            self.assertEqual(recording["summary"]["decision"], "ACTION_COMMITTED")
            self.assertTrue(
                any(
                    e["trace"]
                    and e["trace"]["authorization"] == "exact_confirmation_checked"
                    for e in recording["events"]
                )
            )
            for suffix in [
                "",
                "/" + run_id + "?limit=2",
                "/" + run_id + "/export?format=json",
                "/" + run_id + "/export?format=csv",
            ]:
                r = self.client.get(self.base() + suffix)
                self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(self.database_snapshot(), before)
        self.assertEqual(len(self.load()["actions"]), 1)

    def test_escalation_trace_links_structured_case_without_exposing_note(self):
        self.session = self.create_scenario("D02")
        self.verify()
        self.run_flow()
        s = self.load()
        trace = self.recording(s["last_run"]["id"])
        self.assertEqual(trace["summary"]["decision"], "REVIEW_CREATED")
        self.assertIn("CONTRACT-1", [r["id"] for r in trace["summary"]["sources"]])
        self.assertIsNotNone(s["ticket"])
        self.assertEqual(
            [e["tool"] for e in trace["events"] if e["type"] == "tool.completed"][-1],
            "create_escalation",
        )

    def test_timeout_recovery_and_usage_have_distinct_trace_ids(self):
        failed = self.model_run("Write a fictional welcome [timeout]")
        old = self.recording(failed)
        self.assertEqual(old["summary"]["error_class"], "timeout")
        self.assertIsNotNone(old["summary"]["recovery_hint"])
        recovered = self.model_run(retry=failed)
        new = self.recording(recovered)
        self.assertEqual(new["summary"]["retry_of"], failed)
        self.assertNotEqual(old["summary"]["trace_id"], new["summary"]["trace_id"])
        self.assertEqual(new["summary"]["usage_source"], "provider")
        self.assertEqual(new["summary"]["execution_mode"], "controlled_test")
        self.assertEqual(new["summary"]["total_tokens"], 50)

    def test_pending_recording_is_rejected_without_recovery_or_start(self):
        self.model_run()
        run_id = self.load()["last_run"]["id"]
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.runs SET status='pending',lease_at=now()-interval '2 minutes' WHERE id=%s",
                (run_id,),
            )
        with (
            patch.object(
                self.app.state.engine,
                "recover_stale",
                side_effect=AssertionError("Recovery reader called"),
            ),
            patch.object(
                self.app.state.engine,
                "start",
                side_effect=AssertionError("Pending run started"),
            ),
        ):
            response = self.client.get(self.base() + "/" + run_id)
            self.assertEqual(response.status_code, 409)
            self.assertEqual(
                self.client.get(self.base() + "/" + run_id + "/export").status_code, 409
            )
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.runs SET status='cancelled' WHERE id=%s", (run_id,)
            )

    def test_run_and_event_pagination_are_bounded_and_duplicate_free(self):
        ids = [self.model_run() for _ in range(3)]
        first = self.client.get(self.base() + "?limit=2").json()
        second = self.client.get(
            self.base() + "?limit=2&cursor=" + first["next_cursor"]
        ).json()
        actual = [r["trace_id"] for r in first["items"] + second["items"]]
        self.assertEqual(set(actual), set(ids))
        self.assertEqual(len(actual), len(set(actual)))
        self.assertEqual(first["stats"]["sample_size"], 3)
        self.assertEqual(first["stats"]["measured_count"], 3)
        after, sequences = 0, []
        for _ in range(20):
            response = self.client.get(self.base() + f"/{ids[0]}?limit=2&after={after}")
            self.assertEqual(response.status_code, 200, response.text)
            data = response.json()
            self.assertLessEqual(len(data["events"]), 2)
            sequences += [e["sequence"] for e in data["events"]]
            if data["next_after"] is None:
                break
            after = data["next_after"]
        self.assertEqual(sequences, list(range(1, data["snapshot_sequence"] + 1)))
        for suffix in [
            "?limit=51",
            "?limit=0",
            "?q=" + "a" * 65,
            "?status=unknown",
            "/" + ids[0] + "?limit=101",
            "/" + ids[0] + "?after=-1",
            "/" + ids[0] + "?after=99999",
        ]:
            self.assertEqual(self.client.get(self.base() + suffix).status_code, 422)

    def test_filters_and_distributions_have_measured_denominators(self):
        run_id = self.model_run()
        data = self.client.get(self.base() + "?q=" + run_id[:8]).json()
        self.assertEqual(len(data["items"]), 1)
        self.assertLessEqual(data["stats"]["p50_ms"], data["stats"]["p95_ms"])
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.runs SET trace_clock='{}' WHERE id=%s", (run_id,)
            )
        stats = self.client.get(self.base()).json()["stats"]
        self.assertEqual(stats["measured_count"], 0)
        self.assertIsNone(stats["p50_ms"])
        self.assertEqual(
            self.client.get(self.base() + "?status=failed").json()["items"], []
        )
        self.assertEqual(self.client.get(self.base() + "?q=%25").json()["items"], [])

    def test_owner_session_cursor_and_expiry_are_enforced(self):
        run_id = self.model_run()
        other = self.create_scenario("D03")
        for suffix in ["/" + run_id, "/" + run_id + "/export", "?cursor=" + run_id]:
            self.assertEqual(
                self.client.get(self.base(other) + suffix).status_code, 404
            )
        outsider = TestClient(self.app)
        try:
            self.assertEqual(outsider.get(self.base()).status_code, 404)
        finally:
            outsider.close()
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.sessions SET expires_at=now()-interval '1 second' WHERE id=%s",
                (self.session["id"],),
            )
        self.assertEqual(self.client.get(self.base() + "/" + run_id).status_code, 404)

    def test_reset_hides_old_generation_recordings(self):
        run_id = self.model_run()
        response = self.client.post(
            f"/api/sessions/{self.session['id']}/reset",
            json=self.mutation(scenario_id="D02"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get(self.base()).json()["items"], [])
        self.assertEqual(self.client.get(self.base() + "/" + run_id).status_code, 404)

    def test_replay_and_exports_exclude_arbitrary_private_and_legacy_content(self):
        run_id = self.model_run()
        marker = "SYNTHETIC-PRIVATE-CONTENT-api_key=not-a-real-key"
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.runs SET prompt=%s,output_text=%s,error_detail=%s WHERE id=%s",
                (Jsonb([{"private_reasoning": marker}]), marker, marker, run_id),
            )
            rows = db.execute(
                "SELECT sequence,payload FROM supportloop.run_events WHERE run_id=%s",
                (run_id,),
            ).fetchall()
            for row in rows:
                envelope = row["payload"]
                for k in list(envelope["payload"]):
                    if k in {"text", "label", "detail"}:
                        envelope["payload"][k] = marker
                envelope["hidden_reasoning"] = marker
                if envelope.get("trace"):
                    envelope["trace"]["decision"] = marker
                db.execute(
                    "UPDATE supportloop.run_events SET payload=%s WHERE run_id=%s AND sequence=%s",
                    (Jsonb(envelope), run_id, row["sequence"]),
                )
        for suffix in [
            "",
            "/" + run_id,
            "/" + run_id + "/export?format=json",
            "/" + run_id + "/export?format=csv",
        ]:
            r = self.client.get(self.base() + suffix)
            self.assertEqual(r.status_code, 200, r.text)
            self.assertNotIn(marker, r.text)
            self.assertNotIn("hidden_reasoning", r.text)
            self.assertNotIn("origin", r.text)

    def test_database_failure_returns_sanitized_recovery_response(self):
        with patch.object(
            self.app.state.pool,
            "connection",
            side_effect=psycopg.OperationalError(
                "postgresql://SYNTHETIC_PRIVATE_PASSWORD@invalid"
            ),
        ):
            response = self.client.get(self.base())
        self.assertEqual(response.status_code, 503)
        self.assertNotIn("SYNTHETIC_PRIVATE_PASSWORD", response.text)

    def test_metadata_overhead_is_bounded_without_additional_events(self):
        run_id = self.model_run()
        with self.app.state.pool.connection() as db:
            rows = db.execute(
                "SELECT payload FROM supportloop.run_events WHERE run_id=%s", (run_id,)
            ).fetchall()
            clock = db.execute(
                "SELECT trace_clock FROM supportloop.runs WHERE id=%s", (run_id,)
            ).fetchone()["trace_clock"]
        added = [len(json.dumps(row["payload"]["trace"]).encode()) for row in rows]
        self.assertTrue(added)
        self.assertLess(max(added), 1100)
        self.assertLess(len(json.dumps(clock).encode()), 8192)
        self.assertLessEqual(len(clock["spans"]), 24)
        from supportloop.trace_capture import capture

        durations = []
        for _ in range(100):
            row = {"id": uuid4(), "response_kind": "model"}
            start = time.perf_counter_ns()
            capture(row, "run.started", {}).model_dump(mode="json")
            capture(row, "run.completed", {}).model_dump(mode="json")
            durations.append((time.perf_counter_ns() - start) / 2 / 1000)
        measure = {
            "provenance": "controlled local run; metadata logical JSON sizes and 100 sequential start/end capture pairs; no model inference",
            "event_count": len(rows),
            "added_rows": 0,
            "metadata_max_bytes": max(added),
            "metadata_total_bytes": sum(added),
            "clock_json_bytes": len(json.dumps(clock).encode()),
            "spans": len(clock["spans"]),
            "capture_serialize_median_microseconds_per_event": statistics.median(
                durations
            ),
            "scope": "capture + Pydantic serialization; excludes SQL, full request latency, compressed memory and hosted load",
        }
        destination = (
            Path(__file__).resolve().parents[3] / ".local/phase03/overhead.json"
        )
        destination.write_text(json.dumps(measure, indent=2) + "\n")
        stamps = [
            row["payload"]["trace"] for row in rows if row["payload"].get("trace")
        ]
        self.assertEqual(
            [s["elapsed_ms"] for s in stamps], sorted(s["elapsed_ms"] for s in stamps)
        )
        self.assertEqual(stamps[-1]["span_id"], run_id)
        self.assertIsNone(stamps[-1]["parent_span_id"])
        self.assertTrue(
            all(
                s["duration_ms"] is None or 0 <= s["duration_ms"] <= s["elapsed_ms"]
                for s in stamps
            )
        )

    def test_quota_exhaustion_is_recorded_without_provider_dispatch(self):
        self.provider.counts_quota = True
        with patch.object(self.app.state.engine, "reserve_budget", return_value=False):
            run_id = self.model_run()
        value = self.recording(run_id)
        self.assertEqual(value["summary"]["error_class"], "quota")
        self.assertEqual(self.provider.calls, 0)
        self.assertEqual(value["events"][-1]["trace"]["provider_status"], "not_used")

    def test_sse_reconnect_returns_the_same_recorded_trace_envelopes(self):
        run_id = self.model_run()
        before = self.database_snapshot()
        response = self.client.get(f"/api/runs/{run_id}/events?after=3")
        self.assertEqual(response.status_code, 200)
        frames = [
            json.loads(line[5:])
            for line in response.text.splitlines()
            if line.startswith("data:")
        ]
        self.assertTrue(frames)
        self.assertTrue(
            all(
                e["sequence"] > 3
                and e["runId"] == run_id
                and (e["trace"] is None or e["trace"]["trace_id"] == run_id)
                for e in frames
            )
        )
        self.assertEqual(self.database_snapshot(), before)

    def test_controlled_voice_interruption_is_a_cancelled_voice_trace(self):
        from supportloop.models import StartRun

        response = self.client.post(
            f"/api/sessions/{self.session['id']}/mode", json=self.mutation(mode="voice")
        )
        self.assertEqual(response.status_code, 200)
        body = StartRun(**self.body("LoopDesk refund policy", self.load())).model_copy(
            update={"mode": "voice"}
        )
        run = self.app.state.engine.reserve(
            UUID(self.session["id"]), self.owner, body, voice=True
        )
        self.assertIsNotNone(self.app.state.engine.claim(run["id"]))
        r = self.client.post(f"/api/runs/{run['id']}/cancel", json=self.mutation())
        self.assertEqual(r.status_code, 200, r.text)
        trace = self.recording(run["id"])
        self.assertEqual(trace["summary"]["mode"], "voice")
        self.assertEqual(trace["summary"]["status"], "cancelled")
        self.assertEqual(trace["events"][-1]["type"], "run.cancelled")
        self.assertEqual(self.provider.calls, 0)

    def test_lost_action_response_reconciles_one_receipt_and_original_trace(self):
        self.verify()
        self.run_flow()
        with patch.dict("os.environ", {"ENABLE_DEMO_FAILURES": "yes"}):
            body = self.mutation(
                proposal=self.load()["proposal"], failure_mode="lost_response"
            )
            response = self.confirm(body)
            self.assertEqual(response.status_code, 503, response.text)
            run_id = self.load()["last_run"]["id"]
            trace = self.recording(run_id)
            again = self.confirm(body)
            self.assertEqual(again.status_code, 200, again.text)
        self.assertEqual(len(self.load()["actions"]), 1)
        self.assertEqual(self.load()["last_run"]["id"], run_id)
        self.assertEqual(trace["summary"]["decision"], "ACTION_COMMITTED")

    def test_trace_migration_rollback_round_trip_preserves_events_and_receipts(self):
        run_id = self.model_run()
        root = Path(__file__).resolve().parents[3]
        with self.app.state.pool.connection() as db:
            count = db.execute(
                "SELECT count(*) AS n FROM supportloop.run_events WHERE run_id=%s",
                (run_id,),
            ).fetchone()["n"]
            db.execute(
                (root / "docs/flagship/sql/phase-03-rollback.sql").read_text(),
                prepare=False,
            )
            db.execute(
                (root / "db/migrations/20261210073916_flagship_traces.sql").read_text(),
                prepare=False,
            )
            self.assertEqual(
                db.execute(
                    "SELECT count(*) AS n FROM supportloop.run_events WHERE run_id=%s",
                    (run_id,),
                ).fetchone()["n"],
                count,
            )
            db.rollback()
        self.assertTrue(self.recording(run_id)["events"])


class MonotonicMetadata(unittest.TestCase):
    def test_process_clock_change_does_not_fabricate_durations(self):
        from supportloop.trace_capture import capture

        row = {"id": uuid4(), "response_kind": "model"}
        first = capture(row, "run.started", {})
        row["trace_clock"]["clock_id"] = "a-different-process"
        with patch("supportloop.trace_capture.time.monotonic_ns", return_value=1):
            last = capture(row, "run.completed", {})
        self.assertEqual(first.elapsed_ms, 0)
        self.assertIsNone(last.elapsed_ms)
        self.assertIsNone(last.duration_ms)
        self.assertEqual(last.timing_source, "unavailable")

    def test_monotonic_span_parent_and_duration_ignore_wall_clock(self):
        from supportloop.trace_capture import capture

        row = {"id": uuid4(), "response_kind": "tools"}
        with patch(
            "supportloop.trace_capture.time.monotonic_ns",
            side_effect=[10_000_000, 12_000_000, 19_000_000, 21_000_000],
        ):
            start = capture(row, "run.started", {})
            tool = capture(
                row, "tool.started", {"name": "get_subscription", "attempt": 1}
            )
            end = capture(
                row, "tool.completed", {"name": "get_subscription", "attempt": 1}
            )
            terminal = capture(row, "run.completed", {})
        self.assertEqual(tool.parent_span_id, start.span_id)
        self.assertEqual(tool.span_id, end.span_id)
        self.assertEqual(end.duration_ms, 7)
        self.assertEqual(terminal.duration_ms, 11)
        self.assertEqual(str(terminal.trace_id), str(row["id"]))
