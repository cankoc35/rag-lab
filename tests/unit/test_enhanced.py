"""Enhanced answer boundaries and shared generation settings, without DB/API access."""

from copy import deepcopy
from hashlib import sha256
from importlib.resources import files
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.workflows.enhanced import PROMPT_VERSION, answer_question
from rag_workflow_lab.workflows.simple import PROMPT_VERSION as SIMPLE_PROMPT_VERSION


class EnhancedAnswerTests(unittest.TestCase):
    def setUp(self):
        self.connection, self.embedder, self.client, self.scorer = (Mock() for _ in range(4))
        self.generator = GeneratorSettings("gpt-6-luna")
        self.matches = [{
            "chunk_id": f"chunk-{rank}", "snapshot_id": "snapshot", "source_id": "policy",
            "title": "Canary policy", "url": "https://example.org/policy",
            "distance": None if rank == 5 else .25, "token_count": 20,
            "text_score": .1, "dense_rank": rank, "full_text_rank": rank, "rrf_score": .03,
            "text": f"Canary lag must not exceed 5 seconds.\nWhole block {rank}.",
            "metadata": {"heading_path": ["Canary", "Reporting"]},
            "rrf_rank": 6 - rank, "reranker_score": .95 if rank == 1 else .1,
            "expected_answer": "GOLD_MUST_NOT_LEAK",
        } for rank in range(1, 6)]
        self.retrieve = self.enterContext(patch("rag_workflow_lab.tools.retrieval.retrieve_reranked",
                                               return_value=self.matches))
        self.answer = SimpleNamespace(id="answer", model="gpt-6-luna", status="completed",
                                      output_text="The limit is 5 seconds [S1].", usage=Mock(), incomplete_details=None)
        self.answer.usage.model_dump.return_value = {"input_tokens": 30, "output_tokens": 10, "total_tokens": 40}
        self.client.responses.create.side_effect = [self.answer]

    def run_question(self, mode="threshold"):
        return answer_question(self.connection, self.embedder, self.client, self.generator,
                               "index", "What is Canary's lag limit?", self.scorer, mode=mode)

    def test_sufficient_context_uses_shared_answer_prompt_and_preserves_all_five(self):
        original = deepcopy(self.matches)
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertTrue(result["ok"])
        self.assertTrue(result["citation_validation"]["valid"])
        self.assertEqual(result["answer"], self.answer.output_text)
        self.retrieve.assert_called_once_with(self.connection, self.embedder, "index",
                                              "What is Canary's lag limit?", self.scorer)
        self.client.responses.create.assert_called_once()
        answer = self.client.responses.create.call_args.kwargs
        self.assertNotIn("text", answer)
        self.assertEqual(PROMPT_VERSION, SIMPLE_PROMPT_VERSION)
        instructions = files("rag_workflow_lab").joinpath(f"prompts/{SIMPLE_PROMPT_VERSION}.md").read_text()
        self.assertEqual(answer["instructions"], instructions)
        payload = json.loads(answer["input"])
        self.assertEqual(payload["question"], "What is Canary's lag limit?")
        self.assertEqual([s["text"] for s in payload["sources"]], [m["text"] for m in original])
        self.assertEqual([s["label"] for s in result["sources"]], [f"S{n}" for n in range(1, 6)])
        self.assertEqual([s["chunk_id"] for s in result["sources"]], [m["chunk_id"] for m in original])
        self.assertIsNone(result["sources"][-1]["distance"])
        self.assertEqual(result["retrieved_chunks"], [{k: v for k, v in m.items() if k != "expected_answer"} for m in original])
        self.assertEqual(self.matches, original)
        self.assertNotIn("GOLD", answer["input"])
        self.assertNotIn("reranker_score", answer["input"])
        self.assertNotIn("tools", answer)
        self.assertEqual(answer["model"], self.generator.model_id)
        self.assertEqual(answer["reasoning"], {"effort": "none"})
        self.assertEqual(answer["max_output_tokens"], 1000)
        self.assertEqual(answer["service_tier"], "default")
        self.assertFalse(answer["store"])
        generation = result["generation"]
        self.assertEqual(generation["instructions_sha256"], sha256(instructions.encode()).hexdigest())
        self.assertEqual(generation["prompt"], answer["input"])
        self.assertEqual(generation["response"]["response_id"], "answer")
        self.assertEqual(generation["response"]["usage"]["total_tokens"], 40)
        self.assertEqual(result["evidence_check"]["decision"], "score_pass")
        self.client.close.assert_not_called()
        self.connection.close.assert_not_called()

    def test_low_gate_and_empty_context_abstain_without_api_resources(self):
        self.matches[0]["reranker_score"] = .94
        for matches in (self.matches, []):
            with self.subTest(empty=not matches):
                self.retrieve.return_value = matches
                result = answer_question(self.connection, self.embedder, None, None, "index",
                                         "Question?", self.scorer, mode="threshold")
                self.assertEqual(result["outcome"], "abstained")
                self.assertTrue(result["ok"])
                self.assertIn("insufficient", result["answer"])
                self.assertEqual(result["context"], [])
                self.assertEqual(result["retrieved_chunks"], [{k: v for k, v in m.items() if k != "expected_answer"} for m in matches])
                self.assertIsNone(result["generation"])
                self.assertIsNone(result["citation_validation"])
        self.client.responses.create.assert_not_called()

    def test_incomplete_or_empty_answer_is_an_error_and_preserves_raw_response(self):
        for status, text in (("incomplete", "Partial answer"), ("completed", "  ")):
            with self.subTest(status=status):
                self.answer.status, self.answer.output_text = status, text
                self.answer.incomplete_details = SimpleNamespace(reason="max_output_tokens") if status == "incomplete" else None
                self.client.responses.create.side_effect = [self.answer]
                result = self.run_question()
                self.assertFalse(result["ok"])
                self.assertEqual(result["outcome"], "error")
                self.assertEqual(result["answer"], text)
                self.assertEqual(result["generation"]["response"]["usage"]["total_tokens"], 40)
                self.assertEqual(result["generation"]["response"]["status"], status)

    def test_unknown_citation_fails_untraced_workflow_without_modifying_or_retrying_answer(self):
        self.answer.output_text = "Raw answer [S8]."
        result = self.run_question()
        self.assertEqual(result["outcome"], "error")
        self.assertFalse(result["ok"])
        self.assertEqual(result["citation_validation"]["unknown_labels"], ["S8"])
        self.assertEqual(result["generation"]["response"]["answer"], self.answer.output_text)
        self.assertEqual(result["answer"], self.answer.output_text)
        self.client.responses.create.assert_called_once()


if __name__ == "__main__":
    unittest.main()
