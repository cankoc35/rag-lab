"""Verify conditional repair and model evidence-status handling."""

import json
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.workflows import answer_status


def response(answer, status="answered"):
    return {"status": "completed", "answer": json.dumps({"answer": answer, "status": status})}


class AnswerStatusTests(unittest.TestCase):
    def setUp(self):
        self.sources = [{"label": "S1", "text": "The limit is five seconds."}]
        self.prompt = json.dumps({"question": "What is the limit?", "sources": self.sources})

    def generate(self, *outputs):
        with patch.object(answer_status, "generate_with_trace", side_effect=outputs) as generate:
            result = answer_status.generate_answer(Mock(), GeneratorSettings("fixture"), prompt=self.prompt,
                                                   instructions="Answer.", sources=self.sources)
        return result, [call.args[2] for call in generate.call_args_list]

    def test_valid_model_status_does_not_trigger_review(self):
        for status, expected in (("answered", "sufficient"), ("insufficient_evidence", "insufficient_evidence")):
            with self.subTest(status=status):
                result, calls = self.generate(response("The limit is five seconds. [S1]", status))
                self.assertEqual(calls, ["answer"])
                self.assertEqual(result["evidence_status"], expected)
                self.assertEqual(result["answer"], "The limit is five seconds. [S1]")

    def test_invalid_json_or_citation_triggers_only_one_repair(self):
        good = response("The limit is five seconds. [S1]")
        for invalid in ({"status": "completed", "answer": "not JSON"}, response("The limit is five seconds. [S2]")):
            with self.subTest(invalid=invalid):
                result, calls = self.generate(invalid, good)
                self.assertEqual(calls, ["answer", "answer_review"])
                self.assertEqual(result["evidence_status"], "sufficient")
        result, calls = self.generate(response("Wrong label. [S2]"), response("Wrong label. [S3]"))
        self.assertEqual(calls, ["answer", "answer_review"])
        self.assertEqual(result["evidence_status"], "repair_required")

    def test_valid_citation_does_not_establish_semantic_correctness(self):
        result = answer_status.validate_answer(response("The limit is 50 seconds. [S1]"), self.sources)
        self.assertEqual(result["evidence_status"], "sufficient")

    def test_existing_controller_answer_repairs_without_repeating_generation(self):
        with patch.object(answer_status, "generate_with_trace",
                          return_value=response("The limit is five seconds. [S1]")) as generate:
            result = answer_status.generate_answer(Mock(), GeneratorSettings("fixture"), prompt=self.prompt,
                                                   instructions="Answer.", sources=self.sources,
                                                   candidate=response("The limit is five seconds. [S9]"))
        self.assertEqual(result["evidence_status"], "sufficient")
        self.assertEqual([call.args[2] for call in generate.call_args_list], ["answer_review"])
