"""One actual idle-period/wake measurement; never sends keep-alive traffic."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time

import httpx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--idle-seconds", type=int, default=960)
    args = parser.parse_args()
    if args.idle_seconds < 960:
        raise ValueError("Use at least sixteen minutes for a real idle check")
    base = os.environ["TEST_BASE_URL"].rstrip("/")
    if not base.startswith("https://"):
        raise ValueError("A verified HTTPS target is required")
    directory = Path(os.environ["TEST_OUTPUT_DIRECTORY"])
    directory.mkdir(parents=True, exist_ok=True)
    output = directory / "cold-start.json"
    marker = directory / "idle-start.json"
    if output.exists() or marker.exists():
        raise ValueError("Refusing to overwrite evidence")
    began = time.monotonic()
    marker.write_text(
        json.dumps(
            {
                "base_url": base,
                "quiet_period_started_at": datetime.now(timezone.utc).isoformat(),
                "requested_idle_seconds": args.idle_seconds,
                "note": "No agent application requests during this interval. Other public visitors cannot be excluded; verify platform sleep separately.",
            },
            indent=2,
        )
        + "\n"
    )
    print(
        "Idle timer started; no application requests until the wake check.", flush=True
    )
    while time.monotonic() - began < args.idle_seconds:
        time.sleep(max(0, min(1, args.idle_seconds - (time.monotonic() - began))))
    idle_elapsed = time.monotonic() - began
    measurements = []
    wake_began = time.monotonic()
    with httpx.Client(base_url=base, timeout=90) as client:
        ready = False
        while time.monotonic() - wake_began < 180:
            request_began = time.monotonic()
            response = client.get("/ready")
            content_type = response.headers.get("content-type", "")
            valid = (
                response.status_code == 200
                and "application/json" in content_type
                and response.json().get("status") == "ready"
            )
            measurements.append(
                {
                    "status": response.status_code,
                    "content_type": content_type,
                    "elapsed_ms": round((time.monotonic() - request_began) * 1000),
                    "ready": valid,
                }
            )
            if valid:
                ready = True
                break
            time.sleep(5)
        wake_ms = round((time.monotonic() - wake_began) * 1000)
        warm_began = time.monotonic()
        warm = client.get("/ready")
        warm_ms = round((time.monotonic() - warm_began) * 1000)
    result = {
        "base_url": base,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "agent_quiet_period_seconds": round(idle_elapsed, 1),
        "wake_attempts": measurements,
        "first_request_to_ready_ms": wake_ms,
        "ready_after_idle": ready,
        "warm_ready_status": warm.status_code,
        "warm_ready_ms": warm_ms,
        "platform_sleep_verified": "See separately retained Render Dashboard evidence; elapsed idle alone is not proof.",
    }
    output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))
    return ready and warm.status_code == 200


if __name__ == "__main__":
    try:
        sys.exit(0 if main() else 1)
    except Exception as exc:
        sys.exit(
            f"Cold-start measurement failed ({type(exc).__name__}); private details withheld."
        )
