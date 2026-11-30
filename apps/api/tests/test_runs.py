"""Deterministic provider, real database. No provider requests are made by this suite."""

import asyncio
import concurrent.futures
import hashlib
import json
import os
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import TypeAdapter, ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from supportloop.main import create_app  # noqa: E402
from supportloop.models import RunEvent, StartRun  # noqa: E402
from supportloop.provider import (
    Delta,
    Finished,
    ProviderFailure,
    Usage,
    redact,
)  # noqa: E402

HEADERS = {"X-SupportLoop-Client": "web"}


class ControlledProvider:
    model = "controlled-test"
    configured = True
    counts_quota = False

    def __init__(self):
        self.calls = 0
        self.prompts = []

    async def stream(self, prompt):
        self.calls += 1
        self.prompts.append(prompt)
        text = prompt[-1]["parts"][0]["text"]
        first = self.calls == 1
        if "[timeout]" in text and first:
            raise ProviderFailure("timeout")
        yield Delta("A stable first sentence. ")
        await asyncio.sleep(0.2)
        if "[partial]" in text and first:
            raise ProviderFailure("unavailable")
        for _ in range(3):
            await asyncio.sleep(0.8 if "[slow]" in text else 0.04)
            yield Delta("Another measured sentence in this demonstration. ")
        yield Usage(20, 30, 50)
        yield Finished("STOP")


def events(response):
    return [
        json.loads(line[5:])
        for line in response.text.splitlines()
        if line.startswith("data:")
    ]


class StreamingAcceptance(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(
            os.environ, {"APP_ORIGIN": "http://testserver", "APP_ENV": "development"}
        )
        self.environment.start()
        self.provider = ControlledProvider()
        self.app = create_app(self.provider)
        self.client = TestClient(self.app, headers=HEADERS)
        self.client.__enter__()
        self.ids = []
        self.session = self.create()
        self.owner = hashlib.sha256(
            self.client.cookies.get("supportloop_owner").encode()
        ).hexdigest()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        # The lifecycle has closed this pool, so reopen one only for owned test cleanup.
        from supportloop.database import make_pool

        pool = make_pool()
        pool.open()
        try:
            with pool.connection() as db:
                for session_id in self.ids:
                    db.execute(
                        "DELETE FROM supportloop.sessions WHERE id=%s", (session_id,)
                    )
        finally:
            pool.close()
            self.environment.stop()

    def create(self):
        response = self.client.post(
            "/api/sessions", json={"scenario_id": "D01", "request_id": str(uuid4())}
        )
        self.assertEqual(response.status_code, 201)
        self.ids.append(response.json()["id"])
        return response.json()

    def body(self, text="Write a fictional welcome [normal]", session=None):
        s = session or self.session
        return {
            "request_id": str(uuid4()),
            "expected_version": s["version"],
            "text": text,
            "mode": "chat",
        }

    def start(self, body=None):
        return self.client.post(
            f"/api/sessions/{self.session['id']}/runs", json=body or self.body()
        )

    def load(self):
        return self.client.get(f"/api/sessions/{self.session['id']}").json()

    def wait_run(self):
        deadline = time.monotonic() + 12
        while time.monotonic() < deadline:
            state = self.load()
            run = state["last_run"]
            if run and run["output_text"]:
                return state, run
            time.sleep(0.1)
        self.fail("The controlled provider did not persist its first delta")

    def test_stream_persistence_replay_and_owner_scope(self):
        response = self.start()
        self.assertEqual(response.status_code, 200)
        frames = events(response)
        self.assertGreaterEqual(
            len([e for e in frames if e["type"] == "answer.delta"]), 2
        )
        self.assertEqual(
            [e["sequence"] for e in frames], list(range(1, len(frames) + 1))
        )
        self.assertEqual(frames[-1]["type"], "run.completed")
        run_id = response.headers["X-Run-Id"]
        replay = events(self.client.get(f"/api/runs/{run_id}/events?after=3"))
        self.assertEqual(replay, frames[3:])
        state = self.load()
        self.assertEqual([m["role"] for m in state["messages"]], ["user", "assistant"])
        self.assertEqual(state["messages"][1]["text"], state["last_run"]["output_text"])
        trace = self.client.get(f"/api/sessions/{self.session['id']}/traces").json()
        self.assertEqual(trace["input_tokens"], 20)
        self.assertIsNotNone(trace["last_run"]["provider_ttft_ms"])
        self.assertIsNotNone(trace["last_run"]["total_ms"])
        self.assertEqual(trace["last_run"]["usage_source"], "provider")
        self.assertEqual(trace["prompt_version"], "phase-4.1")
        self.assertEqual(
            self.client.get(
                f"/api/runs/{run_id}",
                headers={"Cookie": "supportloop_owner=" + "f" * 64},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                f"/api/runs/{run_id}/events",
                headers={"Cookie": "supportloop_owner=" + "f" * 64},
            ).status_code,
            404,
        )

    def test_concurrent_submission_is_one_user_message_and_one_provider_call(self):
        body = self.body()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: self.start(body), range(2)))
        self.assertEqual([r.status_code for r in results], [200, 200])
        self.assertEqual(results[0].headers["X-Run-Id"], results[1].headers["X-Run-Id"])
        self.assertEqual(self.provider.calls, 1)
        self.assertEqual(len(self.load()["messages"]), 2)
        changed = self.start({**body, "text": "A different question"})
        self.assertEqual(changed.status_code, 409)

    def test_stop_persists_partial_and_rejects_late_output(self):
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(
                self.start, self.body("Write a long fictional greeting [slow]")
            )
            state, run = self.wait_run()
            response = self.client.post(
                f"/api/runs/{run['id']}/cancel",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": max(0, state["version"] - 1),
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["status"], "cancelled")
            frames = events(future.result(timeout=12))
        self.assertEqual(frames[-1]["type"], "run.cancelled")
        state = self.load()
        self.assertEqual(state["messages"][-1]["status"], "interrupted")
        sequence = state["last_run"]["output_text"]
        time.sleep(0.3)
        self.assertEqual(self.load()["last_run"]["output_text"], sequence)

    def test_reset_clears_active_run_without_resurrection(self):
        body = self.body("Write a long fictional greeting [slow]")
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(self.start, body)
            state, run = self.wait_run()
            response = self.client.post(
                f"/api/sessions/{state['id']}/reset",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": state["version"],
                    "scenario_id": "D02",
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["messages"], [])
            future.result(timeout=12)
        time.sleep(0.2)
        state = self.load()
        self.assertEqual(state["messages"], [])
        self.assertEqual(state["scenario"]["id"], "D02")
        self.assertIsNone(state["last_run"])
        self.assertEqual(self.client.get(f"/api/runs/{run['id']}").status_code, 404)
        self.assertEqual(self.start(body).status_code, 410)

    def test_mode_change_invalidates_active_generation(self):
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(
                self.start, self.body("Write a fictional greeting [slow]")
            )
            state, _ = self.wait_run()
            changed = self.client.post(
                f"/api/sessions/{state['id']}/mode",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": state["version"],
                    "mode": "voice",
                },
            )
            self.assertEqual(changed.status_code, 200)
            future.result(timeout=12)
        result = self.load()
        self.assertEqual(result["mode"], "voice")
        self.assertEqual(result["last_run"]["status"], "cancelled")
        self.assertEqual(result["messages"][-1]["status"], "interrupted")

    def test_failure_retry_reuses_question_and_retry_id_is_idempotent(self):
        response = self.start(self.body("Write a welcome [timeout]"))
        self.assertEqual(events(response)[-1]["type"], "run.failed")
        state = self.load()
        self.assertEqual(state["last_run"]["error_code"], "timeout")
        self.assertEqual(len(state["messages"]), 1)
        original = state["last_run"]["id"]
        body = {"request_id": str(uuid4()), "expected_version": state["version"]}
        response = self.client.post(f"/api/runs/{original}/retry", json=body)
        self.assertEqual(events(response)[-1]["type"], "run.completed")
        repeated = self.client.post(f"/api/runs/{original}/retry", json=body)
        self.assertEqual(repeated.headers["X-Run-Id"], response.headers["X-Run-Id"])
        self.assertEqual(self.provider.calls, 2)
        self.assertEqual(
            len([m for m in self.load()["messages"] if m["role"] == "user"]), 1
        )
        obsolete_retry = self.client.post(
            f"/api/runs/{original}/retry",
            json={
                "request_id": str(uuid4()),
                "expected_version": self.load()["version"],
            },
        )
        self.assertEqual(obsolete_retry.status_code, 409)

    def test_partial_failure_is_saved_as_interrupted(self):
        self.start(self.body("Write a welcome [partial]"))
        state = self.load()
        self.assertEqual(state["last_run"]["status"], "failed")
        self.assertEqual(state["messages"][-1]["status"], "interrupted")
        self.assertEqual(state["messages"][-1]["text"], "A stable first sentence. ")

    def test_policy_grounding_has_no_text_provider_usage_or_fake_cost(self):
        from unittest.mock import AsyncMock

        vector = [1.0] + [0.0] * 767
        with patch("supportloop.runs.embed", new=AsyncMock(return_value=[vector])):
            response = self.start(self.body("refund"))
        self.assertEqual(events(response)[-1]["type"], "run.completed")
        state = self.load()
        self.assertEqual(state["last_run"]["response_kind"], "grounded")
        self.assertEqual(self.provider.calls, 0)
        self.assertIsNone(state["last_run"]["input_tokens"])
        self.assertIsNone(state["last_run"]["paid_estimate_usd"])
        frames = events(response)
        verified = next(
            i
            for i, e in enumerate(frames)
            if e["type"] == "step.completed"
            and e["payload"].get("step_id") == "verification"
        )
        self.assertTrue(all(e["type"] != "answer.delta" for e in frames[:verified]))
        with patch("supportloop.runs.embed", new=AsyncMock(return_value=[vector])):
            self.start(self.body("What about that?", session=state))
        state = self.load()
        self.assertEqual(state["last_run"]["response_kind"], "grounded")
        self.start(self.body("Write a fictional welcome", session=state))
        self.assertEqual(self.load()["last_run"]["response_kind"], "model")

    def test_secret_redaction_and_runtime_event_validation(self):
        response = self.start(
            self.body("Write a welcome. api_key=SYNTHETIC-PRIVATE-VALUE")
        )
        prompt = str(self.provider.prompts)
        self.assertNotIn("SYNTHETIC-PRIVATE-VALUE", prompt)
        self.assertEqual(self.provider.prompts[0][0]["role"], "system")
        trace = self.client.get(f"/api/sessions/{self.session['id']}/traces")
        self.assertNotIn("SYNTHETIC-PRIVATE-VALUE", trace.text)
        adapter = TypeAdapter(RunEvent)
        first = events(response)[0]
        adapter.validate_python(first)
        with self.assertRaises(ValidationError):
            adapter.validate_python({**first, "sequence": 0})
        self.assertIn("[redacted]", redact("password=fictional-secret"))

    def test_quota_failure_does_not_call_provider(self):
        self.provider.counts_quota = True
        with patch.object(self.app.state.engine, "reserve_budget", return_value=False):
            self.start()
        self.assertEqual(self.load()["last_run"]["error_code"], "quota")
        self.assertEqual(self.provider.calls, 0)

    def test_abandoned_lease_is_reconciled(self):
        engine = self.app.state.engine
        run = engine.reserve(self.session["id"], self.owner, StartRun(**self.body()))
        engine.claim(run["id"])
        engine.write(run["id"], text="Saved before a simulated process failure.")
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.runs SET lease_at=now()-interval '100 seconds' WHERE id=%s",
                (run["id"],),
            )
        response = self.client.get(f"/api/runs/{run['id']}/events")
        self.assertEqual(events(response)[-1]["type"], "run.failed")
        self.assertEqual(self.load()["last_run"]["error_code"], "interrupted")

    def test_global_admission_is_bounded_and_rejected_turn_is_not_inserted(self):
        engine = self.app.state.engine
        second, third = self.create(), self.create()
        engine.reserve(self.session["id"], self.owner, StartRun(**self.body()))
        engine.reserve(second["id"], self.owner, StartRun(**self.body(session=second)))
        response = self.client.post(
            f"/api/sessions/{third['id']}/runs", json=self.body(session=third)
        )
        self.assertEqual(response.status_code, 429)
        self.assertEqual(
            self.client.get(f"/api/sessions/{third['id']}").json()["messages"], []
        )
        self.assertEqual(self.provider.calls, 0)

    def test_obsolete_generation_cannot_append_or_advance_session(self):
        engine = self.app.state.engine
        run = engine.reserve(self.session["id"], self.owner, StartRun(**self.body()))
        engine.claim(run["id"])
        engine.write(run["id"], text="Old generation text")
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.sessions SET generation=generation+1,version=version+1 WHERE id=%s",
                (self.session["id"],),
            )
        version = self.load()["version"]
        self.assertFalse(engine.write(run["id"], text="stale", final="completed"))
        state = self.load()
        self.assertEqual(state["version"], version)
        self.assertEqual(len(state["messages"]), 1)
        self.assertEqual(state["last_run"]["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
