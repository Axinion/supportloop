"""Bounded offline speech transport. Raw microphone audio is never stored."""

import asyncio
import io
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import time
import wave
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException, WebSocket, WebSocketDisconnect
from psycopg.types.json import Jsonb

from .sessions import credential, owned, state
from .database import ROOT
from .models import StartRun
from .grounding import verify
from .account_tools import access_tiers

RATE = 16000
MAX_SECONDS = 60
HEADER = struct.Struct("!I16sI")


def decode_input(data, epoch):
    if not 6 <= len(data) <= 3204 or (len(data) - 4) % 2:
        raise ValueError("Invalid PCM frame")
    tag = struct.unpack("!I", data[:4])[0]
    return data[4:] if tag == epoch else b""


def speech_text(run):
    # No generative support prose is admitted by this audio boundary.
    if run["status"] != "completed":
        raise ValueError("Unreleased answer")
    if run["response_kind"] not in ("grounded", "tools"):
        return "The general answer is saved as text. Voice playback supports cited LoopDesk policies and the verified fictional account workflow."
    text = run["output_text"]
    if len(text) > 500 or len(text.split()) > 85:
        return "The verified answer is saved in the conversation. Please read the complete details and cited sources before taking action."
    return text


async def synthesize(text):
    if not text.strip() or len(text) > 4000:
        raise ValueError("Speech text bound")
    binary = shutil.which("espeak-ng")
    proc = None
    try:
        if binary:
            proc = await asyncio.create_subprocess_exec(
                binary,
                "--stdout",
                "--stdin",
                "-v",
                "en-us",
                "-s",
                "175",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            async with asyncio.timeout(10):
                wav, _ = await proc.communicate(text.encode())
        elif (
            sys.platform == "darwin"
            and shutil.which("say")
            and os.getenv("APP_ENV") != "production"
        ):
            # Only synthesized approved output touches this disposable file.
            with tempfile.TemporaryDirectory(prefix="supportloop-tts-") as folder:
                target = str(Path(folder) / "approved.wav")
                proc = await asyncio.create_subprocess_exec(
                    "/usr/bin/say",
                    "-o",
                    target,
                    "--file-format=WAVE",
                    "--data-format=LEI16@16000",
                    "-f",
                    "-",
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                async with asyncio.timeout(10):
                    await proc.communicate(text.encode())
                wav = Path(target).read_bytes()
        else:
            raise ValueError("Speech synthesis unavailable")
        if proc.returncode != 0 or len(wav) > 4_000_000:
            raise ValueError("Speech synthesis failed")
        with wave.open(io.BytesIO(wav), "rb") as audio:
            rate = audio.getframerate()
            if (
                audio.getnchannels() != 1
                or audio.getsampwidth() != 2
                or rate not in (16000, 22050)
            ):
                raise ValueError("Unsupported synthesis format")
            pcm = audio.readframes(rate * 41)
        if not pcm or len(pcm) > rate * 2 * 40:
            raise ValueError(
                "Answer exceeds forty-second speech limit; read the saved text"
            )
        return rate, pcm
    finally:
        if proc and proc.returncode is None:
            proc.kill()
            await proc.wait()


class VoiceService:
    def __init__(self, pool, engine):
        self.pool = pool
        self.engine = engine
        self.model = None
        self.slot = asyncio.Lock()
        self.connections = {}
        self.loop = asyncio.get_running_loop()
        self.recognizer_factory = None

    @property
    def synth_name(self):
        if shutil.which("espeak-ng"):
            return "eSpeak NG"
        if (
            sys.platform == "darwin"
            and shutil.which("say")
            and os.getenv("APP_ENV") != "production"
        ):
            return "macOS local voice"
        return None

    @property
    def model_path(self):
        paths = [
            Path(os.getenv("VOSK_MODEL_PATH", "/nonexistent")),
            ROOT / ".local/speech/vosk-model-small-en-us-0.15",
            ROOT / "assets/vosk-model-small-en-us-0.15",
        ]
        return next((p for p in paths if (p / "am/final.mdl").is_file()), None)

    @property
    def configured(self):
        return bool(self.model_path and self.synth_name)

    def recognizer(self):
        if self.recognizer_factory:
            return self.recognizer_factory()
        from vosk import Model, KaldiRecognizer, SetLogLevel

        SetLogLevel(-1)
        if self.model is None:
            self.model = Model(str(self.model_path))
        return KaldiRecognizer(self.model, RATE)

    def invalidate(self, session_id):
        connection = self.connections.get(str(session_id))
        if connection:
            self.loop.call_soon_threadsafe(
                lambda: asyncio.create_task(connection.shutdown())
            )

    async def close(self):
        await asyncio.gather(
            *(c.shutdown() for c in list(self.connections.values())),
            return_exceptions=True,
        )

    def claim(self, session_id, owner):
        with self.pool.connection() as db:
            s = owned(db, session_id, owner, lock=True)
            if s["mode"] != "voice" or s["control_mode"] != "ai":
                raise HTTPException(409, "Select voice mode first.")
            s = db.execute(
                "UPDATE supportloop.sessions SET voice_epoch=gen_random_uuid() WHERE id=%s RETURNING *",
                (session_id,),
            ).fetchone()
            return s

    async def connect(self, ws: WebSocket, session_id, origin, production):
        allowed = (
            {origin}
            if production
            else {origin, "http://localhost:5173", "http://127.0.0.1:5173"}
        )
        if (
            ws.headers.get("origin") not in allowed
            or self.slot.locked()
            or not self.configured
        ):
            await ws.close(code=1008)
            return
        try:
            owner = credential(ws)
            async with self.slot:
                s = await asyncio.to_thread(self.claim, session_id, owner)
                await ws.accept()
                connection = VoiceConnection(self, ws, s, owner)
                self.connections[str(session_id)] = connection
                try:
                    recognizer = await asyncio.to_thread(self.recognizer)
                    await connection.listen(recognizer)
                finally:
                    await connection.shutdown()
                    self.connections.pop(str(session_id), None)
        except (HTTPException, WebSocketDisconnect, RuntimeError):
            try:
                await ws.close(code=1008)
            except RuntimeError:
                pass


class VoiceConnection:
    def __init__(self, service, ws, session, owner):
        self.service = service
        self.ws = ws
        self.session = session
        self.owner = owner
        self.epoch = 0
        self.closed = False
        self.send_lock = asyncio.Lock()
        self.pipeline = None
        self.speech = None
        self.run_id = None
        self.spoken = set()
        self.turn_id = uuid4()
        self.last_partial = ""
        self.began = time.monotonic()
        self.byte_count = 0
        self.controls = 0

    async def send(self, kind, **values):
        if self.closed:
            return
        async with self.send_lock:
            await self.ws.send_json({"type": kind, "epoch": self.epoch, **values})

    def current(self):
        with self.service.pool.connection() as db:
            s = owned(db, self.session["id"], self.owner)
            if (
                s["voice_epoch"] != self.session["voice_epoch"]
                or s["mode"] != "voice"
                or s["generation"] != self.session["generation"]
            ):
                raise HTTPException(409, "Voice lease expired.")
            return s

    def snapshot(self):
        with self.service.pool.connection() as db:
            return state(db, owned(db, self.session["id"], self.owner)).model_dump(
                mode="json"
            )

    def cancel_run(self, exact_id=None):
        from .runs import finish_locked

        target = exact_id or self.run_id
        if not target:
            return
        with self.service.pool.connection() as db:
            s = owned(db, self.session["id"], self.owner, lock=True)
            r = db.execute(
                "SELECT * FROM supportloop.runs WHERE id=%s AND session_id=%s FOR UPDATE",
                (target, s["id"]),
            ).fetchone()
            if r and r["status"] in ("pending", "running"):
                finish_locked(db, s, r, "cancelled")
        self.service.engine.signal_cancel(target)

    async def interrupt(self, epoch):
        if not self.epoch < epoch <= self.epoch + 1:
            raise ValueError("Invalid voice epoch")
        self.epoch = epoch
        tasks = [
            task
            for task in (self.pipeline, self.speech)
            if task and task is not asyncio.current_task()
        ]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if self.run_id:
            await asyncio.to_thread(
                self.metric, self.run_id, {"audio_interrupted": True}
            )
        await asyncio.to_thread(self.cancel_run)
        await self.send("interrupted")
        await self.send("session", session=await asyncio.to_thread(self.snapshot))

    async def shutdown(self):
        if self.closed:
            return
        self.closed = True
        for task in (self.pipeline, self.speech):
            if task and task is not asyncio.current_task():
                task.cancel()
        try:
            await asyncio.to_thread(self.cancel_run)
        except Exception:
            pass
        await asyncio.gather(
            *(
                t
                for t in (self.pipeline, self.speech)
                if t and t is not asyncio.current_task()
            ),
            return_exceptions=True,
        )
        try:
            await self.ws.close(code=1000)
        except (RuntimeError, WebSocketDisconnect):
            pass

    async def listen(self, recognizer):
        await self.send(
            "ready",
            session=await asyncio.to_thread(self.snapshot),
            sampleRate=RATE,
            maxSeconds=MAX_SECONDS,
            speechEngine=self.service.synth_name,
        )
        try:
            async with asyncio.timeout(MAX_SECONDS):
                while not self.closed:
                    message = await asyncio.wait_for(self.ws.receive(), 20)
                    if message["type"] == "websocket.disconnect":
                        break
                    if message.get("bytes") is not None:
                        data = decode_input(message["bytes"], self.epoch)
                        self.byte_count += len(data)
                        if (
                            self.byte_count > RATE * 2 * MAX_SECONDS
                            or self.byte_count
                            > RATE * 2 * (time.monotonic() - self.began + 2)
                        ):
                            raise ValueError("Audio rate exceeded")
                        if not data:
                            continue
                        final = await asyncio.to_thread(recognizer.AcceptWaveform, data)
                        result = json.loads(
                            recognizer.Result() if final else recognizer.PartialResult()
                        )
                        text = result.get("text" if final else "partial", "")[
                            :2000
                        ].strip()
                        if final:
                            self.last_partial = ""
                            if text:
                                if self.pipeline and not self.pipeline.done():
                                    await self.interrupt(self.epoch + 1)
                                turn = self.turn_id
                                self.turn_id = uuid4()
                                self.pipeline = asyncio.create_task(
                                    self.answer(text, turn, self.epoch)
                                )
                        elif text != self.last_partial:
                            self.last_partial = text
                            await self.send(
                                "transcript.partial",
                                turnId=str(self.turn_id),
                                text=text,
                            )
                    else:
                        raw = message.get("text", "")
                        self.controls += 1
                        if len(raw) > 1024 or self.controls > 120:
                            raise ValueError("Control size exceeded")
                        data = json.loads(raw)
                        if data.get("type") == "end":
                            break
                        elif data.get("type") == "interrupt":
                            await self.interrupt(int(data["epoch"]))
                        elif data.get("type") == "speak":
                            run_id = UUID(data["runId"])
                            if run_id not in self.spoken:
                                self.spoken.add(run_id)
                                if self.speech:
                                    self.speech.cancel()
                                self.speech = asyncio.create_task(
                                    self.speak(run_id, self.epoch)
                                )
                        elif data.get("type") == "metrics":
                            values = {
                                k: v
                                for k, v in data.get("values", {}).items()
                                if k
                                in (
                                    "browser_final_to_first_audio_ms",
                                    "browser_speech_request_to_first_audio_ms",
                                    "browser_stop_ms",
                                )
                                and type(v) in (int, float)
                                and 0 <= v <= 120000
                            }
                            if values:
                                await asyncio.to_thread(
                                    self.metric, UUID(data["runId"]), values
                                )
                        else:
                            raise ValueError("Unsupported voice control")
        except (WebSocketDisconnect, TimeoutError):
            pass
        except (ValueError, KeyError, TypeError):
            await self.send(
                "error",
                detail="Voice input exceeded its format or rate limit. Reconnect or return to chat.",
            )

    async def answer(self, text, turn, epoch):
        try:
            await asyncio.to_thread(self.cancel_run)
            s = await asyncio.to_thread(self.current)
            body = StartRun(
                request_id=turn, expected_version=s["version"], text=text, mode="voice"
            )
            if re.search(r"\b(code|password|secret|api key)\b", text, re.I):
                await self.send(
                    "error",
                    detail="Use the dedicated fictional verification field for codes. This transcript was not saved or submitted.",
                )
                return
            reservation = asyncio.create_task(
                asyncio.to_thread(
                    self.service.engine.reserve,
                    s["id"],
                    self.owner,
                    body,
                    voice=True,
                    voice_turn_id=turn,
                    voice_epoch=s["voice_epoch"],
                )
            )
            try:
                run = await asyncio.shield(reservation)
            except asyncio.CancelledError:
                # An in-flight database reservation cannot be cancelled by asyncio.
                # Repeated Stop/disconnect signals must still reconcile its exact ID.
                while True:
                    try:
                        run = await asyncio.shield(reservation)
                        break
                    except asyncio.CancelledError:
                        continue
                cleanup = asyncio.create_task(
                    asyncio.to_thread(self.cancel_run, run["id"])
                )
                while not cleanup.done():
                    try:
                        await asyncio.shield(cleanup)
                    except asyncio.CancelledError:
                        continue
                cleanup.result()
                raise
            if self.closed or epoch != self.epoch:
                self.run_id = run["id"]
                await asyncio.to_thread(self.cancel_run)
                return
            self.run_id = run["id"]
            self.service.engine.start(run["id"])
            await self.send(
                "transcript.final",
                runId=str(run["id"]),
                turnId=str(turn),
                text=text,
                generation=run["generation"],
                version=run["version"],
            )
            await self.send("session", session=await asyncio.to_thread(self.snapshot))
            cursor = 0
            while epoch == self.epoch and not self.closed:
                run, events = await asyncio.to_thread(
                    self.service.engine.events, run["id"], self.owner, cursor
                )
                for event in events:
                    cursor = event["sequence"]
                    await self.send("event", event=event)
                if (
                    run["status"] not in ("pending", "running")
                    and cursor >= run["last_sequence"]
                ):
                    await self.send(
                        "session", session=await asyncio.to_thread(self.snapshot)
                    )
                    return
                await asyncio.sleep(0.2)
        except asyncio.CancelledError:
            raise
        except Exception:
            if self.closed or epoch != self.epoch:
                return
            await self.send(
                "error",
                detail="This voice turn could not finish. Your saved session can be checked in chat.",
            )

    def approved(self, run_id):
        s = self.current()
        with self.service.pool.connection() as db:
            latest = db.execute(
                "SELECT * FROM supportloop.runs WHERE session_id=%s ORDER BY created_at DESC,id DESC LIMIT 1",
                (s["id"],),
            ).fetchone()
            if (
                not latest
                or latest["id"] != run_id
                or latest["generation"] != s["generation"]
                or latest["status"] != "completed"
            ):
                raise ValueError("Obsolete speech")
            plan = latest["grounding"]
            if (
                plan.get("private")
                and not db.execute(
                    "SELECT verified FROM supportloop.customer_snapshots WHERE session_id=%s",
                    (s["id"],),
                ).fetchone()["verified"]
            ):
                raise ValueError("Private speech blocked")
            if not verify(db, plan, access_tiers(db, s["id"])):
                raise ValueError("Evidence changed")
            return latest, speech_text(latest)

    def metric(self, run_id, values):
        with self.service.pool.connection() as db:
            db.execute(
                """UPDATE supportloop.runs r SET voice_metrics=voice_metrics || %s FROM supportloop.sessions s
            WHERE r.id=%s AND r.session_id=s.id AND s.id=%s AND s.owner_hash=%s AND s.generation=r.generation AND s.expires_at>now()""",
                (Jsonb(values), run_id, self.session["id"], self.owner),
            )

    async def speak(self, run_id, epoch):
        try:
            run, text = await asyncio.to_thread(self.approved, run_id)
            self.run_id = run_id
            began = time.perf_counter()
            rate, pcm = await synthesize(text)
            await asyncio.to_thread(self.approved, run_id)
            if self.closed or self.epoch != epoch:
                return
            metrics = {
                "tts_prepare_ms": round((time.perf_counter() - began) * 1000),
                "pcm_duration_ms": round(len(pcm) / 2 / rate * 1000),
                "sample_rate": rate,
                "synthesizer": self.service.synth_name,
            }
            await asyncio.to_thread(self.metric, run_id, metrics)
            await self.send(
                "audio.start",
                runId=str(run_id),
                turnId=str(run["turn_id"]),
                generation=run["generation"],
                version=run["version"],
                sampleRate=rate,
                **metrics,
            )
            for sequence, offset in enumerate(range(0, len(pcm), 3200)):
                if self.closed or self.epoch != epoch:
                    return
                async with self.send_lock:
                    await self.ws.send_bytes(
                        HEADER.pack(epoch, run_id.bytes, sequence)
                        + pcm[offset : offset + 3200]
                    )
                await asyncio.sleep(0)
            await self.send("audio.end", runId=str(run_id))
        except asyncio.CancelledError:
            raise
        except Exception:
            if not self.closed and epoch == self.epoch and self.run_id == run_id:
                try:
                    await asyncio.to_thread(self.approved, run_id)
                except Exception:
                    return
                await self.send(
                    "error",
                    detail="Speech playback is unavailable for this answer. Its saved text remains available.",
                )
