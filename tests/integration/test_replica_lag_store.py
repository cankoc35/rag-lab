"""Opt-in replica-lag checks; migration DDL runs only on session-local tables."""

from copy import deepcopy
from importlib import import_module
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts.import_replica_lag import load_fixture
from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import get_replica_lag_observation, save_replica_lag_fixture
from rag_workflow_lab.tools.database import make_get_replica_lag
from rag_workflow_lab.tracing import finish_trace, start_trace


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class ReplicaLagStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.driver = psycopg
        self.connection = psycopg.connect(**load_database_settings().connect_kwargs(),
                                          options="-c statement_timeout=5000")
        self.addCleanup(self.connection.close)
        self.migration = import_module("migrations.versions.0003_create_replica_lag_tables")
        # Reuse the real DDL/constraints without creating permanent application tables.
        with patch.object(self.migration.op, "execute", side_effect=self.execute_temporary_ddl):
            self.migration.upgrade()
        self.fixture, self.digest = load_fixture(ROOT / "data/sandbox/replica_lag_v1.json")
        self.cases = json.loads((ROOT / "data/evaluation/dev/replica_lag_questions_v1.json").read_text())["cases"]
        save_replica_lag_fixture(self.connection, self.fixture, self.digest)
        self.connection.execute("SET TIME ZONE 'America/New_York'")
        self.connection.commit()  # Temporary tables survive this commit until connection.close().
        self.connection.read_only = True

    def execute_temporary_ddl(self, statement):
        return self.connection.execute(statement.replace("CREATE TABLE", "CREATE TEMP TABLE"))

    def test_all_five_reference_results_match_real_sql_with_utc_serialization(self):
        for case in self.cases:
            with self.subTest(case=case["id"]):
                tool = make_get_replica_lag(self.connection, case["runtime_context"]["state_id"])
                result = tool(replica_id="atlas-replica-01")
                self.assertEqual(result, case["expected_tool_result"])
                json.dumps(result, allow_nan=False)

    def test_exact_scope_unknown_state_and_parameterized_replica_input(self):
        tool = make_get_replica_lag(self.connection, "atlas-lag-v1-a")
        requested = "replica' OR TRUE; DROP TABLE replica_lag_states; --"
        result = tool(requested)
        self.assertEqual(result["replica_id"], requested)
        self.assertEqual(result["status"], "not_found")
        self.assertIsNone(result["observation_id"])
        self.assertEqual(tool("atlas-replica-01")["replay_lag_seconds"], 3)
        other = make_get_replica_lag(self.connection, "atlas-lag-v1-b")
        self.assertEqual(other("atlas-replica-01")["replay_lag_seconds"], 12)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            make_get_replica_lag(self.connection, "undefined-state")

    def test_repeated_import_is_identical_including_null_and_empty_state(self):
        self.connection.read_only = False
        save_replica_lag_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        self.connection.read_only = True
        self.assertEqual(get_replica_lag_observation(self.connection, "atlas-lag-v1-d", "atlas-replica-01")["status"], "unavailable")
        self.assertEqual(get_replica_lag_observation(self.connection, "atlas-lag-v1-e", "atlas-replica-01")["status"], "not_found")
        self.assertEqual(self.connection.execute("SELECT count(*) FROM replica_lag_states").fetchone()[0], 5)
        self.assertEqual(self.connection.execute("SELECT count(*) FROM replica_lag_observations").fetchone()[0], 4)

    def test_conflicting_import_rolls_back_new_rows_and_preserves_existing_values(self):
        self.connection.read_only = False
        changed = deepcopy(self.fixture)
        changed["states"][0]["observations"][0]["replay_lag_seconds"] = 4
        changed["states"].insert(0, {"state_id": "partial-import", "observations": []})
        with self.assertRaisesRegex(ValueError, "observation differs"):
            with self.connection.transaction():
                save_replica_lag_fixture(self.connection, changed, self.digest)
        self.assertIsNone(self.connection.execute("SELECT state_id FROM replica_lag_states WHERE state_id='partial-import'").fetchone())
        self.assertEqual(get_replica_lag_observation(self.connection, "atlas-lag-v1-a", "atlas-replica-01")["replay_lag_seconds"], 3)
        with self.assertRaisesRegex(ValueError, "state differs"):
            save_replica_lag_fixture(self.connection, self.fixture, "b" * 64)

    def test_database_constraints_and_zero_measurement(self):
        self.connection.read_only = False
        statement = """INSERT INTO replica_lag_observations
            (observation_id, state_id, replica_id, replay_lag_seconds, observed_at)
            VALUES ('extra', %s, %s, %s, %s)"""
        for value in (-1, float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=value), self.assertRaises(self.driver.errors.CheckViolation):
                with self.connection.transaction():
                    self.connection.execute(statement, ("atlas-lag-v1-a", "extra", value, "2026-11-29T09:00:00Z"))
        for state, replica in (("undefined-state", "extra"), ("atlas-lag-v1-a", "atlas-replica-01")):
            with self.subTest(state=state, replica=replica), self.assertRaises(self.driver.IntegrityError):
                with self.connection.transaction():
                    self.connection.execute(statement, (state, replica, 0, "2026-11-29T09:00:00Z"))
        self.connection.execute(statement, ("atlas-lag-v1-a", "extra", 0, "2026-11-29T09:00:00Z"))
        self.connection.commit()
        self.connection.read_only = True
        self.assertEqual(make_get_replica_lag(self.connection, "atlas-lag-v1-a")("extra")["status"], "available")

    def test_trace_round_trip_keeps_missing_data_as_successful_observations(self):
        writer = self.driver.connect(**load_database_settings().connect_kwargs(), autocommit=True)
        self.addCleanup(writer.close)
        writer.execute("CREATE TEMP TABLE traces (LIKE public.traces INCLUDING ALL)")
        writer.execute("CREATE TEMP TABLE spans (LIKE public.spans INCLUDING ALL)")
        writer.execute("ALTER TABLE spans ADD FOREIGN KEY (trace_id) REFERENCES traces (trace_id)")
        for case in self.cases:
            with self.subTest(case=case["id"]):
                trace_id = start_trace(writer, "Fixture tool check", "replica_lag_tool_check", question_id=case["id"])
                tool = make_get_replica_lag(self.connection, case["runtime_context"]["state_id"],
                                            writer=writer, trace_id=trace_id)
                result = tool("atlas-replica-01")
                finish_trace(writer, trace_id)
                row = writer.execute("SELECT kind, name, status, inputs, outputs, usage, cost FROM spans WHERE trace_id=%s",
                                     (trace_id,)).fetchone()
                self.assertEqual(row[:3], ("tool", "get_replica_lag", "ok"))
                self.assertEqual(row[3]["state"]["fixture_sha256"], self.digest)
                self.assertEqual(row[3]["arguments"], {"replica_id": "atlas-replica-01"})
                self.assertEqual(row[4], result)
                self.assertEqual(row[5:], (None, None))

    def test_downgrade_removes_only_session_local_tables(self):
        self.connection.read_only = False
        with patch.object(self.migration.op, "execute", side_effect=self.execute_temporary_ddl):
            self.migration.downgrade()
        row = self.connection.execute("SELECT to_regclass('pg_temp.replica_lag_states'), to_regclass('pg_temp.replica_lag_observations')").fetchone()
        self.assertEqual(row, (None, None))


if __name__ == "__main__":
    unittest.main()
