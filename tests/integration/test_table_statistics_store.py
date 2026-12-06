"""Exercise statistics lookup and immutable imports on temporary PostgreSQL tables."""

from copy import deepcopy
from importlib import import_module
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import get_table_statistics_state, save_table_statistics_fixture
from rag_workflow_lab.tools.table_statistics import make_get_table_statistics
from scripts.import_table_statistics import load_fixture


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class TableStatisticsStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.connection = psycopg.connect(**load_database_settings().connect_kwargs())
        self.addCleanup(self.connection.close)
        self.migration = import_module("migrations.versions.0009_create_table_statistics_states")
        with patch.object(self.migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
            self.migration.upgrade()
        self.fixture, self.digest = load_fixture(ROOT / "data/sandbox/table_statistics_v1.json")
        save_table_statistics_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        self.connection.read_only = True

    def test_exact_results_unknown_zero_missing_and_changed_states(self):
        refs = json.loads((ROOT / "data/evaluation/dev/table_statistics_questions_v1.json").read_text())
        self.assertEqual(self.digest, refs["fixture"]["sha256"])
        for case in refs["cases"]:
            if case["expected_tool_calls"]:
                with self.subTest(case=case["id"]):
                    tool = make_get_table_statistics(self.connection, case["runtime_context"]["statistics_state_id"])
                    call = next(call for call in case["expected_tool_calls"] if call["name"] == "get_table_statistics")
                    self.assertEqual(tool(**call["arguments"]), case["expected_result"])
        self.assertEqual(get_table_statistics_state(self.connection, "atlas-schema-v1-a")["fixture_sha256"], self.digest)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            make_get_table_statistics(self.connection, "unknown")

    def test_identical_reimport_and_conflicting_batch_rollback(self):
        self.connection.read_only = False
        save_table_statistics_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        changed = deepcopy(self.fixture)
        changed["states"][0]["tables"][0]["estimated_rows"] += 1
        changed["states"].insert(0, {"state_id": "partial", "tables": []})
        with self.assertRaisesRegex(ValueError, "state differs"), self.connection.transaction():
            save_table_statistics_fixture(self.connection, changed, self.digest)
        self.connection.rollback()
        self.assertEqual(self.connection.execute("SELECT count(*) FROM table_statistics_states WHERE state_id='partial'").fetchone(), (0,))
        self.assertEqual(self.connection.execute("SELECT count(*) FROM table_statistics_states").fetchone(), (3,))

    def test_downgrade_drops_only_the_temporary_table(self):
        self.connection.read_only = False
        with patch.object(self.migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("table_statistics_states", "pg_temp.table_statistics_states"))):
            self.migration.downgrade()
        self.assertEqual(self.connection.execute("SELECT to_regclass('pg_temp.table_statistics_states')").fetchone(), (None,))
