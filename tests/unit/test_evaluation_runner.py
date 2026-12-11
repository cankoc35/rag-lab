"""Checks for offline aggregation of completed and incomplete records."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from rag_workflow_lab.evaluation.runner import POLICIES, replay_comparison


class EvaluationReplayTests(unittest.TestCase):
    def setUp(self):
        buckets = {"normal": 4, "cached": 7, "write_30m": 8, "write_12h": 3, "output": 2}
        call = {"name": "answer", "usage": {"total_tokens": 24}, "priced_tokens": buckets}
        self.saved = {
            "questions": {"P01": {"question": "What does EXPLAIN do?"}},
            "prices": {"normal": ".10", "cached": ".01", "write_30m": ".125", "write_12h": ".25", "output": ".50"},
            "policies": {policy: {"P01": {"trace_id": policy, "full_correctness": 1,
                                           "elapsed_seconds": 2, "model_calls": [call]}}
                         for policy in POLICIES},
            "summary": {"simple": {"complete_answers": 100}},
        }
        self.saved["policies"]["routed"]["P01"]["model_calls"].insert(0, {**call, "name": "router_decision"})

    def test_recomputes_saved_cost_and_counts_router_calls_separately(self):
        result = replay_comparison(self.saved)
        simple = result["summary"]["simple"]
        self.assertEqual(simple["complete_answers"], 1)
        self.assertEqual(simple["total_seconds"], 2)
        self.assertEqual(simple["total_tokens"], 24)
        self.assertEqual(simple["estimate_usd"], "0.00000322")
        self.assertEqual(simple["uncached_estimate_usd"], "0.0000032")
        routed = result["summary"]["routed"]
        self.assertEqual((routed["model_requests"], routed["total_tokens"], routed["estimate_usd"]),
                         (2, 48, "0.00000644"))
        self.assertEqual(result["router_overhead"], {"api_requests": 1, "tokens": 24, "estimate_usd": "0.00000322"})

    def test_missing_usage_leaves_policy_cost_unknown(self):
        self.saved["policies"]["enhanced"]["P01"]["model_calls"].append({"name": "failed_answer", "usage": None})
        result = replay_comparison(self.saved)["summary"]["enhanced"]
        self.assertEqual(result["model_requests"], 2)
        self.assertFalse(result["usage_complete"])
        self.assertIsNone(result["estimate_usd"])

    def test_requires_the_same_questions_and_a_saved_correctness_judgment(self):
        self.saved["policies"]["simple"]["P01"].pop("full_correctness")
        with self.assertRaisesRegex(ValueError, "saved 0 or 1 judgment"):
            replay_comparison(self.saved)
        self.saved["policies"]["simple"].clear()
        with self.assertRaisesRegex(ValueError, "exactly the reference question IDs"):
            replay_comparison(self.saved)

    def test_replays_separate_judgments_without_modifying_raw_records(self):
        judgments = {policy: {"P01": 0} for policy in POLICIES}
        result = replay_comparison(self.saved, judgments)
        self.assertTrue(all(value["complete_answers"] == 0 for value in result["summary"].values()))
        self.assertEqual(self.saved["policies"]["simple"]["P01"]["full_correctness"], 1)

    def test_question_inputs_support_the_existing_dataset_and_case_manifest(self):
        from scripts.run_evaluation import read_questions

        case = {"question": "What does EXPLAIN do?", "expected_answer": "A private reference"}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "questions.json"
            for dataset in ({"cases": {"P01": case}}, {"questions": [{"question_id": "P01", **case}]}):
                path.write_text(json.dumps(dataset), encoding="utf-8")
                self.assertEqual(read_questions(path, ["P01"]), {"P01": case["question"]})
