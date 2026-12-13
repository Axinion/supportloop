"""Run existing offline guards with credentials, dotenv and network disabled.

This is a subset of the integration suite, not a replacement for it.
Run from the repository root with .venv/bin/python scripts/flagship/check-baseline.py.
"""

import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "apps/api/tests"))
sys.path.insert(0, str(ROOT / "apps/api"))

CASES = [
    "test_account_tools.RefundEligibilityGuards",
    "test_delivery.TopicCoverage",
    "test_grounding.GroundingGuards.test_manifest_validation_before_publication",
    "test_grounding.GroundingGuards.test_conflicting_evidence_and_injection_withhold_answer",
    "test_provider.ProviderTransportAcceptance",
    "test_resilience.AdmissionBounds",
    "test_voice.SpeechBoundary.test_pcm_format_epoch_and_binary_header",
    "test_voice.SpeechBoundary.test_unreleased_and_general_model_text_never_enter_policy_audio",
]


def forbidden(*args, **kwargs):
    raise AssertionError("Offline baseline attempted an external connection")


if __name__ == "__main__":
    # Do not load even an ignored local .env; the provider tests use MockTransport.
    clean = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "TMPDIR")}
    with (
        patch.dict(os.environ, clean, clear=True),
        patch("dotenv.load_dotenv", return_value=False),
        patch("socket.socket.connect", forbidden),
        patch("socket.socket.connect_ex", forbidden),
        patch("psycopg.connect", forbidden),
    ):
        suite = unittest.defaultTestLoader.loadTestsFromNames(CASES)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
