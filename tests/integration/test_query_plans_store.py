"""Exercise migration, immutable imports and state isolation on temporary tables."""

from copy import deepcopy
from importlib import import_module
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import get_query_plan_state, save_query_plans_fixture
from rag_workflow_lab.tools.query_plan import make_explain_query
from scripts.import_query_plans import load_fixture


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class QueryPlanStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.connection = psycopg.connect(**load_database_settings().connect_kwargs())
        self.addCleanup(self.connection.close)
        self.migration = import_module("migrations.versions.0007_create_query_plan_states")
        with patch.object(self.migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
            self.migration.upgrade()
        self.fixture, self.digest = load_fixture(ROOT / "data/sandbox/query_plans_v1.json")
        save_query_plans_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        self.connection.read_only = True

    def test_exact_round_trip_changed_state_and_missing_plans(self):
        refs = json.loads((ROOT / "data/evaluation/dev/query_plan_questions_v1.json").read_text())
        self.assertEqual(self.digest, refs["fixture"]["sha256"])
        for case in refs["cases"]:
            expected = case.get("expected_plan_result")
            if expected is not None:
                with self.subTest(case=case["id"]):
                    tool = make_explain_query(self.connection, case["runtime_context"]["plan_state_id"])
                    self.assertEqual(tool(expected["query_id"]), expected)
        empty = make_explain_query(self.connection, "atlas-plans-v1-empty")
        self.assertEqual(empty("Q-ATLAS-CUSTOMER-LOOKUP")["status"], "not_found")
        self.assertEqual(get_query_plan_state(self.connection, "atlas-schema-v1-a")["fixture_sha256"], self.digest)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            make_explain_query(self.connection, "unknown")

    def test_identical_repeat_and_conflicting_batch_rollback(self):
        self.connection.read_only = False
        save_query_plans_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        changed = deepcopy(self.fixture)
        changed["states"][0]["plans"].pop()
        changed["states"].insert(0, {"state_id": "partial", "plans": []})
        with self.assertRaisesRegex(ValueError, "state differs"), self.connection.transaction():
            save_query_plans_fixture(self.connection, changed, self.digest)
        self.connection.rollback()
        self.assertEqual(self.connection.execute("SELECT count(*) FROM query_plan_states WHERE state_id='partial'").fetchone(), (0,))
        self.assertEqual(self.connection.execute("SELECT count(*) FROM query_plan_states").fetchone(), (3,))

    def test_downgrade_drops_only_the_temporary_table(self):
        self.connection.read_only = False
        with patch.object(self.migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("query_plan_states", "pg_temp.query_plan_states"))):
            self.migration.downgrade()
        self.assertEqual(self.connection.execute("SELECT to_regclass('pg_temp.query_plan_states')").fetchone(), (None,))
