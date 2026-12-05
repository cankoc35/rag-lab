"""Verify backup state storage on session-local PostgreSQL tables."""

from copy import deepcopy
from importlib import import_module
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import get_backup_run_state, save_backup_runs_fixture
from rag_workflow_lab.tools.backup_run import make_get_backup_run
from scripts.import_backup_runs import load_fixture


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class BackupRunStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.connection = psycopg.connect(**load_database_settings().connect_kwargs())
        self.addCleanup(self.connection.close)
        self.migration = import_module("migrations.versions.0008_create_backup_run_states")
        with patch.object(self.migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
            self.migration.upgrade()
        self.fixture, self.digest = load_fixture(ROOT / "data/sandbox/backup_runs_v1.json")
        save_backup_runs_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        self.connection.read_only = True

    def test_exact_results_dates_changed_states_and_missing_records(self):
        refs = json.loads((ROOT / "data/evaluation/dev/backup_run_questions_v1.json").read_text())
        self.assertEqual(self.digest, refs["fixture"]["sha256"])
        for case in refs["cases"]:
            if case["expected_tool_calls"]:
                with self.subTest(case=case["id"]):
                    tool = make_get_backup_run(self.connection, case["runtime_context"]["backup_state_id"])
                    self.assertEqual(tool(**case["expected_tool_calls"][0]["arguments"]), case["expected_result"])
        self.assertEqual(make_get_backup_run(self.connection, "atlas-backups-v1-empty")(
            "ATLAS-BACKUP-DAILY", "2026-11-28")["status"], "not_found")
        self.assertEqual(get_backup_run_state(self.connection, "atlas-backups-v1-a")["fixture_sha256"], self.digest)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            make_get_backup_run(self.connection, "unknown")

    def test_identical_reimport_and_conflicting_batch_rollback(self):
        self.connection.read_only = False
        save_backup_runs_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        changed = deepcopy(self.fixture)
        changed["states"][0]["runs"].pop()
        changed["states"].insert(0, {"state_id": "partial", "runs": []})
        with self.assertRaisesRegex(ValueError, "state differs"), self.connection.transaction():
            save_backup_runs_fixture(self.connection, changed, self.digest)
        self.connection.rollback()
        self.assertEqual(self.connection.execute("SELECT count(*) FROM backup_run_states WHERE state_id='partial'").fetchone(), (0,))
        self.assertEqual(self.connection.execute("SELECT count(*) FROM backup_run_states").fetchone(), (3,))

    def test_downgrade_drops_only_the_temporary_table(self):
        self.connection.read_only = False
        with patch.object(self.migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("backup_run_states", "pg_temp.backup_run_states"))):
            self.migration.downgrade()
        self.assertEqual(self.connection.execute("SELECT to_regclass('pg_temp.backup_run_states')").fetchone(), (None,))
