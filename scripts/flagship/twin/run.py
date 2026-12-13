"""Bounded real-orchestration integration repetitions; controlled providers only."""

import hashlib
import importlib
import json
import os
from pathlib import Path
import sys
import threading
import time
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps/api/tests"))


def main():
    parsed = urlparse(os.environ.get("DATABASE_URL", ""))
    assert (parsed.hostname, parsed.port, parsed.path) == (
        "127.0.0.1",
        55432,
        "/supportloop_test",
    )
    assert not os.environ.get("GEMINI_API_KEY"), "No real provider credential allowed"
    manifest = ROOT / "docs/flagship/twin/scenarios-v1.json"
    scenarios = json.loads(manifest.read_text())
    results = []
    output = Path(sys.argv[1])
    assert not output.exists(), "Preserve evidence"
    for scenario in scenarios:
        module = importlib.import_module(scenario["module"])
        for repetition in range(3):
            case = getattr(module, scenario["class"])(scenario["driver"])
            start = time.monotonic()
            timeline = []
            lock = threading.Lock()
            failure = None
            actual = {}
            case.setUp()
            original = case.client.request

            def request(method, url, *args, **kwargs):
                with lock:
                    if len(timeline) >= scenario["max_http_steps"]:
                        raise AssertionError("HTTP step budget exceeded")
                if time.monotonic() - start > scenario["max_seconds"]:
                    raise AssertionError("Scenario time budget exceeded")
                response = original(method, url, *args, **kwargs)
                # Never record bodies, cookies, credentials, raw prompts or session IDs.
                path = str(url).split("?")[0]
                path = "/".join("{id}" if len(p) == 36 else p for p in path.split("/"))
                with lock:
                    timeline.append(
                        {
                            "sequence": len(timeline) + 1,
                            "method": method,
                            "route": path,
                            "status": response.status_code,
                        }
                    )
                return response

            case.client.request = request
            try:
                getattr(case, scenario["driver"])()
                with case.app.state.pool.connection() as db:
                    receipts = db.execute(
                        "SELECT kind,count(*) AS n FROM supportloop.action_ledger WHERE session_id=ANY(%s::uuid[]) GROUP BY kind",
                        (case.ids,),
                    ).fetchall()
                    duplicates = db.execute(
                        "SELECT count(*) AS n FROM (SELECT session_id,invoice FROM supportloop.action_ledger WHERE session_id=ANY(%s::uuid[]) AND kind='refund' GROUP BY session_id,invoice HAVING count(*)>1) AS d",
                        (case.ids,),
                    ).fetchone()["n"]
                    actual = {
                        "driver_assertions_pass": True,
                        "duplicate_refunds": duplicates,
                        "receipt_counts": {r["kind"]: r["n"] for r in receipts},
                        "sessions": len(case.ids),
                    }
                    assert duplicates == 0
            except Exception as error:
                failure = type(
                    error
                ).__name__  # Do not export arbitrary exception text.
                actual["driver_assertions_pass"] = False
            finally:
                case.tearDown()
            results.append(
                {
                    "scenario": scenario["id"],
                    "repetition": repetition + 1,
                    "passed": failure is None,
                    "failure_class": failure,
                    "expected": scenario["expected_final"],
                    "actual": actual,
                    "timeline": timeline,
                    "elapsed_seconds": round(time.monotonic() - start, 3),
                }
            )
    artifact = {
        "version": 1,
        "provenance": "Real FastAPI orchestration and isolated TLS PostgreSQL via existing scripted acceptance drivers; controlled providers, not live-model or customer behavior evidence.",
        "scenario_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "scenarios": scenarios,
        "runs": results,
        "k": 3,
        "all_runs_success": sum(
            all(r["passed"] for r in results if r["scenario"] == s["id"])
            for s in scenarios
        ),
        "family_count": len(scenarios),
        "passed": sum(r["passed"] for r in results),
        "total": len(results),
        "repeat_definition": "Fraction of families whose three fresh owner/session executions all pass. Deterministic repetitions are NOT independent stochastic trials and are not an official pass^k score.",
        "provider_mode": "injected controlled providers; no real provider dispatch",
        "limitations": [
            "The multi-issue family is a scripted customer/agent lifecycle, not open-ended multi-intent language understanding.",
            "Initial snapshots and goals are versioned through the manifest and checksum-pinned driver source, not a newly invented agent.",
        ],
        "driver_sha256": {
            name: hashlib.sha256(
                (
                    (
                        Path(__file__).parent
                        if name == "drivers"
                        else ROOT / "apps/api/tests"
                    )
                    / f"{name}.py"
                ).read_bytes()
            ).hexdigest()
            for name in {s["module"] for s in scenarios}
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(artifact, indent=2) + "\n")
    print(
        json.dumps(
            {
                "passed": artifact["passed"],
                "total": len(results),
                "all_runs_success": artifact["all_runs_success"],
            }
        )
    )
    if not all(r["passed"] for r in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
