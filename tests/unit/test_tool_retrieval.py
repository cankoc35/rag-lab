"""Tool discovery orchestration and shared fusion without models or a database."""

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import EmbeddingSettings
from rag_workflow_lab.embeddings import (
    ADAPTER_VERSION, DOCUMENT_PREFIX, MODEL_ID, MODEL_REVISION, NORMALIZATION, QUERY_PREFIX, EmbeddingResult,
)
from rag_workflow_lab.retrieval import reciprocal_rank_fusion
from rag_workflow_lab.tool_retrieval import rank_tools, retrieve_tools


class ToolRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.connection = Mock()
        settings = EmbeddingSettings(MODEL_ID, MODEL_REVISION, Path("unused"))
        self.query = EmbeddingResult("query", MODEL_ID, MODEL_REVISION, ADAPTER_VERSION, "a" * 64,
                                     10, (1.0,) + (0.0,) * 767)
        self.embedder = SimpleNamespace(settings=settings, embed_query=Mock(return_value=self.query))
        self.index = {
            "model_id": MODEL_ID, "model_revision": MODEL_REVISION, "adapter_version": ADAPTER_VERSION,
            "settings": {"model": {"model_id": MODEL_ID, "revision": MODEL_REVISION, "dimensions": 768,
                                  "device": "cpu", "dtype": "float32", "max_tokens": 1024,
                                  "adapter_version": ADAPTER_VERSION, "normalization": NORMALIZATION,
                                  "document_prefix": DOCUMENT_PREFIX, "query_prefix": QUERY_PREFIX}},
        }
        self.get_index = self.enterContext(patch("rag_workflow_lab.tool_retrieval.get_tool_embedding_index", return_value=self.index))
        self.dense = self.enterContext(patch("rag_workflow_lab.tool_retrieval.search_tools_dense", return_value=[
            {"tool_name": name, "distance": rank / 10} for rank, name in enumerate(("a", "b", "c", "d"), 1)]))
        self.full_text = self.enterContext(patch("rag_workflow_lab.tool_retrieval.search_tools_full_text", return_value=[
            {"tool_name": "b", "text_score": 0.8}]))

    def test_raw_question_is_embedded_once_and_both_components_default_to_enabled_only(self):
        result = rank_tools(self.connection, self.embedder, "tools-index", "Recorded lag?")
        self.embedder.embed_query.assert_called_once_with("Recorded lag?")
        self.dense.assert_called_once_with(self.connection, "tools-index", self.query.vector, 10, include_planned=False)
        self.full_text.assert_called_once_with(self.connection, "tools-index", "Recorded lag?", 10, include_planned=False)
        self.assertEqual(result["query"], self.query)
        self.assertEqual(result["hybrid"][0]["tool_name"], "b")

    def test_runtime_output_has_at_most_three_unique_tool_names(self):
        result = retrieve_tools(self.connection, self.embedder, "tools-index", "Question")
        self.assertEqual([match["tool_name"] for match in result], ["b", "a", "c"])
        self.assertEqual(result[0]["dense_rank"], 2)
        self.assertEqual(result[0]["full_text_rank"], 1)
        self.assertNotIn("chunk_id", result[0])

    def test_planned_card_diagnostic_requires_explicit_flag_on_both_queries(self):
        retrieve_tools(self.connection, self.embedder, "tools-index", "Question", include_planned=True)
        self.assertTrue(self.dense.call_args.kwargs["include_planned"])
        self.assertTrue(self.full_text.call_args.kwargs["include_planned"])

    def test_completed_document_tool_is_excluded_in_both_component_queries(self):
        retrieve_tools(self.connection, self.embedder, "tools-index", "Question", exclude_tools=("search_documents",))
        self.assertEqual(self.dense.call_args.kwargs["exclude_tools"], ("search_documents",))
        self.assertEqual(self.full_text.call_args.kwargs["exclude_tools"], ("search_documents",))

    def test_unknown_or_inconsistent_collection_fails_before_query_embedding(self):
        self.get_index.side_effect = ValueError("Unknown or inconsistent tool embedding index.")
        with self.assertRaisesRegex(ValueError, "Unknown"):
            retrieve_tools(self.connection, self.embedder, "unknown", "Question")
        self.embedder.embed_query.assert_not_called()
        self.dense.assert_not_called()

    def test_model_and_embedding_profile_drift_fail_before_inference(self):
        for field in ("model_id", "revision", "dimensions", "device", "dtype", "max_tokens",
                      "adapter_version", "normalization", "document_prefix", "query_prefix"):
            index = deepcopy(self.index)
            index["settings"]["model"].pop(field)
            self.get_index.return_value = index
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "differ"):
                retrieve_tools(self.connection, self.embedder, "tools-index", "Question")
        self.get_index.return_value = {**self.index, "model_revision": "other"}
        with self.assertRaisesRegex(ValueError, "differ"):
            retrieve_tools(self.connection, self.embedder, "tools-index", "Question")
        self.embedder.embed_query.assert_not_called()

    def test_empty_lexical_results_keep_dense_order_and_empty_pools_return_no_candidates(self):
        self.full_text.return_value = []
        result = retrieve_tools(self.connection, self.embedder, "tools-index", "Question")
        self.assertEqual([row["tool_name"] for row in result], ["a", "b", "c"])
        self.dense.return_value = []
        self.assertEqual(retrieve_tools(self.connection, self.embedder, "tools-index", "Question"), [])

    def test_shared_fusion_uses_tool_identity_and_deterministic_ties_without_mutation(self):
        dense = [{"tool_name": "z", "distance": 0.1}]
        lexical = [{"tool_name": "a", "text_score": 0.9}]
        before = deepcopy((dense, lexical))
        result = reciprocal_rank_fusion(dense, lexical, id_field="tool_name")
        self.assertEqual([row["tool_name"] for row in result], ["a", "z"])
        self.assertAlmostEqual(result[0]["rrf_score"], 1 / 61)
        self.assertEqual((dense, lexical), before)


if __name__ == "__main__":
    unittest.main()
