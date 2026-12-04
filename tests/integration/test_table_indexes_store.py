"""Check the index metadata tool on session-local PostgreSQL tables."""

from copy import deepcopy
from importlib import import_module
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import get_table_index_state, save_table_indexes_fixture, save_table_schema_fixture
from rag_workflow_lab.tool_selection import execute_selected_tools, validate_calls
from rag_workflow_lab.tools import table_indexes, table_schema
from rag_workflow_lab.tracing import finish_trace, start_trace
from scripts.import_table_indexes import load_fixture as load_indexes
from scripts.import_table_schema import load_fixture as load_schema


ROOT = Path(__file__).resolve().parents[2]
STATE = "atlas-schema-v1-a"
INDEX_TOOL = "list_table_indexes"
SCHEMA_TOOL = "inspect_table_schema"


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class TableIndexesStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.settings = load_database_settings().connect_kwargs()
        self.connection = psycopg.connect(**self.settings, options="-c statement_timeout=5000")
        self.addCleanup(self.connection.close)
        schema_migration = import_module("migrations.versions.0005_create_table_schema_states")
        self.migration = import_module("migrations.versions.0006_create_table_index_states")
        for revision in (schema_migration, self.migration):
            with patch.object(revision.op, "execute", side_effect=self.create_temporary_table):
                revision.upgrade()
        self.refs = json.loads((ROOT / "data/evaluation/dev/table_indexes_questions_v1.json").read_text())
        self.fixture, self.digest = load_indexes(ROOT / self.refs["fixture"]["path"])
        schema, schema_digest = load_schema(ROOT / self.refs["schema_fixture"]["path"])
        self.assertEqual(schema_digest, self.refs["schema_fixture"]["sha256"])
        save_table_indexes_fixture(self.connection, self.fixture, self.digest)
        save_table_schema_fixture(self.connection, schema, schema_digest)
        self.connection.commit()
        self.connection.read_only = True

    def create_temporary_table(self, statement):
        self.connection.execute(statement.replace("CREATE TABLE", "CREATE TEMP TABLE"))

    def check_records(self, actual, expected, *, complete=False):
        by_name = {row["name"]: row for row in actual}
        for record in expected:
            actual_record = by_name[record["name"]]
            self.assertEqual({key: actual_record[key] for key in record}, record)
        if complete or not expected:
            self.assertEqual(set(by_name), {row["name"] for row in expected})

    def test_reference_cases_read_actual_index_and_schema_metadata(self):
        candidates = [{"tool_name": module.TOOL_DEFINITION["name"], "input_schema": module.TOOL_DEFINITION["parameters"]}
                      for module in (table_indexes, table_schema)]
        sources = {source["source_id"]: source for source in self.refs["document_sources"]}
        for case in self.refs["cases"]:
            with self.subTest(case=case["id"]):
                state = case["runtime_context"]["state_id"]
                functions = {INDEX_TOOL: table_indexes.make_list_table_indexes(self.connection, state),
                             SCHEMA_TOOL: table_schema.make_inspect_table_schema(self.connection, state)}
                documents = []
                if evidence := case.get("expected_document_evidence"):
                    document = (ROOT / sources[evidence["source_id"]]["path"]).read_text()
                    self.assertIn(evidence["quote"], document)
                    documents.append({"text": evidence["quote"]})
                calls = [{**call, "call_id": f"{case['id']}-{number}", "arguments": json.dumps(call["arguments"])}
                         for number, call in enumerate(case["expected_tool_calls"], 1)]
                selected = validate_calls(calls, candidates, case["question"], documents)
                if not calls:
                    self.assertEqual(selected, [])
                    guessed = {"name": INDEX_TOOL, "call_id": case["id"], "arguments": '{"table_name":"atlas_app.orders"}'}
                    with self.assertRaisesRegex(ValueError, "unsupported"):
                        validate_calls([guessed], candidates, case["question"], [])
                    continue
                results = {call["name"]: functions[call["name"]](**call["arguments"]) for call in selected}
                index_result = results[INDEX_TOOL]
                expected = case["expected_index_result"]
                self.assertEqual(index_result["state_id"], state)
                index_call = next(call for call in selected if call["name"] == INDEX_TOOL)
                self.assertEqual(index_result["table_name"], index_call["arguments"]["table_name"])
                self.assertEqual(index_result["status"], expected["status"])
                self.check_records(index_result["indexes"], expected["indexes"], complete=SCHEMA_TOOL in results)
                self.assertTrue(set(case.get("expected_absent_index_names", [])).isdisjoint(
                    row["name"] for row in index_result["indexes"]))
                if SCHEMA_TOOL in results:
                    schema = results[SCHEMA_TOOL]
                    self.assertEqual((schema["state_id"], schema["table_name"]), (state, index_result["table_name"]))
                    self.assertEqual(schema["status"], case["expected_schema_result"]["status"])
                    for field in ("columns", "constraints"):
                        self.check_records(schema[field], case["expected_schema_result"][field], complete=True)

    def test_identical_reimport_and_conflicting_import_rollback(self):
        self.connection.read_only = False
        save_table_indexes_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        changed = deepcopy(self.fixture)
        changed["states"][0]["tables"].pop()
        changed["states"].insert(0, {"state_id": "partial", "tables": []})
        with self.assertRaisesRegex(ValueError, "state differs"), self.connection.transaction():
            save_table_indexes_fixture(self.connection, changed, self.digest)
        self.connection.rollback()
        empty = {**self.fixture, "states": [{"state_id": "empty", "tables": []}]}
        save_table_indexes_fixture(self.connection, empty, "a" * 64)
        self.connection.commit()
        self.connection.read_only = True
        with self.assertRaisesRegex(ValueError, "Unknown"):
            table_indexes.make_list_table_indexes(self.connection, "partial")
        listing = table_indexes.make_list_table_indexes(self.connection, STATE)
        self.assertEqual(listing("atlas_app.orders_staging"), {
            "state_id": STATE, "table_name": "atlas_app.orders_staging", "status": "available", "indexes": [],
        })
        self.assertEqual(table_indexes.make_list_table_indexes(self.connection, "empty")("atlas_app.orders")["status"],
                         "not_found")
        self.assertEqual(get_table_index_state(self.connection, STATE)["fixture_sha256"], self.digest)
        with self.assertRaisesRegex(ValueError, "schema-qualified"):
            listing("orders")

    def test_shared_executor_captures_actual_index_result(self):
        import psycopg

        with psycopg.connect(**self.settings, autocommit=True) as writer:
            writer.execute("CREATE TEMP TABLE traces (LIKE public.traces INCLUDING ALL)")
            writer.execute("CREATE TEMP TABLE spans (LIKE public.spans INCLUDING ALL)")
            trace_id = start_trace(writer, "List table indexes", "table_indexes_check")
            registry = {INDEX_TOOL: {"version": table_indexes.TOOL_VERSION,
                                    "provenance": get_table_index_state(self.connection, STATE),
                                    "function": table_indexes.make_list_table_indexes(self.connection, STATE)}}
            call = {"call_id": "indexes-call", "name": INDEX_TOOL, "arguments": {"table_name": "atlas_app.orders"}}
            result, = execute_selected_tools({"ok": True, "calls": [call]}, registry, writer=writer, trace_id=trace_id)
            finish_trace(writer, trace_id)
            inputs, outputs = writer.execute("SELECT inputs, outputs FROM spans WHERE trace_id = %s", (trace_id,)).fetchone()
            self.assertEqual(inputs["provenance"]["fixture_sha256"], self.digest)
            self.assertEqual(inputs["arguments"], call["arguments"])
            self.assertEqual(outputs, result["result"])

    def test_downgrade_removes_the_session_local_index_table(self):
        self.connection.read_only = False
        with patch.object(self.migration.op, "execute", side_effect=self.drop_temporary_table):
            self.migration.downgrade()
        self.assertEqual(self.connection.execute("SELECT to_regclass('pg_temp.table_index_states')").fetchone(), (None,))

    def drop_temporary_table(self, statement):
        self.connection.execute(statement.replace("DROP TABLE ", "DROP TABLE pg_temp."))
