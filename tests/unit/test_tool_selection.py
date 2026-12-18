"""Bounded call selection validation and dispatch, without hosted requests."""

import json
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.tools import query_plan, table_statistics
from rag_workflow_lab.tool_selection import execute_selected_tools, select_tools, validate_calls


class ToolSelectionTests(unittest.TestCase):
    def setUp(self):
        self.schema = {"type": "object", "properties": {"resource_id": {"type": "string"}},
                       "required": ["resource_id"], "additionalProperties": False}
        self.candidates = [{"tool_name": name, "tool_version": name + "_v1", "status": "enabled",
                            "card_text": "Read a recorded value.", "input_schema": self.schema}
                           for name in ("first", "second", "third")]
        self.registry = {item["tool_name"]: {"version": item["tool_version"],
                         "definition": {"type": "function", "name": item["tool_name"], "parameters": self.schema},
                         "function": Mock(return_value={"value": 1}), "provenance": {"state_id": "fixture"}}
                         for item in self.candidates}
        self.calls = [{"call_id": f"call-{n}", "name": item["tool_name"],
                       "arguments": json.dumps({"resource_id": f"resource-{n}"})}
                      for n, item in enumerate(self.candidates, 1)]
        self.question = "Read resource-1, resource-2 and resource-3."

    def test_three_distinct_calls_execute_once_each_in_validated_order(self):
        calls, rejected = validate_calls(self.calls, self.candidates)
        self.assertEqual(rejected, [])
        results = execute_selected_tools({"ok": True, "calls": calls}, self.registry)
        self.assertEqual([result["tool_name"] for result in results], ["first", "second", "third"])
        for n, name in enumerate(self.registry, 1):
            self.registry[name]["function"].assert_called_once_with(resource_id=f"resource-{n}")

    def test_rejects_over_budget_and_preserves_distinct_valid_calls(self):
        accepted, rejected = validate_calls(self.calls + [self.calls[0]], self.candidates)
        self.assertEqual([call["name"] for call in accepted], ["first", "second", "third"])
        self.assertEqual([item["index"] for item in rejected], [3])
        for invalid in (self.calls[0], {**self.calls[1], "name": "unknown"},
                        {**self.calls[1], "call_id": self.calls[0]["call_id"]}):
            accepted, rejected = validate_calls([self.calls[0], invalid, self.calls[2]], self.candidates)
            self.assertEqual([call["name"] for call in accepted], ["first", "third"])
            self.assertEqual([item["index"] for item in rejected], [1])
        for entry in self.registry.values():
            entry["function"].assert_not_called()

    def test_same_candidate_can_run_for_different_arguments_within_call_limit(self):
        raw = [{**call, "name": "first"} for call in self.calls]
        duplicate = {**raw[0], "call_id": "duplicate"}
        extra = {**raw[0], "call_id": "extra", "arguments": '{"resource_id":"resource-4"}'}
        calls, rejected = validate_calls([raw[0], duplicate, *raw[1:], extra], self.candidates)
        self.assertEqual([call["call_id"] for call in calls], [call["call_id"] for call in raw])
        self.assertEqual([item["index"] for item in rejected], [1, 4])
        results = execute_selected_tools({"ok": True, "calls": calls}, self.registry)
        self.assertEqual([result["arguments"]["resource_id"] for result in results],
                         ["resource-1", "resource-2", "resource-3"])
        self.assertEqual(self.registry["first"]["function"].call_count, 3)

    def test_rejects_missing_extra_nonstring_and_malformed_arguments(self):
        for arguments in ({}, {"resource_id": "resource-1", "state_id": "arbitrary"},
                          {"resource_id": None}, {"resource_id": " "}):
            with self.subTest(arguments=arguments):
                calls, rejected = validate_calls([{**self.calls[0], "arguments": json.dumps(arguments)}], self.candidates)
                self.assertEqual(calls, [])
                self.assertEqual(len(rejected), 1)
        calls, rejected = validate_calls([{**self.calls[0], "arguments": "not JSON"}], self.candidates)
        self.assertEqual(calls, [])
        self.assertEqual(len(rejected), 1)

    def test_empty_candidates_skip_model_and_invalid_selection_cannot_execute(self):
        client = Mock()
        selection = select_tools(client, None, self.question, [], [], self.registry, {"allowed": False})
        self.assertTrue(selection["ok"])
        self.assertEqual(execute_selected_tools(selection, self.registry), [])
        client.responses.create.assert_not_called()
        with self.assertRaises(ValueError):
            execute_selected_tools({"ok": False, "calls": self.calls}, self.registry)

    def test_planned_or_stale_candidate_contract_fails_before_model_call(self):
        client = Mock()
        for edit in ({"status": "planned"}, {"tool_version": "changed"}, {"input_schema": {}}):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                select_tools(client, None, self.question, [], [{**self.candidates[0], **edit}],
                             self.registry, {"allowed": False})
        client.responses.create.assert_not_called()

    def test_row_estimate_tools_use_native_descriptions_after_discovery(self):
        candidates = [self.candidates[0]]
        for module in (query_plan, table_statistics):
            definition = module.TOOL_DEFINITION
            name = definition["name"]
            candidates.append({"tool_name": name, "tool_version": module.TOOL_VERSION, "status": "enabled",
                               "card_text": "Pinned retrieval card", "input_schema": definition["parameters"]})
            self.registry[name] = {"version": module.TOOL_VERSION, "definition": definition}
        with patch("rag_workflow_lab.tool_selection.generate_text", return_value={
            "status": "completed", "answer": "No tool needed.", "tool_calls": [],
        }) as generate:
            select_tools(Mock(), GeneratorSettings("gpt-6-luna"), self.question, [], candidates, self.registry,
                         {"allowed": False})
        self.assertEqual([tool["description"] for tool in generate.call_args.kwargs["tools"]], [
            self.candidates[0]["card_text"], query_plan.TOOL_DEFINITION["description"],
            table_statistics.TOOL_DEFINITION["description"],
        ])


if __name__ == "__main__":
    unittest.main()
