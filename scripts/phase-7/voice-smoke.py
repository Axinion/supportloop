"""Synthetic speech through the real socket, recognizer, grounding and synthesis.

Uses two free query embeddings; creates and deletes only its own fictional session.
No physical microphone or speaker is exercised.
"""

import asyncio
import json
import os
import math
import struct
import sys
import time
from array import array
from pathlib import Path
from uuid import uuid4

import httpx
from websockets.asyncio.client import connect

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.voice import synthesize, HEADER  # noqa: E402
from supportloop.database import make_pool  # noqa: E402

BASE = os.getenv("TEST_BASE_URL", "http://127.0.0.1:48240").rstrip("/")


async def main():
    output_directory = Path(os.getenv("TEST_OUTPUT_DIRECTORY", ROOT / "docs/phase-7"))
    output_path = output_directory / "digital-smoke.json"
    if BASE.startswith("https://") and output_path.exists():
        raise RuntimeError("Refusing to overwrite hosted or local voice evidence")
    rate, pcm = await synthesize("What is the refund window?")
    if rate != 16000:
        import audioop

        pcm = audioop.ratecv(pcm, 2, 1, rate, 16000, None)[0]
    pcm += b"\0\0" * 32000
    async with httpx.AsyncClient(
        base_url=BASE, headers={"X-SupportLoop-Client": "web"}, timeout=30
    ) as client:
        response = await client.post(
            "/api/sessions", json={"scenario_id": "D03", "request_id": str(uuid4())}
        )
        response.raise_for_status()
        session = response.json()
        ident = session["id"]
        try:
            response = await client.post(
                f"/api/sessions/{ident}/mode",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": session["version"],
                    "mode": "voice",
                },
            )
            response.raise_for_status()
            cookie = client.cookies.get("supportloop_owner")
            async with connect(
                f"{BASE.replace('http', 'ws', 1)}/api/sessions/{ident}/voice",
                origin=BASE,
                additional_headers={"Cookie": "supportloop_owner=" + cookie},
                max_size=100_000,
                open_timeout=15,
            ) as ws:
                ready = json.loads(await ws.recv())
                assert ready["type"] == "ready"
                partials = set()
                finals = []
                samples = 0
                energy = 0
                sequences = []
                first_audio = None
                final_at = None
                epoch = 0
                stage = 0
                began = time.perf_counter()

                async def send_audio(tag):
                    for offset in range(0, len(pcm), 3200):
                        chunk = pcm[offset : offset + 3200]
                        await ws.send(struct.pack("!I", tag) + chunk)
                        await asyncio.sleep(len(chunk) / 32000)

                sender = asyncio.create_task(send_audio(0))
                async with asyncio.timeout(55):
                    while True:
                        message = await ws.recv()
                        if isinstance(message, bytes):
                            tag, run_bytes, sequence = HEADER.unpack(message[:24])
                            if tag != epoch:
                                continue
                            sequences.append(sequence)
                            values = array("h", message[24:])
                            samples += len(values)
                            energy += sum((v / 32768) ** 2 for v in values)
                            if first_audio is None:
                                first_audio = round(
                                    (time.perf_counter() - final_at) * 1000
                                )
                            if stage == 0 and len(sequences) >= 2:
                                await sender
                                epoch = 1
                                await ws.send(
                                    json.dumps({"type": "interrupt", "epoch": 1})
                                )
                                stage = 1
                            continue
                        event = json.loads(message)
                        if event["type"] == "error":
                            raise RuntimeError("Voice service reported a safe error")
                        if event["type"] == "transcript.partial" and event.get("text"):
                            partials.add(event["text"])
                        if event["type"] == "transcript.final":
                            finals.append(event["text"])
                            final_at = time.perf_counter()
                        if event["type"] == "session":
                            run = event["session"]["last_run"]
                            if (
                                run
                                and run["status"] == "completed"
                                and run["id"] not in requested
                            ):
                                requested.add(run["id"])
                                await ws.send(
                                    json.dumps({"type": "speak", "runId": run["id"]})
                                )
                        if event["type"] == "interrupted" and stage == 1:
                            stage = 2
                            sequences = []
                            sender = asyncio.create_task(send_audio(1))
                        if event["type"] == "audio.end" and stage == 2:
                            break
                await sender
                state = (await client.get("/api/sessions/" + ident)).json()
                assert (
                    len(finals) == 2
                    and len([m for m in state["messages"] if m["role"] == "user"]) == 2
                )
                assert all(m["mode"] == "voice" for m in state["messages"])
                assert sequences == list(range(len(sequences))) and energy > 0
                result = {
                    "base_url": BASE,
                    "partial_variants": len(partials),
                    "final_transcripts": finals,
                    "saved_messages": len(state["messages"]),
                    "second_reply_pcm_chunks": len(sequences),
                    "pcm_rms": round(math.sqrt(energy / samples), 4),
                    "first_final_received_to_audio_ms": first_audio,
                    "elapsed_ms": round((time.perf_counter() - began) * 1000),
                    "interruption_acknowledged": stage == 2,
                    "voice_metrics": state["last_run"]["voice_metrics"],
                    "physical_audio_tested": False,
                }
                output_directory.mkdir(parents=True, exist_ok=True)
                output_path.write_text(json.dumps(result, indent=2) + "\n")
                print(json.dumps(result))
        finally:
            pool = make_pool()
            pool.open()
            try:
                with pool.connection() as db:
                    db.execute("DELETE FROM supportloop.sessions WHERE id=%s", (ident,))
            finally:
                pool.close()


requested = set()
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(
            f"Digital voice smoke failed ({type(exc).__name__}). No credential or provider response body is logged."
        )
