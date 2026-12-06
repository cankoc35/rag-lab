"""Reject invalid statistics and unsupported table arguments before execution."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.tool_selection import validate_calls
from rag_workflow_lab.tools.table_statistics import TOOL_DEFINITION, make_get_table_statistics
from scripts.import_table_statistics import load_fixture


ROOT = Path(__file__).resolve().parents[2]


class TableStatisticsTests(unittest.TestCase):
    def test_rejects_invalid_metrics_times_duplicates_and_gold_fields(self):
        original, _ = load_fixture(ROOT / "data/sandbox/table_statistics_v1.json")
        defects = [("estimated_rows", value) for value in (-1, True, float("nan"), float("inf"))]
        defects += [("pages", -1), ("pages", 1.5), ("total_bytes", True), ("total_bytes", None),
                    ("recorded_at", "2026-12-05T00:00:00"), ("recorded_at", "not-a-timeZ"),
                    ("expected_answer", "gold")]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            for field, value in defects:
                with self.subTest(field=field, value=value):
                    fixture = deepcopy(original)
                    fixture["states"][0]["tables"][0][field] = value
                    path.write_text(json.dumps(fixture))
                    with self.assertRaises(ValueError):
                        load_fixture(path)
            fixture = deepcopy(original)
            fixture["states"][0]["tables"].append(fixture["states"][0]["tables"][0])
            path.write_text(json.dumps(fixture))
            with self.assertRaisesRegex(ValueError, "Duplicate table"):
                load_fixture(path)

    def test_requires_read_only_binding_and_a_qualified_table(self):
        connection = Mock(read_only=False)
        with self.assertRaisesRegex(ValueError, "read-only"):
            make_get_table_statistics(connection, "state")
        connection.read_only = True
        with patch("rag_workflow_lab.tools.table_statistics.get_table_statistics_state"), \
                patch("rag_workflow_lab.tools.table_statistics.get_table_statistics", return_value={"estimated_rows": None}) as read:
            tool = make_get_table_statistics(connection, "state")
            self.assertEqual(tool("atlas_app.orders"), {"estimated_rows": None})
            read.assert_called_once_with(connection, "state", "atlas_app.orders")
            for invalid in ("orders", "atlas_app.orders; DROP TABLE chunks", None):
                with self.assertRaisesRegex(ValueError, "schema-qualified"):
                    tool(invalid)

    def test_selection_grounds_tables_and_rejects_extra_or_guessed_arguments(self):
        candidates = [{"tool_name": "get_table_statistics", "input_schema": TOOL_DEFINITION["parameters"]}]
        call = {"name": "get_table_statistics", "call_id": "stats", "arguments": '{"table_name":"atlas_app.orders"}'}
        self.assertEqual(validate_calls([call], candidates, "Inspect atlas_app.orders.customer_id", [])[0]["name"], call["name"])
        for arguments in ({"table_name": "orders"}, {"table_name": "atlas_app.customers"},
                          {"table_name": "atlas_app.orders", "state_id": "guessed"}):
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                validate_calls([{**call, "arguments": json.dumps(arguments)}], candidates, "Inspect atlas_app.orders", [])
