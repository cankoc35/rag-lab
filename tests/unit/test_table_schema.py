"""Offline checks for the schema fixture and tool argument boundary."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.tool_selection import validate_calls
from rag_workflow_lab.tools.table_schema import TOOL_DEFINITION, TOOL_VERSION, make_inspect_table_schema
from scripts.import_table_schema import load_fixture


ROOT = Path(__file__).resolve().parents[2]


class TableSchemaTests(unittest.TestCase):
    def test_catalog_and_reference_pin_match_the_implementation(self):
        catalog = json.loads((ROOT / "data/tools/catalog_v1.json").read_text())
        card = next(tool for tool in catalog["tools"] if tool["name"] == "inspect_table_schema")
        cases = json.loads((ROOT / "data/evaluation/dev/table_schema_questions_v1.json").read_text())
        fixture, digest = load_fixture(ROOT / cases["fixture"]["path"])

        self.assertEqual(card["status"], "planned")
        self.assertEqual(card["input_schema"], TOOL_DEFINITION["parameters"])
        self.assertEqual(TOOL_VERSION, card["version"])
        self.assertEqual(TOOL_VERSION, cases["tool_version"])
        self.assertEqual(digest, cases["fixture"]["sha256"])
        self.assertEqual(fixture["fixture_version"], cases["fixture"]["fixture_version"])

    def test_fixture_rejects_duplicate_records_and_answer_fields(self):
        original, _ = load_fixture(ROOT / "data/sandbox/table_schema_v1.json")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            for defect in ("state", "table", "column", "constraint", "gold"):
                with self.subTest(defect=defect):
                    fixture = deepcopy(original)
                    state = fixture["states"][0]
                    table = state["tables"][0]
                    if defect == "gold":
                        table["columns"][0]["expected_answer"] = "Evaluation only"
                    else:
                        records = {"state": fixture["states"], "table": state["tables"],
                                   "column": table["columns"], "constraint": table["constraints"]}[defect]
                        records.append(deepcopy(records[0]))
                    path.write_text(json.dumps(fixture))
                    with self.assertRaises(ValueError):
                        load_fixture(path)

    def test_tool_rejects_malformed_arguments_before_the_lookup(self):
        with patch("rag_workflow_lab.tools.table_schema.get_table_schema_state"), \
                patch("rag_workflow_lab.tools.table_schema.get_table_schema") as lookup:
            inspect_table_schema = make_inspect_table_schema(Mock(read_only=True), "state-a")
            for table_name in (None, "orders", "Atlas_app.orders", "atlas_app.orders.created_at", "atlas_app.orders\n"):
                with self.subTest(table_name=table_name), self.assertRaises(ValueError):
                    inspect_table_schema(table_name)
            with self.assertRaises(TypeError):
                inspect_table_schema(table_name="atlas_app.orders", state_id="another-state")
            with self.assertRaisesRegex(ValueError, "read-only"):
                make_inspect_table_schema(Mock(read_only=False), "state-a")
            lookup.assert_not_called()

    def test_selector_rejects_a_grounded_but_unqualified_table_name(self):
        name = TOOL_DEFINITION["name"]
        call = {"name": name, "call_id": "schema-call", "arguments": '{"table_name":"orders"}'}
        candidate = {"tool_name": name, "input_schema": TOOL_DEFINITION["parameters"]}
        with self.assertRaisesRegex(ValueError, "invalid or unsupported"):
            validate_calls([call], [candidate], "What columns are on orders?", [])

    def test_selector_resolves_the_table_from_a_qualified_column(self):
        name = TOOL_DEFINITION["name"]
        call = {"name": name, "call_id": "schema-call", "arguments": '{"table_name":"atlas_app.orders"}'}
        candidate = {"tool_name": name, "input_schema": TOOL_DEFINITION["parameters"]}
        validated = validate_calls([call], [candidate], "What type is atlas_app.orders.created_at?", [])
        self.assertEqual(validated[0]["arguments"], {"table_name": "atlas_app.orders"})
        with self.assertRaisesRegex(ValueError, "invalid or unsupported"):
            validate_calls([call], [candidate], "What type is atlas_app.orders_archive.created_at?", [])
