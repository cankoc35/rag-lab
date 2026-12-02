"""Opt-in migration checks using only session-local tables and synthetic vectors."""

from importlib import import_module
import json
import os
import unittest
from unittest.mock import patch

from rag_workflow_lab.config import load_database_settings


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class ToolEmbeddingSchemaTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.driver = psycopg
        self.connection = psycopg.connect(**load_database_settings().connect_kwargs(),
                                          options="-c statement_timeout=5000")
        self.addCleanup(self.connection.close)
        self.migration = import_module("migrations.versions.0004_create_tool_embeddings")
        with patch.object(self.migration.op, "execute", side_effect=self.execute_temporary_ddl):
            self.migration.upgrade()
        self.connection.commit()

    def execute_temporary_ddl(self, statement):
        statement = statement.replace("CREATE TABLE", "CREATE TEMP TABLE")
        statement = statement.replace("DROP TABLE tool_embeddings", "DROP TABLE pg_temp.tool_embeddings")
        return self.connection.execute(statement)

    def insert_tool(self, **changes):
        values = {
            "index_id": "tool-index-a", "tool_name": "fixture_tool", "tool_version": "fixture_tool_v1",
            "status": "enabled", "card_text": "Read a recorded fixture value.",
            "embedding_text": "search_document: Read a recorded fixture value.",
            "input_schema": '{"type":"object","properties":{},"additionalProperties":false}',
            "output_fields": '["value"]', "catalog_id": "fixture-catalog", "catalog_version": "1.0.0",
            "catalog_sha256": "a" * 64, "model_id": "fixture-model", "model_revision": "fixture-revision",
            "adapter_version": "fixture-adapter-v1", "settings": '{"normalization":"L2"}',
            "artifact_sha256": "b" * 64, "input_sha256": "c" * 64, "token_count": 12,
            "embedding": json.dumps([0.6, 0.8] + [0.0] * 766),
        }
        values.update(changes)
        columns = ", ".join(values)
        placeholders = ", ".join(["%s"] * len(values))
        self.connection.execute(f"INSERT INTO pg_temp.tool_embeddings ({columns}) VALUES ({placeholders})",
                                tuple(values.values()))

    def test_round_trip_keeps_tool_definitions_provenance_and_vectors_without_chunks(self):
        self.insert_tool()
        row = self.connection.execute("""SELECT tool_name, tool_version, status, input_schema, output_fields,
            catalog_sha256, model_revision, settings, artifact_sha256, input_sha256,
            token_count, embedding::text FROM pg_temp.tool_embeddings""").fetchone()
        self.assertEqual(row[:3], ("fixture_tool", "fixture_tool_v1", "enabled"))
        self.assertEqual(row[3], {"type": "object", "properties": {}, "additionalProperties": False})
        self.assertEqual(row[4:11], (["value"], "a" * 64, "fixture-revision", {"normalization": "L2"},
                                    "b" * 64, "c" * 64, 12))
        vector = json.loads(row[11])
        self.assertEqual(len(vector), 768)
        self.assertAlmostEqual(vector[0], 0.6)
        self.assertAlmostEqual(vector[1], 0.8)

    def test_tool_identity_is_unique_per_index_and_planned_cards_stay_distinct(self):
        self.insert_tool()
        with self.assertRaises(self.driver.errors.UniqueViolation):
            with self.connection.transaction():
                self.insert_tool(tool_version="fixture_tool_v2")
        self.insert_tool(index_id="tool-index-b", tool_version="fixture_tool_v2")
        self.insert_tool(tool_name="planned_tool", status="planned")
        enabled = self.connection.execute("""SELECT tool_name FROM pg_temp.tool_embeddings
            WHERE index_id = %s AND status = 'enabled'""", ("tool-index-a",)).fetchall()
        self.assertEqual(enabled, [("fixture_tool",)])
        self.assertEqual(self.connection.execute("SELECT count(*) FROM pg_temp.tool_embeddings").fetchone()[0], 3)

    def test_rejects_invalid_metadata_and_vector_dimensions(self):
        edits = (
            {"index_id": " "}, {"tool_name": " "}, {"status": "unknown"}, {"token_count": 0},
            {"catalog_sha256": "bad"}, {"artifact_sha256": "bad"}, {"input_sha256": "bad"},
            {"input_schema": "[]"}, {"output_fields": "{}"}, {"settings": "[]"},
            {"embedding": "[1,0]"}, {"embedding": None},
        )
        for edit in edits:
            with self.subTest(fields=list(edit)), self.assertRaises(self.driver.Error):
                with self.connection.transaction():
                    self.insert_tool(**edit)
        self.assertEqual(self.connection.execute("SELECT count(*) FROM pg_temp.tool_embeddings").fetchone()[0], 0)

    def test_downgrade_removes_only_the_session_local_table(self):
        self.insert_tool()
        before = self.connection.execute("SELECT to_regclass('public.tool_embeddings')::oid").fetchone()
        with patch.object(self.migration.op, "execute", side_effect=self.execute_temporary_ddl):
            self.migration.downgrade()
        self.assertIsNone(self.connection.execute("SELECT to_regclass('pg_temp.tool_embeddings')").fetchone()[0])
        self.assertEqual(self.connection.execute("SELECT to_regclass('public.tool_embeddings')::oid").fetchone(), before)


if __name__ == "__main__":
    unittest.main()
