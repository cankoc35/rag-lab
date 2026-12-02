"""Tool diagnostic scope and raw-question boundaries without a DB or ML packages."""

from contextlib import redirect_stderr
from copy import deepcopy
import io
import json
import unittest
from unittest.mock import MagicMock, Mock, patch

from scripts.check_tool_retrieval import check_questions, validate_tool_scope
from rag_workflow_lab.embeddings import ADAPTER_VERSION, MODEL_ID, MODEL_REVISION, EmbeddingResult


class ToolDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.connection = MagicMock()
        self.cursor = self.connection.cursor.return_value.__enter__.return_value
        self.rows = [{"index_id": "tools-index", "tool_name": "tool", "status": "enabled",
                      "embedding": [0.6, 0.8] + [0.0] * 766}]
        self.metadata = {key: value for key, value in self.rows[0].items() if key != "embedding"}

    def test_exact_scope_accepts_float32_round_trip_without_loading_a_model(self):
        self.cursor.fetchall.return_value = [(self.metadata, json.dumps(self.rows[0]["embedding"]))]
        self.assertEqual(len(validate_tool_scope(self.connection, self.rows)), 64)

    def test_scope_rejects_missing_members_metadata_or_changed_vectors(self):
        changed = deepcopy(self.rows[0]["embedding"])
        changed[0] = 0.7
        cases = ([], [({**self.metadata, "status": "planned"}, json.dumps(self.rows[0]["embedding"]))],
                 [(self.metadata, json.dumps(changed))])
        for stored in cases:
            self.cursor.fetchall.return_value = stored
            with self.subTest(stored_rows=len(stored)), self.assertRaises(ValueError):
                validate_tool_scope(self.connection, self.rows)

    def test_only_question_text_reaches_retrieval_and_gold_is_scored_afterward(self):
        question = {"question_id": "T01", "question": "Raw question", "case_type": "single_tool",
                    "required_tools": ["tool"], "optional_tools": [], "missing_arguments": [], "rationale": "Gold only."}
        query = EmbeddingResult("query", MODEL_ID, MODEL_REVISION, ADAPTER_VERSION, "a" * 64,
                                6, (1.0,) + (0.0,) * 767)
        ranked = {"query": query, **{method: [{"tool_name": "tool"}]
                                    for method in ("dense", "full_text", "hybrid")}}
        embedder = Mock()
        with patch("scripts.check_tool_retrieval.rank_tools", return_value=ranked) as retrieve, redirect_stderr(io.StringIO()):
            result = check_questions(self.connection, embedder, self.rows, {"questions": [question]})
        retrieve.assert_called_once_with(self.connection, embedder, "tools-index", "Raw question", include_planned=False)
        self.assertEqual(result["summary"]["methods"]["hybrid"]["full_set_hits_at_3"], 1)


if __name__ == "__main__":
    unittest.main()
