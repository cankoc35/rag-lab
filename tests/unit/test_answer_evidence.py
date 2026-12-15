"""Check quote attribution against the exact answer sources."""

import unittest

from rag_workflow_lab.workflows.answer_evidence import check_requirements


class EvidenceChecklistTests(unittest.TestCase):
    def setUp(self):
        self.sources = [
            {"label": "S1", "text": "The lag limit is\n5 seconds."},
            {"label": "S2", "text": '{"replay_lag_seconds": 12}'},
        ]
        self.limit = {"fact": "Lag limit", "source_label": "S1", "quote": "The lag limit is 5 seconds."}
        self.observed = {"fact": "Recorded lag", "source_label": "S2", "quote": '"replay_lag_seconds": 12'}

    def test_verifies_document_and_tool_quotes(self):
        result = check_requirements({"requirements": [self.limit, self.observed], "missing_evidence_type": None},
                                    self.sources)
        self.assertEqual(result["evidence_status"], "sufficient")
        self.assertTrue(all(item["verified"] for item in result["requirements"]))

    def test_one_missing_quote_blocks_a_sufficient_result(self):
        for changed in (
            {"source_label": None, "quote": None},
            {"source_label": "S9"},
            {"source_label": "S1"},
            {"quote": '"replay_lag_seconds": 15'},
            {"quote": " "},
        ):
            with self.subTest(changed=changed):
                result = check_requirements(
                    {"requirements": [self.limit, {**self.observed, **changed}], "missing_evidence_type": None},
                    self.sources,
                )
                self.assertEqual(result["evidence_status"], "insufficient_evidence")
                self.assertEqual(result["missing_evidence_type"], "unknown")
                self.assertEqual([item["verified"] for item in result["requirements"]], [True, False])

    def test_empty_checklist_does_not_count_as_sufficient(self):
        result = check_requirements({"requirements": [], "missing_evidence_type": None}, self.sources)
        self.assertEqual(result["evidence_status"], "insufficient_evidence")
