"""Mixed Enhanced evidence boundaries with native function-call responses, no API/DB."""

import json
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.tools.database import TOOL_DEFINITION, TOOL_VERSION
from rag_workflow_lab.workflows.enhanced import answer_question


def response(text="", calls=(), status="completed"):
    output = []
    for call in calls:
        data = {"type": "function_call", **call}
        output.append(SimpleNamespace(**data, model_dump=lambda data=data, **options: data))
    return SimpleNamespace(id="fixture-response", model="gpt-6-luna", status=status,
                           output_text=text, output=output, usage=None, incomplete_details=None)


class EnhancedToolAnswerTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock()
        self.embedder, self.client, self.scorer = (Mock() for _ in range(3))
        self.generator = GeneratorSettings("gpt-6-luna")
        self.question = "What replay lag is recorded for atlas-replica-01?"
        self.matches = [{
            "chunk_id": f"chunk-{n}", "snapshot_id": "snapshot", "source_id": "policy",
            "title": "Atlas policy", "url": "local://policy", "distance": .1, "token_count": 10,
            "text_score": .1, "dense_rank": n, "full_text_rank": n, "rrf_score": .03,
            "text": "DOCUMENT_CANARY: The Atlas reporting lag limit is 5 seconds.",
            "metadata": {"heading_path": ["Atlas"]}, "rrf_rank": n, "reranker_score": .94,
            "expected_answer": "GOLD_MUST_NOT_LEAK",
        } for n in range(1, 6)]
        self.documents = self.enterContext(patch("rag_workflow_lab.tools.retrieval.retrieve_reranked", return_value=self.matches))
        self.candidate = {"tool_name": "get_replica_lag", "tool_version": TOOL_VERSION, "status": "enabled",
                          "card_text": "Read a recorded replica lag.", "input_schema": TOOL_DEFINITION["parameters"]}
        self.discover = self.enterContext(patch("rag_workflow_lab.workflows.enhanced_tools.rank_tools", side_effect=self.rank))
        self.state = {"state_id": "recorded-state", "fixture_id": "fixture", "fixture_version": "1.0.0",
                      "fixture_sha256": "a" * 64, "document_state": "atlas-expanded-v1"}
        self.enterContext(patch("rag_workflow_lab.workflows.enhanced_tools.get_replica_lag_state", return_value=self.state))
        self.tool_result = {"state_id": "recorded-state", "replica_id": "atlas-replica-01", "status": "available",
                            "observation_id": "observation", "replay_lag_seconds": 12, "observed_at": "2026-11-29T09:00:00Z"}
        self.tool = Mock(return_value=self.tool_result)
        self.enterContext(patch("rag_workflow_lab.workflows.enhanced_tools.database.make_get_replica_lag", return_value=self.tool))
        self.call = {"call_id": "call-1", "name": "get_replica_lag", "arguments": '{"replica_id":"atlas-replica-01"}'}

    def rank(self, *args, **kwargs):
        return {"query": SimpleNamespace(input_sha256="b" * 64, token_count=12),
                **{method: [self.candidate] for method in ("dense", "full_text", "hybrid")}}

    def run_question(self, **options):
        return answer_question(self.connection, self.embedder, self.client, self.generator,
                               "document-index", self.question, self.scorer, mode="threshold",
                               tool_index_id="tool-index", replica_state_id="recorded-state", **options)

    def test_rejected_document_gate_still_selects_and_executes_tool_before_answer(self):
        order = []
        self.tool.side_effect = lambda **kwargs: (order.append("tool"), self.tool_result)[1]
        responses = [response(calls=[self.call]), response("Recorded synthetic lag is 12 seconds [S1].")]
        def provider(**kwargs):
            order.append("selector" if "tools" in kwargs else "checker" if "text" in kwargs else "answer")
            return responses.pop(0)
        self.client.responses.create.side_effect = provider
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(order, ["selector", "tool", "answer"])
        self.assertFalse(result["document_gate"]["allowed"])
        self.assertEqual(result["context"], [])
        self.assertEqual(result["sources"][0]["kind"], "tool")
        self.assertEqual(result["generation"]["prompt_version"], "answer_tools_v1")
        self.assertEqual(result["evidence_check"]["decision"], "score_reject")
        self.documents.assert_called_once()
        self.discover.assert_called_once_with(self.connection, self.embedder, "tool-index", self.question,
                                              exclude_tools=("search_documents", "inspect_table_schema", "list_table_indexes", "explain_query",
                                                             "get_backup_run", "get_table_statistics"))
        self.tool.assert_called_once_with(replica_id="atlas-replica-01")
        requests = [call.kwargs for call in self.client.responses.create.call_args_list]
        self.assertEqual([tool["name"] for tool in requests[0]["tools"]], ["get_replica_lag"])
        self.assertEqual(json.loads(requests[0]["input"])["sources"], [])
        for request in requests:
            self.assertNotIn("DOCUMENT_CANARY", request["input"])
            self.assertNotIn("GOLD_MUST_NOT_LEAK", request["input"])
            self.assertFalse(request["store"])

    def test_exact_threshold_pass_keeps_all_five_documents_and_adds_tool_as_sixth_source(self):
        self.matches[0]["reranker_score"] = .95
        self.client.responses.create.side_effect = [response(calls=[self.call]), response("Recorded synthetic lag is 12 seconds [S6].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertTrue(result["document_gate"]["allowed"])
        self.assertEqual(len(result["context"]), 5)
        self.assertEqual([source["kind"] for source in result["sources"]], ["document"] * 5 + ["tool"])
        self.assertEqual([source["label"] for source in result["sources"]], [f"S{n}" for n in range(1, 7)])
        answer_input = json.loads(self.client.responses.create.call_args_list[1].kwargs["input"])
        self.assertEqual(answer_input["sources"], result["evidence_sources"])

    def test_empty_document_retrieval_can_still_answer_from_tools(self):
        self.documents.return_value = []
        self.client.responses.create.side_effect = [response(calls=[self.call]), response("12 seconds [S1].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(result["retrieved_chunks"], [])
        self.tool.assert_called_once()

    def test_zero_calls_and_rejected_documents_abstain_without_generation(self):
        self.client.responses.create.return_value = response("No additional calls are needed.")
        result = self.run_question()
        self.assertEqual(result["outcome"], "abstained")
        self.assertEqual(result["tool_results"], [])
        self.assertIsNone(result["generation"])
        self.tool.assert_not_called()
        self.client.responses.create.assert_called_once()

    def test_zero_calls_with_accepted_documents_generates_directly(self):
        self.matches[0]["reranker_score"] = .95
        self.client.responses.create.side_effect = [response("No additional calls are needed."),
            response("The limit is 5 seconds [S1].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertTrue(all(source["kind"] == "document" for source in result["sources"]))
        self.tool.assert_not_called()
        self.assertEqual(self.client.responses.create.call_count, 2)

    def test_selector_cannot_call_document_search_again(self):
        self.matches[0]["reranker_score"] = .95
        self.client.responses.create.side_effect = [response(calls=[{**self.call, "name": "search_documents"}]),
                                                   response("The limit is 5 seconds [S1].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertFalse(result["tool_selection"]["ok"])
        self.assertEqual(result["tool_results"], [])
        self.assertTrue(all(source["kind"] == "document" for source in result["sources"]))
        self.documents.assert_called_once()
        self.tool.assert_not_called()

    def test_valid_tool_in_mixed_selection_can_use_an_argument_absent_from_sources(self):
        self.question = "How far behind is the reporting replica?"
        self.matches[0]["reranker_score"] = .95
        invalid = {**self.call, "call_id": "invalid", "name": "not_a_candidate"}
        self.client.responses.create.side_effect = [response(calls=[invalid, self.call]),
                                                   response("The lag is 12 seconds [S6].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(len(result["tool_selection"]["rejected"]), 1)
        self.assertEqual([source["kind"] for source in result["sources"]], ["document"] * 5 + ["tool"])
        self.tool.assert_called_once_with(replica_id="atlas-replica-01")

    def test_selector_request_error_preserves_documents(self):
        self.matches[0]["reranker_score"] = .95
        self.client.responses.create.side_effect = [RuntimeError("Provider error"), response("The limit is 5 seconds [S1].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertFalse(result["tool_selection"]["ok"])
        self.assertEqual(result["tool_results"], [])
        self.tool.assert_not_called()

    def test_incomplete_selection_with_no_accepted_sources_abstains(self):
        self.client.responses.create.return_value = response(calls=[self.call], status="incomplete")
        result = self.run_question()
        self.assertEqual(result["outcome"], "abstained")
        self.assertEqual(result["sources"], [])
        self.tool.assert_not_called()

    def test_unknown_tool_source_citation_preserves_raw_answer_as_error(self):
        self.client.responses.create.side_effect = [response(calls=[self.call]), response("12 seconds [S2].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "error")
        self.assertEqual(result["answer"], "12 seconds [S2].")
        self.assertEqual(result["citation_validation"]["unknown_labels"], ["S2"])

    def test_bound_statistics_state_requires_an_enabled_catalog_card(self):
        with patch("rag_workflow_lab.workflows.enhanced_tools.get_table_statistics_state", return_value=self.state), \
                patch("rag_workflow_lab.workflows.enhanced_tools.table_statistics.make_get_table_statistics") as make_tool:
            with self.assertRaisesRegex(ValueError, "no enabled table statistics card"):
                self.run_question(statistics_state_id="statistics-state")

        make_tool.assert_called_once_with(self.connection, "statistics-state")
        self.assertNotIn("get_table_statistics", self.discover.call_args.kwargs["exclude_tools"])
        self.client.responses.create.assert_not_called()

    def test_tool_configuration_requires_both_identifiers_and_threshold_mode(self):
        for options in ({"tool_index_id": "index"}, {"replica_state_id": "state"},
                        {"schema_state_id": "state"},
                        {"table_index_state_id": "state"},
                        {"plan_state_id": "state"},
                        {"backup_state_id": "state"},
                        {"tool_index_id": "index", "replica_state_id": "state", "mode": "baseline"}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                answer_question(self.connection, self.embedder, self.client, self.generator, "index", self.question,
                                self.scorer, **{"mode": "threshold", **options})
        self.documents.assert_not_called()
        self.client.responses.create.assert_not_called()


if __name__ == "__main__":
    unittest.main()
