"""Small seeded incident benchmark contracts, not real outage accuracy."""

import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location(
    "incident_analysis", ROOT / "scripts/flagship/incident-intelligence.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class IncidentContracts(unittest.TestCase):
    def test_seed_reproducibility_and_bounds(self):
        a = module.generate()
        self.assertEqual(a, module.generate())
        self.assertEqual(len(a["windows"]), 216)
        for w in a["windows"]:
            if w["volume"] is not None:
                self.assertLessEqual(w["errors"], w["volume"])

    def test_rate_detects_seeded_event_and_rejects_ordinary_spike(self):
        data = module.generate()
        alerts = module.detect(data)["alerts"]
        m = module.metrics(data, alerts)
        self.assertEqual(
            (m["true_positive_events"], m["false_positive_events"]), (1, 0)
        )
        self.assertEqual(m["detection_delay_hours"], [1])
        self.assertFalse(any(30 <= a["hour"] <= 33 for a in alerts))

    def test_fixed_count_control_has_known_false_alerts(self):
        data = module.generate()
        m = module.metrics(data, module.detect(data, "fixed")["alerts"])
        self.assertEqual(m["false_positive_events"], 2)
        self.assertAlmostEqual(m["false_alerts_per_day"], 2 / 3)

    def test_missing_and_low_volume_windows_do_not_alert(self):
        result = module.detect(module.generate())
        self.assertTrue(any(w["baseline"] is None for w in result["series"]))
        self.assertFalse(any(a["feature"] == "low_volume" for a in result["alerts"]))

    def test_labels_do_not_drive_detection(self):
        data = module.generate()
        original = module.detect(data)
        data["truth"] = []
        self.assertEqual(original, module.detect(data))

    def test_zero_variance_has_absolute_margin_and_no_division_error(self):
        data = module.generate()
        for w in data["windows"]:
            if w["volume"] is not None:
                w["errors"] = 0
        self.assertEqual(module.detect(data)["alerts"], [])

    def test_matching_is_one_to_one_and_undefined_precision_is_null(self):
        data = module.generate()
        alert = module.detect(data)["alerts"][0]
        m = module.metrics(data, [alert, alert])
        self.assertEqual(m["true_positive_events"], 1)
        self.assertEqual(m["false_positive_events"], 1)
        self.assertIsNone(module.metrics(data, [])["precision"])

    def test_controlled_seed_sensitivity(self):
        for seed in [1, 42, 1729]:
            data = module.generate(seed)
            m = module.metrics(data, module.detect(data)["alerts"])
            self.assertEqual(m["recall"], 1)
            self.assertEqual(m["false_positive_events"], 0)
