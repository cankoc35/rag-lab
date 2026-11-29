"""Citation membership and trace results without model or database access."""

from copy import deepcopy
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.tracing import validate_citations_with_trace
from rag_workflow_lab.validation import CITATION_VERSION, validate_citations


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.sources = [{"label": "S1", "chunk_id": "first"}, {"label": "S2", "chunk_id": "second"}]

    def test_known_labels_are_valid_and_repetitions_keep_first_citation_order(self):
        result = validate_citations("First [S2]. Then [S1] and again [S2].", self.sources)
        self.assertEqual(result, {"version": CITATION_VERSION, "valid": True,
                                  "cited_labels": ["S2", "S1"], "unknown_labels": []})

    def test_unknown_labels_fail_without_changing_answer_or_sources(self):
        answer = "Correct name [S1]. Other claim [S8] [S8]."
        original = deepcopy(self.sources)
        result = validate_citations(answer, self.sources)
        self.assertFalse(result["valid"])
        self.assertEqual(result["unknown_labels"], ["S8"])
        self.assertEqual(result["cited_labels"], ["S1", "S8"])
        self.assertEqual(self.sources, original)
        self.assertEqual(answer, "Correct name [S1]. Other claim [S8] [S8].")

    def test_grouped_and_adjacent_citations_check_every_label(self):
        result = validate_citations("One [ S1,\nS8 ]; two [S2; S9][S1].", self.sources)
        self.assertEqual(result["cited_labels"], ["S1", "S8", "S2", "S9"])
        self.assertEqual(result["unknown_labels"], ["S8", "S9"])

    def test_labels_match_exact_case_and_spelling(self):
        result = validate_citations("Claims [s1] [S01] [S0] [S100000].", self.sources)
        self.assertEqual(result["unknown_labels"], ["s1", "S01", "S0", "S100000"])
        self.assertFalse(result["valid"])

    def test_no_citations_are_allowed_including_abstention_and_empty_input(self):
        for text in ("The supplied evidence is insufficient.", "Uncited claim.", ""):
            with self.subTest(text=text):
                result = validate_citations(text, [])
                self.assertTrue(result["valid"])
                self.assertEqual(result["cited_labels"], [])
        self.assertFalse(validate_citations("Invented source [S1].", [])["valid"])

    def test_plain_labels_arrays_and_other_reference_formats_are_outside_the_check(self):
        result = validate_citations('S8, ARRAY[1, 2], [E1], [section], ["S8"].', self.sources)
        self.assertTrue(result["valid"])
        self.assertEqual(result["cited_labels"], [])

    def test_membership_is_not_a_semantic_support_check(self):
        result = validate_citations("A deliberately unsupported assertion [S1].", self.sources)
        self.assertTrue(result["valid"])


class CitationTracingTests(unittest.TestCase):
    def test_validation_span_keeps_raw_answer_and_records_validity_without_usage(self):
        for label, valid in (("S1", True), ("S8", False)):
            with self.subTest(label=label), \
                    patch("rag_workflow_lab.tracing.start_span", return_value="citation-span") as start, \
                    patch("rag_workflow_lab.tracing.finish_span") as finish:
                writer = Mock()
                answer = f"Raw answer [{label}]."
                result = validate_citations_with_trace(writer, "trace", answer, [{"label": "S1"}])
                start.assert_called_once_with(writer, "trace", "validation", "answer_citations", {
                    "version": CITATION_VERSION, "answer": answer, "source_labels": ["S1"],
                })
                self.assertEqual(finish.call_args.kwargs["outputs"], result)
                self.assertEqual(result["valid"], valid)
                self.assertEqual(finish.call_args.kwargs["error"] is None, valid)
                self.assertNotIn("usage", finish.call_args.kwargs)
                self.assertNotIn("cost", finish.call_args.kwargs)

    def test_logging_failures_propagate_without_retry(self):
        for stage in ("start_span", "finish_span"):
            with self.subTest(stage=stage), patch("rag_workflow_lab.tracing.start_span") as start, \
                    patch("rag_workflow_lab.tracing.finish_span") as finish:
                operation = start if stage == "start_span" else finish
                operation.side_effect = RuntimeError("Writer unavailable")
                with self.assertRaises(RuntimeError):
                    validate_citations_with_trace(Mock(), "trace", "Answer [S1].", [{"label": "S1"}])
                operation.assert_called_once()


if __name__ == "__main__":
    unittest.main()
