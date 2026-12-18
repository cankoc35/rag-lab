"""Check Agentic decisions and answers with a fake Responses API client."""

from contextlib import ExitStack, redirect_stderr
from io import StringIO
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import GeneratorSettings, load_settings
from rag_workflow_lab.tools import backup_run, query_plan, retrieval, table_indexes, table_schema, table_statistics
from rag_workflow_lab.workflows.agentic import (
    answer_question, generate_final_answer, propose_first_action, propose_next_action, run_first_action, run_next_action,
)
from scripts import run_agentic_rag


def model_response(*calls, answer="", status="completed"):
    return SimpleNamespace(
        id="resp_fixture", model="gpt-6-luna", status=status, output_text=answer,
        output=[SimpleNamespace(**call, model_dump=lambda item=call, **options: item) for call in calls],
        usage=None, incomplete_details=None,
    )


class ReviewedAgenticTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.generator = GeneratorSettings("gpt-6-luna")

    def test_dependent_plan_call_is_revalidated_after_document_search(self):
        query_id = "Q-ATLAS-UNBILLED"
        search = Mock(return_value=[{"text": f"The unbilled queue is {query_id}."}])
        plan = Mock(return_value={"status": "available", "plan": [{"Plan": {
            "Schema": "atlas_app", "Relation Name": "orders", "Node Type": "Seq Scan",
        }}]})
        registry = {
            "search_documents": {"definition": retrieval.TOOL_DEFINITION, "version": "fixture",
                                 "function": search, "provenance": {}},
            "explain_query": {"definition": query_plan.TOOL_DEFINITION, "version": "fixture",
                              "function": plan, "provenance": {}},
        }
        calls = [{"type": "function_call", "call_id": "plan", "name": "explain_query",
                  "arguments": json.dumps({"query_id": query_id})},
                 {"type": "function_call", "call_id": "search", "name": "search_documents",
                  "arguments": json.dumps({"query": "unbilled queue"})}]
        payload = json.dumps({"requirements": [{"claim": "The plan scans orders.", "status": "supported",
            "references": [{"source_label": "S2", "quote": "orders", "path": "/result/plan/0/Plan/Relation Name"}],
            "calculation": None}], "missing_evidence_type": None})
        self.client.responses.create.side_effect = [model_response(*calls),
                                                   model_response(answer="The plan scans orders. [S2]"),
                                                   model_response(answer=payload)]
        result = answer_question(self.client, self.generator, "Find the unbilled queue's plan.", registry, reviewed=True)
        plan.assert_called_once_with(query_id=query_id)
        search.assert_called_once_with(query="unbilled queue")
        self.assertEqual(result["answer"], "The plan scans orders. [S2]")
        self.assertEqual(self.client.responses.create.call_count, 3)

    def test_fallback_reuses_a_successful_existing_tool_result(self):
        tool = Mock()
        registry = {"list_table_indexes": {"definition": table_indexes.TOOL_DEFINITION, "version": "fixture",
                                           "function": tool, "provenance": {}}}
        previous = {"call_id": "original", "tool_name": "list_table_indexes", "tool_version": "fixture",
                    "arguments": {"table_name": "atlas_app.orders"}, "provenance": {},
                    "result": {"status": "available", "indexes": [{"name": "idx_example", "valid": False}]}}
        context = {"chunks": [], "tool_results": [previous], "answer": "The index is invalid.", "requirements": []}
        duplicate = {"type": "function_call", "call_id": "repeat", "name": "list_table_indexes",
                     "arguments": json.dumps(previous["arguments"])}
        payload = json.dumps({"requirements": [{"claim": "The index is invalid.", "status": "supported",
            "references": [{"source_label": "S1", "quote": "false", "path": "/result/indexes/0/valid"}],
            "calculation": None}], "missing_evidence_type": None})
        self.client.responses.create.side_effect = [model_response(duplicate), model_response(answer="Invalid. [S1]"),
                                                   model_response(answer=payload)]
        result = answer_question(self.client, self.generator, "Is idx_example valid?", registry,
                                 reviewed=True, initial_context=context)
        tool.assert_not_called()
        self.assertEqual(result["tool_results"], [previous])
        self.assertEqual(result["answer"], "The index is invalid. [S1]")


class FirstActionTests(unittest.TestCase):
    def setUp(self):
        self.query_id = "Q-ATLAS-CUSTOMER-LOOKUP"
        self.question = f"What is the estimated row count of the table scanned by {self.query_id}?"
        self.tools = [query_plan.TOOL_DEFINITION, table_statistics.TOOL_DEFINITION, retrieval.TOOL_DEFINITION]
        self.call = {
            "type": "function_call",
            "call_id": "call_fixture",
            "name": "explain_query",
            "arguments": json.dumps({"query_id": self.query_id}),
        }
        self.client = Mock()

    def set_response(self, *calls, answer="", status="completed"):
        self.client.responses.create.return_value = model_response(*calls, answer=answer, status=status)

    def propose(self, *calls, answer="", status="completed"):
        self.set_response(*calls, answer=answer, status=status)
        return propose_first_action(self.client, GeneratorSettings("gpt-6-luna"), self.question, self.tools)

    def test_atlas_question_returns_raw_and_validated_calls_after_one_request(self):
        result = self.propose(self.call)

        self.assertEqual(self.client.responses.create.call_count, 1)
        request = self.client.responses.create.call_args.kwargs
        self.assertEqual(request["input"], self.question)
        self.assertEqual(request["tools"], self.tools)
        self.assertEqual(request["tool_choice"], "auto")
        self.assertEqual(result["tool_calls"], [{key: self.call[key] for key in ("call_id", "name", "arguments")}])
        self.assertEqual(result["validated_calls"], [{
            "call_id": "call_fixture", "name": "explain_query", "arguments": {"query_id": self.query_id},
        }])

    def test_rejects_known_tool_when_not_offered(self):
        self.tools.remove(query_plan.TOOL_DEFINITION)
        with self.assertRaisesRegex(ValueError, "not offered"):
            self.propose(self.call)

    def test_rejects_missing_extra_nonstring_and_blank_arguments(self):
        for arguments in ({}, {"query_id": self.query_id, "state_id": "other"},
                          {"query_id": 1}, {"query_id": " "}):
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                self.propose({**self.call, "arguments": json.dumps(arguments)})
        with self.assertRaises(json.JSONDecodeError):
            self.propose({**self.call, "arguments": "not JSON"})

    def test_rejects_allowlisted_identifier_absent_from_question(self):
        call = {**self.call, "arguments": json.dumps({"query_id": "Q-ATLAS-DEVICE-RANGE"})}
        with self.assertRaisesRegex(ValueError, "unsupported"):
            self.propose(call)

    def test_rejects_unlisted_identifier_even_when_given_in_question(self):
        self.question = "Show the plan for Q-ATLAS-UNKNOWN."
        call = {**self.call, "arguments": json.dumps({"query_id": "Q-ATLAS-UNKNOWN"})}
        with self.assertRaisesRegex(ValueError, "invalid"):
            self.propose(call)

    def test_document_search_accepts_reformulated_query(self):
        query = "PostgreSQL row count estimates"
        call = {**self.call, "name": "search_documents", "arguments": json.dumps({"query": query})}
        result = self.propose(call)
        self.assertEqual(result["validated_calls"][0]["arguments"], {"query": query})

    def test_completed_text_without_tool_calls_stays_available(self):
        result = self.propose(answer="Which query ID should I inspect?")
        self.assertEqual(result["answer"], "Which query ID should I inspect?")
        self.assertEqual(result["validated_calls"], [])

    def test_rejects_incomplete_decision_and_duplicate_call_ids(self):
        with self.assertRaisesRegex(ValueError, "did not complete"):
            self.propose(self.call, status="incomplete")
        with self.assertRaisesRegex(ValueError, "unique"):
            self.propose(self.call, self.call)

    def test_first_action_rejects_invalid_or_multiple_calls_before_dispatch(self):
        tool = Mock()
        registry = {"explain_query": {
            "definition": query_plan.TOOL_DEFINITION, "version": query_plan.TOOL_VERSION,
            "function": tool, "provenance": {"state_id": "atlas-schema-v1-a"},
        }}
        invalid = {**self.call, "arguments": json.dumps({"query_id": "Q-ATLAS-DEVICE-RANGE"})}
        for calls, error in (((invalid,), "unsupported"),
                             ((self.call, {**self.call, "call_id": "second"}), "only one tool call")):
            with self.subTest(error=error), self.assertRaisesRegex(ValueError, error):
                self.set_response(*calls)
                run_first_action(self.client, GeneratorSettings("gpt-6-luna"), self.question, registry)
        tool.assert_not_called()

    def test_followup_grounds_tables_in_nested_plan_nodes(self):
        first_action = {"output": [self.call], "tool_results": [{
            "call_id": self.call["call_id"], "tool_name": "explain_query",
            "result": {"status": "available", "plan": [{"Plan": {"Node Type": "Sort", "Plans": [{
                "Schema": "atlas_app", "Relation Name": "orders", "Alias": "atlas_app.other",
            }]}}]},
        }]}
        tool = Mock()
        registry = {"get_table_statistics": {
            "definition": table_statistics.TOOL_DEFINITION, "version": table_statistics.TOOL_VERSION,
            "function": tool, "provenance": {"state_id": "atlas-schema-v1-a"},
        }}
        generator = GeneratorSettings("gpt-6-luna")
        call = {**self.call, "call_id": "stats", "name": "get_table_statistics"}
        args = {"table_name": "atlas_app.orders"}
        self.set_response({**call, "arguments": json.dumps(args)})
        action = propose_next_action(self.client, generator, self.question, first_action, registry)
        self.assertEqual(action["validated_calls"][0]["arguments"], args)

        self.set_response({**call, "arguments": json.dumps({"table_name": "atlas_app.other"})})
        with self.assertRaisesRegex(ValueError, "unsupported"):
            run_next_action(self.client, generator, self.question, first_action, registry)
        tool.assert_not_called()

    def test_final_answer_with_unknown_citation_or_incomplete_output_is_rejected(self):
        generator = GeneratorSettings("gpt-6-luna")
        tool_results = [{"tool_name": "get_table_statistics", "tool_version": table_statistics.TOOL_VERSION,
                         "call_id": "stats", "arguments": {"table_name": "atlas_app.orders"},
                         "result": {"status": "available", "estimated_rows": 80_000}}]
        for status, text in (("completed", "80,000 rows [S2]."), ("incomplete", "80,000 rows [S1]."),
                             ("completed", " ")):
            with self.subTest(status=status, answer=text):
                self.set_response(answer=text, status=status)
                result = generate_final_answer(self.client, generator, self.question, tool_results)
                self.assertFalse(result["ok"])
                self.assertIsNone(result["answer"])
                self.assertEqual(result["generation"]["response"]["answer"], text)
                if status == "completed" and text.strip():
                    self.assertEqual(result["citation_validation"]["unknown_labels"], ["S2"])

    def test_final_answer_without_tool_evidence_skips_generation(self):
        result = generate_final_answer(self.client, GeneratorSettings("gpt-6-luna"), self.question, [])
        self.assertEqual(result["outcome"], "abstained")
        self.assertEqual(result["sources"], [])
        self.client.responses.create.assert_not_called()


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.generator = GeneratorSettings("gpt-6-luna")
        self.question = "What are the columns and the estimated row count of atlas_app.orders?"
        schema = Mock(return_value={"status": "available", "columns": ["order_id"]})
        statistics = Mock(return_value={"status": "available", "estimated_rows": 80_000})
        self.registry = {
            "inspect_table_schema": {"definition": table_schema.TOOL_DEFINITION, "version": table_schema.TOOL_VERSION,
                                     "function": schema, "provenance": {"state_id": "atlas-schema-v1-a"}},
            "get_table_statistics": {"definition": table_statistics.TOOL_DEFINITION, "version": table_statistics.TOOL_VERSION,
                                     "function": statistics, "provenance": {"state_id": "atlas-schema-v1-a"}},
        }
        self.calls = [{"type": "function_call", "call_id": f"call_{name}", "name": name,
                       "arguments": json.dumps({"table_name": "atlas_app.orders"})} for name in self.registry]

    def test_lists_indexes_for_a_foreign_key_target_returned_by_schema_inspection(self):
        self.question = "Which unique index covers external_code on the customer_id foreign-key target of atlas_app.orders?"
        schema = self.registry["inspect_table_schema"]["function"]
        schema.return_value = {"status": "available", "constraints": [{
            "type": "foreign_key", "definition": "FOREIGN KEY (customer_id) REFERENCES atlas_app.customers(customer_id)",
        }, {
            "type": "check", "definition": "CHECK (note <> 'REFERENCES atlas_app.other')",
        }]}
        indexes = Mock(return_value={"status": "available", "indexes": [{"name": "customers_external_code_key"}]})
        self.registry["list_table_indexes"] = {
            "definition": table_indexes.TOOL_DEFINITION, "version": table_indexes.TOOL_VERSION,
            "function": indexes, "provenance": {"state_id": "atlas-schema-v1-a"},
        }
        target = {"type": "function_call", "call_id": "target", "name": "list_table_indexes",
                  "arguments": json.dumps({"table_name": "atlas_app.customers"})}
        unrelated = {**target, "call_id": "unrelated", "arguments": json.dumps({"table_name": "atlas_app.other"})}
        self.client.responses.create.side_effect = [
            model_response(self.calls[0]), model_response(target, unrelated),
            model_response(answer="The foreign key references atlas_app.customers [S1], indexed by customers_external_code_key [S2]."),
        ]

        result = answer_question(self.client, self.generator, self.question, self.registry)

        indexes.assert_called_once_with(table_name="atlas_app.customers")
        self.assertEqual(result["outcome"], "answered")
        self.assertEqual(result["citation_validation"]["cited_labels"], ["S1", "S2"])

    def test_backup_lookup_uses_date_from_previous_plan_parameter(self):
        question = "Does ATLAS-BACKUP-DAILY have a run on the date in the Q-ATLAS-CUSTOMER-LOOKUP plan?"
        plan = Mock(return_value={"status": "available", "plan": [],
                                  "parameters": {"$1": 42017, "$2": "2026-11-01T00:00:00"}})
        backup = Mock(return_value={"status": "not_found"})
        registry = {
            "explain_query": {"definition": query_plan.TOOL_DEFINITION, "version": "fixture",
                              "function": plan, "provenance": {}},
            "get_backup_run": {"definition": backup_run.TOOL_DEFINITION, "version": "fixture",
                               "function": backup, "provenance": {}},
        }
        first = {"type": "function_call", "call_id": "plan", "name": "explain_query",
                 "arguments": '{"query_id":"Q-ATLAS-CUSTOMER-LOOKUP"}'}
        correct = {"type": "function_call", "call_id": "backup", "name": "get_backup_run",
                   "arguments": '{"job_id":"ATLAS-BACKUP-DAILY","run_date":"2026-11-01"}'}
        wrong = {**correct, "call_id": "wrong", "arguments": correct["arguments"].replace("11-01", "11-02")}
        self.client.responses.create.side_effect = [model_response(first), model_response(correct, wrong),
                                                   model_response(answer="No matching run for November 1. [S2]")]
        result = answer_question(self.client, self.generator, question, registry)
        backup.assert_called_once_with(job_id="ATLAS-BACKUP-DAILY", run_date="2026-11-01")
        self.assertEqual(result["answer"], "No matching run for November 1. [S2]")
        feedback = self.client.responses.create.call_args.kwargs["input"][-1]
        self.assertEqual(feedback["call_id"], "wrong")
        self.assertEqual(json.loads(feedback["output"])["status"], "error")

    def test_independent_tools_share_one_turn_and_answer_finishes_the_next_turn(self):
        answer = "The table has an order_id column [S1] and an estimated 80,000 rows [S2]."
        self.client.responses.create.side_effect = [model_response(*self.calls), model_response(answer=answer)]

        result = answer_question(self.client, self.generator, self.question, self.registry)

        self.assertEqual(self.client.responses.create.call_count, 2)
        request = self.client.responses.create.call_args.kwargs
        history = request["input"]
        self.assertEqual(history[1:3], self.calls)
        self.assertEqual([item["call_id"] for item in history[3:]], [call["call_id"] for call in self.calls])
        self.assertEqual([json.loads(item["output"])["label"] for item in history[3:]], ["S1", "S2"])
        self.assertEqual(result["answer"], answer)
        self.assertEqual(result["citation_validation"]["cited_labels"], ["S1", "S2"])
        for entry in self.registry.values():
            entry["function"].assert_called_once_with(table_name="atlas_app.orders")

    def test_repairs_bad_argument_and_preserves_valid_result_from_same_turn(self):
        ungrounded = {**self.calls[1], "arguments": json.dumps({"table_name": "atlas_app.other"})}
        correction = {**self.calls[1], "call_id": "corrected-stats"}
        answer = "The table has order_id [S1] and an estimated 80,000 rows [S2]."
        self.client.responses.create.side_effect = [model_response(self.calls[0], ungrounded),
                                                   model_response(correction), model_response(answer=answer)]

        result = answer_question(self.client, self.generator, self.question, self.registry)

        self.assertEqual(result["answer"], answer)
        self.assertEqual(self.client.responses.create.call_count, 3)
        _, second, final = [call.kwargs for call in self.client.responses.create.call_args_list]
        good, bad = second["input"][-2:]
        self.assertEqual(json.loads(good["output"])["label"], "S1")
        self.assertEqual(bad["call_id"], ungrounded["call_id"])
        self.assertEqual(json.loads(bad["output"])["status"], "error")
        self.assertEqual([item["call_id"] for item in result["tool_results"]], [self.calls[0]["call_id"], "corrected-stats"])
        self.assertEqual(json.loads(final["input"][-1]["output"])["label"], "S2")
        self.registry["get_table_statistics"]["function"].assert_called_once_with(table_name="atlas_app.orders")

    def test_oversized_batch_executes_first_three_valid_calls_and_returns_feedback(self):
        invalid = {**self.calls[0], "call_id": "invalid", "arguments": "{}"}
        schema_calls = [{**self.calls[0], "call_id": f"schema-{n}"} for n in range(3)]
        postponed = self.calls[1]
        retried = {**postponed, "call_id": "stats-next-turn"}
        self.client.responses.create.side_effect = [
            model_response(invalid, *schema_calls, postponed),
            model_response(retried),
            model_response(answer="The order_id column is documented [S1]. Estimated rows: 80,000 [S4]."),
        ]

        result = answer_question(self.client, self.generator, self.question, self.registry)

        self.assertEqual(result["outcome"], "answered")
        second_request = self.client.responses.create.call_args_list[1].kwargs
        outputs = {item["call_id"]: json.loads(item["output"]) for item in second_request["input"]
                   if item.get("type") == "function_call_output"}
        self.assertEqual(outputs["invalid"]["status"], "error")
        self.assertEqual([outputs[call["call_id"]]["label"] for call in schema_calls], ["S1", "S2", "S3"])
        self.assertIn("Turn limit reached", outputs[postponed["call_id"]]["message"])
        self.assertEqual([item["call_id"] for item in result["tool_results"]],
                         [call["call_id"] for call in schema_calls] + [retried["call_id"]])
        self.assertEqual(self.registry["inspect_table_schema"]["function"].call_count, 3)
        self.registry["get_table_statistics"]["function"].assert_called_once_with(table_name="atlas_app.orders")

    def test_connection_retry_counts_toward_five_requests_and_reserves_final_answer(self):
        schema_calls = [{**self.calls[0], "call_id": f"schema-{n}"} for n in range(3)]
        self.client.responses.create.side_effect = [
            TimeoutError("simulated timeout"), *(model_response(call) for call in schema_calls),
            model_response(answer="The recorded schema includes order_id [S1]."),
        ]

        with patch("rag_workflow_lab.tracing._is_connection_error", return_value=True):
            result = answer_question(self.client, self.generator, self.question, self.registry)

        self.assertEqual(result["outcome"], "answered")
        requests = self.client.responses.create.call_args_list
        self.assertEqual(len(requests), 5)
        self.assertEqual(requests[0], requests[1])
        self.assertNotIn("tools", requests[-1].kwargs)
        self.assertEqual(self.registry["inspect_table_schema"]["function"].call_count, 3)

    def test_final_request_cannot_retry_after_the_budget_is_used(self):
        schema_calls = [{**self.calls[0], "call_id": f"schema-{n}"} for n in range(4)]
        self.client.responses.create.side_effect = [
            *(model_response(call) for call in schema_calls), TimeoutError("final timeout"),
        ]

        with patch("rag_workflow_lab.tracing._is_connection_error", return_value=True), \
                self.assertRaisesRegex(TimeoutError, "final timeout"):
            answer_question(self.client, self.generator, self.question, self.registry)

        self.assertEqual(self.client.responses.create.call_count, 5)

    def test_exhausted_recovery_with_no_evidence_abstains(self):
        invalid = {**self.calls[0], "arguments": "{}"}
        self.client.responses.create.side_effect = [
            model_response({**invalid, "call_id": f"invalid-{turn}"}) for turn in range(4)
        ]
        result = answer_question(self.client, self.generator, self.question, self.registry)
        self.assertEqual(result["outcome"], "abstained")
        self.assertEqual(result["sources"], [])
        self.assertEqual(self.client.responses.create.call_count, 4)

    def test_no_tool_and_no_evidence_stops_after_one_call(self):
        self.client.responses.create.return_value = model_response(answer="The recorded tool evidence is unavailable.")
        result = answer_question(self.client, self.generator, self.question, self.registry)
        self.assertEqual(result["outcome"], "abstained")
        self.assertEqual(result["tool_results"], [])
        self.client.responses.create.assert_called_once()

    def test_repeated_valid_calls_run_until_the_answer_budget(self):
        schema_call = self.calls[0]
        call_ids = [f"call_schema_{turn}" for turn in range(4)]
        self.client.responses.create.side_effect = [
            *(model_response({**schema_call, "call_id": call_id}) for call_id in call_ids),
            model_response(answer="The recorded schema includes order_id [S1]."),
        ]

        result = answer_question(self.client, self.generator, self.question, self.registry)

        self.assertEqual(self.client.responses.create.call_count, 5)
        self.assertNotIn("tools", self.client.responses.create.call_args.kwargs)
        self.assertEqual([item["call_id"] for item in result["tool_results"]], call_ids)
        self.assertEqual(self.registry["inspect_table_schema"]["function"].call_count, 4)
        self.registry["get_table_statistics"]["function"].assert_not_called()


class AgenticRunnerTests(unittest.TestCase):
    def test_command_requires_explicit_api_opt_in(self):
        stderr = StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit) as error:
            run_agentic_rag.main(["--question", "What columns does atlas_app.orders have?"])
        self.assertEqual(error.exception.code, 2)
        self.assertIn("Pass --call-api", stderr.getvalue())

    def test_atlas_runner_offers_all_seven_tools_before_loading_document_models(self):
        embedding = load_settings(run_agentic_rag.ROOT / "configs/pilot.toml").embedding
        connection = Mock(read_only=True)
        state_readers = ("database.get_replica_lag_state", "table_schema.get_table_schema_state",
                         "table_indexes.get_table_index_state", "query_plan.get_query_plan_state",
                         "backup_run.get_backup_run_state", "table_statistics.get_table_statistics_state")
        with ExitStack() as patches:
            for reader in state_readers:
                patches.enter_context(patch(f"rag_workflow_lab.tools.{reader}", return_value={}))
            patches.enter_context(patch.object(run_agentic_rag, "get_embedding_index"))
            nomic = patches.enter_context(patch.object(run_agentic_rag.NomicEmbedder, "from_local"))
            reranker = patches.enter_context(patch.object(run_agentic_rag, "load_reranker", return_value=(Mock(), Mock())))
            bind_search = patches.enter_context(patch.object(retrieval, "make_search_documents"))
            registry = run_agentic_rag.atlas_tools(connection, embedding)

            client = Mock()
            client.responses.create.return_value = model_response(answer="The supplied evidence is insufficient.")
            answer_question(client, GeneratorSettings("gpt-6-luna"), "What columns does Atlas have?", registry)
            definitions = client.responses.create.call_args.kwargs["tools"]
            self.assertEqual({tool["name"] for tool in definitions}, {
                "search_documents", "get_replica_lag", "inspect_table_schema", "list_table_indexes",
                "explain_query", "get_backup_run", "get_table_statistics",
            })
            nomic.assert_not_called()
            reranker.assert_not_called()

            search = registry["search_documents"]["function"]
            search("First query")
            search("Second query")
            nomic.assert_called_once_with(embedding)
            reranker.assert_called_once()
            bind_search.assert_called_once()
            self.assertEqual(bind_search.call_args.args[:3],
                             (connection, nomic.return_value, run_agentic_rag.DOCUMENT_INDEX_ID))
            self.assertEqual(bind_search.return_value.call_count, 2)
