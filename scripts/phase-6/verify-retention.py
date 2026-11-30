"""Approved-policy integration: cascades, batch bounds, live receipt reconciliation."""

import json
import os
import sys
import unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api/tests"))
import test_account_tools as accounts  # noqa: E402


class RetentionAcceptance(unittest.TestCase):
    setUp = accounts.AccountAcceptance.setUp
    tearDown = accounts.AccountAcceptance.tearDown
    create = accounts.AccountAcceptance.create
    body = accounts.AccountAcceptance.body
    load = accounts.AccountAcceptance.load
    mutation = accounts.AccountAcceptance.mutation
    verify = accounts.AccountAcceptance.verify
    run_flow = accounts.AccountAcceptance.run_flow
    confirm = accounts.AccountAcceptance.confirm

    def test_batch_cascades_maximum_age_challenges_and_pending_proposals(self):
        self.verify()
        self.run_flow()
        self.assertEqual(self.confirm().status_code, 200)
        live = self.load()
        tables = (
            "messages",
            "runs",
            "operations",
            "customer_snapshots",
            "action_proposals",
            "action_ledger",
        )
        with self.app.state.pool.connection() as db:
            before = {
                t: db.execute(
                    f"SELECT count(*) AS n FROM supportloop.{t} WHERE session_id=%s",
                    (live["id"],),
                ).fetchone()["n"]
                for t in tables
            }
            doomed = []
            for old in (False, True):
                sid, turn, rid = uuid4(), uuid4(), uuid4()
                doomed.append(sid)
                db.execute(
                    "INSERT INTO supportloop.sessions(id,owner_hash,creation_key,scenario_id,creation_scenario_id,created_at,expires_at) VALUES (%s,%s,%s,'D01','D01', CASE WHEN %s THEN now()-interval '8 days' ELSE now() END, CASE WHEN %s THEN now()+interval '1 day' ELSE now()-interval '1 minute' END)",
                    (sid, self.owner, uuid4(), old, old),
                )
                db.execute(
                    "INSERT INTO supportloop.customer_snapshots(session_id,scenario_id,data) VALUES (%s,'D01','{}')",
                    (sid,),
                )
                db.execute(
                    "INSERT INTO supportloop.messages(id,session_id,generation,ordinal,role,text,mode,status) VALUES (%s,%s,0,1,'user','Synthetic retention check','chat','saved')",
                    (turn, sid),
                )
                db.execute(
                    "INSERT INTO supportloop.runs(id,session_id,turn_id,version,status) VALUES (%s,%s,%s,1,'completed')",
                    (rid, sid, turn),
                )
                db.execute(
                    "INSERT INTO supportloop.run_events(run_id,sequence,type,payload) VALUES (%s,1,'run.completed','{}')",
                    (rid,),
                )
                db.execute(
                    "INSERT INTO supportloop.operations(session_id,request_id,fingerprint,kind,result) VALUES (%s,%s,'synthetic','run','{}')",
                    (sid, uuid4()),
                )
                db.execute(
                    "INSERT INTO supportloop.identity_challenges(id,session_id,generation,scenario_id,code_hash) VALUES (%s,%s,0,'D01','synthetic-not-a-code')",
                    (uuid4(), sid),
                )
                db.execute(
                    "INSERT INTO supportloop.action_proposals(id,session_id,generation,run_id,payload,facts_hash,policy_checksums,status) VALUES (%s,%s,0,%s,'{}','synthetic','{}','committed')",
                    (uuid4(), sid, rid),
                )
                db.execute(
                    "INSERT INTO supportloop.action_ledger(id,session_id,generation,kind,invoice,payload,run_id) VALUES (%s,%s,0,'refund','RETENTION-TEST','{}',%s)",
                    (uuid4(), sid, rid),
                )
            challenge, proposal = uuid4(), uuid4()
            db.execute(
                "INSERT INTO supportloop.identity_challenges(id,session_id,generation,scenario_id,code_hash,expires_at) VALUES (%s,%s,0,'D01','synthetic-not-a-code',now()-interval '1 minute')",
                (challenge, live["id"]),
            )
            db.execute(
                "INSERT INTO supportloop.action_proposals(id,session_id,generation,run_id,payload,facts_hash,policy_checksums,expires_at) VALUES (%s,%s,0,%s,'{}','synthetic','{}',now()-interval '1 minute')",
                (proposal, live["id"], live["last_run"]["id"]),
            )
            for _ in range(4):
                result = db.execute(
                    "SELECT supportloop.cleanup_expired(1) AS counts"
                ).fetchone()["counts"]
                self.assertLessEqual(result["sessions_deleted"], 1)
            self.assertEqual(
                db.execute(
                    "SELECT count(*) AS n FROM supportloop.sessions WHERE id=ANY(%s)",
                    (doomed,),
                ).fetchone()["n"],
                0,
            )
            for table in (*tables, "identity_challenges"):
                self.assertEqual(
                    db.execute(
                        f"SELECT count(*) AS n FROM supportloop.{table} WHERE session_id=ANY(%s)",
                        (doomed,),
                    ).fetchone()["n"],
                    0,
                )
            self.assertEqual(
                db.execute(
                    "SELECT count(*) AS n FROM supportloop.run_events WHERE run_id NOT IN (SELECT id FROM supportloop.runs)"
                ).fetchone()["n"],
                0,
            )
            self.assertIsNone(
                db.execute(
                    "SELECT id FROM supportloop.identity_challenges WHERE id=%s",
                    (challenge,),
                ).fetchone()
            )
            self.assertEqual(
                db.execute(
                    "SELECT status FROM supportloop.action_proposals WHERE id=%s",
                    (proposal,),
                ).fetchone()["status"],
                "cancelled",
            )
            for table in tables:
                actual = db.execute(
                    f"SELECT count(*) AS n FROM supportloop.{table} WHERE session_id=%s",
                    (live["id"],),
                ).fetchone()["n"]
                self.assertEqual(
                    actual, before[table] + (1 if table == "action_proposals" else 0)
                )
            # This branch tests all cascade semantics without persisting synthetic fixtures.
            db.rollback()

    def test_lost_commit_response_reconciles_after_cleanup_then_expiry_removes_receipt(
        self,
    ):
        self.verify()
        self.run_flow()
        body = self.mutation(
            proposal=self.load()["proposal"], failure_mode="lost_response"
        )
        with patch.dict(os.environ, {"ENABLE_DEMO_FAILURES": "yes"}):
            self.assertEqual(self.confirm(body).status_code, 503)
            original = self.load()["actions"][0]
            with self.app.state.pool.connection() as db:
                db.execute("SELECT supportloop.cleanup_expired(200)")
            self.assertEqual(self.confirm(body).status_code, 200)
            self.assertEqual(self.load()["actions"], [original])
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.sessions SET expires_at=now()-interval '1 minute' WHERE id=%s",
                (self.session["id"],),
            )
            db.execute("SELECT supportloop.cleanup_expired(200)")
            for table in (
                "sessions",
                "action_ledger",
                "runs",
                "messages",
                "operations",
                "identity_challenges",
                "action_proposals",
                "customer_snapshots",
            ):
                column = "id" if table == "sessions" else "session_id"
                self.assertEqual(
                    db.execute(
                        f"SELECT count(*) AS n FROM supportloop.{table} WHERE {column}=%s",
                        (self.session["id"],),
                    ).fetchone()["n"],
                    0,
                )
        self.assertEqual(
            self.client.get(f"/api/sessions/{self.session['id']}").status_code, 404
        )


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RetentionAcceptance)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    (ROOT / "docs/phase-6/retention-verification.json").write_text(
        json.dumps(
            {
                "tests_run": result.testsRun,
                "failures": len(result.failures),
                "errors": len(result.errors),
                "passed": result.wasSuccessful(),
                "policy": "Explicitly owner-approved 2026-11-29; actual function tested, plus one committed owned-session expiry deletion.",
            },
            indent=2,
        )
        + "\n"
    )
    sys.exit(0 if result.wasSuccessful() else 1)
