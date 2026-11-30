"""Live HTTP/database acceptance checks. Creates and deletes only its own synthetic sessions."""

import concurrent.futures
import os
import sys
import unittest
from pathlib import Path
from uuid import uuid4

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from supportloop.database import make_pool

BASE = os.getenv("TEST_BASE_URL", "http://127.0.0.1:48240")
HEADERS = {"X-SupportLoop-Client": "web"}


class SessionAcceptance(unittest.TestCase):
    def setUp(self):
        self.a = httpx.Client(base_url=BASE, headers=HEADERS, timeout=20)
        self.b = httpx.Client(base_url=BASE, headers=HEADERS, timeout=20)
        self.ids = []

    def tearDown(self):
        self.a.close()
        self.b.close()
        pool = make_pool()
        pool.open()
        try:
            with pool.connection() as db:
                for session_id in self.ids:
                    db.execute(
                        "DELETE FROM supportloop.sessions WHERE id=%s", (session_id,)
                    )
        finally:
            pool.close()

    def create(self, client=None, scenario="D01", request_id=None):
        response = (client or self.a).post(
            "/api/sessions",
            json={
                "scenario_id": scenario,
                "request_id": request_id or str(uuid4()),
            },
        )
        self.assertEqual(response.status_code, 201)
        value = response.json()
        if value["id"] not in self.ids:
            self.ids.append(value["id"])
        return value

    def message(self, session, text="A fictional billing question", request_id=None):
        return {
            "request_id": request_id or str(uuid4()),
            "expected_version": session["version"],
            "mode": session["mode"],
            "text": text,
        }

    def test_persistence_and_cookie(self):
        s = self.create()
        cookie = self.a.cookies.get("supportloop_owner")
        self.assertEqual(len(cookie), 64)
        body = self.message(s)
        saved = self.a.post(f"/api/sessions/{s['id']}/messages", json=body)
        self.assertEqual(saved.status_code, 200)
        # A new HTTP client with the owning cookie reloads the committed message.
        with httpx.Client(
            base_url=BASE, cookies={"supportloop_owner": cookie}, timeout=20
        ) as reload:
            result = reload.get(f"/api/sessions/{s['id']}").json()
        self.assertEqual(result["messages"][0]["text"], body["text"])
        self.assertEqual(result["messages"][0]["id"], saved.json()["messages"][0]["id"])
        self.assertNotIn("owner_hash", result)
        self.assertNotIn("facts", result["scenario"])

    def test_owner_isolation_all_routes(self):
        a = self.create()
        b = self.create(self.b)
        root = f"/api/sessions/{a['id']}"
        for path in (root, root + "/traces"):
            self.assertEqual(self.b.get(path).status_code, 404)
        for path, body in (
            ("/messages", self.message(a)),
            (
                "/reset",
                {
                    "request_id": str(uuid4()),
                    "expected_version": 0,
                    "scenario_id": "D02",
                },
            ),
            (
                "/mode",
                {"request_id": str(uuid4()), "expected_version": 0, "mode": "voice"},
            ),
        ):
            self.assertEqual(self.b.post(root + path, json=body).status_code, 404)
        with httpx.Client(base_url=BASE, timeout=20) as anonymous:
            self.assertEqual(anonymous.get(root).status_code, 404)
        self.assertEqual(self.b.get(f"/api/sessions/{b['id']}").json()["version"], 0)

    def test_message_retry_and_concurrent_requests(self):
        s = self.create()
        body = self.message(s)
        endpoint = f"/api/sessions/{s['id']}/messages"
        cookie = self.a.cookies.get("supportloop_owner")

        def send():
            return httpx.post(
                BASE + endpoint,
                headers=HEADERS,
                cookies={"supportloop_owner": cookie},
                json=body,
                timeout=20,
            )

        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(lambda _: send(), range(2)))
        self.assertEqual([r.status_code for r in responses], [200, 200])
        self.assertEqual(len(responses[1].json()["messages"]), 1)
        different = {**body, "text": "Changed request"}
        self.assertEqual(self.a.post(endpoint, json=different).status_code, 409)
        stale = self.message(s, request_id=str(uuid4()))
        self.assertEqual(self.a.post(endpoint, json=stale).status_code, 409)

    def test_reset_retry_preserves_later_messages_and_other_visitor(self):
        a = self.create()
        b = self.create(self.b)
        root = f"/api/sessions/{a['id']}"
        a = self.a.post(root + "/messages", json=self.message(a)).json()
        reset = {
            "request_id": str(uuid4()),
            "expected_version": a["version"],
            "scenario_id": "D02",
        }
        fresh = self.a.post(root + "/reset", json=reset).json()
        self.assertEqual(fresh["messages"], [])
        self.assertEqual(fresh["scenario"]["id"], "D02")
        later = self.a.post(root + "/messages", json=self.message(fresh)).json()
        retry = self.a.post(root + "/reset", json=reset)
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(retry.json()["messages"], later["messages"])
        self.assertEqual(
            self.b.get(f"/api/sessions/{b['id']}").json()["scenario"]["id"], "D01"
        )
        pool = make_pool()
        pool.open()
        try:
            with pool.connection() as db:
                snapshot = db.execute(
                    "SELECT * FROM supportloop.customer_snapshots WHERE session_id=%s",
                    (a["id"],),
                ).fetchone()
                self.assertEqual(snapshot["scenario_id"], "D02")
                self.assertEqual(snapshot["data"]["invoice"]["amount_cents"], 40000)
                self.assertFalse(snapshot["verified"])
        finally:
            pool.close()

    def test_mode_change_keeps_memory(self):
        s = self.create()
        root = f"/api/sessions/{s['id']}"
        s = self.a.post(root + "/messages", json=self.message(s)).json()
        messages = s["messages"]
        for mode in ("voice", "chat"):
            body = {
                "request_id": str(uuid4()),
                "expected_version": s["version"],
                "mode": mode,
            }
            response = self.a.post(root + "/mode", json=body)
            self.assertEqual(response.status_code, 200)
            s = response.json()
            self.assertEqual(s["mode"], mode)
            self.assertEqual(s["messages"], messages)
            retry = self.a.post(root + "/mode", json=body)
            self.assertEqual(retry.json()["version"], s["version"])

    def test_validation_csrf_and_sources(self):
        s = self.create()
        root = f"/api/sessions/{s['id']}/messages"
        for text in (" ", "x" * 4001):
            response = self.a.post(root, json=self.message(s, text))
            self.assertEqual(response.status_code, 422)
            if len(text) > 1:
                self.assertNotIn(text, response.text)
        response = self.a.post(
            root, headers={"Origin": "https://untrusted.example"}, json=self.message(s)
        )
        self.assertEqual(response.status_code, 403)
        with httpx.Client(base_url=BASE, cookies=self.a.cookies, timeout=20) as browser:
            self.assertEqual(browser.post(root, json=self.message(s)).status_code, 403)
        self.assertEqual(self.a.get("/api/sources/BILL-1").status_code, 200)
        self.assertEqual(self.a.get("/api/sources/CONTRACT-1").status_code, 404)
        trace = self.a.get(f"/api/sessions/{s['id']}/traces").json()
        self.assertIsNone(trace["input_tokens"])
        self.assertIsNone(trace["estimated_cost_usd"])

    def test_creation_retry_after_switch_and_expiry(self):
        request_id = str(uuid4())
        session = self.create(request_id=request_id)
        endpoint = f"/api/sessions/{session['id']}"
        reset = {
            "request_id": str(uuid4()),
            "expected_version": 0,
            "scenario_id": "D02",
        }
        self.assertEqual(self.a.post(endpoint + "/reset", json=reset).status_code, 200)
        retry = self.create(request_id=request_id)
        self.assertEqual(retry["id"], session["id"])
        self.assertEqual(retry["scenario"]["id"], "D02")
        pool = make_pool()
        pool.open()
        try:
            with pool.connection() as db:
                db.execute(
                    "UPDATE supportloop.sessions SET expires_at=now()-interval '1 second' WHERE id=%s",
                    (session["id"],),
                )
        finally:
            pool.close()
        self.assertEqual(self.a.get(endpoint).status_code, 404)
        response = self.a.post(
            "/api/sessions", json={"request_id": request_id, "scenario_id": "D01"}
        )
        self.assertEqual(response.status_code, 410)

    def test_creation_retries(self):
        request_id = str(uuid4())
        first = self.create(request_id=request_id)
        second = self.create(request_id=request_id)
        self.assertEqual(first["id"], second["id"])
        response = self.a.post(
            "/api/sessions", json={"request_id": request_id, "scenario_id": "D02"}
        )
        self.assertEqual(response.status_code, 409)


if __name__ == "__main__":
    unittest.main()
