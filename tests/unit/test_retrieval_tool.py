"""Document-tool scope, output parity and failures without DB or model access."""

from copy import deepcopy
import inspect
import json
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.llm import build_answer_input
from rag_workflow_lab.retrieval import retrieve_reranked
from rag_workflow_lab.tools.retrieval import TOOL_DEFINITION, make_search_documents


class DocumentToolTests(unittest.TestCase):
    def setUp(self):
        self.reader, self.embedder = Mock(), Mock()
        self.candidates = [{
            "chunk_id": f"chunk-{n}", "snapshot_id": "snapshot", "source_id": "policy",
            "title": "Policy", "url": "https://example.org", "token_count": 20,
            "text": f"Whole SQL block {n}:\nSELECT *\nFROM device_events;",
            "metadata": {"heading_path": ["Policy", "Examples"], "gold": "DO_NOT_EXPOSE"},
            "distance": None if n == 6 else .25, "text_score": .1, "dense_rank": n,
            "full_text_rank": n, "rrf_score": 2 / (60 + n), "extra": "DO_NOT_EXPOSE",
        } for n in range(1, 7)]
        self.hybrid = self.enterContext(patch("rag_workflow_lab.retrieval.retrieve_hybrid",
                                              return_value=self.candidates))
        # Reverse the order, with a tie; all scores are below the evidence gate.
        scores = {match["text"]: score for match, score in zip(self.candidates, [.1, .2, .3, .4, .4, .6])}
        self.scorer = Mock(side_effect=lambda query, passage: scores[passage.split("\n\n", 1)[1]])
        self.search = make_search_documents(self.reader, self.embedder, "bound-index", self.scorer)

    def test_definition_and_callable_expose_only_query(self):
        definition = json.loads(json.dumps(TOOL_DEFINITION))
        self.assertEqual(definition["name"], "search_documents")
        self.assertEqual(definition["parameters"]["required"], ["query"])
        self.assertEqual(list(definition["parameters"]["properties"]), ["query"])
        self.assertFalse(definition["parameters"]["additionalProperties"])
        self.assertTrue(definition["strict"])
        self.assertEqual(list(inspect.signature(self.search).parameters), ["query"])
        with self.assertRaises(TypeError):
            self.search(query="Question?", index_id="other-index")
        self.hybrid.assert_not_called()

    def test_same_order_scores_and_prompt_as_existing_retrieval_without_extra_metadata(self):
        original = deepcopy(self.candidates)
        expected = retrieve_reranked(self.reader, self.embedder, "bound-index", " Raw question? ", self.scorer)
        self.hybrid.reset_mock()
        self.scorer.reset_mock()
        actual = self.search(query=" Raw question? ")
        self.hybrid.assert_called_once_with(self.reader, self.embedder, "bound-index", " Raw question? ", limit=20)
        self.assertEqual(self.scorer.call_count, 6)
        self.assertEqual([m["chunk_id"] for m in actual], ["chunk-6", "chunk-4", "chunk-5", "chunk-3", "chunk-2"])
        for before, after in zip(expected, actual):
            for key in after:
                if key == "metadata":
                    self.assertEqual(after[key], {"heading_path": before[key]["heading_path"]})
                else:
                    self.assertEqual(after[key], before[key])
        self.assertEqual(build_answer_input("Question?", actual), build_answer_input("Question?", expected))
        self.assertIsNone(actual[0]["distance"])
        self.assertNotIn("DO_NOT_EXPOSE", json.dumps(actual, allow_nan=False))
        self.assertEqual(self.candidates, original)
        actual[0]["metadata"]["heading_path"].append("Local change")
        self.assertEqual(self.candidates, original)
        self.reader.close.assert_not_called()
        self.embedder.embed_query.assert_not_called()  # Hybrid retrieval is stubbed.

    def test_invalid_queries_fail_before_retrieval(self):
        for query in (None, 42, {}, "", " \n\t"):
            with self.subTest(query=query), self.assertRaisesRegex(ValueError, "nonempty string"):
                self.search(query=query)
        self.hybrid.assert_not_called()
        self.scorer.assert_not_called()

    def test_no_candidates_returns_empty_without_reranking(self):
        self.hybrid.return_value = []
        self.assertEqual(self.search("Question?"), [])
        self.hybrid.assert_called_once()
        self.scorer.assert_not_called()

    def test_retrieval_and_scorer_errors_propagate_without_retry_or_resource_changes(self):
        self.hybrid.side_effect = RuntimeError("DB unavailable")
        with self.assertRaisesRegex(RuntimeError, "DB unavailable"):
            self.search("Question?")
        self.hybrid.assert_called_once()
        self.hybrid.side_effect = None
        self.scorer.side_effect = RuntimeError("Scorer unavailable")
        with self.assertRaisesRegex(RuntimeError, "Scorer unavailable"):
            self.search("Question?")
        self.scorer.assert_called_once()
        self.reader.commit.assert_not_called()
        self.reader.close.assert_not_called()

    def test_invalid_trace_setup_fails_before_work(self):
        writer = Mock(autocommit=False)
        for options in ({"writer": self.reader}, {"writer": writer}, {"writer": Mock(autocommit=True)}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                make_search_documents(self.reader, self.embedder, "index", self.scorer, **options)
        self.hybrid.assert_not_called()


if __name__ == "__main__":
    unittest.main()
