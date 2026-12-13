"""Published twin record provenance and bounded replay contracts."""

import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]


class TwinRecords(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(
            (ROOT / "apps/web/src/fixtures/twin-v1.json").read_text()
        )

    def test_sixteen_families_and_three_fresh_executions(self):
        self.assertEqual(self.data["family_count"], 16)
        for s in self.data["scenarios"]:
            runs = [r for r in self.data["runs"] if r["scenario"] == s["id"]]
            self.assertEqual([r["repetition"] for r in runs], [1, 2, 3])
            self.assertTrue(all(r["passed"] for r in runs))

    def test_source_manifest_and_drivers_are_pinned(self):
        self.assertEqual(
            self.data["scenario_sha256"],
            hashlib.sha256(
                (ROOT / "docs/flagship/twin/scenarios-v1.json").read_bytes()
            ).hexdigest(),
        )
        for module, digest in self.data["driver_sha256"].items():
            self.assertEqual(
                digest,
                hashlib.sha256(
                    (
                        (
                            ROOT / "scripts/flagship/twin"
                            if module == "drivers"
                            else ROOT / "apps/api/tests"
                        )
                        / f"{module}.py"
                    ).read_bytes()
                ).hexdigest(),
            )

    def test_records_are_sanitized_and_bounded(self):
        for r in self.data["runs"]:
            self.assertLessEqual(len(r["timeline"]), 120)
            self.assertLessEqual(r["elapsed_seconds"], 20)
            self.assertEqual(r["actual"]["duplicate_refunds"], 0)
            for step in r["timeline"]:
                self.assertEqual(set(step), {"sequence", "method", "route", "status"})
                self.assertNotRegex(step["route"], r"[a-f0-9]{8}-[a-f0-9-]{27}")

    def test_repeat_metric_is_empirical_not_independent_probability(self):
        self.assertIn("NOT independent", self.data["repeat_definition"])
        self.assertEqual(self.data["all_runs_success"], 16)
