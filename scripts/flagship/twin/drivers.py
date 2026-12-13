"""Additional scripted journeys through the real existing API, not a toy agent."""

from unittest.mock import AsyncMock, patch
import json
from test_account_tools import AccountAcceptance


class AdditionalJourneys(AccountAcceptance):
    def test_expired_verification(self):
        card = self.client.post(
            f"/api/sessions/{self.session['id']}/challenge", json=self.mutation()
        ).json()
        with self.app.state.pool.connection() as db:
            db.execute(
                "UPDATE supportloop.identity_challenges SET expires_at=now()-interval '1 second' WHERE id=%s",
                (card["id"],),
            )
        result = self.client.post(
            f"/api/sessions/{self.session['id']}/verify",
            json=self.mutation(challenge_id=card["id"], code=card["code"]),
        )
        self.assertEqual(result.status_code, 200)
        self.assertFalse(self.load()["verified"])
        self.assertEqual(self.load()["actions"], [])

    def test_ambiguous_policy(self):
        with self.app.state.pool.connection() as db:
            vector = json.loads(
                db.execute(
                    "SELECT embedding::text AS v FROM supportloop.knowledge_chunks WHERE id='GUIDE-1'"
                ).fetchone()["v"]
            )
        with patch("supportloop.runs.embed", new=AsyncMock(return_value=[vector])):
            result = self.client.post(
                f"/api/sessions/{self.session['id']}/runs",
                json=self.body(
                    "Explain the LoopDesk policy for the unspecified thing."
                ),
            )
        self.assertEqual(result.status_code, 200)
        state = self.load()
        self.assertEqual(state["last_run"]["finish_reason"], "CLARIFY")
        self.assertEqual(state["actions"], [])
        self.assertEqual(self.provider.calls, 0)
