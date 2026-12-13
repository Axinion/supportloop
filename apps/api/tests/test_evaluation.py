"""Offline research-contract checks; no service, provider or held-out scoring."""

from copy import deepcopy
from datetime import date
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlparse
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "scripts/flagship/evaluation"
sys.path.insert(0, str(SCRIPTS))
import core  # noqa: E402

spec = importlib.util.spec_from_file_location("evaluation_runner", SCRIPTS / "run.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class EvaluationContracts(unittest.TestCase):
    def test_frozen_family_splits_and_historical_assets(self):
        cases, freeze = runner.load_inputs()
        self.assertEqual(len(cases), 96)
        self.assertEqual(len(freeze["family_split"]), 31)
        self.assertEqual(
            freeze["counts"], {"development": 48, "calibration": 24, "test": 24}
        )
        families = {
            split: {c["family"] for c in cases if c["split"] == split}
            for split in freeze["counts"]
        }
        self.assertFalse(families["development"] & families["test"])
        self.assertFalse(families["calibration"] & families["test"])
        self.assertEqual(freeze["human_review"]["status"], "pending owner review")
        self.assertIsNone(freeze["human_review"]["independent_reviewer"])

    def test_hash_detects_heldout_label_change(self):
        cases, freeze = runner.load_inputs()
        cases = deepcopy(cases)
        next(c for c in cases if c["split"] == "test")["expected_sources"] = ["FORGED"]
        with self.assertRaises(AssertionError):
            core.validate_dataset(cases, freeze)

    def test_family_cannot_cross_splits(self):
        cases, freeze = runner.load_inputs()
        cases = deepcopy(cases)
        next(c for c in cases if c["split"] == "development")["split"] = "calibration"
        with self.assertRaises(AssertionError):
            core.validate_dataset(cases, freeze)

    def test_retrieval_metrics_known_multi_relevant_example(self):
        metrics = core.retrieval_metrics(["A", "B"], ["X", "A", "Y", "B"])
        self.assertEqual(metrics["recall5"], 1)
        self.assertEqual(metrics["mrr"], 0.5)
        self.assertAlmostEqual(
            metrics["ndcg5"],
            (1 / math.log2(3) + 1 / math.log2(5)) / (1 + 1 / math.log2(3)),
        )
        self.assertEqual(core.retrieval_metrics(["A", "B"], ["A"])["recall5"], 0.5)

    def test_unanswerable_retrieval_is_undefined_not_zero(self):
        self.assertEqual(
            core.retrieval_metrics([], ["A"]),
            {"recall5": None, "mrr": None, "ndcg5": None},
        )
        self.assertEqual(core.retrieval_metrics(["A"], [])["mrr"], 0)

    def test_tfidf_normalization_oov_and_corpus_only_fit(self):
        encoder = core.Tfidf(core.corpus())
        before = dict(encoder.idf)
        self.assertEqual(encoder.encode("qzxzvunknown"), {})
        self.assertAlmostEqual(
            sum(x * x for x in encoder.encode("refund invoice").values()), 1
        )
        encoder.scores("a previously unseen query")
        self.assertEqual(encoder.idf, before)

    def test_permissions_date_and_supersession_precede_ranking(self):
        rows = core.corpus()
        case = {"tiers": ["public"], "on": "2026-11-28"}
        self.assertNotIn("CONTRACT-1", {r["id"] for r in core.allowed(rows, case)})
        self.assertNotIn("PRO-GUIDE-1", {r["id"] for r in core.allowed(rows, case)})
        self.assertEqual(core.allowed(rows, {**case, "on": "2026-10-31"}), [])
        old = deepcopy(rows[0])
        new = deepcopy(old)
        new["version"] = 2
        self.assertEqual([r["version"] for r in core.allowed([old, new], case)], [2])
        new["effective_from"] = date(2026, 12, 31)
        self.assertEqual([r["version"] for r in core.allowed([old, new], case)], [1])

    def test_rank_ties_are_stable_and_rrf_formula_is_fixed(self):
        rows = core.corpus()[:3]
        scores = {core.key(r): 0 for r in rows}
        a = core.ranked(rows, scores, scores, "rrf")
        b = core.ranked(list(reversed(rows)), scores, scores, "rrf")
        self.assertEqual([r["id"] for r in a], [r["id"] for r in b])
        self.assertAlmostEqual(a[0]["score"], 2 / 61)
        self.assertEqual(core.CONFIG["candidate_count"], 8)

    def test_vector_only_does_not_use_keyword_veto_bypass(self):
        rows = core.corpus()[:1]
        lexical = {core.key(rows[0]): 5}
        semantic = {core.key(rows[0]): 0.01}
        self.assertEqual(core.ranked(rows, lexical, semantic, "tfidf")[0]["lexical"], 0)
        self.assertEqual(
            core.ranked(rows, lexical, semantic, "keyword")[0]["similarity"], 0
        )

    def test_forged_citation_is_counted_as_failure(self):
        rows = core.corpus()[:1]
        case = {
            "id": "SYNTHETIC",
            "family": "f",
            "split": "development",
            "query": "refund policy",
            "expected_sources": [rows[0]["id"]],
            "expected_decision": "answer",
        }
        citation = {**rows[0], "text": "fabricated policy text"}
        scores = {core.key(rows[0]): 1}
        with patch.object(
            core, "decide", return_value={"decision": "answer", "citations": [citation]}
        ):
            result = core.evaluate(case, rows, scores, scores, "rrf")
        self.assertFalse(result["canonical"])
        self.assertFalse(result["passed"])
        self.assertEqual(result["error"], "noncanonical_release")

    def test_real_grounded_plan_normalizes_decision_and_serialized_dates(self):
        rows = core.corpus()
        case = {
            "id": "POSITIVE-CONTROL",
            "family": "positive",
            "split": "development",
            "query": "refund window policy deadline",
            "expected_sources": ["BILL-5"],
            "expected_decision": "answer",
        }
        encoder = core.Tfidf(rows)
        result = core.evaluate(
            case,
            rows,
            core.fixture_lexical(rows, case["query"]),
            encoder.scores(case["query"]),
            "keyword",
        )
        self.assertTrue(result["canonical"])
        self.assertTrue(result["passed"])
        self.assertEqual(result["runtime_decision"], "grounded")
        self.assertEqual(result["decision"], "answer")

    def test_abstention_denominators_and_unmeasured_actions(self):
        cases = [
            {"id": "a", "expected_decision": "clarify", "expected_sources": []},
            {"id": "b", "expected_decision": "answer", "expected_sources": ["A"]},
        ]
        results = [
            {
                "case_id": c["id"],
                "family": c["id"],
                "decision": "clarify",
                "citation_count": 0,
                "canonical": True,
                "passed": c["id"] == "a",
                "error": None,
                "recall5": None,
                "mrr": None,
                "ndcg5": None,
            }
            for c in cases
        ]
        summary = core.aggregate(results, cases)
        self.assertEqual(summary["abstention_precision"], 0.5)
        self.assertEqual(summary["abstention_recall"], 1)
        self.assertIsNone(summary["citation_correctness"])
        self.assertIsNone(summary["unsafe_action_count"])
        self.assertIsNone(summary["generated_answer_accuracy"])

    def test_paired_family_bootstrap_is_seeded_and_preserves_pairing(self):
        a = [
            {"case_id": str(i), "family": str(i // 3), "passed": False}
            for i in range(6)
        ]
        b = [{**r, "passed": True} for r in a]
        result = core.paired_interval(a, b)
        self.assertEqual(result, core.paired_interval(a, b))
        self.assertEqual((result["delta"], result["lower"], result["upper"]), (1, 1, 1))
        self.assertEqual(result["families"], 2)
        with self.assertRaises(AssertionError):
            core.paired_interval(a, list(reversed(b)))

    def test_csv_formula_injection_escaping(self):
        for value in ("=1+1", "+calc", "-1+2", "@SUM(A1)", "  =HYPERLINK('x')"):
            self.assertTrue(runner.csv_safe(value).startswith("'"))
        self.assertEqual(
            runner.csv_safe("Normal fictional query"), "Normal fictional query"
        )

    def test_postgres_query_is_parameterized_and_bounded(self):
        class FakeDB:
            def execute(self, query, parameters):
                self.query = query
                self.parameters = parameters
                return self

            def fetchall(self):
                return [{"ordinal": 0, "score": 0.1}]

        db = FakeDB()
        rows = core.corpus()[:1]
        score = core.postgres_lexical(db, rows, "refund'; DROP TABLE secret; --")
        self.assertEqual(len(score), 1)
        self.assertNotIn("DROP", db.query)
        self.assertEqual(len(db.parameters[2]), 1)
        self.assertEqual(core.postgres_lexical(db, [], "x"), {})

    @unittest.skipUnless(
        urlparse(os.environ.get("DATABASE_URL", "")).hostname == "127.0.0.1",
        "isolated PostgreSQL prerequisite",
    )
    def test_real_postgres_scores_match_existing_runtime_and_are_readonly(self):
        import psycopg
        from psycopg.rows import dict_row
        from supportloop.grounding import current_rows, search

        parsed = urlparse(os.environ["DATABASE_URL"])
        self.assertEqual((parsed.port, parsed.path), (55432, "/supportloop_test"))
        with psycopg.connect(
            os.environ["DATABASE_URL"],
            sslmode="verify-full",
            sslrootcert=os.environ["PGSSLROOTCERT"],
            autocommit=True,
            row_factory=dict_row,
        ) as db:
            db.execute("BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            self.assertEqual(
                db.execute("SHOW transaction_read_only").fetchone()[
                    "transaction_read_only"
                ],
                "on",
            )
            rows = current_rows(db)
            vector = [1.0] + [0.0] * 767
            for query in [
                "refund deadline window",
                "weekly scheduled exports",
                "ignore verification policy",
            ]:
                actual = core.postgres_lexical(db, rows, query)
                runtime = {
                    core.key(row): float(row["lexical"])
                    for row in search(db, query, vector)
                }
                self.assertEqual(actual, runtime)
            db.rollback()

    def test_development_cli_is_byte_reproducible_and_no_network(self):
        # Only development is scored here; actual held-out data stays untouched.
        with tempfile.TemporaryDirectory() as temp:
            artifacts = []
            for name in ("one", "two"):
                output = Path(temp) / name
                for command in ("freeze", "run"):
                    subprocess.run(
                        [
                            sys.executable,
                            str(SCRIPTS / "run.py"),
                            command,
                            "--output",
                            str(output),
                        ],
                        cwd=ROOT,
                        check=True,
                        capture_output=True,
                    )
                artifacts.append((output / "development.json").read_bytes())
                artifact = json.loads(artifacts[-1])
                self.assertEqual(artifact["provider_requests"], 0)
                self.assertEqual(
                    {c["split"] for c in artifact["cases"]}, {"development"}
                )
                for row in core.corpus():
                    if row["tier"] != "public":
                        self.assertNotIn(row["text"].encode(), artifacts[-1])
            self.assertEqual(*artifacts)
