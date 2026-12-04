"""Opt-in checks using the real table-schema DDL on session-local tables."""

from copy import deepcopy
from importlib import import_module
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import get_table_schema_state, save_table_schema_fixture
from rag_workflow_lab.tool_selection import execute_selected_tools, validate_calls
from rag_workflow_lab.tools.table_schema import TOOL_DEFINITION, TOOL_VERSION, make_inspect_table_schema
from rag_workflow_lab.tracing import finish_trace, start_trace
from scripts.import_table_schema import load_fixture


ROOT = Path(__file__).resolve().parents[2]
STATE = "atlas-schema-v1-a"


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class TableSchemaStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.settings = load_database_settings().connect_kwargs()
        self.connection = psycopg.connect(**self.settings, options="-c statement_timeout=5000")
        self.addCleanup(self.connection.close)
        self.migration = import_module("migrations.versions.0005_create_table_schema_states")
        with patch.object(self.migration.op, "execute", side_effect=self.create_temporary_table):
            self.migration.upgrade()
        self.fixture, self.digest = load_fixture(ROOT / "data/sandbox/table_schema_v1.json")
        save_table_schema_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        self.connection.read_only = True

    def create_temporary_table(self, statement):
        self.connection.execute(statement.replace("CREATE TABLE", "CREATE TEMP TABLE"))

    def test_reference_cases_and_argument_grounding(self):
        data = json.loads((ROOT / "data/evaluation/dev/table_schema_questions_v1.json").read_text())
        documents_by_id = {source["source_id"]: source for source in data["document_sources"]}
        candidate = {"tool_name": "inspect_table_schema", "input_schema": TOOL_DEFINITION["parameters"]}
        inspect_table_schema = make_inspect_table_schema(self.connection, STATE)
        for case in data["cases"]:
            with self.subTest(case=case["id"]):
                self.assertEqual(STATE, case["runtime_context"]["state_id"])
                call = case["expected_tool_call"]
                if call is None:
                    self.assertEqual(validate_calls([], [candidate], case["question"], []), [])
                    unsupported = {"name": candidate["tool_name"], "call_id": case["id"],
                                   "arguments": json.dumps({"table_name": "atlas_app.orders"})}
                    with self.assertRaisesRegex(ValueError, "unsupported"):
                        validate_calls([unsupported], [candidate], case["question"], [])
                    continue
                raw_call = {**call, "call_id": case["id"], "arguments": json.dumps(call["arguments"])}
                selected = validate_calls([raw_call], [candidate], case["question"], [])
                result = inspect_table_schema(**selected[0]["arguments"])
                self.assertEqual(result["state_id"], STATE)
                self.assertEqual(result["table_name"], call["arguments"]["table_name"])
                expected = case["expected_tool_evidence"]
                self.assertEqual(result["status"], expected["status"])
                for field in ("columns", "constraints"):
                    if result["status"] == "not_found":
                        self.assertEqual(result[field], expected[field])
                    actual = {item["name"]: item for item in result[field]}
                    for item in expected.get(field, []):
                        self.assertLessEqual(item.items(), actual[item["name"]].items())
                if document := case.get("expected_document_evidence"):
                    source = documents_by_id[document["source_id"]]
                    self.assertIn(document["quote"], (ROOT / source["path"]).read_text())

    def test_identical_import_conflicts_rollback_and_states_are_isolated(self):
        self.connection.read_only = False
        save_table_schema_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        changed = deepcopy(self.fixture)
        changed["states"][0]["tables"].pop()
        empty_state = {"state_id": "empty", "tables": []}
        changed["states"].insert(0, empty_state)
        with self.assertRaisesRegex(ValueError, "state differs"), self.connection.transaction():
            save_table_schema_fixture(self.connection, changed, self.digest)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            get_table_schema_state(self.connection, "empty")
        self.connection.rollback()
        save_table_schema_fixture(self.connection, {**self.fixture, "states": [empty_state]}, "a" * 64)
        self.connection.commit()
        self.connection.read_only = True
        orders = make_inspect_table_schema(self.connection, STATE)("atlas_app.orders")
        self.assertEqual([column["name"] for column in orders["columns"]],
                         [column["name"] for column in self.fixture["states"][0]["tables"][-1]["columns"]])
        self.assertEqual(orders["constraints"], sorted(orders["constraints"], key=lambda item: item["name"]))
        self.assertEqual(make_inspect_table_schema(self.connection, "empty")("atlas_app.orders")["status"], "not_found")

    def test_shared_executor_traces_the_exact_result_and_fixture(self):
        import psycopg

        with psycopg.connect(**self.settings, autocommit=True) as writer:
            writer.execute("CREATE TEMP TABLE traces (LIKE public.traces INCLUDING ALL)")
            writer.execute("CREATE TEMP TABLE spans (LIKE public.spans INCLUDING ALL)")
            trace_id = start_trace(writer, "Schema inspection", "table_schema_check")
            state = get_table_schema_state(self.connection, STATE)
            registry = {"inspect_table_schema": {"version": TOOL_VERSION, "provenance": state,
                       "function": make_inspect_table_schema(self.connection, STATE)}}
            call = {"call_id": "schema-call", "name": "inspect_table_schema", "arguments": {"table_name": "atlas_app.orders"}}
            result, = execute_selected_tools({"ok": True, "calls": [call]}, registry, writer=writer, trace_id=trace_id)
            finish_trace(writer, trace_id)
            inputs, outputs = writer.execute("SELECT inputs, outputs FROM spans WHERE trace_id = %s", (trace_id,)).fetchone()
            self.assertEqual(inputs["provenance"]["fixture_sha256"], self.digest)
            self.assertEqual(inputs["arguments"], call["arguments"])
            self.assertEqual(outputs, result["result"])

    def test_downgrade_removes_the_session_local_table(self):
        self.connection.read_only = False
        with patch.object(self.migration.op, "execute", side_effect=self.drop_temporary_table):
            self.migration.downgrade()
        self.assertEqual(self.connection.execute("SELECT to_regclass('pg_temp.table_schema_states')").fetchone(), (None,))

    def drop_temporary_table(self, statement):
        self.connection.execute(statement.replace("DROP TABLE ", "DROP TABLE pg_temp."))
