"""Offline shadow hard vetoes, four outcomes and leakage-free inputs."""

import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from supportloop.uncertainty import features, decide_shadow


class UncertaintyContracts(unittest.TestCase):
    def decision(self, **values):
        return decide_shadow(
            **(
                {
                    "baseline": "answer",
                    "canonical": True,
                    "permitted": True,
                    "conflict": False,
                    "provider_failed": False,
                    "lexical_coverage": 1,
                    "threshold": 0.5,
                }
                | values
            )
        )

    def test_access_and_citation_override_high_features(self):
        for flag in ["permitted", "canonical"]:
            self.assertEqual(self.decision(**{flag: False})["outcome"], "abstain")

    def test_conflict_and_provider_failure_escalate_without_action(self):
        self.assertEqual(
            self.decision(conflict=True)["ticket_reason"], "policy_conflict"
        )
        self.assertEqual(
            self.decision(provider_failed=True)["ticket_reason"], "repeated_failure"
        )

    def test_existing_clarification_is_not_promoted(self):
        self.assertEqual(
            self.decision(baseline="clarify")["outcome"], "ask_clarification"
        )

    def test_low_evidence_escalates_and_high_evidence_answers(self):
        self.assertEqual(self.decision(lexical_coverage=0.1)["outcome"], "escalate")
        self.assertEqual(self.decision()["outcome"], "answer")

    def test_missing_ood_features_use_unchanged_heuristic_after_veto(self):
        self.assertEqual(
            self.decision(lexical_coverage=None)["reason"], "heuristic_fallback"
        )
        self.assertEqual(
            self.decision(in_distribution=False, permitted=False)["outcome"], "abstain"
        )

    def test_invalid_numeric_values_are_rejected(self):
        for value in [float("nan"), float("inf"), -1, 2]:
            with self.assertRaises(ValueError):
                self.decision(lexical_coverage=value)

    def test_unavailable_policy_abstains(self):
        self.assertEqual(self.decision(baseline="unknown")["outcome"], "abstain")

    def test_feature_inputs_have_no_labels_and_no_raw_text_output(self):
        value = features("refund invoice", [{"score": 2}, {"score": 1}], "refund")
        self.assertEqual(value["lexical_coverage"], 0.5)
        self.assertEqual(value["relative_rank_gap"], 0.5)
        self.assertEqual(
            set(value),
            {"lexical_coverage", "relative_rank_gap", "query_terms", "candidate_count"},
        )

    def test_empty_evidence_and_scores_are_bounded(self):
        self.assertEqual(features("", [], "")["lexical_coverage"], 0)
        with self.assertRaises(ValueError):
            features("x", [{"score": float("nan")}], "x")
