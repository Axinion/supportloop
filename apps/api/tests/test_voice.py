"""Voice authorization, PCM boundaries, leases and cross-mode confirmation."""

import asyncio
import json
import struct
import threading
import unittest
from uuid import UUID, uuid4
from unittest.mock import patch, AsyncMock

import test_account_tools as accounts
from starlette.websockets import WebSocketDisconnect
from fastapi import HTTPException
from supportloop.voice import (
    decode_input,
    HEADER,
    speech_text,
    synthesize,
    VoiceConnection,
)
from supportloop.models import StartRun


class FakeRecognizer:
    def AcceptWaveform(self, data):
        return True

    def Result(self):
        return json.dumps({"text": "What is the refund window?"})

    def PartialResult(self):
        return json.dumps({"partial": "refund"})


class VoiceAcceptance(unittest.TestCase):
    create = accounts.AccountAcceptance.create
    body = accounts.AccountAcceptance.body
    load = accounts.AccountAcceptance.load
    tearDown = accounts.AccountAcceptance.tearDown
    mutation = accounts.AccountAcceptance.mutation
    verify = accounts.AccountAcceptance.verify
    run_flow = accounts.AccountAcceptance.run_flow
    confirm = accounts.AccountAcceptance.confirm
    setUp = accounts.AccountAcceptance.setUp

    def mode(self, value):
        r = self.client.post(
            f"/api/sessions/{self.session['id']}/mode", json=self.mutation(mode=value)
        )
        self.assertEqual(r.status_code, 200)
        return r.json()

    def socket(self, headers=None):
        return self.client.websocket_connect(
            f"/api/sessions/{self.session['id']}/voice",
            headers=headers or {"origin": "http://testserver"},
        )

    def test_worklet_asset_and_development_fixture_gate(self):
        response = self.client.get("/voice-capture.js")
        self.assertEqual(response.status_code, 200)
        self.assertIn("javascript", response.headers["content-type"])
        self.assertIn("registerProcessor", response.text)
        self.assertIn(
            "microphone=(self)", self.client.get("/").headers["permissions-policy"]
        )
        self.assertEqual(self.client.get("/api/voice-fixture").status_code, 404)

    def test_socket_rejects_origin_missing_owner_and_chat_mode(self):
        for origin in ("https://untrusted.invalid", "http://testserver"):
            with self.assertRaises(WebSocketDisconnect):
                with self.socket({"origin": origin}):
                    pass
        self.mode("voice")
        with self.assertRaises(WebSocketDisconnect):
            with self.client.websocket_connect(
                f"/api/sessions/{self.session['id']}/voice",
                headers={"origin": "http://testserver", "cookie": ""},
            ):
                pass

    def test_single_recognizer_and_malformed_audio_close(self):
        self.mode("voice")
        self.app.state.voice.recognizer_factory = FakeRecognizer
        with self.socket() as ws:
            self.assertEqual(ws.receive_json()["type"], "ready")
            with self.assertRaises(WebSocketDisconnect):
                with self.socket():
                    pass
            ws.send_bytes(b"bad")
            self.assertEqual(ws.receive_json()["type"], "error")

    def test_end_control_releases_recognizer_for_fresh_connection(self):
        self.mode("voice")
        self.app.state.voice.recognizer_factory = FakeRecognizer
        before = self.load()["messages"]
        with self.socket() as ws:
            self.assertEqual(ws.receive_json()["type"], "ready")
            ws.send_json({"type": "end"})
            with self.assertRaises(WebSocketDisconnect):
                ws.receive_json()
        with self.socket() as fresh:
            ready = fresh.receive_json()
            self.assertEqual(ready["type"], "ready")
            self.assertEqual(ready["session"]["messages"], before)
            fresh.send_json({"type": "end"})
            with self.assertRaises(WebSocketDisconnect):
                fresh.receive_json()

    def test_voice_final_commits_once_and_only_verified_audio_is_emitted(self):
        s = self.mode("voice")
        self.app.state.voice.recognizer_factory = FakeRecognizer
        with self.app.state.pool.connection() as db:
            vector = json.loads(
                db.execute(
                    "SELECT embedding::text AS v FROM supportloop.knowledge_chunks WHERE id='BILL-5'"
                ).fetchone()["v"]
            )
        with (
            patch("supportloop.runs.embed", new=AsyncMock(return_value=[vector])),
            patch(
                "supportloop.voice.synthesize",
                new=AsyncMock(return_value=(16000, b"\1\0" * 3200)),
            ),
        ):
            with self.socket() as ws:
                ready = ws.receive_json()
                self.assertEqual(ready["type"], "ready")
                ws.send_bytes(struct.pack("!I", 0) + b"\0\0" * 1600)
                run_id = None
                while True:
                    item = ws.receive_json()
                    if item["type"] == "transcript.final":
                        run_id = item["runId"]
                        turn_id = item["turnId"]
                    if (
                        item["type"] == "session"
                        and item["session"]["last_run"]
                        and item["session"]["last_run"]["status"] == "completed"
                    ):
                        break
                self.assertEqual(
                    len(
                        [m for m in item["session"]["messages"] if m["role"] == "user"]
                    ),
                    1,
                )
                self.assertEqual(item["session"]["messages"][0]["mode"], "voice")
                ws.send_json({"type": "speak", "runId": run_id})
                audio = ws.receive_json()
                self.assertEqual(audio["type"], "audio.start")
                frame = ws.receive_bytes()
                epoch, ident, sequence = HEADER.unpack(frame[:24])
                self.assertEqual(
                    (epoch, str(UUID(bytes=ident)), sequence), (0, run_id, 0)
                )
                self.assertTrue(any(frame[24:]))
                ws.receive_bytes()
                self.assertEqual(ws.receive_json()["type"], "audio.end")
                # Identical internal turn reservation replays the same run and user message.
                with self.app.state.pool.connection() as db:
                    lease = db.execute(
                        "SELECT voice_epoch FROM supportloop.sessions WHERE id=%s",
                        (s["id"],),
                    ).fetchone()["voice_epoch"]
                body = StartRun(
                    request_id=turn_id,
                    expected_version=0,
                    text="What is the refund window?",
                    mode="voice",
                )
                replay = self.app.state.engine.reserve(
                    UUID(s["id"]),
                    self.owner,
                    body,
                    voice=True,
                    voice_turn_id=UUID(turn_id),
                    voice_epoch=lease,
                )
                self.assertEqual(str(replay["id"]), run_id)
        self.assertEqual(
            len([m for m in self.load()["messages"] if m["role"] == "user"]), 1
        )

    def test_unmatched_speech_clarifies_without_model_or_embedding(self):
        s = self.mode("voice")
        with self.app.state.pool.connection() as db:
            lease = db.execute(
                "SELECT voice_epoch FROM supportloop.sessions WHERE id=%s", (s["id"],)
            ).fetchone()["voice_epoch"]
        turn = uuid4()
        body = StartRun(
            request_id=turn,
            expected_version=s["version"],
            text="what is dirty fun window",
            mode="voice",
        )
        run = self.app.state.engine.reserve(
            UUID(s["id"]),
            self.owner,
            body,
            voice=True,
            voice_turn_id=turn,
            voice_epoch=lease,
        )

        async def exercise():
            await self.app.state.engine.generate(run["id"])

        with patch("supportloop.runs.embed", new=AsyncMock()) as embeddings:
            asyncio.run(exercise())
            self.assertEqual(embeddings.await_count, 0)
        state = self.load()
        self.assertEqual(state["last_run"]["finish_reason"], "CLARIFY_SPEECH")
        self.assertEqual(self.provider.calls, 0)
        self.assertEqual(state["actions"], [])
        self.assertIn("repeat", state["messages"][-1]["text"])

    def test_stale_socket_epoch_cannot_reserve_after_mode_roundtrip(self):
        s = self.mode("voice")
        with self.app.state.pool.connection() as db:
            lease = db.execute(
                "SELECT voice_epoch FROM supportloop.sessions WHERE id=%s", (s["id"],)
            ).fetchone()["voice_epoch"]
        self.mode("chat")
        s = self.mode("voice")
        body = StartRun(
            request_id=uuid4(),
            expected_version=s["version"],
            text="refund",
            mode="voice",
        )
        with self.assertRaises(HTTPException):
            self.app.state.engine.reserve(
                UUID(s["id"]), self.owner, body, voice=True, voice_epoch=lease
            )
        self.assertEqual(self.load()["messages"], [])
        response = self.client.post(
            f"/api/sessions/{s['id']}/runs", json=body.model_dump(mode="json")
        )
        self.assertEqual(response.status_code, 409)

    def test_pending_proposal_and_verified_facts_survive_mode_switch(self):
        self.verify()
        _, s = self.run_flow()
        proposal = s["proposal"]
        s = self.mode("voice")
        self.assertTrue(s["verified"])
        self.assertEqual(s["proposal"], proposal)
        r = self.confirm(self.mutation(proposal=proposal))
        self.assertEqual(r.status_code, 200)
        s = self.mode("chat")
        self.assertTrue(s["verified"])
        self.assertEqual(len(s["actions"]), 1)
        self.assertEqual(s["actions"][0]["invoice"], "I01")

    def test_reset_revokes_live_socket_and_clears_only_its_generation(self):
        self.mode("voice")
        self.app.state.voice.recognizer_factory = FakeRecognizer
        with self.socket() as ws:
            ws.receive_json()
            r = self.client.post(
                f"/api/sessions/{self.session['id']}/reset",
                json=self.mutation(scenario_id="D01"),
            )
            self.assertEqual(r.status_code, 200)
            with self.assertRaises(WebSocketDisconnect):
                ws.receive_json()
        self.assertEqual(self.load()["messages"], [])

    def test_disconnect_during_reservation_reconciles_cancelled_run(self):
        self.mode("voice")
        service = self.app.state.voice
        row = service.claim(UUID(self.session["id"]), self.owner)

        class Socket:
            async def send_json(self, value):
                pass

        connection = VoiceConnection(service, Socket(), row, self.owner)
        reached = threading.Event()
        release = threading.Event()
        original = self.app.state.engine.reserve

        def delayed(*args, **kwargs):
            reached.set()
            release.wait(15)
            return original(*args, **kwargs)

        async def exercise():
            with patch.object(self.app.state.engine, "reserve", delayed):
                task = asyncio.create_task(connection.answer("refund", uuid4(), 0))
                self.assertTrue(await asyncio.to_thread(reached.wait, 15))
                task.cancel()
                await asyncio.sleep(0)
                task.cancel()
                release.set()
                await asyncio.gather(task, return_exceptions=True)

        asyncio.run(exercise())
        state = self.load()
        self.assertEqual(state["last_run"]["status"], "cancelled")
        self.assertEqual(len([m for m in state["messages"] if m["role"] == "user"]), 1)


class SpeechBoundary(unittest.TestCase):
    def test_pcm_format_epoch_and_binary_header(self):
        frame = struct.pack("!I", 2) + b"\1\0" * 1600
        self.assertEqual(decode_input(frame, 1), b"")
        self.assertEqual(len(decode_input(frame, 2)), 3200)
        for bad in (b"", b"12345", b"0" * 3206):
            with self.assertRaises(ValueError):
                decode_input(bad, 0)
        self.assertEqual(HEADER.size, 24)

    def test_unreleased_and_general_model_text_never_enter_policy_audio(self):
        with self.assertRaises(ValueError):
            speech_text({"status": "running"})
        text = speech_text(
            {
                "status": "completed",
                "response_kind": "model",
                "output_text": "Invented unsupported refund claim",
            }
        )
        self.assertNotIn("Invented", text)
        self.assertEqual(
            speech_text(
                {
                    "status": "completed",
                    "response_kind": "grounded",
                    "output_text": "Approved canonical passage",
                }
            ),
            "Approved canonical passage",
        )

    def test_real_local_synthesis_produces_pcm(self):
        rate, pcm = asyncio.run(synthesize("The refund window is seven days."))
        self.assertIn(rate, (16000, 22050))
        self.assertTrue(any(pcm))
        self.assertGreater(len(pcm), 1000)
