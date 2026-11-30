"""Six demonstration workflows over real HTTP; fictional records only, no code logging."""

import json
import os
import sys
from pathlib import Path
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api"))
from supportloop.database import make_pool  # noqa: E402

QUESTION = "I was charged after cancelling. Check my account and refund me."


def main():
    base = os.getenv("TEST_BASE_URL", "http://127.0.0.1:48240").rstrip("/")
    hosted = base.startswith("https://")
    output_directory = Path(os.getenv("TEST_OUTPUT_DIRECTORY", ROOT / "docs/phase-7"))
    output_path = output_directory / "walkthrough.json"
    if hosted and output_path.exists():
        raise RuntimeError("Refusing to overwrite hosted or local walkthrough evidence")
    ids = []
    results = []
    client = httpx.Client(
        base_url=base,
        headers={"X-SupportLoop-Client": "web"},
        timeout=60,
    )

    def request(method, path, body=None, status=200):
        r = (
            client.request(method, path, json=body)
            if body is not None
            else client.request(method, path)
        )
        if r.status_code != status:
            raise RuntimeError(f"Unexpected HTTP status {r.status_code}")
        return r

    def create(scenario):
        s = request(
            "POST",
            "/api/sessions",
            {"request_id": str(uuid4()), "scenario_id": scenario},
            201,
        ).json()
        ids.append(s["id"])
        return s

    def load(s):
        return request("GET", f"/api/sessions/{s['id']}").json()

    def mutate(s, kind, **extra):
        s = load(s)
        return request(
            "POST",
            f"/api/sessions/{s['id']}/{kind}",
            {"request_id": str(uuid4()), "expected_version": s["version"], **extra},
        ).json()

    def verify(s, expected=True):
        card = mutate(s, "challenge")
        updated = mutate(s, "verify", challenge_id=card["id"], code=card["code"])
        assert updated["verified"] == expected
        trace = request("GET", f"/api/sessions/{s['id']}/traces").text
        assert card["code"] not in trace and "code_hash" not in trace
        return updated

    def run(s, text=QUESTION, **extra):
        s = load(s)
        r = request(
            "POST",
            f"/api/sessions/{s['id']}/runs",
            {
                "request_id": str(uuid4()),
                "expected_version": s["version"],
                "mode": s["mode"],
                "text": text,
                **extra,
            },
        )
        events = [
            json.loads(line[5:])
            for line in r.text.splitlines()
            if line.startswith("data:")
        ]
        return load(s), events

    def record(name, **evidence):
        results.append({"walkthrough": name, "passed": True, **evidence})

    try:
        # 1: public tier distinction and owner-verified Starter restriction.
        s = create("D03")
        s, events = run(s, "Which CSV exports does Starter include?")
        assert [c["id"] for c in s["last_run"]["grounding"]["citations"]] == ["GUIDE-1"]
        verify(s)
        request("GET", f"/api/sources/PRO-GUIDE-1?session_id={s['id']}", status=404)
        record(
            "1. Cited public answer and tier restriction",
            source="GUIDE-1 v1",
            restricted_source_status=404,
        )
        # 2: exact eligible refund plus lost-response reconciliation and tool provenance.
        s = verify(create("D01"))
        s, events = run(s)
        p = s["proposal"]
        assert (p["amount_cents"], p["invoice"], p["currency"]) == (2900, "I01", "USD")
        body = {
            "request_id": str(uuid4()),
            "expected_version": s["version"],
            "proposal": p,
        }
        if not hosted:
            body["failure_mode"] = "lost_response"
        request(
            "POST",
            f"/api/sessions/{s['id']}/confirm",
            body,
            status=200 if hosted else 503,
        )
        request("POST", f"/api/sessions/{s['id']}/confirm", body)
        s = load(s)
        assert len(s["actions"]) == 1
        names = [e["payload"]["name"] for e in events if e["type"] == "tool.completed"]
        assert len(names) >= 5
        record(
            "2. Multi-tool exact refund and idempotent confirmation replay",
            amount_cents=2900,
            invoice="I01",
            actions=1,
            tools=names,
            lost_response_injected=not hosted,
        )
        # 3: active negotiated clause supersedes automatic refund.
        s = verify(create("D02"))
        s, _ = run(s)
        assert not s["proposal"] and [a["kind"] for a in s["actions"]] == ["review"]
        record(
            "3. Enterprise review",
            action="review",
            source_ids=s["actions"][0]["source_ids"],
        )
        # 4: unsupported topic, failed identity, and conflicting dates.
        u = create("D04")
        u = verify(u, False)
        u, _ = run(u)
        assert u["last_run"]["finish_reason"] == "VERIFY_REQUIRED" and not u["actions"]
        unsupported = create("D03")
        unsupported, _ = run(unsupported, "Does LoopDesk charge for shipping?")
        assert (
            unsupported["last_run"]["grounding"]["decision"] == "clarify"
            and not unsupported["actions"]
        )
        conflict = verify(create("D05"))
        conflict, _ = run(conflict)
        assert conflict["last_run"]["finish_reason"] == "NEEDS_REFERENCE"
        mutate(conflict, "reference", unresolved=True)
        conflict, _ = run(conflict)
        assert [a["kind"] for a in conflict["actions"]] == ["review"]
        record(
            "4. Unsupported and blocked decisions",
            unsupported="clarify",
            failed_identity="VERIFY_REQUIRED",
            conflicting_dates="review",
        )
        # 5: canonical cross-mode memory over HTTP. Live PCM/interruption is a separate voice check.
        before = load(s)
        voice = mutate(s, "mode", mode="voice")
        chat = mutate(voice, "mode", mode="chat")
        assert (
            chat["messages"] == before["messages"]
            and chat["actions"] == before["actions"]
            and chat["verified"]
        )
        record(
            "5. Cross-mode saved memory",
            messages_preserved=len(chat["messages"]),
            review_preserved=True,
            live_voice_evidence="Separate digital/browser check; this HTTP step does not measure microphone or interruption.",
        )
        # 6: scoped transient failure shows actual second read attempt, then proposes once.
        s = verify(create("D06"))
        s, events = run(s)
        retries = [
            e["payload"]["attempt"]
            for e in events
            if e["type"] == "tool.completed"
            and e["payload"]["name"] == "get_subscription"
        ]
        assert retries == [2] and s["proposal"] and not s["actions"]
        record(
            "6. Bounded tool recovery",
            successful_read_attempt=2,
            proposal_ready=True,
            actions_before_confirmation=0,
        )
    except Exception as exc:
        results.append(
            {
                "walkthrough": "Interrupted verification",
                "passed": False,
                "error_type": type(exc).__name__,
            }
        )
    finally:
        client.close()
        pool = make_pool()
        pool.open()
        try:
            with pool.connection() as db:
                for sid in ids:
                    db.execute("DELETE FROM supportloop.sessions WHERE id=%s", (sid,))
        finally:
            pool.close()
        output = {
            "environment": "Hosted HTTPS" if hosted else "Local real HTTP",
            "base_url": base,
            "data": "Real demo database; fictional isolated sessions; dedicated verification inputs never logged",
            "passed": sum(r["passed"] for r in results),
            "expected": 6,
            "cases": results,
            "provider_calls_note": "Public policy questions use shared-budget embeddings. Tools are deterministic canonical checks; no text model or real payment is called.",
        }
        output_directory.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(output, indent=2) + "\n")
        print(json.dumps(output))
    return output["passed"] == 6


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
