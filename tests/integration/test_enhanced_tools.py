"""Real SQL tools/traces with stubbed models; every write uses session-local tables."""

from importlib import import_module
from hashlib import sha256
import json
import os
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from scripts.import_replica_lag import load_fixture as load_replica_fixture
from scripts.import_table_indexes import load_fixture as load_index_fixture
from scripts.import_query_plans import load_fixture as load_plan_fixture
from scripts.import_backup_runs import load_fixture as load_backup_fixture
from scripts.import_table_schema import load_fixture as load_schema_fixture
from scripts.import_table_statistics import load_fixture as load_statistics_fixture
from scripts.run_agentic_rag import atlas_tools
from scripts.run_evaluation import PRICES, build_workflows
from rag_workflow_lab.evaluation.runner import POLICIES, replay_comparison, run_batch
from rag_workflow_lab.evaluation.records import read_attempt
from rag_workflow_lab.config import load_database_settings, load_settings
from rag_workflow_lab import source_context
from rag_workflow_lab.embeddings import ADAPTER_VERSION, DOCUMENT_PREFIX, NORMALIZATION, QUERY_PREFIX, EmbeddingResult
from rag_workflow_lab.store import (
    save_backup_runs_fixture, save_query_plans_fixture, save_replica_lag_fixture,
    save_table_indexes_fixture, save_table_schema_fixture, save_table_statistics_fixture, save_tool_embeddings,
)
from rag_workflow_lab.tools import backup_run, database, query_plan, retrieval, table_indexes, table_schema, table_statistics
from rag_workflow_lab.workflows.answer_evidence import CHECKLIST_VERSION, PROMPT_VERSION as STATUS_PROMPT_VERSION
from rag_workflow_lab.workflows.enhanced import answer_question
from rag_workflow_lab.workflows.router import answer_question as answer_routed


ROOT = Path(__file__).resolve().parents[2]


def response(text="", calls=()):
    output = []
    for call in calls:
        data = {"type": "function_call", **call}
        output.append(SimpleNamespace(**data, model_dump=lambda data=data, **options: data))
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
        for revision in ("0003_create_replica_lag_tables", "0004_create_tool_embeddings",
                         "0005_create_table_schema_states", "0006_create_table_index_states", "0007_create_query_plan_states",
                         "0008_create_backup_run_states", "0009_create_table_statistics_states"):
            migration = import_module("migrations.versions." + revision)
            with patch.object(migration.op, "execute", side_effect=lambda statement:
                              self.reader.execute(statement.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
                migration.upgrade()
        fixture, digest = load_replica_fixture(ROOT / "data/sandbox/replica_lag_v1.json")
        save_replica_lag_fixture(self.reader, fixture, digest)
        fixture, self.schema_digest = load_schema_fixture(ROOT / "data/sandbox/table_schema_v1.json")
        save_table_schema_fixture(self.reader, fixture, self.schema_digest)
        self.index_fixture, self.index_digest = load_index_fixture(ROOT / "data/sandbox/table_indexes_v1.json")
        save_table_indexes_fixture(self.reader, self.index_fixture, self.index_digest)
        fixture, self.plan_digest = load_plan_fixture(ROOT / "data/sandbox/query_plans_v1.json")
        save_query_plans_fixture(self.reader, fixture, self.plan_digest)
        fixture, self.backup_digest = load_backup_fixture(ROOT / "data/sandbox/backup_runs_v1.json")
        save_backup_runs_fixture(self.reader, fixture, self.backup_digest)
        fixture, self.statistics_digest = load_statistics_fixture(ROOT / "data/sandbox/table_statistics_v1.json")
        save_table_statistics_fixture(self.reader, fixture, self.statistics_digest)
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
                for module in (retrieval, database, table_schema, table_indexes, query_plan, backup_run, table_statistics)]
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
                               mode="threshold", writer=self.writer, reranker_settings=self.reranker,
                               tool_index_id="fixture-tools", replica_state_id=self.state_id)

    def test_router_runs_enhanced_statistics_under_one_trace(self):
        question = "What is the estimated row count of atlas_app.orders?"
        answer = "The recorded estimate is 80,000 rows. [S1]"
        statistics_call = {"name": "get_table_statistics", "call_id": "stats",
                           "arguments": '{"table_name":"atlas_app.orders"}'}
        names = ("router_decision", "tool_selection", "answer")
        usages = [{"total_tokens": value} for value in (31, 80, 100)]
        evidence_answer = response(json.dumps({
            "answer": answer, "missing_evidence_type": None,
            "requirements": [{"fact": "Estimated rows", "source_label": "S1", "quote": '"estimated_rows": 80000'}],
        }))
        responses = [response('{"workflow":"enhanced"}'), response(calls=[statistics_call]), evidence_answer]
        for reply, usage in zip(responses, usages, strict=True):
            reply.usage = SimpleNamespace(model_dump=lambda mode, counts=usage: counts)
        self.client.responses.create.side_effect = responses

        result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                               "fixture-documents", question, question_id="atlas-orders", enhanced_options={
                                   "score_passage": self.scorer, "reranker_settings": self.reranker,
                                   "tool_index_id": "fixture-tools", "statistics_state_id": "atlas-schema-v1-a",
                               })

        self.assertEqual((result["outcome"], result["answer"]), ("answered", answer))
        self.assertEqual(result["tool_results"][0]["result"]["estimated_rows"], 80_000)
        self.assertEqual(result["routing"]["workflow"], "enhanced")
        self.assertEqual(result["citation_validation"]["cited_labels"], ["S1"])
        self.document_search.assert_called_once()
        self.assertEqual(self.client.responses.create.call_count, 3)
        traces = self.writer.execute("SELECT workflow, status, final_answer, configuration FROM traces").fetchall()
        self.assertEqual(len(traces), 1)
        workflow, status, final, config = traces[0]
        self.assertEqual((workflow, status, final), ("routed", "ok", answer))
        self.assertEqual(config["router"]["selected_workflow"], "enhanced")
        self.assertEqual(config["router"]["final_workflow"], "enhanced")
        self.assertEqual(config["router"]["evidence_prompt_version"], CHECKLIST_VERSION)
        self.assertGreaterEqual(config["router"]["elapsed_seconds"], 0)
        self.assertEqual(config["retrieval"]["method"], "hybrid")
        spans = self.writer.execute("""
            SELECT name, kind, usage FROM spans WHERE trace_id = %s ORDER BY started_at
            """, (result["trace_id"],)).fetchall()
        self.assertEqual([name for name, _, _ in spans], [
            "router_decision", "search_documents", "hybrid_retrieval", "rerank", "document_gate",
            "tool_discovery", "tool_selection", "tool_arguments", "get_table_statistics", "answer",
            "answer_evidence_checklist", "answer_citations",
        ])
        self.assertEqual([(name, usage) for name, kind, usage in spans if kind == "llm"],
                         list(zip(names, usages, strict=True)))

    def test_router_runs_agentic_dependent_tools_under_one_trace(self):
        query_id = "Q-ATLAS-CUSTOMER-LOOKUP"
        table_name = "atlas_app.orders"
        question = f"What is the estimated row count of the table scanned by {query_id}?"
        answer = "The query scans atlas_app.orders [S1], which has an estimated 80,000 rows [S2]."
        plan_call = {"name": "explain_query", "call_id": "plan", "arguments": json.dumps({"query_id": query_id})}
        statistics_call = {"name": "get_table_statistics", "call_id": "stats",
                           "arguments": json.dumps({"table_name": table_name})}
        names = ("router_decision", "agentic_turn_1", "agentic_turn_2", "agentic_turn_3")
        usages = [{"total_tokens": value} for value in (31, 80, 120, 100)]
        replies = (response('{"workflow":"agentic"}'), response(calls=[plan_call]),
                   response(calls=[statistics_call]), response(answer))
        for reply, usage in zip(replies, usages, strict=True):
            reply.usage = SimpleNamespace(model_dump=lambda mode, counts=usage: counts)
        self.client.responses.create.side_effect = replies
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings)

        result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                               "fixture-documents", question, question_id="lookup", agentic_registry=registry)

        self.assertEqual((result["outcome"], result["answer"]), ("answered", answer))
        self.assertEqual(result["routing"]["workflow"], "agentic")
        self.assertEqual(result["citation_validation"]["cited_labels"], ["S1", "S2"])
        plan, statistics = result["tool_results"]
        self.assertEqual(plan["result"]["plan"][0]["Plan"]["Plan Rows"], 24)
        self.assertEqual(statistics["result"]["estimated_rows"], 80_000)
        route, first, second, final = [call.kwargs for call in self.client.responses.create.call_args_list]
        self.assertEqual(route["input"], question)
        for turn in (first, second):
            self.assertEqual({tool["name"] for tool in turn["tools"]}, set(registry))
            self.assertEqual(len(turn["tools"]), 7)
        self.assertEqual(json.loads(second["input"][-1]["output"]), {"label": "S1", **plan})
        self.assertEqual(json.loads(final["input"][-1]["output"]), {"label": "S2", **statistics})
        self.document_search.assert_not_called()

        traces = self.writer.execute("SELECT workflow, status, final_answer, configuration FROM traces").fetchall()
        self.assertEqual(len(traces), 1)
        workflow, status, final_answer, config = traces[0]
        self.assertEqual((workflow, status, final_answer), ("routed", "ok", answer))
        self.assertEqual(config["router"]["selected_workflow"], "agentic")
        self.assertEqual(config["controller_prompt_version"], "agentic_controller_v4")
        self.assertEqual(config["max_model_calls"], 5)
        self.assertEqual(set(config["tools"]), set(registry))
        spans = self.writer.execute("""
            SELECT name, kind, usage FROM spans WHERE trace_id = %s ORDER BY started_at
            """, (result["trace_id"],)).fetchall()
        self.assertEqual([span[0] for span in spans], [
            "router_decision", "agentic_turn_1", "explain_query", "agentic_turn_2", "get_table_statistics", "agentic_turn_3",
        ])
        self.assertEqual([(name, usage) for name, kind, usage in spans if kind == "llm"],
                         list(zip(names, usages, strict=True)))

    def test_legacy_router_retries_simple_with_enhanced_only_once(self):
        self.scorer.return_value = .97
        self.documents[1]["text"] = "The exact reporting host is atlas-replica-01."
        insufficient = {
            "answer": "The lag limit is 5 seconds [S1]. The sources do not name the host.",
            "evidence_status": "insufficient_evidence", "missing_evidence_type": "document",
        }
        for question_id, final in (
            ("recovered", {"answer": "The limit is 5 seconds [S1]. The host is atlas-replica-01 [S2].",
                           "evidence_status": "sufficient", "missing_evidence_type": None}),
            ("still-missing", insufficient),
        ):
            with self.subTest(question_id=question_id):
                self.client.reset_mock()
                self.client.responses.create.side_effect = [
                    response('{"workflow":"simple"}'), response(json.dumps(insufficient)), response(json.dumps(final)),
                ]
                with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1]):
                    result = answer_routed(
                        self.reader, self.writer, self.embedder, self.client, self.generator, "fixture-documents",
                        "What are the reporting lag limit and exact host?", run_id="fallback", question_id=question_id,
                        enhanced_options={"score_passage": self.scorer, "reranker_settings": self.reranker},
                        agentic_registry={}, evidence_prompt_version=STATUS_PROMPT_VERSION,
                        simple_document_fallback="enhanced",
                    )
                self.assertEqual(result["answer"], final["answer"])
                self.assertEqual(result["outcome"], "abstained" if final == insufficient else "answered")
                attempt = read_attempt(self.writer, "fallback", "routed", question_id, 0)
                self.assertEqual((attempt["status"], attempt["answer"], attempt["workflow"]),
                                 ("ok", final["answer"], "simple"))
                self.assertEqual(attempt["configuration"]["router"]["final_workflow"], "enhanced")
                self.assertEqual([call["name"] for call in attempt["model_calls"]],
                                 ["router_decision", "answer", "answer"])
                for call in self.client.responses.create.call_args_list[1:]:
                    self.assertEqual(call.kwargs["text"]["format"]["name"], "answer_with_evidence")

    def test_router_retries_enhanced_without_sources_with_agentic(self):
        question = "What replay lag is recorded for atlas-replica-01?"
        answer = "The recorded replay lag is 12 seconds [S1]."
        self.client.responses.create.side_effect = [
            response('{"workflow":"enhanced"}'), response(calls=[self.call]), response(answer),
        ]
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings)
        result = answer_routed(
            self.reader, self.writer, self.embedder, self.client, self.generator, "fixture-documents",
            question, run_id="fallback", question_id="lag",
            enhanced_options={"score_passage": self.scorer, "reranker_settings": self.reranker},
            agentic_registry=registry,
        )
        attempt = read_attempt(self.writer, "fallback", "routed", "lag", 0)
        self.assertEqual((result["answer"], attempt["answer"], attempt["status"]), (answer, answer, "ok"))
        self.assertEqual(attempt["configuration"]["router"]["final_workflow"], "agentic")
        self.assertEqual([call["name"] for call in attempt["model_calls"]],
                         ["router_decision", "agentic_turn_1", "agentic_turn_2"])
        self.assertEqual([tool["name"] for tool in attempt["tools"]], ["search_documents", "get_replica_lag"])

    def test_default_router_retries_simple_document_gap_with_agentic(self):
        self.documents[1]["text"] = "The exact reporting host is atlas-replica-01."
        limit = {"fact": "Lag limit", "source_label": "S1", "quote": "The reporting lag limit is 5 seconds."}
        missing = {"fact": "Exact reporting host", "source_label": None, "quote": None}
        question = "What are the reporting lag limit and exact host?"
        answer = "The limit is 5 seconds and the host is atlas-replica-01 [S1]."
        search_call = {"name": "search_documents", "call_id": "host-search",
                       "arguments": json.dumps({"query": question})}
        self.client.responses.create.side_effect = [
            response('{"workflow":"simple"}'),
            response(json.dumps({"answer": "The limit is 5 seconds [S1]. The exact host is missing.",
                                 "requirements": [limit, missing], "missing_evidence_type": "document"})),
            response(calls=[search_call]), response(answer),
        ]
        search = Mock(return_value=self.documents[:2])
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings, document_search=search)
        with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1]):
            result = answer_routed(
                self.reader, self.writer, self.embedder, self.client, self.generator, "fixture-documents",
                question, run_id="checklist", question_id="host", agentic_registry=registry,
                enhanced_options={"score_passage": self.scorer, "reranker_settings": self.reranker},
            )
        self.assertEqual((result["answer"], result["outcome"]), (answer, "answered"))
        attempt = read_attempt(self.writer, "checklist", "routed", "host", 0)
        routing = attempt["configuration"]["router"]
        self.assertEqual(routing["selected_workflow"], "simple")
        self.assertEqual(routing["final_workflow"], "agentic")
        self.assertEqual(routing["missing_evidence_type"], "document")
        self.assertEqual(routing["evidence_prompt_version"], CHECKLIST_VERSION)
        self.assertEqual([call["name"] for call in attempt["model_calls"]],
                         ["router_decision", "answer", "agentic_turn_1", "agentic_turn_2"])
        self.assertEqual([tool["name"] for tool in attempt["tools"]], ["search_documents"])
        search.assert_called_once_with(question)
        self.document_search.assert_not_called()
        checks = self.writer.execute("""
            SELECT outputs FROM spans WHERE trace_id = %s AND name = 'answer_evidence_checklist' ORDER BY started_at
        """, (result["trace_id"],)).fetchall()
        self.assertEqual([[item["verified"] for item in row["requirements"]] for row, in checks],
                         [[True, False]])

    def test_router_keeps_a_sufficient_simple_answer(self):
        answer = "The limit is 5 seconds [S1]."
        evidence_answer = response(json.dumps({
            "answer": answer, "missing_evidence_type": None,
            "requirements": [{"fact": "Lag limit", "source_label": "S1",
                              "quote": "The reporting lag limit is 5 seconds."}],
        }))
        self.client.responses.create.side_effect = [response('{"workflow":"simple"}'), evidence_answer]
        with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1]):
            result = answer_routed(
                self.reader, self.writer, self.embedder, self.client, self.generator, "fixture-documents",
                "What is the lag limit?", run_id="fallback", question_id="limit", agentic_registry={},
            )
        attempt = read_attempt(self.writer, "fallback", "routed", "limit", 0)
        self.assertEqual((result["answer"], attempt["answer"], attempt["status"]), (answer, answer, "ok"))
        self.assertEqual(attempt["configuration"]["router"]["final_workflow"], "simple")
        self.assertEqual([call["name"] for call in attempt["model_calls"]], ["router_decision", "answer"])
        self.document_search.assert_not_called()

    def test_evidence_aware_router_reuses_complete_simple_chunks(self):
        question = "What is the lag limit?"
        quote = "The reporting lag limit is 5 seconds."
        answer = "The limit is 5 seconds [S1]."
        match = {**self.documents[0], "text": "x" * 800 + "\n" + quote}
        self.client.responses.create.side_effect = [response('{"workflow":"simple"}'), response(json.dumps({
            "answer": answer, "missing_evidence_type": None,
            "requirements": [{"fact": "Lag limit", "source_label": "S1", "quote": quote}],
        }))]
        with patch("rag_workflow_lab.tracing.retrieve", return_value=[match]) as retrieve:
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v7", question_id="limit",
                                   prompt_version="router_v7", agentic_registry={})
        retrieve.assert_called_once_with(self.reader, self.embedder, "fixture-documents", question, limit=5)
        self.assertEqual((result["answer"], result["outcome"]), (answer, "answered"))
        self.assertEqual(self.client.responses.create.call_count, 2)
        routing_request, answer_request = [json.loads(call.kwargs["input"]) for call in self.client.responses.create.call_args_list]
        self.assertNotIn(quote, routing_request["document_candidates"][0]["text"])
        self.assertEqual(answer_request["sources"][0]["text"], match["text"])
        attempt = read_attempt(self.writer, "v7", "routed", "limit", 0)
        self.assertEqual(attempt["configuration"]["router"]["pre_retrieval"]["chunk_ids"], [match["chunk_id"]])
        self.assertTrue(attempt["configuration"]["retrieval"]["reused_router_retrieval"])
        spans = self.writer.execute("SELECT name FROM spans ORDER BY started_at").fetchall()
        self.assertEqual([name for name, in spans], ["router_dense_retrieval", "router_decision", "answer",
                                                      "answer_evidence_checklist", "answer_citations"])

    def test_v8_keeps_agentic_fallback_on_empty_context(self):
        question = "What replay lag is recorded for atlas-replica-01?"
        answer = "The recorded replay lag is 12 seconds [S1]."
        self.client.responses.create.side_effect = [response('{"workflow":"simple"}'), response(calls=[self.call]), response(answer)]
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings)
        with patch("rag_workflow_lab.tracing.retrieve", return_value=[]) as retrieve:
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v8", question_id="lag",
                                   prompt_version="router_v8", agentic_registry=registry)
        retrieve.assert_called_once()
        self.assertEqual((result["answer"], result["routing"]["final_workflow"]), (answer, "agentic"))
        self.assertEqual(self.client.responses.create.call_count, 3)
        self.document_search.assert_not_called()

    def test_reviewed_router_calculates_hypothetical_lag_without_fallback(self):
        question = "A valid observation is 4 seconds. Does it meet the lag limit?"
        payload = json.dumps({"requirements": [{"claim": "Replay lag", "status": "derived", "references": [
            {"source_label": "Q", "quote": "4 seconds", "path": None},
            {"source_label": "S1", "quote": "5 seconds", "path": None},
        ], "calculation": {"operation": "sum", "values": ["4"], "unit": "seconds", "limit": "5",
                           "comparison": "at_most"}}], "missing_evidence_type": None})
        self.client.responses.create.side_effect = [response('{"workflow":"simple"}'), response(payload), response(payload)]
        with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1]) as retrieve:
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v9", question_id="hypothetical",
                                   prompt_version="router_v8", evidence_prompt_version="answer_evidence_v3",
                                   agentic_registry={})
        retrieve.assert_called_once()
        self.assertEqual(result["routing"]["final_workflow"], "simple")
        self.assertIn("Passes the maximum of 5 seconds", result["answer"])
        self.assertEqual(self.client.responses.create.call_count, 3)
        attempt = read_attempt(self.writer, "v9", "routed", "hypothetical", 0)
        self.assertEqual([call["name"] for call in attempt["model_calls"]], ["router_decision", "answer", "answer_review"])

    def test_status_router_accepts_simple_answer_without_review(self):
        payload = json.dumps({"answer": "The limit is 5 seconds. [S1]", "status": "answered"})
        self.client.responses.create.side_effect = [response('{"workflow":"simple"}'), response(payload)]
        with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1]):
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", "What is the lag limit?", run_id="v10", question_id="limit",
                                   prompt_version="router_v8", evidence_prompt_version="answer_status_v1",
                                   agentic_registry={})
        self.assertTrue(result["ok"])
        self.assertEqual(result["answer"], "The limit is 5 seconds. [S1]")
        attempt = read_attempt(self.writer, "v10", "routed", "limit", 0)
        self.assertEqual([call["name"] for call in attempt["model_calls"]], ["router_decision", "answer"])

    def test_status_router_repairs_invalid_citation_once(self):
        wrong = json.dumps({"answer": "The limit is 5 seconds. [S9]", "status": "answered"})
        good = json.dumps({"answer": "The limit is 5 seconds. [S1]", "status": "answered"})
        self.client.responses.create.side_effect = [response('{"workflow":"simple"}'), response(wrong), response(good)]
        with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1]):
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", "What is the lag limit?", run_id="v10", question_id="repair",
                                   prompt_version="router_v8", evidence_prompt_version="answer_status_v1",
                                   agentic_registry={})
        self.assertEqual(result["answer"], "The limit is 5 seconds. [S1]")
        self.assertEqual(result["routing"]["final_workflow"], "simple")
        attempt = read_attempt(self.writer, "v10", "routed", "repair", 0)
        self.assertEqual([call["name"] for call in attempt["model_calls"]],
                         ["router_decision", "answer", "answer_review"])

    def test_status_router_fallback_uses_model_status_and_preserves_evidence(self):
        question = "What is the lag limit and observed lag for atlas-replica-01?"
        first = json.dumps({"answer": "The limit is 5 seconds. [S1] The observation is missing.",
                            "status": "insufficient_evidence"})
        final = json.dumps({"answer": "The limit is 5 seconds [S1] and observed lag is 12 seconds [S2].",
                            "status": "answered"})
        self.client.responses.create.side_effect = [response('{"workflow":"simple"}'), response(first),
                                                   response(calls=[self.call]), response(final)]
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings)
        with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1]):
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v10", question_id="fallback",
                                   prompt_version="router_v8", evidence_prompt_version="answer_status_v1",
                                   agentic_registry=registry)
        self.assertTrue(result["ok"])
        self.assertEqual(result["routing"]["final_workflow"], "agentic")
        self.assertIn("12 seconds [S2]", result["answer"])
        attempt = read_attempt(self.writer, "v10", "routed", "fallback", 0)
        self.assertEqual([call["name"] for call in attempt["model_calls"]],
                         ["router_decision", "answer", "agentic_turn_1", "agentic_turn_2"])
        request = self.client.responses.create.call_args_list[2].kwargs
        self.assertEqual(request["text"]["format"]["name"], "answer_with_status")
        self.assertIn("tools", request)
        self.assertEqual(json.loads(request["input"][0]["content"])["sources"][0]["label"], "S1")

    def test_status_router_finishes_agentic_abstention_without_second_fallback(self):
        final = json.dumps({"answer": "The requested detail is unavailable. [S1]",
                            "status": "insufficient_evidence"})
        self.client.responses.create.side_effect = [response('{"workflow":"agentic"}'),
                                                   response(calls=[self.call]), response(final)]
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings)
        with patch("rag_workflow_lab.tracing.retrieve", return_value=[]):
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", "What detail is recorded for atlas-replica-01?",
                                   run_id="v10", question_id="abstain", prompt_version="router_v8",
                                   evidence_prompt_version="answer_status_v1", agentic_registry=registry)
        self.assertEqual(result["outcome"], "abstained")
        self.assertEqual(result["routing"]["final_workflow"], "agentic")
        self.assertEqual(result["answer"], "The requested detail is unavailable. [S1]")
        attempt = read_attempt(self.writer, "v10", "routed", "abstain", 0)
        self.assertEqual([call["name"] for call in attempt["model_calls"]],
                         ["router_decision", "agentic_turn_1", "agentic_turn_2"])

    def test_v11_direct_agentic_uses_router_evidence_to_ground_tool_call(self):
        question = "What is the recorded customer row estimate?"
        chunk = {**self.documents[0], "text": "The customer table is atlas_app.customers."}
        requirements = [
            {"fact": "Customer table name", "supported": True, "evidence_type": "document",
             "source_labels": ["S1"], "detail": "atlas_app.customers", "search_query": ""},
            {"fact": "Recorded customer row estimate", "supported": False, "evidence_type": "sandbox_record",
             "source_labels": [], "detail": "The estimate requires a frozen record.", "search_query": ""},
        ]
        decision = json.dumps({"workflow": "agentic", "requirements": requirements})
        call = {"name": "get_table_statistics", "call_id": "stats", "arguments": '{"table_name":"atlas_app.customers"}'}
        final = json.dumps({"answer": "The estimate is 12,000 rows. [S2]", "status": "answered"})
        self.client.responses.create.side_effect = [response(decision), response(calls=[call]), response(final)]
        with (patch("scripts.run_agentic_rag.get_embedding_index"),
              patch("rag_workflow_lab.tracing.retrieve_hybrid", return_value=[chunk]) as retrieve):
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v11", question_id="customer",
                                   prompt_version="router_v11", agentic_registry=atlas_tools(self.reader, self.embedder.settings),
                                   router_rerank_options={"score_passage": self.scorer, "reranker_settings": self.reranker})
        retrieve.assert_called_once()
        self.assertEqual(result["answer"], "The estimate is 12,000 rows. [S2]")
        self.assertEqual(result["tool_results"][0]["result"]["estimated_rows"], 12000)
        attempt = read_attempt(self.writer, "v11", "routed", "customer", 0)
        self.assertEqual(attempt["rejected_tool_calls"], 0)
        self.assertEqual(attempt["configuration"]["router"]["agentic_initial_chunk_ids"], [chunk["chunk_id"]])
        self.assertEqual(attempt["configuration"]["answer_evidence_version"], "answer_status_v2")
        self.assertEqual([call["name"] for call in attempt["model_calls"]], ["router_decision", "agentic_turn_1", "agentic_turn_2"])
        first_request = self.client.responses.create.call_args_list[1].kwargs
        payload = json.loads(first_request["input"][0]["content"])
        self.assertEqual(payload["sources"][0]["text"], chunk["text"])
        self.assertEqual(payload["question_requirements"], requirements)
        self.assertIn("opening verdict and final conclusion agree", first_request["instructions"])

    def test_v11_can_answer_from_initial_chunks_with_no_extra_model_or_tool_call(self):
        question = "What is the lag limit?"
        requirements = [{"fact": "Lag limit", "supported": True, "evidence_type": "document",
                         "source_labels": ["S1"], "detail": "5 seconds", "search_query": ""}]
        answer = json.dumps({"answer": "The limit is 5 seconds. [S1]", "status": "answered"})
        documents = [{**self.documents[0], "chunk_id": f"candidate-{n}",
                      "text": f"Candidate {n}. The lag limit is 5 seconds."} for n in range(1, 11)]
        expected = [item["chunk_id"] for item in reversed(documents[5:])]
        for workflow in ("simple", "agentic"):
            with self.subTest(workflow=workflow):
                self.client.responses.create.reset_mock()
                decision = json.dumps({"workflow": workflow, "requirements": requirements})
                self.client.responses.create.side_effect = [response(decision), response(answer)]
                scorer = Mock(side_effect=[n / 100 for n in range(1, 11)])
                with patch("rag_workflow_lab.tracing.retrieve_hybrid", return_value=documents) as retrieve:
                    result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                           "fixture-documents", question, run_id="v11", question_id=workflow,
                                           prompt_version="router_v11", agentic_registry={},
                                           router_rerank_options={"score_passage": scorer, "reranker_settings": self.reranker})
                retrieve.assert_called_once()
                self.assertEqual(retrieve.call_args.kwargs["limit"], 10)
                self.assertEqual(scorer.call_count, 10)
                self.assertEqual(result["routing"]["pre_retrieval"]["chunk_ids"], expected)
                self.assertEqual(result["routing"]["pre_retrieval"]["method"], "hybrid_reranked")
                routing_request = self.client.responses.create.call_args_list[0].kwargs
                candidates = json.loads(routing_request["input"])["document_candidates"]
                self.assertEqual([item["text"] for item in candidates],
                                 [item["text"] for item in reversed(documents[5:])])
                self.assertEqual(result["answer"], "The limit is 5 seconds. [S1]")
                self.assertEqual(result["routing"]["final_workflow"], workflow)
                self.assertEqual(self.client.responses.create.call_count, 2)
                attempt = read_attempt(self.writer, "v11", "routed", workflow, 0)
                self.assertEqual(attempt["tools"], [])
                span_input, span_output = self.writer.execute(
                    "SELECT inputs, outputs FROM spans WHERE trace_id=%s AND name='router_rerank'",
                    (result["trace_id"],)).fetchone()
                self.assertEqual(len(span_input["candidates"]), 10)
                self.assertEqual(span_output["selected_chunk_ids"], expected)
                self.assertEqual(span_output["ranking"][0]["rrf_rank"], 10)

    def test_v11_passes_focused_document_gap_to_agentic(self):
        question = "What is the backup verification procedure?"
        requirements = [{"fact": "Backup verification procedure", "supported": False,
                         "evidence_type": "document", "source_labels": [],
                         "detail": "Only the replica policy was found.", "search_query": "backup checksum verification"}]
        decision = json.dumps({"workflow": "agentic", "requirements": requirements})
        final = json.dumps({"answer": "The procedure is unavailable in the supplied evidence.",
                            "status": "insufficient_evidence"})
        self.client.responses.create.side_effect = [response(decision), response(final)]
        with patch("rag_workflow_lab.tracing.retrieve_hybrid", return_value=self.documents[:1]):
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v11", question_id="gap",
                                   prompt_version="router_v11", agentic_registry={},
                                   router_rerank_options={"score_passage": self.scorer, "reranker_settings": self.reranker})
        payload = json.loads(self.client.responses.create.call_args_list[1].kwargs["input"][0]["content"])
        self.assertEqual(payload["question_requirements"], requirements)
        self.assertEqual(result["routing"]["final_workflow"], "agentic")
        self.assertEqual(self.client.responses.create.call_count, 2)

    def test_v11_simple_uses_requirements_and_falls_back_on_missing_evidence(self):
        question = "What is the lag limit and recorded lag for atlas-replica-01?"
        # Simulate Luna incorrectly classifying a recorded fact as a supported document fact.
        requirements = [
            {"fact": "Policy limit", "supported": True, "evidence_type": "document",
             "source_labels": ["S1"], "detail": "5 seconds", "search_query": ""},
            {"fact": "Recorded lag", "supported": True, "evidence_type": "document",
             "source_labels": ["S1"], "detail": "Claimed recorded lag", "search_query": ""},
        ]
        decision = json.dumps({"workflow": "simple", "requirements": requirements})
        first = json.dumps({"answer": "The limit is 5 seconds [S1]. The observation is missing.",
                            "status": "insufficient_evidence"})
        final = json.dumps({"answer": "The limit is 5 seconds [S1] and observed lag is 12 seconds [S2].",
                            "status": "answered"})
        self.client.responses.create.side_effect = [response(decision), response(first), response(calls=[self.call]), response(final)]
        with (patch("scripts.run_agentic_rag.get_embedding_index"),
              patch("rag_workflow_lab.tracing.retrieve_hybrid", return_value=self.documents[:1]) as retrieve):
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v11", question_id="fallback",
                                   prompt_version="router_v11", agentic_registry=atlas_tools(self.reader, self.embedder.settings),
                                   router_rerank_options={"score_passage": self.scorer, "reranker_settings": self.reranker})
        retrieve.assert_called_once()
        self.assertEqual(result["routing"]["final_workflow"], "agentic")
        self.assertTrue(result["ok"])
        requests = self.client.responses.create.call_args_list
        self.assertEqual(len(requests), 4)
        simple_request = requests[1].kwargs
        agentic_payload = json.loads(requests[2].kwargs["input"][0]["content"])
        expected = requirements
        self.assertEqual(json.loads(simple_request["input"])["question_requirements"], expected)
        self.assertIn("opening verdict and final conclusion agree", simple_request["instructions"])
        self.assertEqual(agentic_payload["question_requirements"], expected)
        self.assertEqual(agentic_payload["sources"][0]["label"], "S1")
        attempt = read_attempt(self.writer, "v11", "routed", "fallback", 0)
        self.assertEqual([call["name"] for call in attempt["model_calls"]],
                         ["router_decision", "answer", "agentic_turn_1", "agentic_turn_2"])

    def run_joint_question(self, question, decision, *responses, registry=None):
        self.client.responses.create.side_effect = [response(json.dumps(decision)), *responses]
        with patch("rag_workflow_lab.tracing.retrieve_hybrid", return_value=self.documents[:1]):
            result = answer_routed(
                self.reader, self.writer, self.embedder, self.client, self.generator,
                "fixture-documents", question, run_id="v11-joint", question_id="joint",
                prompt_version="router_v11_joint", agentic_registry=registry,
                router_rerank_options={"score_passage": self.scorer, "reranker_settings": self.reranker},
            )
        return result, read_attempt(self.writer, "v11-joint", "routed", "joint", 0)

    def test_v11_joint_simple_answers_in_the_routing_request(self):
        requirement = {"fact": "Lag limit", "supported": True, "evidence_type": "document",
                       "source_labels": ["S1"], "detail": "5 seconds", "search_query": ""}
        decision = {"workflow": "simple", "requirements": [requirement],
                    "answer": "The limit is 5 seconds. [S1]", "status": "answered"}
        result, attempt = self.run_joint_question("What is the lag limit?", decision)
        self.assertEqual(result["answer"], decision["answer"])
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(result["sources"][0]["label"], "S1")
        self.assertTrue(result["routing"]["joint_answer"])
        self.assertEqual(attempt["configuration"]["answer_prompt"]["source"], "router_decision")
        self.assertEqual([call["name"] for call in attempt["model_calls"]], ["router_decision"])
        self.client.responses.create.assert_called_once()
        schema = self.client.responses.create.call_args.kwargs["text"]["format"]["schema"]
        self.assertEqual(schema["required"], ["workflow", "requirements", "answer", "status"])

    def test_v11_joint_repairs_invalid_citations_without_regenerating_valid_answers(self):
        requirement = {"fact": "Lag limit", "supported": True, "evidence_type": "document",
                       "source_labels": ["S1"], "detail": "5 seconds", "search_query": ""}
        decision = {"workflow": "simple", "requirements": [requirement],
                    "answer": "The limit is 5 seconds. [S9]", "status": "answered"}
        final = json.dumps({"answer": "The limit is 5 seconds. [S1]", "status": "answered"})
        result, attempt = self.run_joint_question("What is the lag limit?", decision, response(final))
        self.assertEqual(result["answer"], "The limit is 5 seconds. [S1]")
        self.assertEqual([call["name"] for call in attempt["model_calls"]], ["router_decision", "answer_review"])

    def test_v11_joint_insufficient_answer_reuses_evidence_in_agentic_fallback(self):
        requirement = {"fact": "Lag detail", "supported": True, "evidence_type": "document",
                       "source_labels": ["S1"], "detail": "A lag policy is available.", "search_query": ""}
        decision = {"workflow": "simple", "requirements": [requirement],
                    "answer": "The policy limit is 5 seconds [S1]; the observation is missing.",
                    "status": "insufficient_evidence"}
        final = json.dumps({"answer": "The observed lag is 12 seconds. [S2]", "status": "answered"})
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings)
            result, attempt = self.run_joint_question(
                "What is the observed lag for atlas-replica-01?", decision,
                response(calls=[self.call]), response(final), registry=registry,
            )
        self.assertEqual(result["routing"]["final_workflow"], "agentic")
        payload = json.loads(self.client.responses.create.call_args_list[1].kwargs["input"][0]["content"])
        self.assertEqual(payload["candidate_answer"], decision["answer"])
        self.assertEqual(payload["question_requirements"], [requirement])
        self.assertEqual([call["name"] for call in attempt["model_calls"]],
                         ["router_decision", "agentic_turn_1", "agentic_turn_2"])

    def test_v11_joint_discards_answer_if_requirements_need_a_sandbox_tool(self):
        requirement = {"fact": "Observed lag", "supported": True, "evidence_type": "sandbox_record",
                       "source_labels": ["S1"], "detail": "The document gives a limit.", "search_query": ""}
        decision = {"workflow": "simple", "requirements": [requirement],
                    "answer": "The observed lag is 5 seconds. [S1]", "status": "answered"}
        final = json.dumps({"answer": "The observed lag is 12 seconds. [S2]", "status": "answered"})
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings)
            result, attempt = self.run_joint_question(
                "What is the observed lag for atlas-replica-01?", decision,
                response(calls=[self.call]), response(final), registry=registry,
            )
        self.assertEqual(result["routing"]["selected_workflow"], "agentic")
        self.assertFalse(result["routing"]["joint_answer"])
        self.assertEqual(result["answer"], "The observed lag is 12 seconds. [S2]")
        self.assertEqual([call["name"] for call in attempt["model_calls"]],
                         ["router_decision", "agentic_turn_1", "agentic_turn_2"])

    def test_v10_standalone_uses_matching_simple_and_agentic_status_policy(self):
        question = "What is the observed lag for atlas-replica-01?"
        missing = json.dumps({"answer": "No observation in the documents.", "status": "insufficient_evidence"})
        answer = "The observed lag is 12 seconds. [S1]"
        final = json.dumps({"answer": answer, "status": "answered"})
        self.client.responses.create.side_effect = [response(missing), response(calls=[self.call]), response(final)]
        with (patch("scripts.run_agentic_rag.get_embedding_index"),
              patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1])):
            workflows = build_workflows(self.reader, self.writer, self.embedder, self.client, self.generator,
                                        self.scorer, self.reranker, status_mode=True)
            simple = workflows["simple"](question, run_id="matched-v10", question_id="lag")
            agentic = workflows["agentic"](question, run_id="matched-v10", question_id="lag")
        self.assertEqual(simple["outcome"], "abstained")
        self.assertEqual((agentic["outcome"], agentic["answer"]), ("answered", answer))
        simple_record = read_attempt(self.writer, "matched-v10", "simple", "lag", 0)
        agentic_record = read_attempt(self.writer, "matched-v10", "agentic", "lag", 0)
        self.assertEqual(simple_record["configuration"]["answer_prompt"]["evidence_version"], "answer_status_v1")
        self.assertEqual(agentic_record["configuration"]["answer_evidence_version"], "answer_status_v1")
        self.assertEqual(agentic_record["configuration"]["controller_prompt_version"], "agentic_controller_v5")
        self.assertEqual(self.client.responses.create.call_count, 3)

    def test_reviewed_fallback_preserves_chunks_and_adds_actual_tool_result(self):
        question = "What is the policy limit and the observed lag for atlas-replica-01?"
        limit = {"claim": "The reporting lag limit is 5 seconds.", "status": "supported", "references": [
            {"source_label": "S1", "quote": "The reporting lag limit is 5 seconds.", "path": None},
        ], "calculation": None}
        missing = {"claim": "The recorded lag needs a sandbox lookup.", "status": "missing",
                   "references": [], "calculation": None}
        observed = {"claim": "The recorded lag is 12 seconds.", "status": "supported", "references": [
            {"source_label": "S2", "quote": "12.0", "path": "/result/replay_lag_seconds"},
        ], "calculation": None}
        first = json.dumps({"requirements": [limit, missing], "missing_evidence_type": "sandbox"})
        final = json.dumps({"requirements": [limit, observed], "missing_evidence_type": None})
        self.client.responses.create.side_effect = [response('{"workflow":"simple"}'), response(first), response(first),
                                                   response(calls=[self.call]), response("Limit 5 and observed 12."), response(final)]
        with patch("scripts.run_agentic_rag.get_embedding_index"):
            registry = atlas_tools(self.reader, self.embedder.settings)
        with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents[:1]) as retrieve:
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v9", question_id="fallback",
                                   prompt_version="router_v8", evidence_prompt_version="answer_evidence_v3",
                                   agentic_registry=registry)
        retrieve.assert_called_once()
        self.assertEqual(result["routing"]["final_workflow"], "agentic")
        self.assertTrue(result["ok"])
        self.assertIn("The reporting lag limit is 5 seconds. [S1]", result["answer"])
        self.assertIn("The recorded lag is 12 seconds. [S2]", result["answer"])
        self.assertEqual(result["routing"]["fallback_evidence"]["chunk_ids"], [self.documents[0]["chunk_id"]])
        controller_input = json.loads(self.client.responses.create.call_args_list[3].kwargs["input"][0]["content"])
        self.assertEqual(controller_input["sources"][0]["text"], self.documents[0]["text"])
        self.assertIn("candidate_answer", controller_input)

    def test_reviewed_enhanced_repairs_tool_quote_without_fallback(self):
        self.scorer.return_value = .99
        question = "What is the recorded replay lag for atlas-replica-01?"
        item = {"claim": "The recorded replay lag is 12 seconds.", "status": "supported", "calculation": None,
                "references": [{"source_label": "S6", "quote": '"replay_lag_seconds": ... 12', "path": None}]}
        repaired = {**item, "references": [{"source_label": "S6", "quote": "12.0",
                                            "path": "/result/replay_lag_seconds"}]}
        initial = json.dumps({"requirements": [item], "missing_evidence_type": None})
        final = json.dumps({"requirements": [repaired], "missing_evidence_type": None})
        self.client.responses.create.side_effect = [response('{"workflow":"enhanced"}'), response(calls=[self.call]),
                                                   response(initial), response(final)]
        with patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents):
            result = answer_routed(self.reader, self.writer, self.embedder, self.client, self.generator,
                                   "fixture-documents", question, run_id="v7-repaired", question_id="lag",
                                   prompt_version="router_v7", evidence_prompt_version="answer_evidence_v3",
                                   enhanced_options={"score_passage": self.scorer, "reranker_settings": self.reranker,
                                                     "tool_index_id": "fixture-tools", "replica_state_id": self.state_id},
                                   agentic_registry={})
        self.assertEqual(result["routing"]["final_workflow"], "enhanced")
        self.assertEqual(result["answer"], "The recorded replay lag is 12 seconds. [S6]")
        self.assertEqual(self.client.responses.create.call_count, 4)

    def test_evaluation_batch_records_all_four_real_workflow_paths(self):
        question = "What is the estimated row count of atlas_app.orders?"
        answer = "The recorded estimate is 80,000 rows. [S1]"
        call = {"name": "get_table_statistics", "call_id": "stats",
                "arguments": '{"table_name":"atlas_app.orders"}'}
        replies = [response("The documents do not give a row estimate. [S1]"),
                   response(calls=[call]), response(answer), response(calls=[call]), response(answer),
                   response('{"workflow":"agentic"}'), response(calls=[call]), response(answer)]
        for reply in replies:
            reply.usage = SimpleNamespace(model_dump=lambda mode: {"input_tokens": 10, "output_tokens": 2,
                                                                  "total_tokens": 12})
        self.client.responses.create.side_effect = replies

        with (TemporaryDirectory() as directory,
              patch("scripts.run_evaluation.TOOL_INDEX_ID", "fixture-tools"),
              patch("scripts.run_agentic_rag.get_embedding_index"),
              patch("rag_workflow_lab.tracing.retrieve", return_value=self.documents)):
            workflows = build_workflows(self.reader, self.writer, self.embedder, self.client, self.generator,
                                        self.scorer, self.reranker)
            labels = {"P01": {"group": "direct_tool", "expected_abstention": False}}
            path = run_batch(self.writer, {"P01": question}, workflows, Path(directory) / "batch",
                             {"prices": PRICES}, case_labels=labels)
            saved = json.loads(path.read_text(encoding="utf-8"))
            judgments = json.loads(path.with_name("judgments.json").read_text(encoding="utf-8"))
            runtime = json.loads(path.with_name("runtime_summary.json").read_text(encoding="utf-8"))

        self.assertEqual(self.client.responses.create.call_count, 8)
        self.assertEqual(set(saved["policies"]), set(POLICIES))
        self.assertEqual([saved["policies"][policy]["P01"]["workflow"] for policy in POLICIES],
                         ["simple", "enhanced", "agentic", "agentic"])
        self.assertEqual(judgments, {policy: {"P01": {"full_correctness": None, "abstained": None}}
                                     for policy in POLICIES})
        self.assertEqual(saved["questions"]["P01"], {"question": question, **labels["P01"]})
        self.assertEqual(runtime["router_routes"], {"agentic": 1})
        self.assertEqual(runtime["router_overhead"]["tokens"], 12)
        self.assertIn("llm", runtime["summary"]["routed"]["component_seconds"])
        self.assertNotIn("accuracy", runtime["summary"]["routed"])
        for policy in ("enhanced", "agentic", "routed"):
            record = saved["policies"][policy]["P01"]
            self.assertEqual((record["status"], record["outcome"], record["answer"]), ("ok", "answered", answer))
            self.assertEqual(record["tools"][-1]["output"]["estimated_rows"], 80_000)
            self.assertGreaterEqual(record["tools"][-1]["elapsed_seconds"], 0)
        self.assertEqual(self.writer.execute("SELECT count(*) FROM traces WHERE run_id='batch'").fetchone(), (4,))
        scored = {policy: {"P01": {"full_correctness": int(policy != "simple"), "abstained": policy == "simple"}}
                  for policy in POLICIES}
        summary = replay_comparison(saved, scored)["summary"]
        self.assertEqual(summary["simple"]["abstention"]["false_positives"], 1)
        self.assertEqual(summary["routed"]["accuracy"], 1)

    def prepare_source_metadata(self, support_index="fixture-documents"):
        quote = "Job ATLAS-BACKUP-DAILY covers atlas_telemetry."
        self.reader.read_only = False
        self.reader.execute("CREATE TEMP TABLE source_snapshots (snapshot_id TEXT, source_id TEXT, sha256 TEXT)")
        self.reader.execute("CREATE TEMP TABLE chunks (chunk_id TEXT, snapshot_id TEXT, text TEXT)")
        self.reader.execute("CREATE TEMP TABLE chunk_embeddings (index_id TEXT, chunk_id TEXT)")
        self.reader.execute("INSERT INTO source_snapshots VALUES ('backup-snapshot', 'LOCAL-BACKUP', %s)", ("a" * 64,))
        self.reader.execute("INSERT INTO chunks VALUES ('identity', 'backup-snapshot', %s)", (quote,))
        self.reader.execute("INSERT INTO chunk_embeddings VALUES (%s, 'identity')", (support_index,))
        self.reader.commit()
        self.reader.read_only = True
        directory = self.enterContext(TemporaryDirectory())
        path = Path(directory) / "source_metadata.json"
        path.write_text(json.dumps({"schema_version": 1, "version": source_context.VERSION, "sources": [{
            "source_id": "LOCAL-BACKUP", "snapshot_id": "backup-snapshot", "source_sha256": "a" * 64,
            "identities": [{"kind": "backup_job", "value": "ATLAS-BACKUP-DAILY", "evidence_chunk_id": "identity",
                            "evidence_text_sha256": sha256(quote.encode()).hexdigest(), "quote": quote}],
        }]}))
        self.enterContext(patch.object(source_context, "METADATA_PATH", path))
        self.document_search.return_value = [{**self.documents[0], "snapshot_id": "backup-snapshot",
                                            "source_id": "LOCAL-BACKUP", "text": "Completion target is 02:00 UTC."}]
        self.scorer.return_value = .99

    def test_verified_source_identity_enables_the_original_backup_question(self):
        self.prepare_source_metadata()
        refs = json.loads((ROOT / "data/evaluation/dev/backup_run_questions_v1.json").read_text())
        case = next(case for case in refs["cases"] if case["id"] == "BK02")
        call, = case["expected_tool_calls"]
        self.client.responses.create.side_effect = [
            response(calls=[{**call, "call_id": "backup", "arguments": json.dumps(call["arguments"])}]),
            response("The synthetic backup finished 12 minutes late. [S1][S2]"),
        ]
        result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                 case["question"], self.scorer, mode="threshold", writer=self.writer,
                                 reranker_settings=self.reranker, tool_index_id="fixture-tools", backup_state_id="atlas-backups-v1-a")
        self.assertEqual(result["outcome"], "answered")
        self.assertNotIn("source_context", result["retrieved_chunks"][0])
        selector, answer = [json.loads(call.kwargs["input"]) for call in self.client.responses.create.call_args_list]
        self.assertEqual(selector["sources"][0]["source_context"], answer["sources"][0]["source_context"])
        self.assertEqual(result["tool_results"][0]["result"], case["expected_result"])
        metadata, = self.writer.execute("SELECT outputs FROM spans WHERE name='source_context'").fetchone()
        self.assertEqual(metadata["contexts"]["backup-snapshot"], result["context"][0]["source_context"])
        self.assertTrue(result["citation_validation"]["valid"])
        self.document_search.assert_called_once()

    def test_source_support_outside_the_selected_index_fails_before_hosted_calls(self):
        self.prepare_source_metadata(support_index="other-index")
        with self.assertRaisesRegex(ValueError, "pinned snapshot"):
            answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                            "Did the daily backup succeed on 2026-11-29?", self.scorer, mode="threshold",
                            writer=self.writer, reranker_settings=self.reranker, tool_index_id="fixture-tools",
                            backup_state_id="atlas-backups-v1-a")
        self.client.responses.create.assert_not_called()
        self.assertEqual(self.writer.execute("SELECT status FROM spans WHERE name='source_context'").fetchone(), ("error",))

    def test_statistics_cases_preserve_values_joint_evidence_and_traces(self):
        refs = json.loads((ROOT / "data/evaluation/dev/table_statistics_questions_v1.json").read_text())
        self.assertEqual(self.statistics_digest, refs["fixture"]["sha256"])
        for case in refs["cases"]:
            with self.subTest(case=case["id"]):
                self.client.reset_mock()
                self.document_search.reset_mock()
                documents = ([{**self.documents[0], "text": "\n".join(case["document_quotes"])}]
                             if case.get("document_quotes") else [])
                self.document_search.return_value = documents
                self.scorer.return_value = .99
                calls = case["expected_tool_calls"]
                raw = [{**call, "call_id": f"stats-{i}", "arguments": json.dumps(call["arguments"])}
                       for i, call in enumerate(calls)]
                citations = " ".join(f"[S{i}]" for i in range(1, len(documents) + len(calls) + 1))
                self.client.responses.create.side_effect = ([response(calls=raw), response(f"Stub {citations}.")]
                                                            if calls else [response("The table is unresolved.")])
                result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                         case["question"], self.scorer, mode="threshold", writer=self.writer,
                                         reranker_settings=self.reranker, tool_index_id="fixture-tools",
                                         **case["runtime_context"])
                self.assertEqual(result["workflow_version"], "enhanced_tools_v8")
                self.assertEqual(result["outcome"], "answered" if calls else "abstained")
                self.assertEqual(self.client.responses.create.call_count, 2 if calls else 1)
                self.document_search.assert_called_once()
                if not calls:
                    self.assertEqual(result["tool_results"], [])
                    continue
                results = {row["tool_name"]: row for row in result["tool_results"]}
                self.assertEqual(set(results), {call["name"] for call in calls})
                self.assertEqual(results["get_table_statistics"]["result"], case["expected_result"])
                self.assertEqual(result["generation"]["prompt_version"], "answer_tools_v6")
                self.assertIn("fresh exact COUNT(*)", result["generation"]["instructions"])
                if "expected_plan_evidence" in case:
                    plan = results["explain_query"]["result"]["plan"][0]["Plan"]
                    self.assertEqual(plan["Plan Rows"], case["expected_plan_evidence"]["plan_rows"])
                if "expected_index_names" in case:
                    self.assertEqual([index["name"] for index in results["list_table_indexes"]["result"]["indexes"]],
                                     case["expected_index_names"])
                for source in result["sources"]:
                    if source["kind"] == "tool":
                        self.assertEqual(json.loads(source["text"]), results[source["tool_name"]])
                        self.assertIn(source["label"], result["citation_validation"]["cited_labels"])
                inputs, outputs = self.writer.execute(
                    "SELECT inputs, outputs FROM spans WHERE trace_id=%s AND name='get_table_statistics'", (result["trace_id"],),
                ).fetchone()
                self.assertEqual(inputs["provenance"]["fixture_sha256"], self.statistics_digest)
                self.assertEqual(inputs["provenance"]["record_origin"], "authored")
                self.assertEqual(outputs, case["expected_result"])

    def test_backup_cases_preserve_sql_results_and_citation_sources(self):
        refs = json.loads((ROOT / "data/evaluation/dev/backup_run_questions_v1.json").read_text())
        self.assertEqual(self.backup_digest, refs["fixture"]["sha256"])
        policy = (ROOT / refs["document_source"]["path"]).read_text()
        for case in refs["cases"]:
            with self.subTest(case=case["id"]):
                self.client.reset_mock()
                self.document_search.reset_mock()
                documents = [{**self.documents[0], "text": policy}] if case.get("use_policy") else []
                self.document_search.return_value = documents
                self.scorer.return_value = .99
                calls = case["expected_tool_calls"]
                raw = [{**call, "call_id": "backup-call", "arguments": json.dumps(call["arguments"])} for call in calls]
                label = f"S{len(documents) + 1}"
                self.client.responses.create.side_effect = ([response(calls=raw), response(f"Stub [{label}].")]
                                                            if calls else [response("A required argument is missing.")])
                result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                         case["question"], self.scorer, mode="threshold", writer=self.writer,
                                         reranker_settings=self.reranker, tool_index_id="fixture-tools",
                                         backup_state_id=case["runtime_context"]["backup_state_id"])
                self.assertEqual(result["workflow_version"], "enhanced_tools_v7")
                self.assertEqual(result["outcome"], "answered" if calls else "abstained")
                self.assertEqual(self.client.responses.create.call_count, 2 if calls else 1)
                self.document_search.assert_called_once()
                if not calls:
                    self.assertEqual(result["tool_results"], [])
                    continue
                result_call, = result["tool_results"]
                self.assertEqual(result_call["result"], case["expected_result"])
                self.assertEqual(result["generation"]["prompt_version"], "answer_tools_v5")
                self.assertIn("A succeeded run can be late", result["generation"]["instructions"])
                source = next(row for row in result["sources"] if row["kind"] == "tool")
                self.assertEqual(json.loads(source["text"]), result_call)
                self.assertEqual(source["label"], label)
                self.assertTrue(result["citation_validation"]["valid"])
                inputs, outputs = self.writer.execute(
                    "SELECT inputs, outputs FROM spans WHERE trace_id=%s AND name='get_backup_run'", (result["trace_id"],),
                ).fetchone()
                self.assertEqual(inputs["arguments"], calls[0]["arguments"])
                self.assertEqual(inputs["provenance"]["fixture_sha256"], self.backup_digest)
                self.assertEqual(outputs, case["expected_result"])

    def test_query_plan_cases_use_sql_states_and_cited_sources(self):
        refs = json.loads((ROOT / "data/evaluation/dev/query_plan_questions_v1.json").read_text())
        self.assertEqual(self.plan_digest, refs["fixture"]["sha256"])
        for case in refs["cases"]:
            with self.subTest(case=case["id"]):
                self.client.reset_mock()
                self.document_search.reset_mock()
                documents = []
                if quote := case.get("document_quote"):
                    self.assertIn(quote, (ROOT / refs["document_source"]["path"]).read_text())
                    documents = [{**self.documents[0], "text": quote}]
                self.document_search.return_value = documents
                self.scorer.return_value = .99
                calls = case["expected_tool_calls"]
                raw = [{**call, "call_id": f"plan-{i}", "arguments": json.dumps(call["arguments"])}
                       for i, call in enumerate(calls)]
                citations = " ".join(f"[S{i}]" for i in range(1, len(documents) + len(calls) + 1))
                self.client.responses.create.side_effect = ([response(calls=raw), response(f"Stub {citations}.")]
                                                            if calls else [response("No eligible query ID.")])
                result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                         case["question"], self.scorer, mode="threshold", writer=self.writer,
                                         reranker_settings=self.reranker, tool_index_id="fixture-tools",
                                         plan_state_id=case["runtime_context"]["plan_state_id"],
                                         table_index_state_id=case.get("table_index_state_id"))
                self.assertEqual(result["workflow_version"], "enhanced_tools_v5")
                self.assertEqual(result["outcome"], "answered" if calls else "abstained")
                self.assertEqual([row["tool_name"] for row in result["tool_results"]], [row["name"] for row in calls])
                self.assertEqual(self.client.responses.create.call_count, 2 if calls else 1)
                self.document_search.assert_called_once()
                if not calls:
                    self.assertEqual(result["tool_selection"]["decision"], "no_calls")
                    continue
                self.assertEqual(result["generation"]["prompt_version"], "answer_tools_v4")
                self.assertIn("planner cost units", result["generation"]["instructions"])
                call = next(row for row in result["tool_results"] if row["tool_name"] == "explain_query")
                self.assertEqual(call["result"], case["expected_plan_result"])
                source = next(row for row in result["sources"] if row.get("tool_name") == "explain_query")
                self.assertEqual(json.loads(source["text"]), call)
                self.assertIn(source["label"], result["citation_validation"]["cited_labels"])
                inputs, outputs = self.writer.execute(
                    "SELECT inputs, outputs FROM spans WHERE trace_id=%s AND name='explain_query'", (result["trace_id"],),
                ).fetchone()
                self.assertEqual(inputs["provenance"]["fixture_sha256"], self.plan_digest)
                self.assertEqual(inputs["provenance"]["plan_origin"], "authored")
                self.assertEqual(outputs, call["result"])

    def test_index_cases_use_real_sql_and_preserve_evidence(self):
        dataset = json.loads((ROOT / "data/evaluation/dev/table_indexes_questions_v1.json").read_text())
        self.assertEqual(self.index_digest, dataset["fixture"]["sha256"])
        indexes = {table["table_name"]: table["indexes"] for table in self.index_fixture["states"][0]["tables"]}
        for case in dataset["cases"]:
            with self.subTest(case=case["id"]):
                self.client.reset_mock()
                self.document_search.reset_mock()
                document = case.get("expected_document_evidence")
                if document:
                    reference = dataset["document_sources"][0]
                    self.assertIn(document["quote"], (ROOT / reference["path"]).read_text())
                    self.documents[0].update(source_id=reference["source_id"], text=document["quote"])
                self.scorer.return_value = .99 if document else .94
                calls = case["expected_tool_calls"]
                stub_calls = [{**call, "call_id": f"call-{i}", "arguments": json.dumps(call["arguments"])}
                              for i, call in enumerate(calls)]
                citations = "[S1] [S6]" if document else " ".join(f"[S{i}]" for i in range(1, len(calls) + 1))
                self.client.responses.create.side_effect = ([response(calls=stub_calls), response(f"Stub {citations}.")]
                                                            if calls else [response("Table name is missing.")])
                state = case["runtime_context"]["state_id"]
                result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                         case["question"], self.scorer, mode="threshold", writer=self.writer,
                                         reranker_settings=self.reranker, tool_index_id="fixture-tools",
                                         table_index_state_id=state, schema_state_id=state if len(calls) == 2 else None)
                self.assertEqual(result["workflow_version"], "enhanced_tools_v4")
                self.assertEqual(result["outcome"], "answered" if calls else "abstained")
                self.assertEqual(result["document_gate"]["allowed"], bool(document))
                self.document_search.assert_called_once()
                self.assertEqual([row["tool_name"] for row in result["tool_results"]], [call["name"] for call in calls])
                self.assertEqual(self.client.responses.create.call_count, 2 if calls else 1)
                if not calls:
                    self.assertEqual(result["tool_selection"]["decision"], "no_calls")
                    continue
                call = next(row for row in result["tool_results"] if row["tool_name"] == "list_table_indexes")
                table = call["arguments"]["table_name"]
                expected = {"state_id": state, "table_name": table, "status": case["expected_index_result"]["status"],
                            "indexes": sorted(indexes.get(table, []), key=lambda row: row["name"])}
                self.assertEqual(call["result"], expected)
                self.assertEqual(result["generation"]["prompt_version"], "answer_tools_v3")
                source = next(row for row in result["sources"] if row.get("tool_name") == "list_table_indexes")
                self.assertEqual(json.loads(source["text"]), call)
                self.assertIn(source["label"], result["citation_validation"]["cited_labels"])
                inputs, outputs = self.writer.execute(
                    "SELECT inputs, outputs FROM spans WHERE trace_id=%s AND name='list_table_indexes'",
                    (result["trace_id"],),
                ).fetchone()
                self.assertEqual(inputs["provenance"]["fixture_sha256"], self.index_digest)
                self.assertEqual(outputs, expected)

    def test_rejected_documents_still_use_real_tool_and_trace_all_new_stages(self):
        self.client.responses.create.side_effect = [response(calls=[self.call]), response("Recorded synthetic lag is 12 seconds [S1].")]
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
                     "answer", "answer_citations"):
            self.assertEqual(spans[name][0], "ok")
        names = [name for name, *_ in rows]
        self.assertLess(names.index("get_replica_lag"), names.index("answer"))
        self.assertNotIn("sufficiency_check", names)
        self.assertNotIn("combined_evidence_check", names)
        self.assertEqual(self.client.responses.create.call_count, 2)
        self.assertFalse(spans["document_gate"][2]["allowed"])
        self.assertEqual(spans["get_replica_lag"][1]["call_id"], "call-lag")
        self.assertEqual(spans["get_replica_lag"][2]["state_id"], self.state_id)
        self.assertEqual(spans["tool_selection"][1]["tools"][0]["name"], "get_replica_lag")
        for call in self.client.responses.create.call_args_list:
            self.assertNotIn("DOCUMENT_CANARY", call.kwargs["input"])
        trace = self.writer.execute("SELECT status, configuration FROM traces WHERE trace_id=%s", (result["trace_id"],)).fetchone()
        self.assertEqual(trace[0], "ok")
        self.assertTrue(trace[1]["tool_path"]["document_gate_only"])
        self.assertEqual(trace[1]["tool_path"]["selector_prompt_version"], "tool_selection_v5")
        self.assertIn("Examples using a fictional daily report", spans["tool_selection"][1]["instructions"])
        self.assertEqual(trace[1]["workflow_version"], "enhanced_tools_v2")

    def test_passing_document_gate_combines_five_documents_with_real_tool_result(self):
        self.scorer.return_value = .95
        self.client.responses.create.side_effect = [response(calls=[self.call]), response("12 seconds [S6].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(len(result["context"]), 5)
        self.assertEqual([source["kind"] for source in result["sources"]], ["document"] * 5 + ["tool"])
        answer_input = json.loads(self.client.responses.create.call_args_list[1].kwargs["input"])
        self.assertEqual(answer_input["sources"], result["sources"])

    def test_null_measurement_reaches_answer_model_with_null_preserved(self):
        self.state_id = "atlas-lag-v1-d"
        self.client.responses.create.side_effect = [response(calls=[self.call]),
                                                   response("A numeric replay lag is unavailable [S1].")]
        result = self.run_question()
        self.assertEqual(result["answer"], "A numeric replay lag is unavailable [S1].")
        self.assertEqual(result["tool_results"][0]["result"]["status"], "unavailable")
        answer_input = json.loads(self.client.responses.create.call_args.kwargs["input"])
        tool_source = json.loads(answer_input["sources"][0]["text"])
        self.assertIsNone(tool_source["result"]["replay_lag_seconds"])
        self.assertEqual(self.client.responses.create.call_count, 2)
        self.assertEqual(self.writer.execute("SELECT status FROM traces").fetchone()[0], "ok")

    def test_invalid_repeat_document_call_is_logged_and_answer_uses_documents(self):
        self.scorer.return_value = .95
        self.client.responses.create.side_effect = [response(calls=[{**self.call, "name": "search_documents"}]),
                                                   response("The limit is 5 seconds [S1].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.document_search.assert_called_once()
        self.assertEqual(self.client.responses.create.call_count, 2)
        names = dict(self.writer.execute("SELECT name, status FROM spans").fetchall())
        self.assertEqual(names["tool_arguments"], "error")
        self.assertNotIn("get_replica_lag", names)
        self.assertEqual(names["answer"], "ok")
        self.assertEqual(self.writer.execute("SELECT status FROM traces").fetchone()[0], "ok")

    def test_failed_sql_tool_does_not_drop_documents_or_block_the_next_tool(self):
        self.scorer.return_value = .95
        stats = {"call_id": "stats", "name": "get_table_statistics", "arguments": '{"table_name":"atlas_app.orders"}'}
        self.client.responses.create.side_effect = [response(calls=[self.call, stats]),
                                                   response("Estimated rows: 80,000 [S6].")]
        with patch("rag_workflow_lab.tools.database.make_get_replica_lag",
                   return_value=lambda **kwargs: self.reader.execute("SELECT 1 / 0")):
            result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                     "What do we know about reporting?", self.scorer, mode="threshold",
                                     writer=self.writer, reranker_settings=self.reranker, tool_index_id="fixture-tools",
                                     replica_state_id=self.state_id, statistics_state_id="atlas-schema-v1-a")
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual([source["kind"] for source in result["sources"]], ["document"] * 5 + ["tool"])
        self.assertEqual(result["tool_results"][0]["result"]["estimated_rows"], 80_000)
        spans = dict(self.writer.execute("SELECT name, status FROM spans").fetchall())
        self.assertEqual(spans["get_replica_lag"], "error")
        self.assertEqual(spans["get_table_statistics"], "ok")

    def test_enhanced_runs_two_statistics_calls_in_one_selection(self):
        calls = [{"call_id": table, "name": "get_table_statistics",
                  "arguments": json.dumps({"table_name": table})}
                 for table in ("atlas_app.orders", "atlas_app.customers")]
        self.client.responses.create.side_effect = [response(calls=calls),
                                                   response("80,000 [S1] versus 12,000 [S2].")]
        result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                 "Compare the recorded row estimates of orders and customers.", self.scorer,
                                 mode="threshold", writer=self.writer, reranker_settings=self.reranker,
                                 tool_index_id="fixture-tools", statistics_state_id="atlas-schema-v1-a")
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual([row["result"]["estimated_rows"] for row in result["tool_results"]], [80_000, 12_000])
        self.assertEqual([source["label"] for source in result["sources"]], ["S1", "S2"])
        self.assertEqual(self.client.responses.create.call_count, 2)
        spans = self.writer.execute("SELECT status FROM spans WHERE trace_id=%s AND name='get_table_statistics'",
                                    (result["trace_id"],)).fetchall()
        self.assertEqual(spans, [("ok",), ("ok",)])

    def test_failed_selector_request_is_logged_and_answer_uses_documents(self):
        self.scorer.return_value = .95
        self.client.responses.create.side_effect = [RuntimeError("Provider failed"), response("The limit is 5 seconds [S1].")]
        result = self.run_question()
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(result["tool_results"], [])
        spans = dict(self.writer.execute("SELECT name, status FROM spans").fetchall())
        self.assertEqual(spans["tool_selection"], "error")
        self.assertEqual(spans["answer"], "ok")

    def test_schema_candidate_runs_real_sql_and_becomes_a_cited_source(self):
        call = {"call_id": "call-schema", "name": "inspect_table_schema", "arguments": '{"table_name":"atlas_app.orders"}'}
        self.client.responses.create.side_effect = [response(calls=[call]),
                                                   response("The type is timestamp without time zone [S1].")]
        state_id = "atlas-schema-v1-a"
        result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                 "What is the deployed type of the created_at column of atlas_app.orders?", self.scorer,
                                 mode="threshold", writer=self.writer, reranker_settings=self.reranker,
                                 tool_index_id="fixture-tools", schema_state_id=state_id)
        self.assertEqual(result["workflow_version"], "enhanced_tools_v3")
        self.assertFalse(result["document_gate"]["allowed"])
        self.assertEqual([row["tool_name"] for row in result["tool_candidates"]], ["inspect_table_schema"])
        selector, answer = [request.kwargs for request in self.client.responses.create.call_args_list]
        self.assertEqual([tool["name"] for tool in selector["tools"]], ["inspect_table_schema"])
        self.assertEqual(json.loads(selector["input"])["sources"], [])
        source, = json.loads(answer["input"])["sources"]
        self.assertEqual((source["label"], source["kind"], source["tool_name"]), ("S1", "tool", "inspect_table_schema"))
        evidence = json.loads(source["text"])
        self.assertEqual(evidence, result["tool_results"][0])
        columns = {column["name"]: column for column in evidence["result"]["columns"]}
        self.assertEqual(columns["created_at"]["data_type"], "timestamp without time zone")
        self.assertEqual(result["outcome"], "answered")
        self.assertTrue(result["citation_validation"]["valid"])
        inputs, output = self.writer.execute("SELECT inputs, outputs FROM spans WHERE name = 'inspect_table_schema'").fetchone()
        self.assertEqual(inputs["provenance"]["fixture_sha256"], self.schema_digest)
        self.assertEqual(output, evidence["result"])

    def test_deployed_schema_question_sends_precedence_rule_with_conflicting_sources(self):
        dev = json.loads((ROOT / "data/evaluation/dev/table_schema_questions_v1.json").read_text())
        question = dev["cases"][0]["question"]
        source = dev["document_sources"][0]
        catalog = (ROOT / source["path"]).read_text()
        ddl = catalog[catalog.index("CREATE TABLE atlas_app.orders"):].split("```", 1)[0]
        self.documents[0].update(source_id=source["source_id"], snapshot_id=source["snapshot_id"], text=ddl)
        self.scorer.return_value = .99
        call = {"call_id": "call-schema", "name": "inspect_table_schema", "arguments": '{"table_name":"atlas_app.orders"}'}
        self.client.responses.create.side_effect = [response(calls=[call]),
                                                   response("The sandbox type is timestamp without time zone [S6].")]

        result = answer_question(self.reader, self.embedder, self.client, self.generator, "fixture-documents",
                                 question, self.scorer, mode="threshold", writer=self.writer,
                                 reranker_settings=self.reranker, tool_index_id="fixture-tools",
                                 replica_state_id=self.state_id, schema_state_id="atlas-schema-v1-a")

        selector, answer = [request.kwargs for request in self.client.responses.create.call_args_list]
        self.assertEqual({tool["name"] for tool in selector["tools"]}, {"inspect_table_schema", "get_replica_lag"})
        self.assertNotIn("For questions about the deployed schema", selector["instructions"])
        self.assertIn("matching inspect_table_schema tool result and cite that tool", answer["instructions"])
        self.assertIn("separately as the documented definition", answer["instructions"])
        self.assertIn("say what is missing", answer["instructions"])
        sources = {entry["label"]: entry for entry in json.loads(answer["input"])["sources"]}
        self.assertIn("created_at timestamptz NOT NULL", sources["S1"]["text"])
        self.assertEqual(sources["S6"]["kind"], "tool")
        self.assertEqual(sources["S6"]["tool_name"], "inspect_table_schema")
        columns = json.loads(sources["S6"]["text"])["result"]["columns"]
        self.assertEqual(next(column["data_type"] for column in columns if column["name"] == "created_at"),
                         "timestamp without time zone")
        self.assertEqual(result["citation_validation"]["cited_labels"], ["S6"])
        self.assertEqual(result["generation"]["prompt_version"], "answer_tools_v2")
        trace_version, = self.writer.execute("SELECT configuration ->> 'answer_prompt_version' FROM traces").fetchone()
        span_inputs, = self.writer.execute("SELECT inputs FROM spans WHERE name = 'answer'").fetchone()
        self.assertEqual(trace_version, result["generation"]["prompt_version"])
        self.assertEqual(span_inputs["instructions_sha256"], result["generation"]["instructions_sha256"])
        self.assertEqual(span_inputs["instructions"], answer["instructions"])


if __name__ == "__main__":
    unittest.main()
