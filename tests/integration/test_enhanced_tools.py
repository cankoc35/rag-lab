"""Real SQL tools/traces with stubbed models; every write uses session-local tables."""

from importlib import import_module
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from scripts.import_replica_lag import load_fixture
from rag_workflow_lab.config import load_database_settings, load_settings
from rag_workflow_lab.embeddings import ADAPTER_VERSION, DOCUMENT_PREFIX, NORMALIZATION, QUERY_PREFIX, EmbeddingResult
from rag_workflow_lab.store import save_replica_lag_fixture, save_tool_embeddings
from rag_workflow_lab.tools import database, retrieval
from rag_workflow_lab.workflows.enhanced import answer_question


ROOT = Path(__file__).resolve().parents[2]


def response(text="", calls=()):
    output = []
    for call in calls:
        data = {"type": "function_call", **call}
        output.append(SimpleNamespace(**data, model_dump=lambda mode, data=data: data))
    return SimpleNamespace(id="fixture-response", model="gpt-6-luna", status="completed", output_text=text,
                           output=output, usage=None, incomplete_details=None)


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class EnhancedToolIntegrationTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        config = load_database_settings().connect_kwargs()
        self.reader = psycopg.connect(**config, options="-c statement_timeout=5000")
        self.writer = psycopg.connect(**config, autocommit=True, options="-c statement_timeout=5000")
        self.addCleanup(self.reader.close)
        self.addCleanup(self.writer.close)
        for revision in ("0003_create_replica_lag_tables", "0004_create_tool_embeddings"):
            migration = import_module("migrations.versions." + revision)
            with patch.object(migration.op, "execute", side_effect=lambda statement:
                              self.reader.execute(statement.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
                migration.upgrade()
        fixture, digest = load_fixture(ROOT / "data/sandbox/replica_lag_v1.json")
        save_replica_lag_fixture(self.reader, fixture, digest)
        settings = load_settings(ROOT / "configs/pilot.toml")
        model = {"model_id": settings.embedding.model_id, "revision": settings.embedding.revision,
                 "dimensions": 768, "device": "cpu", "dtype": "float32", "max_tokens": 1024,
                 "adapter_version": ADAPTER_VERSION, "normalization": NORMALIZATION,
                 "document_prefix": DOCUMENT_PREFIX, "query_prefix": QUERY_PREFIX}
        base = {"index_id": "fixture-tools", "status": "enabled", "embedding_text": "search_document: Fixture",
                "output_fields": ["value"], "catalog_id": "fixture", "catalog_version": "1.0.0",
                "catalog_sha256": "a" * 64, "model_id": settings.embedding.model_id,
                "model_revision": settings.embedding.revision, "adapter_version": ADAPTER_VERSION,
                "settings": {"model": model}, "artifact_sha256": "b" * 64, "input_sha256": "c" * 64,
                "token_count": 10, "embedding": [1.0] + [0.0] * 767}
        rows = [{**base, "tool_name": module.TOOL_DEFINITION["name"], "tool_version": module.TOOL_VERSION,
                 "card_text": module.TOOL_DEFINITION["description"], "input_schema": module.TOOL_DEFINITION["parameters"]}
                for module in (retrieval, database)]
        save_tool_embeddings(self.reader, rows)
        self.reader.commit()
        self.reader.read_only = True
        self.writer.execute("CREATE TEMP TABLE traces (LIKE public.traces INCLUDING ALL)")
        self.writer.execute("CREATE TEMP TABLE spans (LIKE public.spans INCLUDING ALL)")
        self.writer.execute("ALTER TABLE spans ADD FOREIGN KEY (trace_id) REFERENCES traces (trace_id)")
        self.writer.execute("ALTER TABLE spans ADD FOREIGN KEY (trace_id, parent_span_id) REFERENCES spans (trace_id, span_id)")
        vector = EmbeddingResult("query", settings.embedding.model_id, settings.embedding.revision,
                                 ADAPTER_VERSION, "d" * 64, 12, (1.0,) + (0.0,) * 767)
        self.embedder = SimpleNamespace(settings=settings.embedding, embed_query=Mock(return_value=vector))
        self.generator = settings.generator
        self.documents = [{"chunk_id": f"chunk-{n}", "snapshot_id": "snapshot", "source_id": "policy",
                           "title": "Policy", "url": "local://policy", "token_count": 12,
                           "text": "DOCUMENT_CANARY: The reporting lag limit is 5 seconds.",
                           "distance": .1, "text_score": .1, "dense_rank": n, "full_text_rank": n,
                           "rrf_score": .03, "metadata": {"heading_path": ["Atlas"]}} for n in range(1, 6)]
        self.document_search = self.enterContext(patch("rag_workflow_lab.tracing.retrieve_hybrid", return_value=self.documents))
        self.scorer = Mock(return_value=.94)
        self.reranker = {"model_id": "fixture-qwen", "revision": "fixture", "device": "cpu", "dtype": "float32",
                         "max_tokens": 2048, "instruction": "Score the passage."}
        self.client = Mock()
        self.call = {"call_id": "call-lag", "name": "get_replica_lag", "arguments": '{"replica_id":"atlas-replica-01"}'}
        self.state_id = "atlas-lag-v1-b"

    def run_question(self):
        return answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                               "What replay lag is recorded for atlas-replica-01?", self.scorer,
                               mode="threshold_sufficiency", writer=self.writer, reranker_settings=self.reranker,
                               tool_index_id="fixture-tools", replica_state_id=self.state_id)

    def assessment(self, label="S1", *, unavailable=False):
        data = {"status": "insufficient" if unavailable else "sufficient", "reason": "Recorded source check.",
                "evidence": [] if unavailable else [{"source_label": label, "quote": '"replay_lag_seconds": 12'}],
                "missing_information": ["A numeric replay lag is unavailable."] if unavailable else []}
        return response(json.dumps(data))

    def test_rejected_documents_still_use_real_tool_and_trace_all_new_stages(self):
        self.client.responses.create.side_effect = [response(calls=[self.call]), self.assessment(),
                                                   response("Recorded synthetic lag is 12 seconds [S1].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(result["tool_results"][0]["result"]["replay_lag_seconds"], 12)
        self.assertEqual(result["context"], [])
        self.assertEqual([item["tool_name"] for item in result["tool_candidates"]], ["get_replica_lag"])
        self.document_search.assert_called_once()
        rows = self.writer.execute("SELECT name, status, inputs, outputs FROM spans ORDER BY started_at").fetchall()
        spans = {name: (status, inputs, outputs) for name, status, inputs, outputs in rows}
        self.assertEqual(sum(name == "search_documents" for name, *_ in rows), 1)
        for name in ("document_gate", "tool_discovery", "tool_selection", "tool_arguments", "get_replica_lag",
                     "combined_evidence_check", "sufficiency_check", "answer", "answer_citations"):
            self.assertEqual(spans[name][0], "ok")
        names = [name for name, *_ in rows]
        self.assertLess(names.index("get_replica_lag"), names.index("sufficiency_check"))
        self.assertFalse(spans["document_gate"][2]["allowed"])
        self.assertEqual(spans["get_replica_lag"][1]["call_id"], "call-lag")
        self.assertEqual(spans["get_replica_lag"][2]["state_id"], self.state_id)
        self.assertEqual(spans["tool_selection"][1]["tools"][0]["name"], "get_replica_lag")
        for call in self.client.responses.create.call_args_list:
            self.assertNotIn("DOCUMENT_CANARY", call.kwargs["input"])
        trace = self.writer.execute("SELECT status, configuration FROM traces WHERE trace_id=%s", (result["trace_id"],)).fetchone()
        self.assertEqual(trace[0], "ok")
        self.assertTrue(trace[1]["tool_path"]["document_gate_only"])
        self.assertEqual(trace[1]["workflow_version"], "enhanced_tools_v1")

    def test_passing_document_gate_combines_five_documents_with_real_tool_result(self):
        self.scorer.return_value = .95
        self.client.responses.create.side_effect = [response(calls=[self.call]), self.assessment("S6"), response("12 seconds [S6].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(len(result["context"]), 5)
        self.assertEqual([source["kind"] for source in result["sources"]], ["document"] * 5 + ["tool"])
        checker = json.loads(self.client.responses.create.call_args_list[1].kwargs["input"])
        self.assertEqual(checker["sources"], result["sources"])

    def test_null_measurement_is_not_zero_and_abstention_is_traced_as_success(self):
        self.state_id = "atlas-lag-v1-d"
        self.client.responses.create.side_effect = [response(calls=[self.call]), self.assessment(unavailable=True)]
        result = self.run_question()
        self.assertEqual(result["outcome"], "abstained")
        self.assertEqual(result["tool_results"][0]["result"]["status"], "unavailable")
        self.assertIsNone(result["tool_results"][0]["result"]["replay_lag_seconds"])
        self.assertEqual(self.client.responses.create.call_count, 2)
        self.assertIsNone(result["generation"])
        self.assertEqual(self.writer.execute("SELECT status FROM traces").fetchone()[0], "ok")

    def test_invalid_repeat_document_call_fails_before_execution_or_joint_checker(self):
        self.client.responses.create.return_value = response(calls=[{**self.call, "name": "search_documents"}])
        result = self.run_question()
        self.assertEqual(result["outcome"], "error")
        self.document_search.assert_called_once()
        self.client.responses.create.assert_called_once()
        names = dict(self.writer.execute("SELECT name, status FROM spans").fetchall())
        self.assertEqual(names["tool_arguments"], "error")
        self.assertNotIn("get_replica_lag", names)
        self.assertNotIn("combined_evidence_check", names)
        self.assertEqual(self.writer.execute("SELECT status FROM traces").fetchone()[0], "error")


if __name__ == "__main__":
    unittest.main()
