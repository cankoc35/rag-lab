"""Check frozen statistics, state-sensitive gold and supporting evidence offline."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import unittest

from rag_workflow_lab.tools.table_schema import is_table_name


ROOT = Path(__file__).resolve().parents[2]
METRICS = {"estimated_rows", "pages", "total_bytes", "recorded_at"}


class TableStatisticsFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.refs = json.loads((ROOT / "data/evaluation/dev/table_statistics_questions_v1.json").read_text())
        cls.fixture = json.loads((ROOT / cls.refs["fixture"]["path"]).read_text())
        cls.states = {state["state_id"]: {row["table_name"]: row for row in state["tables"]}
                      for state in cls.fixture["states"]}

    def test_pins_and_planned_catalog_contract(self):
        for name in ("fixture", "index_fixture", "plan_fixture", "document_source", "catalog"):
            ref = self.refs[name]
            self.assertEqual(sha256((ROOT / ref["path"]).read_bytes()).hexdigest(), ref["sha256"])
        catalog = json.loads((ROOT / self.refs["catalog"]["path"]).read_text())
        tool = next(tool for tool in catalog["tools"] if tool["name"] == "get_table_statistics")
        self.assertEqual(tool["status"], "planned")
        self.assertEqual(tool["version"], self.refs["tool_version"])
        self.assertEqual(tool["input_schema"]["required"], ["table_name"])
        self.assertEqual(set(tool["output_fields"]), METRICS | {"state_id", "table_name", "status"})
        self.assertEqual((self.refs["split"], self.refs["language"], self.refs["status"]), ("dev", "en", "prepared"))
        self.assertEqual(self.fixture["data_classification"], "synthetic")
        self.assertEqual(self.fixture["document_state"], self.refs["document_state"])

    def test_records_preserve_numbers_nulls_and_capture_times(self):
        self.assertEqual(len(self.states), len(self.fixture["states"]))
        self.assertEqual(sum(len(tables) for tables in self.states.values()), 6)
        for state in self.fixture["states"]:
            self.assertEqual(len(self.states[state["state_id"]]), len(state["tables"]))
            for row in state["tables"]:
                self.assertEqual(set(row), METRICS | {"table_name"})
                self.assertTrue(is_table_name(row["table_name"]))
                estimate = row["estimated_rows"]
                if estimate is not None:
                    self.assertIn(type(estimate), (int, float))
                    self.assertTrue(math.isfinite(estimate) and estimate >= 0)
                for name in ("pages", "total_bytes"):
                    self.assertIs(type(row[name]), int)
                    self.assertGreaterEqual(row[name], 0)
                captured = datetime.fromisoformat(row["recorded_at"])
                self.assertEqual(captured.tzinfo, timezone.utc)

    def test_expected_results_use_only_the_selected_state(self):
        self.assertEqual([case["id"] for case in self.refs["cases"]], [f"ST{i:02}" for i in range(1, 11)])
        for case in self.refs["cases"]:
            with self.subTest(case=case["id"]):
                calls = case["expected_tool_calls"]
                if not calls:
                    self.assertEqual(case["case_type"], "missing_input")
                    self.assertNotIn("expected_result", case)
                    continue
                self.assertEqual(len({call["name"] for call in calls}), len(calls))
                self.assertLessEqual(len(calls), 3)
                call = next(call for call in calls if call["name"] == "get_table_statistics")
                self.assertEqual(set(call["arguments"]), {"table_name"})
                table = call["arguments"]["table_name"]
                self.assertIn(table, case["question"])
                state = case["runtime_context"]["statistics_state_id"]
                row = self.states[state].get(table)
                expected = {"state_id": state, "table_name": table, "status": "available" if row else "not_found"}
                expected.update({name: row[name] if row else None for name in METRICS})
                self.assertEqual(case["expected_result"], expected)
        cases = {case["id"]: case for case in self.refs["cases"]}
        self.assertEqual(cases["ST01"]["question"], cases["ST05"]["question"])
        self.assertNotEqual(cases["ST01"]["expected_result"], cases["ST05"]["expected_result"])
        self.assertIsNone(cases["ST02"]["expected_result"]["estimated_rows"])
        self.assertEqual(cases["ST03"]["expected_result"]["estimated_rows"], 0)
        self.assertEqual(cases["ST04"]["expected_result"]["status"], "not_found")

    def test_document_and_multi_tool_references_match_their_sources(self):
        cases = {case["id"]: case for case in self.refs["cases"]}
        inventory = (ROOT / self.refs["document_source"]["path"]).read_text()
        for quote in cases["ST08"]["document_quotes"]:
            self.assertIn(quote, inventory)
        for case_id, source, key, state_key, tool_name in (
            ("ST09", "plan_fixture", "plans", "plan_state_id", "explain_query"),
            ("ST10", "index_fixture", "tables", "table_index_state_id", "list_table_indexes"),
        ):
            case = cases[case_id]
            self.assertEqual(case["runtime_context"][state_key], case["runtime_context"]["statistics_state_id"])
            fixture = json.loads((ROOT / self.refs[source]["path"]).read_text())
            state = next(state for state in fixture["states"] if state["state_id"] == case["runtime_context"][state_key])
            call = next(call for call in case["expected_tool_calls"] if call["name"] == tool_name)
            row = next(row for row in state[key] if all(row[name] == value for name, value in call["arguments"].items()))
            if key == "plans":
                plan = row["plan"][0]["Plan"]
                self.assertEqual(case["expected_plan_evidence"], {"node_type": plan["Node Type"], "plan_rows": plan["Plan Rows"]})
                self.assertLess(plan["Plan Rows"], case["expected_result"]["estimated_rows"])
            else:
                self.assertEqual(case["expected_index_names"], [index["name"] for index in row["indexes"]])
