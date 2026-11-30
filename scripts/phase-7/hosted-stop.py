"""Hosted exact-run Stop and isolation; deletes only its own fictional session."""

import json
import os
from pathlib import Path
import sys
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.database import make_pool  # noqa: E402


def frames(response):
    for line in response.iter_lines():
        if line.startswith("data:"):
            yield json.loads(line[5:])


def main():
    base = os.environ["TEST_BASE_URL"].rstrip("/")
    if not base.startswith("https://"):
        raise RuntimeError("A verified HTTPS target is required")
    output = Path(os.environ["TEST_OUTPUT_DIRECTORY"]) / "stop-isolation.json"
    if output.exists():
        raise RuntimeError("Refusing to overwrite evidence")
    ident = None
    headers = {"X-SupportLoop-Client": "web", "Origin": base}
    try:
        with (
            httpx.Client(base_url=base, headers=headers, timeout=60) as owner,
            httpx.Client(base_url=base, headers=headers, timeout=20) as stranger,
        ):
            response = owner.post(
                "/api/sessions",
                json={"request_id": str(uuid4()), "scenario_id": "D03"},
            )
            assert response.status_code == 201
            session = response.json()
            ident = session["id"]
            with owner.stream(
                "POST",
                f"/api/sessions/{ident}/runs",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": session["version"],
                    "mode": "chat",
                    "text": "Explain in detail how a paper airplane stays in the air.",
                },
            ) as stream:
                assert stream.status_code == 200
                run_id = stream.headers["X-Run-Id"]
                first = next(frames(stream))
                body = {"request_id": str(uuid4()), "expected_version": 0}
                cancelled = owner.post(f"/api/runs/{run_id}/cancel", json=body)
                assert cancelled.status_code == 200
                assert cancelled.json()["status"] == "cancelled"
            denied = []
            for path in [f"/api/runs/{run_id}", f"/api/runs/{run_id}/events"]:
                denied.append(stranger.get(path).status_code)
            denied.append(
                stranger.post(f"/api/runs/{run_id}/cancel", json=body).status_code
            )
            assert denied == [404, 404, 404]
            with owner.stream("GET", f"/api/runs/{run_id}/events") as replay:
                events = list(frames(replay))
            assert [e["sequence"] for e in events] == list(range(1, len(events) + 1))
            assert events[-1]["type"] == "run.cancelled"
            session = owner.get(f"/api/sessions/{ident}").json()
            with owner.stream(
                "POST",
                f"/api/sessions/{ident}/runs",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": session["version"],
                    "mode": "chat",
                    "text": "Check my fictional account and refund the charge after cancellation.",
                },
            ) as stream:
                assert stream.status_code == 200
                later_id = stream.headers["X-Run-Id"]
                list(frames(stream))
            assert (
                owner.post(f"/api/runs/{run_id}/cancel", json=body).status_code == 200
            )
            later = owner.get(f"/api/runs/{later_id}").json()
            assert later["status"] == "completed"
            result = {
                "base_url": base,
                "active_exact_run_stop": "cancelled",
                "first_received_event": first["type"],
                "cancelled_replay_contiguous": True,
                "foreign_run_read_replay_cancel_statuses": denied,
                "old_stop_preserves_later_run": later["status"],
                "provider_note": "The cancelled general question can consume one Free dispatch; later account verification is deterministic.",
            }
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(result, indent=2) + "\n")
            print(json.dumps(result))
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
        main()
    except Exception as exc:
        sys.exit(
            f"Hosted Stop check failed ({type(exc).__name__}); private details withheld."
        )
