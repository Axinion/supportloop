"""Synthetic gap taxonomy, clustering and public-artifact boundaries."""

import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location(
    "gap_analysis", ROOT / "scripts/flagship/gap-intelligence.py"
)
gaps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gaps)


class GapContracts(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(
            (ROOT / "docs/flagship/gaps/records-v1.json").read_text()
        )

    def test_duplicates_do_not_inflate_unique_support(self):
        result = gaps.analyze(self.rows)
        self.assertGreaterEqual(result["deduplicated"], 1)
        self.assertLess(result["unique_n"], result["raw_n"])

    def test_permission_outage_and_retrieval_are_not_missing_knowledge(self):
        result = gaps.analyze(self.rows)
        ids = {i for c in result["clusters"] for i in c["members"]}
        self.assertFalse(
            ids & {r["id"] for r in self.rows if r["reason"] != "missing_evidence"}
        )

    def test_labels_do_not_drive_candidate_membership(self):
        changed = [
            {**r, "label_family": "forged", "label_gap": not r["label_gap"]}
            for r in self.rows
        ]
        self.assertEqual(
            gaps.analyze(self.rows)["clusters"], gaps.analyze(changed)["clusters"]
        )

    def test_cluster_ids_are_input_order_stable(self):
        self.assertEqual(
            gaps.analyze(self.rows, True)["clusters"],
            gaps.analyze(list(reversed(self.rows)), True)["clusters"],
        )

    def test_false_positives_and_singletons_are_retained(self):
        result = gaps.analyze(self.rows, True)
        self.assertTrue(result["metrics"]["false_positive_ids"])
        self.assertTrue(any(c["singleton"] for c in result["clusters"]))

    def test_private_operational_fields_are_rejected(self):
        with self.assertRaises(AssertionError):
            gaps.analyze([{**self.rows[0], "internal_notes": "never ingest"}])

    def test_source_suggestions_only_reference_public_canonical_versions(self):
        public = {
            (p["id"], p["version"])
            for p in json.loads(
                (ROOT / "apps/web/src/fixtures/public-demo.json").read_text()
            )["sources"]
        }
        for cluster in gaps.analyze(self.rows, True)["clusters"]:
            for source in cluster["nearest_sources"]:
                self.assertIn((source["id"], source["version"]), public)
