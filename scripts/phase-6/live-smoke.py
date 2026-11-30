"""One Free text dispatch with safe diagnostic evidence even when timing is batched."""

import json
import sys
import time
from pathlib import Path
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.database import make_pool  # noqa: E402


def main():
    result = {
        "passed": False,
        "note": "One local synthetic Free text request. Delta receipt timestamps may tie; they are not screen paint measurements.",
    }
    sid = None
    try:
        with httpx.Client(
            base_url="http://127.0.0.1:48240",
            headers={"X-SupportLoop-Client": "web"},
            timeout=60,
        ) as client:
            r = client.post(
                "/api/sessions", json={"request_id": str(uuid4()), "scenario_id": "D01"}
            )
            result["create_status"] = r.status_code
            assert r.status_code == 201
            s = r.json()
            sid = s["id"]
            cursor, text, final, arrivals = 0, "", None, []
            started = time.perf_counter()

            def consume(response, initial):
                nonlocal cursor, text, final
                for line in response.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    event = json.loads(line[5:])
                    assert event["sequence"] == cursor + 1
                    cursor = event["sequence"]
                    if event["type"] == "answer.delta":
                        text += event["payload"]["text"]
                        arrivals.append(round(1000 * (time.perf_counter() - started)))
                        if initial and len(arrivals) == 2:
                            break
                    if event["type"] == "answer.completed":
                        final = event["payload"]["text"]

            with client.stream(
                "POST",
                f"/api/sessions/{sid}/runs",
                json={
                    "request_id": str(uuid4()),
                    "expected_version": s["version"],
                    "text": "Explain in about 150 words how a paper airplane stays in the air. Use short paragraphs.",
                    "mode": "chat",
                },
            ) as response:
                result["stream_status"] = response.status_code
                assert response.status_code == 200
                rid = response.headers["X-Run-Id"]
                consume(response, True)
            with client.stream(
                "GET", f"/api/runs/{rid}/events", params={"after": cursor}
            ) as response:
                result["replay_status"] = response.status_code
                assert response.status_code == 200
                consume(response, False)
            state = client.get(f"/api/sessions/{sid}").json()
            run = state["last_run"]
            result.update(
                {
                    key: run[key]
                    for key in (
                        "status",
                        "error_code",
                        "model",
                        "provider_ttft_ms",
                        "release_ms",
                        "total_ms",
                        "input_tokens",
                        "output_tokens",
                        "usage_source",
                        "finish_reason",
                    )
                }
            )
            result.update(
                delta_arrivals_ms=arrivals,
                delta_count=len(arrivals),
                separate_delta_receipts=len(set(arrivals)) > 1,
                replay_contiguous=True,
                saved_messages=len(state["messages"]),
                text_matches_saved=(text == final == state["messages"][-1]["text"]),
            )
            assert (
                run["status"] == "completed"
                and result["text_matches_saved"]
                and len(state["messages"]) == 2
            )
            result["passed"] = True
    except Exception as exc:
        result["failure_type"] = type(exc).__name__
    finally:
        if sid:
            pool = make_pool()
            pool.open()
            try:
                with pool.connection() as db:
                    db.execute("DELETE FROM supportloop.sessions WHERE id=%s", (sid,))
            finally:
                pool.close()
        (ROOT / "docs/phase-6/live-smoke.json").write_text(
            json.dumps(result, indent=2) + "\n"
        )
        print(json.dumps(result))
    return result["passed"]


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
