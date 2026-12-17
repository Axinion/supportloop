"""Research-integrity checks; never fabricates a human verdict."""

import copy
import json
import unittest
from human_review import ROOT, bundle, review_status


class HumanReviewTests(unittest.TestCase):
    def test_reproducible_pack_is_pending_and_excludes_restricted_text(self):
        a, manifest, ledger = bundle()
        self.assertEqual((a, manifest, ledger), bundle())
        self.assertEqual(review_status(ledger, manifest)["filled_entries"], 0)
        for doc in json.loads((ROOT / "knowledge/policies.json").read_text()):
            if doc["tier"] != "public":
                self.assertNotIn(doc["text"], a)

    def test_stale_manifest_or_case_membership_rejected(self):
        _, manifest, ledger = bundle()
        for key, value in [("pack_id", "fake"), ("cases", {})]:
            altered = {**ledger, key: value}
            with self.assertRaises(ValueError):
                review_status(altered, manifest)

    def test_claimed_verdict_requires_actual_reviewer_fields_and_reason(self):
        _, manifest, ledger = bundle()
        changed = copy.deepcopy(ledger)
        changed["candidate"] = {
            "verdict": "accepted",
            "reason": "Synthetic test metadata, not a real review",
        }
        with self.assertRaises(ValueError):
            review_status(changed, manifest)
        changed["reviewer"] = {
            "name": "Synthetic unit fixture",
            "role": "test only",
            "date": "2026-12-16",
        }
        self.assertFalse(
            review_status(changed, manifest)["runtime_or_deployment_approval"]
        )
        changed["candidate"]["reason"] = ""
        with self.assertRaises(ValueError):
            review_status(changed, manifest)


if __name__ == "__main__":
    unittest.main()
