"""Offline checks: audit gate cannot turn findings or unavailable evidence green."""

import contextlib
import io
import json
from pathlib import Path
import runpy
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).with_name("audit-python.py")


class AuditGateTests(unittest.TestCase):
    def run_audit(self, response=None, error=None):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "audit.json"
            with (
                patch.object(sys, "argv", [str(SCRIPT), str(out)]),
                patch(
                    "importlib.metadata.distributions",
                    return_value=[
                        SimpleNamespace(
                            metadata={"Name": "synthetic-package"}, version="1.0"
                        )
                    ],
                ),
                patch(
                    "urllib.request.urlopen",
                    side_effect=error,
                    return_value=io.StringIO(json.dumps(response)),
                ),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                try:
                    runpy.run_path(str(SCRIPT), run_name="__main__")
                    code = 0
                except SystemExit as exc:
                    code = exc.code
            return code, json.loads(out.read_text())

    def test_clean_response_is_zero(self):
        code, report = self.run_audit({"results": [{}]})
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["findings"], [])

    def test_known_finding_fails_gate(self):
        code, report = self.run_audit(
            {"results": [{"vulns": [{"id": "SYNTHETIC-ADVISORY"}]}]}
        )
        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "completed")
        self.assertEqual(len(report["findings"]), 1)

    def test_unavailable_service_is_incomplete_and_redacted(self):
        code, report = self.run_audit(error=OSError("synthetic private network detail"))
        self.assertEqual(code, 2)
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["error_class"], "OSError")
        self.assertNotIn("private network", json.dumps(report))


if __name__ == "__main__":
    unittest.main()
