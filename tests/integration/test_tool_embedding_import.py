"""Opt-in immutable tool imports in temporary tables, with synthetic vectors only."""

from copy import deepcopy
from importlib import import_module
import json
import os
import unittest
from unittest.mock import patch

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import save_tool_embeddings


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class ToolEmbeddingStorageTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.connection = psycopg.connect(**load_database_settings().connect_kwargs(),
                                          options="-c statement_timeout=5000")
        self.addCleanup(self.connection.close)
        migration = import_module("migrations.versions.0004_create_tool_embeddings")
        with patch.object(migration.op, "execute", side_effect=lambda statement:
                          self.connection.execute(statement.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
            migration.upgrade()
        self.connection.commit()
        row = {
            "index_id":"fixture-index", "tool_name":"fixture_tool", "tool_version":"fixture_tool_v1",
            "status":"enabled", "card_text":"Read the fixture value.",
            "embedding_text":"search_document: Read the fixture value.",
            "input_schema":{"type":"object", "properties":{}, "additionalProperties":False},
            "output_fields":["value"], "catalog_id":"fixture", "catalog_version":"1.0.0",
            "catalog_sha256":"a" * 64, "model_id":"fixture-model", "model_revision":"fixture-revision",
            "adapter_version":"fixture-adapter", "settings":{"runtime":{"python":"fixture"}},
            "artifact_sha256":"b" * 64, "input_sha256":"c" * 64, "token_count":12,
            "embedding":[0.6, 0.8] + [0.0] * 766,
        }
        self.rows = [row, {**row, "tool_name":"planned_tool", "status":"planned"}]

    def count(self):
        return self.connection.execute("SELECT count(*) FROM pg_temp.tool_embeddings").fetchone()[0]

    def test_round_trip_and_identical_reimport_preserve_all_rows_and_float32_vectors(self):
        save_tool_embeddings(self.connection, self.rows)
        save_tool_embeddings(self.connection, self.rows)
        self.assertEqual(self.count(), 2)
        stored = self.connection.execute("""SELECT status, input_schema, output_fields, settings,
            artifact_sha256, embedding::text FROM pg_temp.tool_embeddings WHERE tool_name='fixture_tool'""").fetchone()
        self.assertEqual(stored[:5], tuple(self.rows[0][key] for key in
                                         ("status", "input_schema", "output_fields", "settings", "artifact_sha256")))
        for actual, expected in zip(json.loads(stored[5]), self.rows[0]["embedding"]):
            self.assertAlmostEqual(actual, expected, places=7)

    def test_conflicts_roll_back_earlier_new_rows_without_overwriting_existing_data(self):
        save_tool_embeddings(self.connection, self.rows)
        for edit in ({"status":"enabled"}, {"settings":{"changed":True}}, {"tool_version":"other_v2"},
                     {"embedding":[1.0] + [0.0] * 767}, {"input_schema":{"type":"object"}}):
            changed = deepcopy(self.rows)
            changed[1].update(edit)
            changed.insert(0, {**self.rows[0], "tool_name":"new_tool"})
            with self.subTest(fields=list(edit)), self.assertRaisesRegex(ValueError, "differs"):
                with self.connection.transaction():
                    save_tool_embeddings(self.connection, changed)
            self.assertEqual(self.count(), 2)
            self.assertEqual(self.connection.execute("SELECT status FROM pg_temp.tool_embeddings WHERE tool_name='planned_tool'").fetchone()[0], "planned")

    def test_caller_rollback_removes_new_import(self):
        save_tool_embeddings(self.connection, self.rows)
        self.connection.rollback()
        self.assertEqual(self.count(), 0)

    def test_unexpected_existing_tool_aborts_the_import(self):
        save_tool_embeddings(self.connection, [{**self.rows[0], "tool_name":"unexpected_tool"}])
        with self.assertRaisesRegex(ValueError, "unexpected tools"):
            with self.connection.transaction():
                save_tool_embeddings(self.connection, self.rows)
        self.assertEqual(self.count(), 1)

    def test_separate_index_ids_preserve_independent_collections(self):
        save_tool_embeddings(self.connection, self.rows)
        save_tool_embeddings(self.connection, [{**row, "index_id":"other-index"} for row in self.rows])
        self.assertEqual(self.count(), 4)
        counts = self.connection.execute("""SELECT index_id, count(*) FROM pg_temp.tool_embeddings
            GROUP BY index_id ORDER BY index_id""").fetchall()
        self.assertEqual(counts, [("fixture-index", 2), ("other-index", 2)])


if __name__ == "__main__":
    unittest.main()
