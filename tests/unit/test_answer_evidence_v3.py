"""Regression checks for the observed false fallbacks and contradictory calculations."""

import json
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.workflows import answer_evidence_v3 as evidence


def reference(label, quote, path=None):
    return {"source_label": label, "quote": quote, "path": path}


def claim(text, refs, status="supported", calculation=None):
    return {"claim": text, "status": status, "references": refs, "calculation": calculation}


def response(*requirements, missing=None):
    return {"status": "completed", "answer": json.dumps({"requirements": list(requirements),
                                                           "missing_evidence_type": missing})}


class ReviewedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.question = "The restore takes 110 minutes plus 25 minutes. Does it meet the target?"
        self.sources = [{"label": "S1", "text": "The RTO is 120 minutes."},
                        {"label": "S2", "kind": "tool", "text": json.dumps({"result": {
                            "indexes": [{"name": "idx_example", "valid": False}],
                        }})}]
        self.prompt = json.dumps({"question": self.question, "sources": self.sources})

    def test_question_premises_and_source_limit_compute_correct_verdict(self):
        calculation = {"operation": "sum", "values": ["110", "25"], "unit": "minutes",
                       "limit": "120", "comparison": "at_most"}
        result = evidence.check_answer(response(claim("Restore duration", [
            reference("Q", "110 minutes plus 25 minutes"), reference("S1", "120 minutes"),
        ], "derived", calculation)), self.prompt)
        self.assertEqual(result["evidence_status"], "sufficient")
        self.assertEqual(result["answer"], "Restore duration: 110 + 25 = 135 minutes. Fails the maximum of 120 minutes by 15 minutes. [S1]")
        self.assertNotIn("[Q]", result["answer"])

    def test_wrong_operand_is_a_repair_issue_not_an_unsupported_answer(self):
        calculation = {"operation": "sum", "values": ["110", "15"], "unit": "minutes",
                       "limit": "120", "comparison": "at_most"}
        result = evidence.check_answer(response(claim("Restore duration", [
            reference("Q", "110 minutes plus 25 minutes"), reference("S1", "120 minutes"),
        ], "derived", calculation)), self.prompt)
        self.assertEqual(result["evidence_status"], evidence.REPAIR_REQUIRED)
        self.assertNotIn("125 minutes", result["answer"])

    def test_contradictory_calculation_label_requires_repair(self):
        calculation = {"operation": "sum", "values": ["110", "25"], "unit": "minutes",
                       "limit": "120", "comparison": "at_most"}
        result = evidence.check_answer(response(claim("Restore target passes", [
            reference("Q", "110 minutes plus 25 minutes"), reference("S1", "120 minutes"),
        ], "derived", calculation)), self.prompt)
        self.assertEqual(result["evidence_status"], evidence.REPAIR_REQUIRED)

    def test_json_field_and_multiple_quotes_replace_ellipsis(self):
        verified = evidence.check_answer(response(claim("The index is invalid.", [
            reference("S2", "idx_example", "/result/indexes/0/name"),
            reference("S2", "false", "/result/indexes/0/valid"),
        ])), self.prompt)
        self.assertEqual(verified["evidence_status"], "sufficient")
        self.assertEqual(verified["answer"], "The index is invalid. [S2]")
        invalid = evidence.check_answer(response(claim("The index is invalid.", [
            reference("S2", '"name": "idx_example" ... "valid": false'),
        ])), self.prompt)
        self.assertEqual(invalid["evidence_status"], evidence.REPAIR_REQUIRED)
        self.assertIsNone(invalid["missing_evidence_type"])

    def test_supported_abstention_is_distinct_from_obtainable_missing_evidence(self):
        known_absence = claim("The record contains no measured speedup.", [
            reference("S2", "false", "/result/indexes/0/valid"),
        ], "unavailable")
        result = evidence.check_answer(response(known_absence), self.prompt)
        self.assertTrue(result["supported_abstention"])
        self.assertEqual(result["evidence_status"], "sufficient")
        missing = evidence.check_answer(response(claim("The observed lag is missing.", [], "missing"),
                                                 missing="sandbox"), self.prompt)
        self.assertEqual(missing["evidence_status"], evidence.INSUFFICIENT)
        self.assertEqual(missing["missing_evidence_type"], "sandbox")

    def test_equivalent_numeric_tool_field_and_redundant_missing_type(self):
        prompt = json.dumps({"question": "What is the recorded lag?", "sources": [
            {"label": "S1", "kind": "tool", "text": '{"result":{"lag":12.0}}'},
        ]})
        result = evidence.check_answer(response(claim("The recorded lag is 12.", [
            reference("S1", "12", "/result/lag"),
        ]), missing="sandbox"), prompt)
        self.assertEqual(result["evidence_status"], "sufficient")
        self.assertIsNone(result["missing_evidence_type"])

    def test_tool_field_accepts_matching_property_and_rejects_wrong_value_or_key(self):
        path = "/result/indexes/0/valid"
        for quote, expected in [('"valid": false', True), ('"valid": true', False),
                                ('"unique": false', False), ('"valid": 0', False)]:
            with self.subTest(quote=quote):
                result = evidence.check_answer(response(claim("The index is invalid.", [
                    reference("S2", quote, path),
                ])), self.prompt)
                self.assertEqual(result["evidence_status"] == "sufficient", expected)
        # A literal value can itself resemble a JSON property.
        tool = {"label": "S3", "kind": "tool", "text": json.dumps({"result": {"label": '"label": "value"'}})}
        self.assertTrue(evidence.verify_reference(reference("S3", '"label": "value"', "/result/label"),
                                                  self.question, {"S3": tool}))

    def test_document_search_tool_quotes_match_decoded_chunks(self):
        tool = {"label": "S1", "kind": "tool", "tool_name": "search_documents", "text": json.dumps({
            "result": [{"text": "Time spent executing BEFORE triggers\nis included in Execution Time."},
                       {"text": "Planning time is excluded."}],
        })}
        prompt = json.dumps({"question": "What is included in Execution Time?", "sources": [tool]})
        good = response(claim("BEFORE triggers are included.", [
            reference("S1", "time spent executing BEFORE triggers is included in Execution Time."),
        ]))
        self.assertEqual(evidence.check_answer(good, prompt)["evidence_status"], "sufficient")
        bad = response(claim("A combined quote.", [
            reference("S1", "Execution Time. Planning time is excluded."),
        ]))
        self.assertEqual(evidence.check_answer(bad, prompt)["evidence_status"], evidence.REPAIR_REQUIRED)

    def test_wrong_text_source_is_corrected_only_for_unique_match(self):
        candidate = response(claim("The RTO is 120 minutes.", [reference("S2", "120 minutes")]))
        verified = evidence.check_answer(candidate, self.prompt)
        self.assertEqual(verified["answer"], "The RTO is 120 minutes. [S1]")
        self.assertEqual(verified["requirements"][0]["references"][0]["source_label"], "S1")
        ambiguous = json.dumps({"question": self.question, "sources": [*self.sources,
                                                                       {"label": "S3", "text": "120 minutes."}]})
        self.assertEqual(evidence.check_answer(candidate, ambiguous)["evidence_status"], evidence.REPAIR_REQUIRED)

    def test_elapsed_time_uses_completion_and_converts_hours_to_minutes(self):
        prompt = json.dumps({"question": "Maintenance starts at 2026-12-06 02:00 UTC.", "sources": [
            {"label": "S1", "text": "The limit is 24 hours."},
            {"label": "S2", "kind": "tool", "text": json.dumps({"result": {"completed_at": "2026-11-30T01:37:00Z"}})},
        ]})
        item = claim("Backup age", [reference("Q", "2026-12-06 02:00 UTC"), reference("S1", "24 hours"),
                                    reference("S2", "2026-11-30T01:37:00Z", "/result/completed_at")], "derived", {
            "operation": "elapsed_minutes", "values": ["2026-11-30T01:37:00Z", "2026-12-06T02:00:00Z"],
            "unit": "minutes", "limit": "1440", "comparison": "at_most",
        })
        result = evidence.check_answer(response(item), prompt)
        self.assertEqual(result["evidence_status"], "sufficient")
        self.assertIn("6 days, 23 minutes", result["answer"])
        self.assertIn("2026-11-30T01:37:00Z", result["answer"])
        self.assertIn("Fails the maximum of 1 day", result["answer"])

    def test_review_repairs_a_quote_instead_of_triggering_fallback(self):
        bad = response(claim("The index is invalid.", [reference("S2", "idx_example ... false")]))
        good = response(claim("The index is invalid.", [reference("S2", "false", "/result/indexes/0/valid")]))
        with patch.object(evidence, "generate_with_trace", side_effect=[bad, good]) as generate:
            result = evidence.generate_reviewed_answer(Mock(), GeneratorSettings("fixture"),
                                                       prompt=self.prompt, instructions="Answer.")
        self.assertEqual(result["evidence_status"], "sufficient")
        self.assertEqual([call.args[2] for call in generate.call_args_list], ["answer", "answer_review"])
        self.assertEqual(generate.call_args_list[0].args[4].max_output_tokens, 2000)

    def test_review_failure_preserves_the_verified_initial_answer(self):
        good = response(claim("The RTO is 120 minutes.", [reference("S1", "120 minutes")]))
        with patch.object(evidence, "generate_with_trace", side_effect=[good, None]):
            result = evidence.generate_reviewed_answer(Mock(), GeneratorSettings("fixture"),
                                                       prompt=self.prompt, instructions="Answer.")
        self.assertEqual(result["answer"], "The RTO is 120 minutes. [S1]")

    def test_incomplete_initial_json_is_repaired_from_original_evidence(self):
        incomplete = {"status": "incomplete", "answer": '{"requirements": ['}
        good = response(claim("The RTO is 120 minutes.", [reference("S1", "120 minutes")]))
        with patch.object(evidence, "generate_with_trace", side_effect=[incomplete, good]):
            result = evidence.generate_reviewed_answer(Mock(), GeneratorSettings("fixture"),
                                                       prompt=self.prompt, instructions="Answer.")
        self.assertEqual(result["evidence_status"], "sufficient")
        self.assertEqual(result["answer"], "The RTO is 120 minutes. [S1]")
