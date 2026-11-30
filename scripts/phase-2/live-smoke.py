"""One real model run verifies incremental delivery, reconnect replay and durable output."""

import json
import os
import sys
import time
from pathlib import Path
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
    session_id = None
    with httpx.Client(
        base_url=os.getenv("TEST_BASE_URL", "http://127.0.0.1:48240"),
        headers={"X-SupportLoop-Client": "web"},
        timeout=60,
    ) as client:
        created = client.post(
            "/api/sessions", json={"request_id": str(uuid4()), "scenario_id": "D01"}
        )
        assert created.status_code == 201
        session = created.json()
        session_id = session["id"]
        try:
            begin = time.perf_counter()
            cursor, text, arrivals = 0, "", []
            terminal = None
            with client.stream(
                "POST",
                f"/api/sessions/{session_id}/runs",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": session["version"],
                    "text": "Explain in about 150 words how a paper airplane stays in the air. Use short paragraphs.",
                    "mode": "chat",
                },
            ) as response:
                assert response.status_code == 200
                run_id = response.headers["X-Run-Id"]
                for event in frames(response):
                    cursor = event["sequence"]
                    terminal = event["type"]
                    if event["type"] == "answer.delta":
                        text += event["payload"]["text"]
                        arrivals.append(round(1000 * (time.perf_counter() - begin)))
                        if len(arrivals) == 2:
                            break
            # Closing the first reader intentionally exercises the reconnect path.
            with client.stream(
                "GET", f"/api/runs/{run_id}/events", params={"after": cursor}
            ) as response:
                assert response.status_code == 200
                final = None
                for event in frames(response):
                    assert event["sequence"] == cursor + 1
                    cursor = event["sequence"]
                    if event["type"] == "answer.delta":
                        text += event["payload"]["text"]
                    if event["type"] == "answer.completed":
                        final = event["payload"]["text"]
                    terminal = event["type"]
            loaded = client.get(f"/api/sessions/{session_id}").json()
            run = loaded["last_run"]
            if run["status"] != "completed":
                print(
                    json.dumps(
                        {"status": run["status"], "errorCode": run["error_code"]}
                    )
                )
            assert terminal == "run.completed"
            assert len(arrivals) == 2 and arrivals[1] > arrivals[0]
            assert text == final == loaded["messages"][-1]["text"]
            assert len(loaded["messages"]) == 2
            print(
                json.dumps(
                    {
                        "model": run["model"],
                        "firstTwoDeltaArrivalMs": arrivals,
                        "replayContiguous": True,
                        "savedMessageCount": 2,
                        "providerTTFTMs": run["provider_ttft_ms"],
                        "firstServerReleaseMs": run["release_ms"],
                        "totalMs": run["total_ms"],
                        "inputTokens": run["input_tokens"],
                        "outputTokens": run["output_tokens"],
                        "totalTokens": run["total_tokens"],
                        "usageSource": run["usage_source"],
                        "paidRateEstimateUsd": run["paid_estimate_usd"],
                        "finishReason": run["finish_reason"],
                    }
                )
            )
        finally:
            if session_id:
                pool = make_pool()
                pool.open()
                try:
                    with pool.connection() as db:
                        db.execute(
                            "DELETE FROM supportloop.sessions WHERE id=%s",
                            (session_id,),
                        )
                finally:
                    pool.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(
            f"Live smoke failed ({type(exc).__name__}); inspect the safe run status through the application."
        )
