"""Real WSS owner/origin/one-recognizer/reconnect guards; no provider calls."""

import asyncio
import json
import os
from pathlib import Path
import sys
import time
from uuid import uuid4

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.database import make_pool  # noqa: E402


async def main():
    base = os.environ["TEST_BASE_URL"].rstrip("/")
    if not base.startswith("https://"):
        raise RuntimeError("A verified HTTPS target is required")
    output = Path(os.environ["TEST_OUTPUT_DIRECTORY"]) / "voice-guards.json"
    if output.exists():
        raise RuntimeError("Refusing to overwrite evidence")
    ident = None
    stage = "create-session"
    try:
        async with httpx.AsyncClient(
            base_url=base, headers={"X-SupportLoop-Client": "web"}, timeout=30
        ) as client:
            response = await client.post(
                "/api/sessions",
                json={"request_id": str(uuid4()), "scenario_id": "D03"},
            )
            assert response.status_code == 201
            session = response.json()
            ident = session["id"]
            response = await client.post(
                f"/api/sessions/{ident}/mode",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": 0,
                    "mode": "voice",
                },
            )
            assert response.status_code == 200
            session = response.json()
            response = await client.post(
                f"/api/sessions/{ident}/messages",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": session["version"],
                    "mode": "voice",
                    "text": "A fictional reconnect memory marker.",
                },
            )
            assert response.status_code == 200
            messages = response.json()["messages"]
            cookie = client.cookies.get("supportloop_owner")
            url = base.replace("https://", "wss://", 1) + f"/api/sessions/{ident}/voice"
            owned_headers = {"Cookie": "supportloop_owner=" + cookie}

            async def denied(origin, headers):
                try:
                    async with connect(
                        url, origin=origin, additional_headers=headers, open_timeout=15
                    ):
                        raise AssertionError("Forbidden voice connection accepted")
                except InvalidStatus as exc:
                    assert exc.response.status_code == 403
                    return exc.response.status_code

            stage = "first-connection"
            async with connect(
                url, origin=base, additional_headers=owned_headers, open_timeout=15
            ) as ws:
                ready = json.loads(await ws.recv())
                assert ready["type"] == "ready"
                stage = "overload-rejection"
                overload = await denied(base, owned_headers)
                # The first recognizer must remain usable after rejecting the second.
                await ws.send(json.dumps({"type": "interrupt", "epoch": 1}))
                event = json.loads(await ws.recv())
                assert event["type"] == "interrupted"
                # Interruption also sends the authoritative session snapshot. Drain
                # that acknowledgement before testing an orderly reconnect.
                event = json.loads(await ws.recv())
                assert event["type"] == "session"
                response = await client.get("/ready")
                assert response.status_code == 200
                ended_at = time.monotonic()
                await ws.send(json.dumps({"type": "end"}))
            # Allow the normal server close path to release the singleton slot.
            await asyncio.sleep(0.2)
            stage = "foreign-origin"
            foreign = await denied("https://foreign.invalid", owned_headers)
            stage = "missing-owner"
            unowned = await denied(base, {})
            stage = "reconnect"
            async with connect(
                url, origin=base, additional_headers=owned_headers, open_timeout=15
            ) as ws:
                ready = json.loads(await ws.recv())
                assert ready["type"] == "ready"
                reconnect_ms = round((time.monotonic() - ended_at) * 1000)
                try:
                    event = await asyncio.wait_for(ws.recv(), timeout=0.5)
                except TimeoutError:
                    pass
                else:
                    raise AssertionError(
                        "Unexpected old event/audio on fresh connection"
                    )
                await ws.send(json.dumps({"type": "end"}))
            state = (await client.get(f"/api/sessions/{ident}")).json()
            assert state["messages"] == messages
            result = {
                "base_url": base,
                "second_recognizer_status": overload,
                "first_connection_survived_rejection": True,
                "foreign_voice_origin_status": foreign,
                "missing_owner_voice_status": unowned,
                "reconnect_ready": True,
                "reconnect_after_full_interrupt_acknowledgement": True,
                "explicit_end_control": True,
                "end_to_reconnect_ready_ms": reconnect_ms,
                "old_event_audio_replayed_within_500ms": False,
                "saved_marker_preserved": True,
                "provider_calls": 0,
                "scope": "Protocol/reconnect marker checks; actual two-turn speech and physical device evidence are separate.",
            }
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(result, indent=2) + "\n")
            print(json.dumps(result))
    except Exception as exc:
        # Retain safe failure metadata; never serialize headers, cookies or bodies.
        response = getattr(exc, "response", None)
        print(
            json.dumps(
                {
                    "stage": stage,
                    "passed": False,
                    "error_type": type(exc).__name__,
                    "http_status": getattr(response, "status_code", None),
                }
            )
        )
        raise
    finally:
        if ident:
            pool = make_pool()
            pool.open()
            try:
                with pool.connection() as db:
                    db.execute("DELETE FROM supportloop.sessions WHERE id=%s", (ident,))
            finally:
                pool.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(
            f"Hosted voice guards failed ({type(exc).__name__}); private details withheld."
        )
