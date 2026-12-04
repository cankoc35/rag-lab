"""Verify the index fixture pin and reject ambiguous index metadata."""

from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from rag_workflow_lab.tools.table_indexes import TOOL_DEFINITION, TOOL_VERSION
from scripts.import_table_indexes import load_fixture


ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "data/sandbox/table_indexes_v1.json"


class TableIndexesFixtureTests(unittest.TestCase):
    def test_frozen_fixture_and_catalog_contract_match_the_reference(self):
        fixture, digest = load_fixture(FIXTURE)
        refs = json.loads((ROOT / "data/evaluation/dev/table_indexes_questions_v1.json").read_text())
        catalog = json.loads((ROOT / "data/tools/catalog_v1_1.json").read_text())
        card = next(card for card in catalog["tools"] if card["name"] == TOOL_DEFINITION["name"])
        self.assertEqual(card["status"], "planned")
        self.assertEqual(card["input_schema"], TOOL_DEFINITION["parameters"])
        self.assertEqual(card["version"], refs["tool_version"])
        self.assertEqual(TOOL_VERSION, refs["tool_version"])
        self.assertEqual(digest, refs["fixture"]["sha256"])
        self.assertEqual(fixture["states"][0]["tables"][-1]["indexes"], [])

    def test_rejects_duplicate_records_and_malformed_index_fields(self):
        original, _ = load_fixture(FIXTURE)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            for field, value in (("valid", 1), ("unique", "yes"), ("predicate", " "),
                                 ("key_columns", []), ("key_columns", "customer_id"), ("expected_answer", "gold")):
                with self.subTest(field=field, value=value):
                    fixture = deepcopy(original)
                    fixture["states"][0]["tables"][0]["indexes"][0][field] = value
                    path.write_text(json.dumps(fixture))
                    with self.assertRaisesRegex(ValueError, "Invalid or duplicate index"):
                        load_fixture(path)
            fixture = deepcopy(original)
            indexes = fixture["states"][0]["tables"][0]["indexes"]
            indexes.append(indexes[0])
            path.write_text(json.dumps(fixture))
            with self.assertRaisesRegex(ValueError, "Invalid or duplicate index"):
                load_fixture(path)
