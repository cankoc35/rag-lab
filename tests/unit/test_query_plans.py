"""Validate frozen plans and keep model arguments within the query allowlist."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.tool_selection import validate_calls, validate_tool_arguments
from rag_workflow_lab.tools.query_plan import QUERY_IDS, TOOL_DEFINITION, make_explain_query
from scripts.import_query_plans import load_fixture


ROOT = Path(__file__).resolve().parents[2]


class QueryPlanTests(unittest.TestCase):
    def test_references_pin_fixture_indexes_and_documents(self):
        refs = json.loads((ROOT / "data/evaluation/dev/query_plan_questions_v1.json").read_text())
        fixture, digest = load_fixture(ROOT / refs["fixture"]["path"])
        self.assertEqual(digest, refs["fixture"]["sha256"])
        self.assertEqual(fixture["plan_origin"], "authored")
        from hashlib import sha256

        for name in ("index_fixture", "document_source"):
            self.assertEqual(sha256((ROOT / refs[name]["path"]).read_bytes()).hexdigest(), refs[name]["sha256"])
        self.assertEqual({row["query_id"] for row in fixture["states"][0]["plans"]}, set(QUERY_IDS))
        for case in refs["cases"]:
            if case.get("document_quote"):
                self.assertIn(case["document_quote"], (ROOT / refs["document_source"]["path"]).read_text())

    def test_rejects_duplicate_plans_bad_estimates_and_actual_runtime_fields(self):
        original, _ = load_fixture(ROOT / "data/sandbox/query_plans_v1.json")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            for defect in ("duplicate", "query_id", "parameters", "time", "runtime", "negative", "nan", "children", "header"):
                with self.subTest(defect=defect):
                    fixture = deepcopy(original)
                    plans = fixture["states"][0]["plans"]
                    row = plans[0]
                    if defect == "duplicate":
                        plans.append(deepcopy(row))
                    elif defect == "query_id":
                        row["query_id"] = "SELECT * FROM orders"
                    elif defect == "parameters":
                        row["parameters"]["$3"] = 42
                    elif defect == "time":
                        row["recorded_at"] = "2026-12-05T00:00:00"
                    elif defect == "runtime":
                        row["plan"][0]["Plan"]["Actual Total Time"] = 5.0
                    elif defect in ("negative", "nan"):
                        row["plan"][0]["Plan"]["Total Cost"] = -1 if defect == "negative" else float("nan")
                    elif defect == "children":
                        plans[1]["plan"][0]["Plan"]["Plans"] = [None]
                    else:
                        fixture["expected_answer"] = "gold"
                    path.write_text(json.dumps(fixture))
                    with self.assertRaises(ValueError):
                        load_fixture(path)

    def test_tool_rejects_sql_unknown_ids_and_extra_arguments(self):
        with patch("rag_workflow_lab.tools.query_plan.get_query_plan_state"), \
                patch("rag_workflow_lab.tools.query_plan.get_query_plan") as lookup:
            explain = make_explain_query(Mock(read_only=True), "state")
            for value in (None, "SELECT 1", "Q-ATLAS-UNKNOWN", "Q-ATLAS-UNBILLED\n"):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    explain(value)
            with self.assertRaises(TypeError):
                explain(QUERY_IDS[0], state_id="another-state")
            with self.assertRaisesRegex(ValueError, "read-only"):
                make_explain_query(Mock(read_only=False), "state")
            lookup.assert_not_called()

    def test_enhanced_accepts_allowlisted_query_id_without_literal_grounding(self):
        candidate = {"tool_name": "explain_query", "input_schema": TOOL_DEFINITION["parameters"]}
        call = {"name": "explain_query", "call_id": "plan", "arguments": json.dumps({"query_id": QUERY_IDS[0]})}
        accepted, rejected = validate_calls([call], [candidate])
        self.assertEqual(accepted[0]["arguments"], {"query_id": QUERY_IDS[0]})
        self.assertEqual(rejected, [])
        call["arguments"] = '{"query_id":"UNKNOWN"}'
        self.assertEqual(validate_calls([call], [candidate])[0], [])

    def test_agentic_still_requires_literal_grounding(self):
        raw = json.dumps({"query_id": QUERY_IDS[0]})
        for question in ("Show the reporting plan.", QUERY_IDS[0] + "-OTHER"):
            with self.subTest(question=question), self.assertRaises(ValueError):
                validate_tool_arguments("explain_query", raw, TOOL_DEFINITION["parameters"], question)
