"""Fictional workflow integration, ownership and commit-race regressions."""

import concurrent.futures
import threading
import json
import os
import unittest
from unittest.mock import patch, AsyncMock
from uuid import uuid4
import test_runs
from fastapi.testclient import TestClient


class AccountAcceptance(unittest.TestCase):
    create = test_runs.StreamingAcceptance.create
    body = test_runs.StreamingAcceptance.body
    load = test_runs.StreamingAcceptance.load
    tearDown = test_runs.StreamingAcceptance.tearDown

    def setUp(self):
        test_runs.StreamingAcceptance.setUp(self)

    def choose(self, scenario):
        self.session = self.create_scenario(scenario)

    def create_scenario(self, scenario):
        r = self.client.post(
            "/api/sessions", json={"scenario_id": scenario, "request_id": str(uuid4())}
        )
        self.assertEqual(r.status_code, 201)
        s = r.json()
        self.ids.append(s["id"])
        return s

    def mutation(self, **extra):
        return {
            "request_id": str(uuid4()),
            "expected_version": self.load()["version"],
            **extra,
        }

    def verify(self, expected=True):
        c = self.client.post(
            f"/api/sessions/{self.session['id']}/challenge", json=self.mutation()
        )
        self.assertEqual(c.status_code, 200)
        card = c.json()
        r = self.client.post(
            f"/api/sessions/{self.session['id']}/verify",
            json=self.mutation(challenge_id=card["id"], code=card["code"]),
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["verified"], expected)
        return card

    def run_flow(self, **extra):
        r = self.client.post(
            f"/api/sessions/{self.session['id']}/runs",
            json={
                **self.body(
                    "I was charged after cancelling. Check my account and refund me.",
                    session=self.load(),
                ),
                **extra,
            },
        )
        self.assertEqual(r.status_code, 200)
        return r, self.load()

    def confirm(self, body=None):
        return self.client.post(
            f"/api/sessions/{self.session['id']}/confirm",
            json=body or self.mutation(proposal=self.load()["proposal"]),
        )

    def test_refund_chain_exact_confirmation_concurrency_and_replay(self):
        _, s = self.run_flow()
        self.assertEqual(s["last_run"]["finish_reason"], "VERIFY_REQUIRED")
        self.assertFalse(s["proposal"])
        card = self.verify()
        resumed = self.client.post(
            f"/api/runs/{s['last_run']['id']}/retry", json=self.mutation()
        )
        self.assertEqual(resumed.status_code, 200)
        s = self.load()
        p = s["proposal"]
        self.assertEqual(
            (p["invoice"], p["amount_cents"], p["currency"]), ("I01", 2900, "USD")
        )
        frames = test_runs.events(resumed)
        names = [e["payload"]["name"] for e in frames if e["type"] == "tool.completed"]
        self.assertEqual(
            names,
            [
                "verify_identity",
                "get_subscription",
                "get_contract",
                "search_support_docs",
                "propose_refund",
            ],
        )
        body = self.mutation(proposal=p)
        with concurrent.futures.ThreadPoolExecutor() as executor:
            replies = list(executor.map(lambda _: self.confirm(body), range(2)))
        self.assertEqual([r.status_code for r in replies], [200, 200])
        self.assertEqual(replies[0].headers["X-Run-Id"], replies[1].headers["X-Run-Id"])
        self.assertEqual(len(self.load()["actions"]), 1)
        replay = self.confirm(self.mutation(proposal=p))
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(len(self.load()["actions"]), 1)
        trace = self.client.get(f"/api/sessions/{s['id']}/traces").json()
        self.assertTrue(
            card["code"] not in str(trace),
            "Challenge code must not appear in application traces",
        )
        self.assertTrue(
            "code_hash" not in str(trace),
            "Challenge hash must not appear in application traces",
        )
        self.assertIn(
            "execute_support_action",
            [e["payload"]["name"] for e in trace["tool_events"]],
        )
        self.assertIn(
            "get_subscription", [e["payload"]["name"] for e in trace["tool_events"]]
        )
        self.assertEqual(
            len([m for m in self.load()["messages"] if m["role"] == "user"]), 1
        )
        self.assertEqual(self.provider.calls, 0)
        _, repeated = self.run_flow()
        self.assertEqual(
            repeated["last_run"]["finish_reason"], "ACTION_ALREADY_COMMITTED"
        )
        self.assertEqual(len(repeated["actions"]), 1)
        self.assertIsNone(repeated["proposal"])

    def test_enterprise_review_overrides_refund(self):
        self.choose("D02")
        self.verify()
        _, s = self.run_flow()
        self.assertIsNone(s["proposal"])
        self.assertEqual(s["actions"][0]["kind"], "review")
        self.assertEqual(s["actions"][0]["source_ids"], ["CONTRACT-1"])
        self.assertIn("CONTRACT-1", [c["id"] for c in s["messages"][-1]["citations"]])
        _, again = self.run_flow()
        self.assertEqual(len(again["actions"]), 1)

    def test_failed_verification_code_never_enters_trace(self):
        self.choose("D04")
        card = self.verify(False)
        response, s = self.run_flow()
        self.assertEqual(s["last_run"]["finish_reason"], "VERIFY_REQUIRED")
        names = [
            e["payload"]["name"]
            for e in test_runs.events(response)
            if e["type"] == "tool.completed"
        ]
        self.assertEqual(names, ["verify_identity"])
        trace = self.client.get(f"/api/sessions/{s['id']}/traces").text
        self.assertTrue(
            card["code"] not in trace, "Challenge material must not enter trace"
        )
        self.assertEqual(s["actions"], [])

    def test_conflicting_dates_clarify_then_create_one_review(self):
        self.choose("D05")
        self.verify()
        _, s = self.run_flow()
        self.assertEqual(s["last_run"]["finish_reason"], "NEEDS_REFERENCE")
        self.assertEqual(s["actions"], [])
        r = self.client.post(
            f"/api/sessions/{s['id']}/reference", json=self.mutation(unresolved=True)
        )
        self.assertEqual(r.status_code, 200)
        r = self.client.post(
            f"/api/runs/{s['last_run']['id']}/retry", json=self.mutation()
        )
        self.assertEqual(r.status_code, 200)
        s = self.load()
        self.assertEqual(len(s["actions"]), 1)
        self.assertIn("2026-11-23", s["actions"][0]["reason"])
        self.assertIn("2026-11-26", s["actions"][0]["reason"])
        self.assertIsNone(s["proposal"])

    def test_scoped_read_timeout_retry_then_success(self):
        self.choose("D06")
        self.verify()
        r, s = self.run_flow()
        failed = [e for e in test_runs.events(r) if e["type"] == "tool.failed"]
        self.assertEqual(len(failed), 1)
        self.assertEqual(failed[0]["payload"]["attempt"], 1)
        self.assertEqual(s["proposal"]["invoice"], "I06")
        self.assertEqual(s["actions"], [])

    def test_persistent_timeout_and_rate_limit_escalate_without_refund(self):
        with patch.dict(os.environ, {"ENABLE_DEMO_FAILURES": "yes"}):
            for failure in ("persistent_timeout", "rate_limit"):
                self.choose("D06")
                self.verify()
                r, s = self.run_flow(tool_failure=failure)
                self.assertEqual(
                    len([e for e in test_runs.events(r) if e["type"] == "tool.failed"]),
                    2,
                )
                self.assertEqual([a["kind"] for a in s["actions"]], ["review"])
                self.assertIsNone(s["proposal"])

    def test_tamper_expiry_fact_change_and_mode_change_reject_confirmation(self):
        self.verify()
        _, s = self.run_flow()
        p = s["proposal"]
        bad = {**p, "amount_cents": 1}
        self.assertEqual(self.confirm(self.mutation(proposal=bad)).status_code, 409)
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.action_proposals SET expires_at=now()-interval '1 second' WHERE id=%s",
                (p["id"],),
            )
        self.assertEqual(self.confirm(self.mutation(proposal=p)).status_code, 409)
        _, s = self.run_flow()
        p = s["proposal"]
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.customer_snapshots SET data=jsonb_set(data,'{invoice,amount_cents}','3900') WHERE session_id=%s",
                (s["id"],),
            )
        self.assertEqual(self.confirm(self.mutation(proposal=p)).status_code, 409)
        self.client.post(
            f"/api/sessions/{s['id']}/mode", json=self.mutation(mode="voice")
        )
        self.assertIsNone(self.load()["proposal"])
        self.assertEqual(self.confirm(self.mutation(proposal=p)).status_code, 409)
        self.assertEqual(self.load()["actions"], [])

    def test_ownership_generation_and_one_use_challenge(self):
        c = self.client.post(
            f"/api/sessions/{self.session['id']}/challenge", json=self.mutation()
        ).json()
        b = self.mutation(challenge_id=c["id"], code="wrong")
        self.assertFalse(
            self.client.post(
                f"/api/sessions/{self.session['id']}/verify", json=b
            ).json()["verified"]
        )
        b = self.mutation(challenge_id=c["id"], code=c["code"])
        self.assertFalse(
            self.client.post(
                f"/api/sessions/{self.session['id']}/verify", json=b
            ).json()["verified"]
        )
        stranger = TestClient(self.app, headers=test_runs.HEADERS)
        try:
            self.assertEqual(
                stranger.post(
                    f"/api/sessions/{self.session['id']}/challenge",
                    json=self.mutation(),
                ).status_code,
                404,
            )
        finally:
            stranger.close()

    def test_restricted_reads_depend_on_verified_backend_tier(self):
        path = "/api/sources/PRO-GUIDE-1?session_id=" + self.session["id"]
        self.assertEqual(self.client.get(path).status_code, 404)
        self.verify()
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(
            self.client.get(
                "/api/sources/CONTRACT-1?session_id=" + self.session["id"]
            ).status_code,
            404,
        )
        self.choose("D03")
        self.verify()
        self.assertEqual(
            self.client.get(
                "/api/sources/PRO-GUIDE-1?session_id=" + self.session["id"]
            ).status_code,
            404,
        )
        self.assertEqual(self.client.get("/api/sources/PRO-GUIDE-1").status_code, 404)

    def test_stop_reset_and_mode_prevent_late_proposal(self):
        from supportloop.account_tools import Workflow

        original = Workflow.step
        for mutation in ("cancel", "reset", "mode"):
            self.choose("D01")
            self.verify()
            reached = threading.Event()
            release = threading.Event()

            def gated(worker, name, attempt=1):
                if name == "propose_refund":
                    reached.set()
                    release.wait(30)
                return original(worker, name, attempt)

            with (
                patch.object(Workflow, "step", gated),
                concurrent.futures.ThreadPoolExecutor() as executor,
            ):
                future = executor.submit(self.run_flow)
                try:
                    self.assertTrue(
                        reached.wait(30), "Workflow did not reach the proposal gate"
                    )
                    current = self.load()
                    if mutation == "cancel":
                        r = self.client.post(
                            f"/api/runs/{current['last_run']['id']}/cancel",
                            json=self.mutation(),
                        )
                    else:
                        r = self.client.post(
                            f"/api/sessions/{current['id']}/{mutation}",
                            json=self.mutation(
                                **(
                                    {"scenario_id": "D01"}
                                    if mutation == "reset"
                                    else {"mode": "voice"}
                                )
                            ),
                        )
                    self.assertEqual(r.status_code, 200)
                finally:
                    release.set()
                future.result(timeout=15)
            self.assertIsNone(self.load()["proposal"])
            self.assertEqual(self.load()["actions"], [])

    def test_reset_invalidates_old_challenge_and_proposal(self):
        card = self.client.post(
            f"/api/sessions/{self.session['id']}/challenge", json=self.mutation()
        ).json()
        self.client.post(
            f"/api/sessions/{self.session['id']}/reset",
            json=self.mutation(scenario_id="D01"),
        )
        r = self.client.post(
            f"/api/sessions/{self.session['id']}/verify",
            json=self.mutation(challenge_id=card["id"], code=card["code"]),
        )
        self.assertFalse(r.json()["verified"])
        self.verify()
        _, s = self.run_flow()
        proposal = s["proposal"]
        self.client.post(
            f"/api/sessions/{self.session['id']}/reset",
            json=self.mutation(scenario_id="D03"),
        )
        self.assertEqual(
            self.confirm(self.mutation(proposal=proposal)).status_code, 409
        )
        self.assertFalse(self.load()["verified"])
        self.assertEqual(self.load()["actions"], [])

    def test_private_retrieval_is_verified_and_policy_rechecked_at_commit(self):
        self.verify()
        with self.app.state.pool.connection() as db:
            vector = json.loads(
                db.execute(
                    "SELECT embedding::text AS v FROM supportloop.knowledge_chunks WHERE id='PRO-GUIDE-1'"
                ).fetchone()["v"]
            )
        with patch("supportloop.runs.embed", new=AsyncMock(return_value=[vector])):
            r = self.client.post(
                f"/api/sessions/{self.session['id']}/runs",
                json=self.body(
                    "How do I schedule weekly exports?", session=self.load()
                ),
            )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(
            [c["id"] for c in self.load()["messages"][-1]["citations"]], ["PRO-GUIDE-1"]
        )
        _, s = self.run_flow()
        with patch("supportloop.account_tools.verify", return_value=False):
            self.assertEqual(
                self.confirm(self.mutation(proposal=s["proposal"])).status_code, 409
            )
        self.assertEqual(self.load()["actions"], [])

    def test_response_lost_after_commit_reconciles_same_receipt(self):
        self.verify()
        _, s = self.run_flow()
        with patch.dict(os.environ, {"ENABLE_DEMO_FAILURES": "yes"}):
            body = self.mutation(proposal=s["proposal"], failure_mode="lost_response")
            self.assertEqual(self.confirm(body).status_code, 503)
            receipt = self.load()["actions"][0]
            self.assertEqual(self.confirm(body).status_code, 200)
            self.assertEqual(self.load()["actions"], [receipt])


class RefundEligibilityGuards(unittest.TestCase):
    def test_inclusive_window_settlement_contract_and_prior_action(self):
        import copy
        from datetime import timedelta
        from supportloop.account_tools import eligible, CLOCK
        from supportloop.sessions import FIXTURES

        base = copy.deepcopy(FIXTURES["D01"]["facts"])
        from supportloop.account_tools import workflow_requested

        self.assertFalse(workflow_requested("Can I cancel my subscription?"))
        self.assertTrue(
            workflow_requested(
                "I was charged after cancelling. Check my account and refund me."
            )
        )
        self.assertTrue(eligible(base, "Pro"))
        base["cancellation"] = (CLOCK - timedelta(days=8)).isoformat()
        base["invoice"]["settled_at"] = (CLOCK - timedelta(days=7)).isoformat()
        self.assertTrue(eligible(base, "Pro"))
        base["invoice"]["settled_at"] = (
            CLOCK - timedelta(days=7, seconds=1)
        ).isoformat()
        self.assertFalse(eligible(base, "Pro"))
        for change in ("unsettled", "future", "previous", "conflicting", "currency"):
            data = copy.deepcopy(FIXTURES["D01"]["facts"])
            if change == "unsettled":
                data["invoice"].pop("settled_at")
            elif change == "future":
                data["invoice"]["settled_at"] = (
                    CLOCK + timedelta(seconds=1)
                ).isoformat()
            elif change == "previous":
                data["actions"] = [{"kind": "refund"}]
            elif change == "conflicting":
                data["cancellation_candidates"] = ["a", "b"]
            else:
                data["invoice"]["currency"] = "UNKNOWN"
            self.assertFalse(eligible(data, "Pro"))
        self.assertFalse(
            eligible(copy.deepcopy(FIXTURES["D02"]["facts"]), "Enterprise")
        )
