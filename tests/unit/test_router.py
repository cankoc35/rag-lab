"""Verify the router boundary with a stubbed Responses client."""

from importlib.resources import files
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.workflows import router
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

    def test_evidence_aware_router_sends_bounded_document_previews_once(self):
        self.set_response('{"workflow":"simple"}')
        matches = [{"chunk_id": f"chunk-{number}", "title": "Policy", "text": "x" * 800,
                    "expected_answer": "GOLD"} for number in range(6)]
        result = choose_workflow(self.client, self.generator, self.question,
                                 prompt_version=router.EVIDENCE_AWARE_PROMPT_VERSION, document_matches=matches)
        self.assertEqual(result["workflow"], "simple")
        self.client.responses.create.assert_called_once()
        request = self.client.responses.create.call_args.kwargs
        payload = json.loads(request["input"])
        self.assertEqual(payload["question"], self.question)
        self.assertEqual(len(payload["document_candidates"]), 5)
        self.assertEqual(payload["document_candidates"][0], {"title": "Policy", "text": "x" * 700, "truncated": True})
        self.assertNotIn("GOLD", request["input"])
        self.assertNotIn("tools", request)

    def test_evidence_aware_router_accepts_no_matches(self):
        self.set_response('{"workflow":"enhanced"}')
        result = choose_workflow(self.client, self.generator, self.question,
                                 prompt_version=router.EVIDENCE_AWARE_PROMPT_VERSION, document_matches=[])
        self.assertEqual(result["workflow"], "enhanced")
        self.assertEqual(json.loads(self.client.responses.create.call_args.kwargs["input"])["document_candidates"], [])

    def test_v8_uses_evidence_and_only_offers_simple_or_agentic(self):
        for workflow in ("simple", "agentic"):
            self.set_response(json.dumps({"workflow": workflow}))
            result = choose_workflow(self.client, self.generator, self.question,
                                     prompt_version=router.EVIDENCE_AWARE_TWO_ROUTE_VERSION,
                                     document_matches=[{"title": "Policy", "text": "Evidence"}])
            self.assertEqual(result["workflow"], workflow)
            request = self.client.responses.create.call_args.kwargs
            self.assertEqual(json.loads(request["input"])["document_candidates"][0]["text"], "Evidence")
            self.assertEqual(request["text"]["format"]["schema"]["properties"]["workflow"]["enum"],
                             ["simple", "agentic"])
        self.set_response('{"workflow":"enhanced"}')
        with self.assertRaisesRegex(ValueError, "supported workflow"):
            choose_workflow(self.client, self.generator, self.question,
                            prompt_version=router.EVIDENCE_AWARE_TWO_ROUTE_VERSION, document_matches=[])

    def test_v11_requires_coverage_and_uses_complete_chunks(self):
        matches = [{"title": "Policy", "text": "x" * 800 + "Important condition."}]
        for supported, expected in ((True, "simple"), (False, "agentic")):
            with self.subTest(supported=supported):
                requirements = [{"fact": "The requested condition", "supported": supported,
                                 "evidence_type": "document", "source_labels": ["S1"] if supported else [],
                                 "detail": "Condition from the document" if supported else "Condition not found",
                                 "search_query": "" if supported else "Policy condition"}]
                self.set_response(json.dumps({"workflow": "simple", "requirements": requirements}))
                result = choose_workflow(self.client, self.generator, self.question,
                                         prompt_version=router.COVERAGE_PROMPT_VERSION, document_matches=matches)
                self.assertEqual(result["workflow"], expected)
                self.assertEqual(result["model_workflow"], "simple")
                self.assertEqual(result["requirements"], requirements)
                request = self.client.responses.create.call_args.kwargs
                self.assertEqual(json.loads(request["input"])["document_candidates"][0]["text"], matches[0]["text"])
                self.assertEqual(json.loads(request["input"])["document_candidates"][0]["label"], "S1")
                self.assertEqual(request["text"]["format"]["schema"]["required"], ["workflow", "requirements"])

    def test_v11_routes_missing_source_or_record_to_agentic(self):
        for evidence_type, labels in (("document", ["S9"]), ("document", []), ("sandbox_record", ["S1"])):
            with self.subTest(evidence_type=evidence_type, labels=labels):
                requirement = {"fact": "Required value", "supported": True,
                               "evidence_type": evidence_type, "source_labels": labels,
                               "detail": "Claimed support", "search_query": ""}
                self.set_response(json.dumps({"workflow": "simple", "requirements": [requirement]}))
                result = choose_workflow(self.client, self.generator, self.question,
                                         prompt_version=router.COVERAGE_PROMPT_VERSION,
                                         document_matches=[{"title": "Policy", "text": "Reference data"}])
                self.assertEqual(result["workflow"], "agentic")
                self.assertFalse(result["requirements"][0]["supported"])
                self.assertNotIn("S9", result["requirements"][0]["source_labels"])

    def test_v11_accepts_question_premises_without_document_labels(self):
        requirement = {"fact": "Supplied value", "supported": True, "evidence_type": "question_premise",
                       "source_labels": [], "detail": "The question supplies 5 seconds.", "search_query": ""}
        self.set_response(json.dumps({"workflow": "simple", "requirements": [requirement]}))
        result = choose_workflow(self.client, self.generator, "Is 5 seconds greater than 4 seconds?",
                                 prompt_version=router.COVERAGE_PROMPT_VERSION, document_matches=[])
        self.assertEqual(result["workflow"], "simple")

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

    def test_fixed_enhanced_route_keeps_the_same_agentic_fallback(self):
        reader, writer = Mock(), Mock(autocommit=True)
        registry = {"search_documents": {"provenance": {"reranker_model_id": "4B"}}}
        with (patch.object(router, "choose_workflow") as choose,
              patch.object(router, "start_trace", return_value="trace"),
              patch.object(router, "update_trace_configuration"),
              patch.object(router.enhanced, "answer_question", return_value={
                  "ok": True, "evidence_status": "insufficient_evidence", "missing_evidence_type": "document",
              }) as enhanced,
              patch.object(router.agentic, "answer_with_trace", return_value={"ok": True}) as agentic):
            result = router.answer_question(reader, writer, None, self.client, self.generator, "index", self.question,
                                            prompt_version="router_v6", fixed_workflow="enhanced",
                                            enhanced_options={"reranker_settings": {"model_id": "0.6B"}},
                                            agentic_registry=registry)
        choose.assert_not_called()
        self.assertEqual(enhanced.call_args.kwargs["reranker_settings"], {"model_id": "0.6B"})
        self.assertFalse(enhanced.call_args.kwargs["finalize_trace"])
        self.assertEqual(agentic.call_args.args[-1], registry)
        self.assertEqual(result["routing"]["decision_source"], "fixed")
        self.assertEqual(result["routing"]["final_workflow"], "agentic")
