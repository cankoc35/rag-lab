"""Tool cards and tool-retrieval references: committed data, code parity and rejected edits."""

from copy import deepcopy
import json
from pathlib import Path
import unittest

from rag_workflow_lab.embeddings import file_sha256
from rag_workflow_lab.evaluation.tool_questions import validate_tool_questions
from rag_workflow_lab.tools.catalog import card_text, load_catalog, validate_catalog


ROOT = Path(__file__).resolve().parents[2]
CATALOG = ROOT / "data/tools/catalog_v1.json"
QUESTIONS = ROOT / "data/evaluation/dev/tool_retrieval_questions_v1.json"


class ToolCatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog(CATALOG)
        self.tools = {tool["name"]: tool for tool in self.catalog["tools"]}

    def test_ten_tools_with_six_initial_and_only_implemented_ones_enabled(self):
        self.assertEqual(len(self.tools), 10)
        self.assertEqual(sum(tool["stage"] == "initial" for tool in self.tools.values()), 6)
        enabled = {name for name, tool in self.tools.items() if tool["status"] == "enabled"}
        self.assertEqual(enabled, {"search_documents", "get_replica_lag"})

    def test_rejects_drift_from_implementation_and_wrong_status(self):
        edits = (
            lambda tools: tools[0]["input_schema"]["properties"]["query"].update(description="Changed."),
            lambda tools: tools[1].update(version="get_replica_lag_v2"),
            lambda tools: tools[2].update(status="enabled", version="inspect_table_schema_v2"),
            lambda tools: tools[7].update(status="enabled"),
        )
        for number, edit in enumerate(edits):
            with self.subTest(number):
                catalog = deepcopy(self.catalog)
                edit(catalog["tools"])
                with self.assertRaisesRegex(ValueError, "implement"):
                    validate_catalog(catalog)

    def test_runtime_catalog_enables_schema_inspection_and_preserves_card_text(self):
        active = load_catalog(ROOT / "data/tools/catalog_v1_1.json")
        self.assertEqual(active["catalog_version"], "1.1.0")
        self.assertEqual({tool["name"] for tool in active["tools"] if tool["status"] == "enabled"},
                         {"search_documents", "get_replica_lag", "inspect_table_schema"})
        self.assertEqual([card_text(tool) for tool in active["tools"]],
                         [card_text(tool) for tool in self.catalog["tools"]])

    def test_v1_2_enables_only_the_index_card_relative_to_v1_1(self):
        previous = load_catalog(ROOT / "data/tools/catalog_v1_1.json")
        active = load_catalog(ROOT / "data/tools/catalog_v1_2.json")
        self.assertEqual(active["catalog_version"], "1.2.0")
        activated = next(tool for tool in previous["tools"] if tool["name"] == "list_table_indexes")
        self.assertEqual(activated["status"], "planned")
        activated["status"] = "enabled"
        self.assertEqual(active["tools"], previous["tools"])

    def test_v1_3_enables_query_plans_and_preserves_the_previous_cards(self):
        previous = load_catalog(ROOT / "data/tools/catalog_v1_2.json")
        active = load_catalog(ROOT / "data/tools/catalog_v1_3.json")
        self.assertEqual(active["catalog_version"], "1.3.0")
        next(tool for tool in previous["tools"] if tool["name"] == "explain_query")["status"] = "enabled"
        self.assertEqual(active["tools"], previous["tools"])

    def test_v1_4_enables_backup_runs_and_preserves_previous_cards(self):
        previous = load_catalog(ROOT / "data/tools/catalog_v1_3.json")
        active = load_catalog(ROOT / "data/tools/catalog_v1_4.json")
        self.assertEqual(active["catalog_version"], "1.4.0")
        next(tool for tool in previous["tools"] if tool["name"] == "get_backup_run")["status"] = "enabled"
        self.assertEqual(active["tools"], previous["tools"])

    def test_rejects_loose_schemas_duplicates_and_incomplete_cards(self):
        edits = (
            lambda tools: tools[2]["input_schema"].update(additionalProperties=True),
            lambda tools: tools[2]["input_schema"].update(required=[]),
            lambda tools: tools[2]["input_schema"]["properties"]["table_name"].pop("description"),
            lambda tools: tools[3].update(name="inspect_table_schema"),
            lambda tools: tools[3].update(version="other_v1"),
            lambda tools: tools[3].update(stage="later"),
            lambda tools: tools[3].update(expected_answer="gold"),
            lambda tools: tools[3]["card"].update(examples=[]),
            lambda tools: tools[3]["card"].update(purpose=" "),
            lambda tools: tools[3].update(output_fields=[]),
        )
        for number, edit in enumerate(edits):
            with self.subTest(number):
                catalog = deepcopy(self.catalog)
                edit(catalog["tools"])
                with self.assertRaises(ValueError):
                    validate_catalog(catalog)

    def test_v1_5_enables_statistics_and_preserves_previous_cards(self):
        previous = load_catalog(ROOT / "data/tools/catalog_v1_4.json")
        active = load_catalog(ROOT / "data/tools/catalog_v1_5.json")
        self.assertEqual(active["catalog_version"], "1.5.0")
        next(tool for tool in previous["tools"] if tool["name"] == "get_table_statistics")["status"] = "enabled"
        self.assertEqual(active["tools"], previous["tools"])
        self.assertEqual(sum(tool["status"] == "enabled" for tool in active["tools"]), 7)

    def test_card_text_embeds_purpose_use_arguments_and_examples_only(self):
        tool = self.tools["get_backup_run"]
        text = card_text(tool)
        for part in ("Tool: get_backup_run", tool["card"]["purpose"], tool["card"]["use_when"],
                     "job_id: Backup job ID", "run_date: UTC date", *tool["card"]["examples"]):
            self.assertIn(part, text)
        for hidden in (tool["version"], "planned", "archive_sha256", "initial"):
            self.assertNotIn(hidden, text)
        self.assertIn("Arguments: none", card_text(self.tools["get_lock_snapshot"]))


class ToolQuestionTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog(CATALOG)
        self.dataset = json.loads(QUESTIONS.read_text(encoding="utf-8"))

    def edited(self, target, **fields):
        dataset = deepcopy(self.dataset)
        next(q for q in dataset["questions"] if q["question_id"] == target).update(fields)
        return dataset

    def test_committed_questions_are_valid_and_pin_the_catalog_bytes(self):
        validate_tool_questions(self.dataset, self.catalog)
        self.assertEqual(self.dataset["catalog"]["sha256"], file_sha256(CATALOG))

    def test_questions_cover_every_tool_and_case_type(self):
        questions = self.dataset["questions"]
        required = {name for question in questions for name in question["required_tools"]}
        self.assertEqual(required, {tool["name"] for tool in self.catalog["tools"]})
        self.assertEqual({question["case_type"] for question in questions}, {
            "document_only", "single_tool", "document_plus_tool", "multi_tool", "missing_input", "out_of_scope"})

    def test_rejects_inconsistent_references(self):
        example = self.catalog["tools"][1]["card"]["examples"][0]
        datasets = (
            self.edited("T02", question_id="T01"),
            self.edited("T05", required_tools=["drop_table"]),
            self.edited("T24", required_tools=["search_documents", "get_maintenance_history",
                                               "get_backup_run", "get_table_statistics"]),
            self.edited("T05", required_tools=["search_documents", "inspect_table_schema"]),
            self.edited("T19", optional_tools=["explain_query"]),
            self.edited("T27", missing_arguments=["replica_id"]),
            self.edited("T27", missing_arguments=[]),
            self.edited("T08", missing_arguments=["run_date"]),
            self.edited("T30", optional_tools=["search_documents"]),
            self.edited("T13", question=f"  {example.upper()} "),
            self.edited("T13", expected_answer="3 seconds"),
            self.edited("T13", rationale=" "),
        )
        for number, dataset in enumerate(datasets):
            with self.subTest(number):
                with self.assertRaises(ValueError):
                    validate_tool_questions(dataset, self.catalog)
        dataset = deepcopy(self.dataset)
        dataset["catalog"]["catalog_version"] = "2.0.0"
        with self.assertRaisesRegex(ValueError, "catalog version"):
            validate_tool_questions(dataset, self.catalog)


if __name__ == "__main__":
    unittest.main()
