"""Exercise migration, immutable imports and state isolation on temporary tables."""

from copy import deepcopy
from importlib import import_module
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import GeneratorSettings, load_database_settings
from rag_workflow_lab.store import get_query_plan_state, save_query_plans_fixture, save_table_statistics_fixture
from rag_workflow_lab.tools import table_statistics
from rag_workflow_lab.tools.query_plan import TOOL_DEFINITION, TOOL_VERSION, make_explain_query
from rag_workflow_lab.workflows.agentic import answer_question
from scripts.import_query_plans import load_fixture
from scripts.import_table_statistics import load_fixture as load_statistics_fixture


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(os.environ.get("RAG_LAB_TEST_DB") == "1", "Set RAG_LAB_TEST_DB=1 for local DB tests.")
class QueryPlanStoreTests(unittest.TestCase):
    def setUp(self):
        import psycopg

        self.connection = psycopg.connect(**load_database_settings().connect_kwargs())
        self.addCleanup(self.connection.close)
        self.migration = import_module("migrations.versions.0007_create_query_plan_states")
        with patch.object(self.migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
            self.migration.upgrade()
        self.fixture, self.digest = load_fixture(ROOT / "data/sandbox/query_plans_v1.json")
        save_query_plans_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        self.connection.read_only = True

    def test_exact_round_trip_changed_state_and_missing_plans(self):
        refs = json.loads((ROOT / "data/evaluation/dev/query_plan_questions_v1.json").read_text())
        self.assertEqual(self.digest, refs["fixture"]["sha256"])
        for case in refs["cases"]:
            expected = case.get("expected_plan_result")
            if expected is not None:
                with self.subTest(case=case["id"]):
                    tool = make_explain_query(self.connection, case["runtime_context"]["plan_state_id"])
                    self.assertEqual(tool(expected["query_id"]), expected)
        empty = make_explain_query(self.connection, "atlas-plans-v1-empty")
        self.assertEqual(empty("Q-ATLAS-CUSTOMER-LOOKUP")["status"], "not_found")
        self.assertEqual(get_query_plan_state(self.connection, "atlas-schema-v1-a")["fixture_sha256"], self.digest)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            make_explain_query(self.connection, "unknown")

    def test_agentic_answer_cites_the_plan_and_statistics_for_its_table(self):
        self.connection.read_only = False
        migration = import_module("migrations.versions.0009_create_table_statistics_states")
        with patch.object(migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("CREATE TABLE", "CREATE TEMP TABLE"))):
            migration.upgrade()
        fixture, digest = load_statistics_fixture(ROOT / "data/sandbox/table_statistics_v1.json")
        save_table_statistics_fixture(self.connection, fixture, digest)
        self.connection.commit()
        self.connection.read_only = True

        state_id = "atlas-schema-v1-a"
        query_id = "Q-ATLAS-CUSTOMER-LOOKUP"
        question = f"What is the estimated row count of the table scanned by {query_id}?"
        registry = {
            "explain_query": {"definition": TOOL_DEFINITION, "version": TOOL_VERSION,
                              "function": make_explain_query(self.connection, state_id),
                              "provenance": {"state_id": state_id}},
            "get_table_statistics": {
                "definition": table_statistics.TOOL_DEFINITION, "version": table_statistics.TOOL_VERSION,
                "function": table_statistics.make_get_table_statistics(self.connection, state_id),
                "provenance": {"state_id": state_id},
            },
        }
        table_name = "atlas_app.orders"
        self.assertNotIn(table_name, question)
        call = {"type": "function_call", "call_id": "call_plan", "name": "explain_query",
                "arguments": json.dumps({"query_id": query_id})}
        arguments = {"table_name": table_name}
        next_call = {"type": "function_call", "call_id": "call_stats", "name": "get_table_statistics",
                     "arguments": json.dumps(arguments)}
        answer = "The query scans atlas_app.orders [S1]. The table has an estimated 80,000 rows [S2]."
        client = Mock()
        client.responses.create.side_effect = [
            SimpleNamespace(id=f"resp_{item['call_id']}", model="gpt-6-luna", status="completed", output_text="",
                            output=[SimpleNamespace(**item, model_dump=lambda value=item, **options: value)],
                            usage=None, incomplete_details=None)
            for item in (call, next_call)
        ] + [SimpleNamespace(id="resp_answer", model="gpt-6-luna", status="completed", output_text=answer,
                             usage=None, incomplete_details=None)]

        generator = GeneratorSettings("gpt-6-luna")
        final = answer_question(client, generator, question, registry)

        observation, statistics = final["tool_results"]
        self.assertEqual(observation["call_id"], "call_plan")
        result = observation["result"]
        self.assertEqual((result["state_id"], result["query_id"], result["status"]), (state_id, query_id, "available"))
        plan = result["plan"][0]["Plan"]
        self.assertEqual((plan["Schema"], plan["Relation Name"], plan["Node Type"]), ("atlas_app", "orders", "Index Scan"))
        self.assertEqual(plan["Plan Rows"], 24)

        first_request, request, final_request = [call.kwargs for call in client.responses.create.call_args_list]
        self.assertEqual(first_request["input"], [{"role": "user", "content": question}])
        original, prior_call, tool_output = request["input"]
        self.assertEqual(original, {"role": "user", "content": question})
        self.assertEqual(prior_call, call)
        self.assertEqual(tool_output["type"], "function_call_output")
        self.assertEqual(tool_output["call_id"], "call_plan")
        self.assertEqual(json.loads(tool_output["output"]), {"label": "S1", **observation})
        self.assertFalse(request["store"])
        self.assertEqual(final["tool_decisions"][1]["validated_calls"], [
            {"call_id": "call_stats", "name": "get_table_statistics", "arguments": arguments},
        ])
        self.assertEqual(statistics["call_id"], "call_stats")
        self.assertEqual(statistics["tool_version"], table_statistics.TOOL_VERSION)
        self.assertEqual(statistics["result"], {
            "state_id": state_id, "table_name": table_name, "status": "available",
            "estimated_rows": 80_000, "pages": 4_000, "total_bytes": 50_331_648,
            "recorded_at": "2026-12-05T00:00:00Z",
        })

        self.assertNotIn("tools", final_request)
        prompt = json.loads(final_request["input"])
        self.assertEqual(prompt["question"], question)
        self.assertEqual(prompt["sources"], final["sources"])
        self.assertEqual([source["label"] for source in final["sources"]], ["S1", "S2"])
        self.assertEqual([json.loads(source["text"]) for source in final["sources"]], [observation, statistics])
        self.assertTrue(final["ok"])
        self.assertEqual(final["answer"], answer)
        self.assertEqual(final["citation_validation"]["cited_labels"], ["S1", "S2"])

    def test_identical_repeat_and_conflicting_batch_rollback(self):
        self.connection.read_only = False
        save_query_plans_fixture(self.connection, self.fixture, self.digest)
        self.connection.commit()
        changed = deepcopy(self.fixture)
        changed["states"][0]["plans"].pop()
        changed["states"].insert(0, {"state_id": "partial", "plans": []})
        with self.assertRaisesRegex(ValueError, "state differs"), self.connection.transaction():
            save_query_plans_fixture(self.connection, changed, self.digest)
        self.connection.rollback()
        self.assertEqual(self.connection.execute("SELECT count(*) FROM query_plan_states WHERE state_id='partial'").fetchone(), (0,))
        self.assertEqual(self.connection.execute("SELECT count(*) FROM query_plan_states").fetchone(), (3,))

    def test_downgrade_drops_only_the_temporary_table(self):
        self.connection.read_only = False
        with patch.object(self.migration.op, "execute", side_effect=lambda sql:
                          self.connection.execute(sql.replace("query_plan_states", "pg_temp.query_plan_states"))):
            self.migration.downgrade()
        self.assertEqual(self.connection.execute("SELECT to_regclass('pg_temp.query_plan_states')").fetchone(), (None,))
