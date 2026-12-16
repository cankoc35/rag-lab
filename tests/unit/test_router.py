"""Verify the router boundary with a stubbed Responses client."""

from importlib.resources import files
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.workflows.router import SIMPLE_AGENTIC_PROMPT_VERSION, choose_workflow


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.generator = GeneratorSettings("gpt-6-luna")
        self.question = "Which columns belong to the table identified by this recorded query plan?"

    def set_response(self, answer, status="completed"):
        usage = Mock()
        usage.model_dump.return_value = {"input_tokens": 120, "output_tokens": 7}
        self.client.responses.create.return_value = SimpleNamespace(
            id="resp_fixture", model="gpt-6-luna", status=status,
            output_text=answer, usage=usage, incomplete_details=None,
        )

    def test_returns_each_workflow_with_usage_from_one_question_only_request(self):
        instructions = files("rag_workflow_lab").joinpath("prompts/router_v5.md").read_text(encoding="utf-8")
        for workflow in ("simple", "enhanced", "agentic"):
            with self.subTest(workflow=workflow):
                self.client.reset_mock()
                self.set_response(json.dumps({"workflow": workflow}))
                result = choose_workflow(self.client, self.generator, self.question)

                self.assertEqual(result["workflow"], workflow)
                self.assertEqual(result["prompt_version"], "router_v5")
                self.assertEqual(result["usage"], {"input_tokens": 120, "output_tokens": 7})
                self.assertGreaterEqual(result["elapsed_seconds"], 0)
                self.client.responses.create.assert_called_once()
                request = self.client.responses.create.call_args.kwargs
                self.assertEqual(request["input"], self.question)
                self.assertEqual(request["instructions"], instructions)
                self.assertNotIn("tools", request)
                self.assertEqual(request["text"]["format"]["schema"]["properties"]["workflow"]["enum"],
                                 ["simple", "enhanced", "agentic"])

    def test_rejects_unsupported_or_incomplete_choice(self):
        for answer, status in (("{}", "completed"), ('{"workflow":"llm_only"}', "completed"),
                               ("", "incomplete")):
            with self.subTest(answer=answer, status=status), self.assertRaises(ValueError):
                self.set_response(answer, status)
                choose_workflow(self.client, self.generator, self.question)

    def test_candidate_uses_its_own_prompt_with_the_same_question_only_input(self):
        self.set_response('{"workflow":"enhanced"}')
        result = choose_workflow(self.client, self.generator, self.question, prompt_version="router_v3")
        self.assertEqual(result["prompt_version"], "router_v3")
        self.client.responses.create.assert_called_once()
        request = self.client.responses.create.call_args.kwargs
        self.assertIn("must come from an earlier tool result", request["instructions"])
        self.assertEqual(request["input"], self.question)
        self.assertNotIn("tools", request)

    def test_rejects_blank_question_before_calling_model(self):
        with self.assertRaises(ValueError):
            choose_workflow(self.client, self.generator, "  ")
        self.client.responses.create.assert_not_called()

    def test_two_route_candidate_offers_only_simple_and_agentic(self):
        for workflow in ("simple", "agentic"):
            with self.subTest(workflow=workflow):
                self.set_response(json.dumps({"workflow": workflow}))
                result = choose_workflow(self.client, self.generator, self.question,
                                         prompt_version=SIMPLE_AGENTIC_PROMPT_VERSION)
                self.assertEqual(result["workflow"], workflow)
                request = self.client.responses.create.call_args.kwargs
                self.assertEqual(request["input"], self.question)
                self.assertEqual(request["text"]["format"]["schema"]["properties"]["workflow"]["enum"],
                                 ["simple", "agentic"])
        self.set_response('{"workflow":"enhanced"}')
        with self.assertRaisesRegex(ValueError, "supported workflow"):
            choose_workflow(self.client, self.generator, self.question, prompt_version=SIMPLE_AGENTIC_PROMPT_VERSION)
