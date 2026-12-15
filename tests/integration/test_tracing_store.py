"""Opt-in tracing tests after migration 0002; writes use session-local tables."""

import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import EmbeddingSettings, GeneratorSettings, load_database_settings
from rag_workflow_lab.embeddings import MODEL_ID, MODEL_REVISION
from rag_workflow_lab.tools import table_schema, table_statistics
from rag_workflow_lab.tracing import (
    finish_span, finish_trace, generate_with_trace, retrieve_with_trace, start_span, start_trace,
)
from rag_workflow_lab.workflows.simple import answer_question
from rag_workflow_lab.workflows.llm_only import answer_question as answer_without_retrieval
from rag_workflow_lab.workflows.enhanced import answer_question as answer_enhanced
from rag_workflow_lab.workflows.router import answer_question as answer_routed
from scripts.run_agentic_rag import run_question as run_agentic_question


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class TracingStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.driver = psycopg
        self.writer = psycopg.connect(**load_database_settings().connect_kwargs(),
                                      autocommit=True, options="-c statement_timeout=5000")
        self.addCleanup(self.writer.close)
        with self.writer.cursor() as cursor:
            cursor.execute("SELECT to_regclass('public.traces'), to_regclass('public.spans')")
            if None in cursor.fetchone():
                self.skipTest("Requires the owner-approved application of migration 0002.")
            cursor.execute("CREATE TEMP TABLE traces (LIKE public.traces INCLUDING ALL)")
            cursor.execute("CREATE TEMP TABLE spans (LIKE public.spans INCLUDING ALL)")
            cursor.execute("ALTER TABLE spans ADD FOREIGN KEY (trace_id) REFERENCES traces (trace_id)")
            cursor.execute("ALTER TABLE spans ADD FOREIGN KEY (trace_id, parent_span_id) REFERENCES spans (trace_id, span_id)")

    def test_round_trip_preserves_prompt_usage_cost_and_source_payloads(self):
        trace_id = start_trace(self.writer, "Can NULL mean 'zero'?", "simple", run_id="batch", question_id="P04")
        span_id = start_span(self.writer, trace_id, "llm", "answer", {"messages": ["Question π"]})
        outputs = {"answer": "Insufficient evidence.", "context_chunk_ids": ["chunk"]}
        usage = {"input_tokens": 20, "output_tokens": 5, "total_tokens": 25}
        finish_span(self.writer, span_id, outputs=outputs, usage=usage)
        finish_trace(self.writer, trace_id, answer=outputs["answer"])
        with self.writer.cursor() as cursor:
            cursor.execute("SELECT status, final_answer, finished_at >= started_at FROM traces WHERE trace_id=%s", (trace_id,))
            self.assertEqual(cursor.fetchone(), ("ok", outputs["answer"], True))
            cursor.execute("SELECT outputs, usage, cost, error FROM spans WHERE span_id=%s", (span_id,))
            self.assertEqual(cursor.fetchone(), (outputs, usage, None, None))

    def test_agentic_runner_reports_model_and_tool_spans(self):
        tool = Mock(return_value={"status": "available", "estimated_rows": 80_000})
        registry = {"get_table_statistics": {
            "definition": table_statistics.TOOL_DEFINITION, "version": table_statistics.TOOL_VERSION,
            "function": tool, "provenance": {"state_id": "atlas-schema-v1-a"},
        }}
        call = {"type": "function_call", "call_id": "call_stats", "name": "get_table_statistics",
                "arguments": '{"table_name":"atlas_app.orders"}'}
        usage = {"input_tokens": 25, "output_tokens": 10, "total_tokens": 35}
        answer = "The estimated row count is 80,000 [S1]."
        client = Mock()
        client.responses.create.side_effect = [
            SimpleNamespace(id="resp_tool", model="gpt-6-luna", status="completed", output_text="",
                            output=[SimpleNamespace(**call, model_dump=lambda **options: call)],
                            usage=SimpleNamespace(model_dump=lambda mode: usage), incomplete_details=None),
            SimpleNamespace(id="resp_answer", model="gpt-6-luna", status="completed", output_text=answer,
                            output=[], usage=None, incomplete_details=None),
        ]

        report = run_agentic_question(self.writer, client, GeneratorSettings("gpt-6-luna"),
                                     "What is the estimated row count of atlas_app.orders?", registry)

        self.assertEqual((report["outcome"], report["answer"], report["model_requests"]), ("answered", answer, 2))
        first, tool_span, second = report["spans"]
        self.assertEqual([span["name"] for span in report["spans"]],
                         ["agentic_turn_1", "get_table_statistics", "agentic_turn_2"])
        self.assertEqual([span["usage"] for span in report["spans"]], [usage, None, None])
        self.assertEqual(tool_span["call_id"], "call_stats")
        self.assertTrue(all(span["elapsed_seconds"] >= 0 for span in (first, tool_span, second)))
        self.assertEqual(self.writer.execute("""
            SELECT workflow, status, configuration ->> 'controller_prompt_version' FROM traces
            """).fetchone(), ("agentic", "ok", "agentic_controller_v4"))
        self.assertIn("Before answering, compare the information requested", client.responses.create.call_args.kwargs["instructions"])
        tool.assert_called_once_with(table_name="atlas_app.orders")

    def test_agentic_returns_validation_and_execution_failures_with_successful_evidence(self):
        with self.driver.connect(**load_database_settings().connect_kwargs()) as reader:
            reader.read_only = True
            reader.execute("SELECT 1")
            registry = {
                "inspect_table_schema": {"definition": table_schema.TOOL_DEFINITION, "version": table_schema.TOOL_VERSION,
                                         "function": lambda **kw: reader.execute("SELECT 1 / 0"), "provenance": {}},
                "get_table_statistics": {"definition": table_statistics.TOOL_DEFINITION, "version": table_statistics.TOOL_VERSION,
                                         "function": lambda **kw: {"estimated_rows": reader.execute("SELECT 80000").fetchone()[0]},
                                         "provenance": {}},
            }
            calls = [{"type": "function_call", "call_id": call_id, "name": name, "arguments": args}
                     for call_id, name, args in (
                         ("invalid", "get_table_statistics", '{"table_name":"atlas_app.other"}'),
                         ("sql-error", "inspect_table_schema", '{"table_name":"atlas_app.orders"}'),
                         ("valid", "get_table_statistics", '{"table_name":"atlas_app.orders"}'),
                     )]
            client = Mock()
            client.responses.create.side_effect = [
                SimpleNamespace(id="resp1", model="gpt-6-luna", status="completed", output_text="",
                                output=[SimpleNamespace(**call, model_dump=lambda item=call, **kw: item) for call in calls],
                                usage=None, incomplete_details=None),
                SimpleNamespace(id="resp2", model="gpt-6-luna", status="completed", output_text="80,000 rows [S1].",
                                output=[], usage=None, incomplete_details=None),
            ]
            report = run_agentic_question(self.writer, client, GeneratorSettings("gpt-6-luna"),
                                          "What is the estimate for atlas_app.orders?", registry, reader=reader)
        self.assertEqual(report["outcome"], "answered")
        self.assertEqual({s["name"]: s["status"] for s in report["spans"]}, {
            "agentic_turn_1": "ok", "agentic_tool_arguments": "error", "inspect_table_schema": "error",
            "get_table_statistics": "ok", "agentic_turn_2": "ok",
        })
        _, second = [call.kwargs for call in client.responses.create.call_args_list]
        outputs = {item["call_id"]: json.loads(item["output"]) for item in second["input"]
                   if item.get("type") == "function_call_output"}
        self.assertEqual(outputs["invalid"]["status"], "error")
        self.assertEqual(outputs["sql-error"], {"status": "error", "message": "Tool execution failed."})
        self.assertEqual(outputs["valid"]["result"], {"estimated_rows": 80_000})
        self.assertEqual(outputs["valid"]["label"], "S1")

    def test_a_parent_span_cannot_belong_to_another_question(self):
        first = start_trace(self.writer, "First question", "simple")
        second = start_trace(self.writer, "Second question", "simple")
        parent = start_span(self.writer, first, "tool", "inspect", {})
        with self.assertRaises(self.driver.IntegrityError):
            start_span(self.writer, second, "tool", "child", {}, parent_span_id=parent)
        child = start_span(self.writer, first, "tool", "child", {}, parent_span_id=parent)
        self.assertNotEqual(parent, child)

    def test_simple_workflow_persists_generation_and_citation_results_separately(self):
        embedder = SimpleNamespace(settings=EmbeddingSettings(MODEL_ID, MODEL_REVISION, Path("unused")))
        matches = [{"chunk_id": "chunk", "snapshot_id": "snapshot", "source_id": "PG-STATS",
                    "title": "Fixture", "url": "https://example.org", "distance": 0.25,
                    "token_count": 20, "text": "Whole source text."}]
        for status, answer in (("completed", "Answer [S1]"), ("completed", "Answer [S8]"), ("incomplete", "Partial [S8]")):
            result = {"response_id": "response", "model": "gpt-6-luna", "status": status,
                      "answer": answer, "usage": {"input_tokens": 10, "output_tokens": 3},
                      "incomplete_reason": None if status == "completed" else "max_output_tokens"}
            with self.subTest(status=status, answer=answer), \
                    patch("rag_workflow_lab.tracing.retrieve", return_value=matches), \
                    patch("rag_workflow_lab.tracing.generate_text", return_value=result):
                observed = answer_question(object(), self.writer, embedder, object(), GeneratorSettings("gpt-6-luna"),
                                           "index", "Raw question?", question_id="P04")
                trace_id = observed["trace_id"]
                with self.writer.cursor() as cursor:
                    cursor.execute("SELECT status, final_answer, question_id FROM traces WHERE trace_id=%s", (trace_id,))
                    self.assertEqual(cursor.fetchone(), ("ok" if observed["ok"] else "error", result["answer"], "P04"))
                    cursor.execute("SELECT kind, status, inputs, usage, cost FROM spans WHERE trace_id=%s ORDER BY started_at",
                                   (trace_id,))
                    rows = cursor.fetchall()
                    retrieval, llm = rows[:2]
                self.assertEqual(retrieval[:2], ("retrieval", "ok"))
                self.assertEqual(llm[:2], ("llm", "ok" if status == "completed" else "error"))
                self.assertIn("Whole source text.", llm[2]["prompt"])
                self.assertEqual(llm[2]["sources"][0]["chunk_id"], "chunk")
                self.assertEqual(llm[3:], (result["usage"], None))
                self.assertEqual(len(rows), 3 if status == "completed" else 2)
                if status == "completed":
                    self.assertEqual(rows[2][:2], ("validation", "ok" if observed["ok"] else "error"))
                    self.assertEqual(rows[2][2]["answer"], answer)
                    self.assertEqual(rows[2][3:], (None, None))
                    self.assertEqual(observed["citation_validation"]["valid"], answer == "Answer [S1]")
                else:
                    self.assertIsNone(observed["citation_validation"])

    def test_model_connection_retry_records_both_requests_and_only_retries_connection_errors(self):
        try:
            import httpx2
            from openai import APIConnectionError, APITimeoutError
        except ImportError:
            self.skipTest("Requires the optional generation dependencies.")
        request = httpx2.Request("POST", "https://example.org")
        usage = {"input_tokens": 20, "output_tokens": 8, "total_tokens": 28}
        success = SimpleNamespace(id="response", model="gpt-6-luna", status="completed", output_text="Answer",
                                  usage=SimpleNamespace(model_dump=lambda mode: usage), incomplete_details=None)
        for responses, expected in (
            ([APITimeoutError(request), success], [("error", "APITimeoutError"), ("ok", None)]),
            ([APIConnectionError(request=request), APITimeoutError(request)],
             [("error", "APIConnectionError"), ("error", "APITimeoutError")]),
            ([ValueError("invalid response")], [("error", "ValueError")]),
        ):
            with self.subTest(expected=expected):
                trace_id = start_trace(self.writer, "Question", "enhanced")
                client = Mock()
                client.responses.create.side_effect = responses
                result = generate_with_trace(self.writer, trace_id, "answer", client, GeneratorSettings("gpt-6-luna"),
                                             instructions="Use evidence.", prompt="Question",
                                             return_on_request_error=True)
                rows = self.writer.execute("""
                    SELECT status, error->>'type', (inputs->>'request_attempt')::int, usage, inputs->>'prompt'
                    FROM spans WHERE trace_id = %s ORDER BY started_at, span_id
                """, (trace_id,)).fetchall()
                self.assertEqual(rows, [
                    (status, error, number, usage if status == "ok" else None, "Question")
                    for number, (status, error) in enumerate(expected, 1)
                ])
                self.assertEqual(client.responses.create.call_count, len(expected))
                if expected[-1][0] == "ok":
                    self.assertEqual((result["answer"], result["request_attempts"]), ("Answer", 2))
                else:
                    self.assertIsNone(result)

    def test_completed_observations_cannot_be_overwritten(self):
        trace_id = start_trace(self.writer, "Question", "simple")
        span_id = start_span(self.writer, trace_id, "retrieval", "dense", {})
        finish_span(self.writer, span_id, outputs={"chunks": []})
        finish_trace(self.writer, trace_id, answer="Original answer")
        with self.assertRaises(ValueError):
            finish_span(self.writer, span_id, outputs={"changed": True})
        with self.assertRaises(ValueError):
            finish_trace(self.writer, trace_id, answer="Changed answer")

    def test_router_runs_simple_without_fallback_and_records_one_trace(self):
        question = "How large is the Atlas database?"
        answer = "The Atlas database is 10.0 GB. [S1]"
        routing_usage = {"input_tokens": 20, "output_tokens": 5, "total_tokens": 25}
        answer_usage = {"input_tokens": 50, "output_tokens": 8, "total_tokens": 58}
        client = Mock()
        client.responses.create.side_effect = [
            SimpleNamespace(id=name, model="gpt-6-luna", status="completed", output_text=text,
                            usage=SimpleNamespace(model_dump=lambda mode, counts=usage: counts), incomplete_details=None)
            for name, text, usage in (("route", '{"workflow":"simple"}', routing_usage), ("answer", answer, answer_usage))
        ]
        embedder = SimpleNamespace(settings=EmbeddingSettings(MODEL_ID, MODEL_REVISION, Path("unused")))
        matches = [{"chunk_id": "atlas-size", "snapshot_id": "atlas", "source_id": "LOCAL-INVENTORY",
                    "title": "Atlas inventory", "url": "https://example.org", "token_count": 10,
                    "distance": .05, "text": "The Atlas database is 10.0 GB."}]
        reader = object()
        with patch("rag_workflow_lab.tracing.retrieve", return_value=matches) as retrieve:
            result = answer_routed(reader, self.writer, embedder, client, GeneratorSettings("gpt-6-luna"),
                                   "index", question, run_id="demo", question_id="atlas-size", evidence_fallback=False)
        retrieve.assert_called_once_with(reader, embedder, "index", question, limit=5)
        self.assertTrue(result["ok"])
        self.assertEqual(result["answer"], answer)
        self.assertEqual(result["routing"]["workflow"], "simple")
        self.assertEqual(client.responses.create.call_count, 2)

        rows = self.writer.execute("SELECT workflow, status, final_answer, run_id, question_id, configuration FROM traces").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][:5], ("routed", "ok", answer, "demo", "atlas-size"))
        configuration = rows[0][5]
        self.assertEqual(configuration["router"]["selected_workflow"], "simple")
        self.assertEqual(configuration["router"]["prompt_version"], "router_v5")
        self.assertGreaterEqual(configuration["router"]["elapsed_seconds"], 0)
        self.assertEqual(configuration["retrieval"]["method"], "dense")
        spans = self.writer.execute("""
            SELECT name, kind, inputs, usage, finished_at >= started_at FROM spans
            WHERE trace_id = %s ORDER BY started_at
            """, (result["trace_id"],)).fetchall()
        self.assertEqual([span[0] for span in spans], ["router_decision", "dense_retrieval", "answer", "answer_citations"])
        self.assertEqual([span[3] for span in spans], [routing_usage, None, answer_usage, None])
        self.assertEqual(spans[0][1], "llm")
        self.assertEqual(spans[0][2]["prompt"], question)
        self.assertTrue(all(span[4] for span in spans))

    def test_router_records_missing_agentic_registry_without_retrieving(self):
        client = Mock()
        client.responses.create.return_value = SimpleNamespace(
            id="route", model="gpt-6-luna", status="completed", output_text='{"workflow":"agentic"}',
            usage=None, incomplete_details=None,
        )
        with patch("rag_workflow_lab.tracing.retrieve") as retrieve, self.assertRaisesRegex(ValueError, "tool registry"):
            answer_routed(object(), self.writer, None, client, GeneratorSettings("gpt-6-luna"), "index", "Question?")
        client.responses.create.assert_called_once()
        retrieve.assert_not_called()
        trace = self.writer.execute("""
            SELECT status, configuration->'router'->>'selected_workflow', error->>'type' FROM traces
            """).fetchone()
        self.assertEqual(trace, ("error", "agentic", "ValueError"))
        self.assertEqual(self.writer.execute("SELECT name FROM spans").fetchall(), [("router_decision",)])

    def test_router_records_enhanced_setup_failure_under_its_trace(self):
        client = Mock()
        client.responses.create.return_value = SimpleNamespace(
            id="route", model="gpt-6-luna", status="completed", output_text='{"workflow":"enhanced"}',
            usage=None, incomplete_details=None,
        )
        with self.assertRaisesRegex(ValueError, "reranker settings"):
            answer_routed(object(), self.writer, None, client, GeneratorSettings("gpt-6-luna"), "index", "Question?",
                          enhanced_options={"score_passage": Mock()})
        client.responses.create.assert_called_once()
        trace = self.writer.execute("""
            SELECT status, configuration->'router'->>'selected_workflow', error->>'message' FROM traces
            """).fetchone()
        self.assertEqual(trace, ("error", "enhanced", "Routed enhanced workflow failed."))
        self.assertEqual(self.writer.execute("SELECT name FROM spans").fetchall(), [("router_decision",)])

    def test_enhanced_round_trip_records_real_stages_and_distinguishes_rejection_from_errors(self):
        embedder = SimpleNamespace(settings=EmbeddingSettings(MODEL_ID, MODEL_REVISION, Path("unused")))
        reranker = dict(model_id="fixture", revision="pinned", device="cpu", dtype="float32",
                        max_tokens=2048, instruction="Score the passage.")
        matches = [{"chunk_id": f"chunk-{n}", "snapshot_id": "snapshot", "source_id": "policy",
                    "title": "Fixture", "url": "https://example.org", "distance": .25,
                    "token_count": 20, "text": f"Whole block {n}. The limit is 5 seconds.",
                    "metadata": {"heading_path": ["Policy"]}, "rrf_score": .03,
                    "dense_rank": n, "full_text_rank": n, "text_score": .1} for n in range(1, 7)]
        for case in ("answered", "incomplete_answer", "invalid_citation", "gate_reject"):
            with self.subTest(case=case):
                usage = Mock()
                usage.model_dump.return_value = {"input_tokens": 30, "output_tokens": 10}
                answer = SimpleNamespace(id="answer", model="fixture", usage=usage,
                                          output_text="Answer [S8]." if case == "invalid_citation" else "Answer [S1].",
                                          status="incomplete" if case == "incomplete_answer" else "completed",
                                          incomplete_details=None)
                client = Mock()
                client.responses.create.side_effect = [answer]
                with patch("rag_workflow_lab.tracing.retrieve_hybrid", return_value=matches):
                    result = answer_enhanced(object(), embedder, client, GeneratorSettings("fixture"), "index",
                                             "Raw question?", Mock(return_value=.94 if case == "gate_reject" else .99),
                                             mode="threshold", writer=self.writer,
                                             reranker_settings=reranker, run_id="batch", question_id="P01")
                with self.writer.cursor() as cursor:
                    cursor.execute("SELECT workflow, status, final_answer, configuration FROM traces WHERE trace_id=%s",
                                   (result["trace_id"],))
                    workflow, trace_status, final_answer, configuration = cursor.fetchone()
                    cursor.execute("""SELECT span_id, parent_span_id, name, status, inputs, outputs, usage, cost,
                                             finished_at >= started_at FROM spans WHERE trace_id=%s ORDER BY started_at""",
                                   (result["trace_id"],))
                    spans = {row[2]: row for row in cursor.fetchall()}
                self.assertEqual((workflow, trace_status), ("enhanced", "ok" if result["ok"] else "error"))
                self.assertEqual(final_answer, result["answer"])
                self.assertEqual(configuration["reranker"]["revision"], "pinned")
                self.assertEqual(configuration["document_tool"]["version"], "search_documents_v1")
                self.assertEqual(spans["search_documents"][4]["arguments"], {"query": "Raw question?"})
                self.assertEqual(spans["search_documents"][5]["chunks"], result["retrieved_chunks"])
                for name in ("hybrid_retrieval", "rerank"):
                    self.assertEqual(spans[name][1], spans["search_documents"][0])
                self.assertEqual(len(spans["hybrid_retrieval"][5]["chunks"]), 6)
                self.assertEqual(len(spans["rerank"][5]["ranking"]), 6)
                self.assertTrue(all(row[8] and row[7] is None for row in spans.values()))
                self.assertNotIn("sufficiency_check", spans)
                if case == "gate_reject":
                    self.assertEqual(len(spans), 4)
                    self.assertEqual(spans["document_gate"][5]["decision"], "score_reject")
                    client.responses.create.assert_not_called()
                    continue
                self.assertEqual(len(spans), 5 if case == "incomplete_answer" else 6)
                self.assertEqual(len(json.loads(spans["answer"][4]["prompt"])["sources"]), 5)
                self.assertEqual(spans["answer"][6], usage.model_dump.return_value)
                self.assertEqual(spans["answer"][3], "error" if case == "incomplete_answer" else "ok")
                client.responses.create.assert_called_once()
                if case != "incomplete_answer":
                    self.assertEqual(spans["answer_citations"][5], result["citation_validation"])
                    self.assertEqual(spans["answer_citations"][3], "error" if case == "invalid_citation" else "ok")
                    self.assertIsNone(spans["answer_citations"][6])

    def test_llm_only_persists_one_llm_span_with_no_source_context(self):
        for status in ("completed", "incomplete"):
            response = {"response_id": "response", "model": "gpt-6-luna", "status": status,
                        "answer": "Answer from prior knowledge.", "usage": {"input_tokens": 10, "output_tokens": 3},
                        "incomplete_reason": None if status == "completed" else "max_output_tokens"}
            with self.subTest(status=status), patch("rag_workflow_lab.workflows.llm_only.generate_text", return_value=response):
                result = answer_without_retrieval(self.writer, object(), GeneratorSettings("gpt-6-luna"),
                                                 "Raw question?", question_id="P01", run_id="batch")
                with self.writer.cursor() as cursor:
                    cursor.execute("SELECT workflow, status, final_answer FROM traces WHERE trace_id=%s", (result["trace_id"],))
                    self.assertEqual(cursor.fetchone(), ("llm_only", "ok" if result["ok"] else "error", response["answer"]))
                    cursor.execute("SELECT kind, inputs, usage, cost FROM spans WHERE trace_id=%s", (result["trace_id"],))
                    rows = cursor.fetchall()
                self.assertEqual(len(rows), 1)
                kind, inputs, usage, cost = rows[0]
                self.assertEqual((kind, inputs["prompt"], inputs["sources"]), ("llm", "Raw question?", []))
                self.assertEqual(usage, response["usage"])
                self.assertIsNone(cost)

    def test_error_records_survive_retrieval_transaction_rollback(self):
        reader = self.driver.connect(**load_database_settings().connect_kwargs())
        self.addCleanup(reader.close)
        reader.read_only = True
        with self.assertRaises(self.driver.Error):
            reader.execute("SELECT 1 / 0")
        embedder = SimpleNamespace(settings=EmbeddingSettings(MODEL_ID, MODEL_REVISION, Path("unused")))
        with self.assertRaises(self.driver.Error):
            retrieve_with_trace(reader, self.writer, embedder, "unused", "Question")
        reader.rollback()
        with self.writer.cursor() as cursor:
            cursor.execute("SELECT t.status, s.status, t.error = s.error, s.usage FROM traces t JOIN spans s USING (trace_id)")
            self.assertEqual(cursor.fetchone(), ("error", "error", True, None))


if __name__ == "__main__":
    unittest.main()
