"""Opt-in tool retrieval with temporary tables, synthetic vectors and a fake embedder."""

from importlib import import_module
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import load_database_settings, load_settings
from rag_workflow_lab.embeddings import ADAPTER_VERSION, DOCUMENT_PREFIX, NORMALIZATION, QUERY_PREFIX, EmbeddingResult
from rag_workflow_lab.store import (
    get_tool_embedding_index, save_tool_embeddings, search_tools_dense, search_tools_full_text,
)
from rag_workflow_lab.tool_retrieval import retrieve_tools
from scripts.check_tool_retrieval import validate_tool_scope


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class ToolRetrievalStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.connection = psycopg.connect(**load_database_settings().connect_kwargs(),
                                          options="-c statement_timeout=5000")
        self.addCleanup(self.connection.close)
        migration = import_module("migrations.versions.0004_create_tool_embeddings")
        with patch.object(migration.op, "execute", side_effect=lambda statement:
                          self.connection.execute(statement.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
            migration.upgrade()
        settings = load_settings(ROOT / "configs/pilot.toml").embedding
        model = {"model_id": settings.model_id, "revision": settings.revision, "dimensions": 768,
                 "device": settings.device, "dtype": "float32", "max_tokens": settings.max_tokens,
                 "adapter_version": ADAPTER_VERSION, "normalization": NORMALIZATION,
                 "document_prefix": DOCUMENT_PREFIX, "query_prefix": QUERY_PREFIX}
        self.vector = (1.0,) + (0.0,) * 767
        query = EmbeddingResult("query", settings.model_id, settings.revision, ADAPTER_VERSION,
                                "c" * 64, 4, self.vector)
        self.embedder = SimpleNamespace(settings=settings, embed_query=Mock(return_value=query))
        base = {"index_id": "tool-fixture", "tool_version": "fixture_v1", "status": "enabled",
                "embedding_text": "search_document: Fixture", "input_schema": {"type": "object"},
                "output_fields": ["value"], "catalog_id": "fixture", "catalog_version": "1.0.0",
                "catalog_sha256": "a" * 64, "model_id": settings.model_id, "model_revision": settings.revision,
                "adapter_version": ADAPTER_VERSION, "settings": {"model": model}, "artifact_sha256": "b" * 64,
                "input_sha256": "c" * 64, "token_count": 10}
        self.rows = [
            {**base, "tool_name": "a_enabled", "card_text": "Replica delay seconds", "embedding": [0.8, 0.6] + [0.0] * 766},
            *[{**base, "tool_name": name, "card_text": "Backup status", "embedding": [0.0, 1.0] + [0.0] * 766}
              for name in ("b_enabled", "c_enabled", "d_enabled")],
            {**base, "tool_name": "z_planned", "status": "planned", "card_text": "Replica delay seconds", "embedding": list(self.vector)},
        ]
        save_tool_embeddings(self.connection, self.rows)
        self.connection.commit()

    def test_dense_filters_planned_before_limit_and_breaks_ties_by_name(self):
        result = search_tools_dense(self.connection, "tool-fixture", self.vector, 1)
        self.assertEqual([row["tool_name"] for row in result], ["a_enabled"])
        self.assertAlmostEqual(result[0]["distance"], 0.2, places=6)
        all_cards = search_tools_dense(self.connection, "tool-fixture", self.vector, include_planned=True)
        self.assertEqual([row["tool_name"] for row in all_cards],
                         ["z_planned", "a_enabled", "b_enabled", "c_enabled", "d_enabled"])

    def test_full_text_or_matching_empty_queries_status_filter_and_safe_parameters(self):
        result = search_tools_full_text(self.connection, "tool-fixture", "replica nonexistentlexeme")
        self.assertEqual([row["tool_name"] for row in result], ["a_enabled"])
        self.assertEqual(result[0]["input_schema"], {"type": "object"})
        self.assertEqual(search_tools_full_text(self.connection, "tool-fixture", "the and"), [])
        self.assertEqual(search_tools_full_text(self.connection, "tool-fixture", ""), [])
        planned = search_tools_full_text(self.connection, "tool-fixture", "replica", include_planned=True)
        self.assertEqual([row["tool_name"] for row in planned], ["a_enabled", "z_planned"])
        tied = search_tools_full_text(self.connection, "tool-fixture", "backup")
        self.assertEqual([row["tool_name"] for row in tied], ["b_enabled", "c_enabled", "d_enabled"])
        search_tools_full_text(self.connection, "tool-fixture", "replica'; DROP TABLE tool_embeddings; --")
        self.assertEqual(self.connection.execute("SELECT count(*) FROM pg_temp.tool_embeddings").fetchone()[0], 5)

    def test_runtime_hybrid_is_read_only_capped_at_three_and_uses_one_query_embedding(self):
        self.connection.read_only = True
        result = retrieve_tools(self.connection, self.embedder, "tool-fixture", "replica")
        self.assertEqual([row["tool_name"] for row in result], ["a_enabled", "b_enabled", "c_enabled"])
        self.assertTrue(all(row["status"] == "enabled" for row in result))
        self.embedder.embed_query.assert_called_once_with("replica")
        diagnostic = retrieve_tools(self.connection, self.embedder, "tool-fixture", "replica", include_planned=True)
        self.assertEqual([row["tool_name"] for row in diagnostic], ["a_enabled", "z_planned", "b_enabled"])

    def test_collection_scope_and_unknown_indexes(self):
        save_tool_embeddings(self.connection, [{**self.rows[0], "index_id": "other-index", "tool_name": "other"}])
        original = search_tools_dense(self.connection, "tool-fixture", self.vector)
        self.assertNotIn("other", [row["tool_name"] for row in original])
        other = search_tools_dense(self.connection, "other-index", self.vector)
        self.assertEqual([row["tool_name"] for row in other], ["other"])
        self.assertEqual(search_tools_dense(self.connection, "missing' OR TRUE --", self.vector), [])
        self.assertEqual(search_tools_full_text(self.connection, "missing", "replica"), [])
        with self.assertRaisesRegex(ValueError, "Unknown"):
            get_tool_embedding_index(self.connection, "missing")

    def test_inconsistent_collection_metadata_is_rejected(self):
        self.connection.execute("UPDATE pg_temp.tool_embeddings SET model_revision='changed' WHERE tool_name='b_enabled'")
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            get_tool_embedding_index(self.connection, "tool-fixture")

    def test_invalid_query_vectors_or_limits_are_rejected(self):
        for vector in ((0.0,) * 768, (1.0,), (float("nan"),) + (0.0,) * 767):
            with self.subTest(dimensions=len(vector)), self.assertRaises(ValueError):
                search_tools_dense(self.connection, "tool-fixture", vector)
        with self.assertRaises(ValueError):
            search_tools_full_text(self.connection, "tool-fixture", "replica", 0)

    def test_search_does_not_commit_the_callers_transaction(self):
        self.connection.execute("UPDATE pg_temp.tool_embeddings SET card_text='Transaction marker' WHERE tool_name='a_enabled'")
        self.assertEqual(len(search_tools_full_text(self.connection, "tool-fixture", "transaction")), 1)
        self.connection.rollback()
        self.assertEqual(search_tools_full_text(self.connection, "tool-fixture", "transaction"), [])

    def test_diagnostic_scope_rejects_changed_stored_vectors(self):
        self.assertEqual(len(validate_tool_scope(self.connection, self.rows)), 64)
        self.connection.execute("UPDATE pg_temp.tool_embeddings SET embedding=%s::vector WHERE tool_name='a_enabled'",
                                (json.dumps(self.vector),))
        with self.assertRaisesRegex(ValueError, "differs"):
            validate_tool_scope(self.connection, self.rows)

    def test_exclusions_apply_before_limits_in_dense_and_lexical_search(self):
        exclusions = ("z_planned", "a_enabled")
        dense = search_tools_dense(self.connection, "tool-fixture", self.vector, 1,
                                   include_planned=True, exclude_tools=exclusions)
        lexical = search_tools_full_text(self.connection, "tool-fixture", "replica backup", 1,
                                         include_planned=True, exclude_tools=exclusions)
        self.assertEqual([row["tool_name"] for row in dense], ["b_enabled"])
        self.assertEqual([row["tool_name"] for row in lexical], ["b_enabled"])


if __name__ == "__main__":
    unittest.main()
