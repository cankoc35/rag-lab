"""Required-tool discovery scores, distinct from selection and argument correctness."""

import unittest

from rag_workflow_lab.evaluation.tool_questions import measure_tool_retrieval, summarize_tool_retrieval


class ToolRetrievalMetricTests(unittest.TestCase):
    def test_optional_or_extra_candidates_do_not_penalize_required_tool_recall(self):
        score = measure_tool_retrieval({"required_tools": ["a", "b"], "optional_tools": ["c"]},
                                       ["c", "b", "a"], {"a", "b", "c"})
        self.assertEqual(score["recall_at_3"], 1)
        self.assertTrue(score["full_set_at_3"])

    def test_required_tool_in_fourth_place_does_not_count_at_three(self):
        score = measure_tool_retrieval({"required_tools": ["a", "b", "c"]}, ["a", "b", "x", "c"],
                                       {"a", "b", "c", "x"})
        self.assertAlmostEqual(score["recall_at_3"], 2 / 3)
        self.assertFalse(score["full_set_at_3"])
        self.assertEqual(score["missing_at_3"], ["c"])
        self.assertEqual(score["required_tool_ranks"]["c"], 4)

    def test_no_tool_question_keeps_returned_candidates_ungraded(self):
        score = measure_tool_retrieval({"required_tools": []}, ["a"], {"a"})
        self.assertIsNone(score["recall_at_3"])
        self.assertIsNone(score["full_set_at_3"])

    def test_unavailable_required_tool_is_separate_from_retrieval_failure(self):
        score = measure_tool_retrieval({"required_tools": ["enabled", "planned"]}, ["enabled"], {"enabled"})
        self.assertEqual(score["unavailable_required_tools"], ["planned"])
        self.assertIsNone(score["recall_at_3"])

    def test_summary_is_macro_averaged_and_excludes_no_tool_and_unavailable_references(self):
        records = []
        for case, required, names, available in (
            ("single_tool", ["a"], ["a"], {"a"}),
            ("multi_tool", ["a", "b", "c"], ["a", "b", "x", "c"], {"a", "b", "c", "x"}),
            ("out_of_scope", [], ["a"], {"a"}),
            ("single_tool", ["unavailable"], ["a"], {"a"}),
        ):
            score = measure_tool_retrieval({"required_tools": required}, names, available)
            records.append({"case_type": case, "required_tools": required,
                            "metrics": {method: score for method in ("dense", "full_text", "hybrid")}})
        summary = summarize_tool_retrieval(records)
        self.assertEqual(summary["no_tool_questions"], 1)
        self.assertEqual(summary["unavailable_reference_questions"], 1)
        method = summary["methods"]["hybrid"]
        self.assertEqual(method["scored_questions"], 2)
        self.assertAlmostEqual(method["mean_required_tool_recall_at_3"], 5 / 6)
        self.assertEqual(method["full_set_hits_at_3"], 1)
        self.assertEqual(method["full_set_coverage_at_3"], 0.5)
        self.assertIsNone(summary["by_case_type"]["out_of_scope"]["hybrid"]["full_set_coverage_at_3"])


if __name__ == "__main__":
    unittest.main()
