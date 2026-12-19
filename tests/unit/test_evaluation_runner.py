"""Checks for offline aggregation of completed and incomplete records."""

from hashlib import sha256
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import json
from unittest.mock import Mock, call, patch

from rag_workflow_lab.evaluation.runner import ENHANCED_RERANKER_PAIR, POLICIES, ROUTER_COMPARISONS, replay_comparison, run_batch


class EvaluationReplayTests(unittest.TestCase):
    def setUp(self):
        buckets = {"normal": 4, "cached": 7, "write_30m": 8, "write_12h": 3, "output": 2}
        call = {"name": "answer", "usage": {"total_tokens": 24}, "priced_tokens": buckets}
        self.saved = {
            "questions": {"P01": {"question": "What does EXPLAIN do?"}},
            "prices": {"normal": ".10", "cached": ".01", "write_30m": ".125", "write_12h": ".25", "output": ".50"},
            "policies": {policy: {"P01": {"trace_id": policy, "full_correctness": 1,
                                           "elapsed_seconds": 2, "model_calls": [call]}}
                         for policy in POLICIES},
            "summary": {"simple": {"complete_answers": 100}},
        }
        self.saved["policies"]["routed"]["P01"]["model_calls"].insert(0, {**call, "name": "router_decision"})

    def test_recomputes_saved_cost_and_counts_router_calls_separately(self):
        result = replay_comparison(self.saved)
        simple = result["summary"]["simple"]
        self.assertEqual(simple["complete_answers"], 1)
        self.assertEqual(simple["total_seconds"], 2)
        self.assertEqual(simple["total_tokens"], 24)
        self.assertEqual(simple["estimate_usd"], "0.00000322")
        self.assertEqual(simple["uncached_estimate_usd"], "0.0000032")
        routed = result["summary"]["routed"]
        self.assertEqual((routed["model_requests"], routed["total_tokens"], routed["estimate_usd"]),
                         (2, 48, "0.00000644"))
        self.assertEqual(result["router_overhead"],
                         {"api_requests": 1, "tokens": 24, "estimate_usd": "0.00000322", "total_seconds": 0})

    def test_missing_usage_leaves_policy_cost_unknown(self):
        self.saved["policies"]["enhanced"]["P01"]["model_calls"].append({"name": "failed_answer", "usage": None})
        result = replay_comparison(self.saved)["summary"]["enhanced"]
        self.assertEqual(result["model_requests"], 2)
        self.assertFalse(result["usage_complete"])
        self.assertIsNone(result["estimate_usd"])

    def test_requires_the_same_questions_and_a_saved_correctness_judgment(self):
        self.saved["policies"]["simple"]["P01"].pop("full_correctness")
        with self.assertRaisesRegex(ValueError, "saved 0 or 1 judgment"):
            replay_comparison(self.saved)
        self.saved["policies"]["simple"].clear()
        with self.assertRaisesRegex(ValueError, "exactly the reference question IDs"):
            replay_comparison(self.saved)

    def test_replays_separate_judgments_without_modifying_raw_records(self):
        judgments = {policy: {"P01": 0} for policy in POLICIES}
        result = replay_comparison(self.saved, judgments)
        self.assertTrue(all(value["complete_answers"] == 0 for value in result["summary"].values()))
        self.assertEqual(self.saved["policies"]["simple"]["P01"]["full_correctness"], 1)

    def test_question_inputs_support_the_existing_dataset_and_case_manifest(self):
        from scripts.run_evaluation import read_question_cases

        case = {"question": "What does EXPLAIN do?", "expected_answer": "A private reference"}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "questions.json"
            for dataset in ({"cases": {"P01": case}}, {"questions": [{"question_id": "P01", **case}]}):
                path.write_text(json.dumps(dataset), encoding="utf-8")
                selected = read_question_cases(path, ["P01"])
                self.assertEqual(list(selected), ["P01"])
                self.assertEqual(selected["P01"]["question"], case["question"])

    def test_enhanced_reranker_is_separate_from_agentic_document_search(self):
        from scripts.run_evaluation import build_workflows

        large_score, small_score, embedder = Mock(), Mock(), Mock()
        large = {"model_id": "Qwen/Qwen3-Reranker-4B"}
        small = {"model_id": "Qwen/Qwen3-Reranker-0.6B"}
        registry = {name: {"provenance": {"state_id": "fixture"}}
                    for name in ("get_replica_lag", "get_backup_run")}
        with (patch("scripts.run_evaluation.make_search_documents") as search,
              patch("scripts.run_evaluation.atlas_tools", return_value=registry)):
            workflows = build_workflows(None, None, embedder, None, None, large_score, large,
                                        enhanced_score=small_score, enhanced_reranker=small, status_mode=True)
        self.assertIs(search.call_args.args[-1], large_score)
        self.assertIs(workflows["enhanced"].keywords["score_passage"], small_score)
        self.assertEqual(workflows["routed"].keywords["enhanced_options"]["reranker_settings"], small)
        self.assertIs(workflows["routed"].keywords["agentic_registry"], registry)
        self.assertEqual(workflows["simple"].keywords["evidence_prompt_version"], "answer_status_v1")
        self.assertTrue(workflows["agentic"].keywords["status_mode"])
        self.assertNotIn("evidence_prompt_version", workflows["enhanced"].keywords)

    def test_labeled_batch_reports_semantic_abstention_separately_from_correctness(self):
        self.saved["questions"]["P01"].update(group="document", expected_abstention=False)
        self.saved["questions"]["P02"] = {"question": "Is this known?", "group": "missing", "expected_abstention": True}
        for policy, records in self.saved["policies"].items():
            records["P02"] = {**records["P01"], "trace_id": f"{policy}-second", "outcome": "answered",
                              "elapsed_seconds": 8}
        judgments = {policy: {"P01": {"full_correctness": 0, "abstained": True},
                              "P02": {"full_correctness": 0, "abstained": True}} for policy in POLICIES}
        result = replay_comparison(self.saved, judgments)["summary"]["simple"]
        self.assertEqual(result["complete_answers"], 0)
        self.assertEqual(result["by_group"]["missing"], {"complete_answers": 0, "questions": 1})
        self.assertEqual((result["median_seconds"], result["p95_seconds"]), (5, 8))
        self.assertEqual(result["abstention"]["true_positives"], 1)
        self.assertEqual(result["abstention"]["false_positives"], 1)
        self.assertAlmostEqual(result["abstention"]["f1"], 2 / 3)
        self.saved["policies"]["simple"]["P02"]["status"] = "error"
        with self.assertRaisesRegex(ValueError, "errors cannot count as abstentions"):
            replay_comparison(self.saved, judgments)
        judgments["simple"]["P02"]["abstained"] = False
        abstention = replay_comparison(self.saved, judgments)["summary"]["simple"]["abstention"]
        self.assertEqual((abstention["false_negatives"], abstention["f1"]), (1, 0.0))

    def test_runtime_summary_does_not_infer_quality_and_reports_routes_and_failures(self):
        self.saved["policies"]["routed"]["P01"].update(
            workflow="agentic", status="error", rejected_tool_calls=2,
            tools=[{"name": "explain_query", "status": "error", "elapsed_seconds": 0.5}],
            stage_seconds={"retrieval": 0.25},
        )
        result = replay_comparison(self.saved, runtime_only=True)
        routed = result["summary"]["routed"]
        self.assertNotIn("complete_answers", routed)
        self.assertEqual(result["router_routes"], {"agentic": 1})
        self.assertEqual(routed["model_requests_histogram"], {2: 1})
        self.assertEqual(routed["failed_attempts"], 1)
        self.assertEqual(routed["tool_execution_errors"], 1)
        self.assertEqual(routed["rejected_tool_calls"], 2)
        self.assertEqual(routed["component_seconds"],
                         {"retrieval": 0.25, "document_search_tools": 0, "sandbox_tools": 0.5})

    def test_combined_report_recomputes_quality_cost_and_latency_in_each_split(self):
        self.saved["questions"]["P01"].update(split="development", expected_abstention=False)
        self.saved["questions"]["N001"] = {"split": "heldout", "expected_abstention": True}
        for policy, records in self.saved["policies"].items():
            records["N001"] = {**records["P01"], "trace_id": f"{policy}-heldout",
                               "elapsed_seconds": 8, "model_calls": []}
        judgments = {policy: {"P01": {"full_correctness": 0, "abstained": True},
                              "N001": {"full_correctness": 1, "abstained": True}} for policy in POLICIES}
        report = replay_comparison(self.saved, judgments)
        self.assertEqual(report["summary"]["simple"]["accuracy"], 0.5)
        self.assertAlmostEqual(report["summary"]["simple"]["abstention"]["f1"], 2 / 3)
        development = report["by_split"]["development"]["summary"]["simple"]
        heldout = report["by_split"]["heldout"]["summary"]["simple"]
        self.assertEqual((development["accuracy"], development["median_seconds"]), (0, 2))
        self.assertEqual((heldout["accuracy"], heldout["median_seconds"], heldout["total_tokens"]), (1, 8, 0))
        self.assertEqual(heldout["abstention"]["f1"], 1)
        self.assertEqual(report["by_split"]["heldout"]["router_overhead"]["api_requests"], 0)

    def test_router_only_batch_keeps_question_ids_and_supports_split_replay(self):
        questions = {"P01": "What does EXPLAIN do?", "N001": "Is this known?"}
        labels = {"P01": {"split": "development", "expected_abstention": False},
                  "N001": {"split": "heldout", "expected_abstention": True}}
        base = self.saved["policies"]["routed"]["P01"]
        results = [{**base, "status": "ok", "workflow": "simple"},
                   {**base, "trace_id": "second", "status": "ok", "workflow": "enhanced"}]
        routed = Mock(side_effect=[{"outcome": "answered"}, {"outcome": "abstained"}])

        with TemporaryDirectory() as directory, patch(
            "rag_workflow_lab.evaluation.runner.read_attempt", side_effect=results
        ) as read:
            output = run_batch(None, questions, {"routed": routed}, Path(directory) / "router-run",
                               {"prices": self.saved["prices"]}, case_labels=labels)
            saved = json.loads(output.read_text())
            grades = json.loads(output.with_name("judgments.json").read_text())
            runtime = json.loads(output.with_name("runtime_summary.json").read_text())

        self.assertEqual(routed.call_args_list,
                         [call(question, run_id="router-run", question_id=qid) for qid, question in questions.items()])
        self.assertEqual([args.args[1:4] for args in read.call_args_list],
                         [("router-run", "routed", qid) for qid in questions])
        self.assertEqual(saved["run_id"], "router-run")
        self.assertEqual(list(saved["policies"]), ["routed"])
        self.assertEqual(list(saved["policies"]["routed"]), list(questions))
        self.assertEqual(runtime["router_routes"], {"simple": 1, "enhanced": 1})
        self.assertEqual(runtime["router_overhead"]["api_requests"], 2)
        self.assertEqual(runtime["by_split"]["heldout"]["summary"]["routed"]["questions"], 1)
        grades["routed"] = {"P01": {"full_correctness": 1, "abstained": False},
                            "N001": {"full_correctness": 1, "abstained": True}}
        self.assertEqual(replay_comparison(saved, grades)["summary"]["routed"]["complete_answers"], 2)

    def test_pilot30_preserves_the_original_twenty_questions_and_rubrics(self):
        root = Path(__file__).resolve().parents[2]
        launcher = (root / "scripts/run_evaluation_20.sh").read_text()
        original_ids = launcher.split("questions=(\n")[1].split("\n)")[0]
        original_ids = [qid for line in original_ids.splitlines() for qid in line.split("#")[0].split()]
        manifest = json.loads((root / "data/evaluation/dev/workflow_pilot30_v1.json").read_text())
        cases = manifest["cases"]
        source = (root / manifest["derived_from"]["path"]).read_bytes()
        self.assertEqual(sha256(source).hexdigest(), manifest["derived_from"]["sha256"])
        self.assertEqual(list(cases)[:20], original_ids)
        self.assertEqual(len(cases), 30)
        self.assertEqual(len({case["question"] for case in cases.values()}), 30)
        self.assertEqual(sum(case["expected_abstention"] for case in cases.values()), 6)
        for row in json.loads(source)["questions"]:
            if row["question_id"] in original_ids:
                case = cases[row["question_id"]]
                self.assertEqual(case["question"], row["question"])
                self.assertEqual(case["expected_answer"], row["expected_answer"])
                self.assertEqual(case["requirements"], [item["statement"] for item in row["answer_requirements"]])

    def test_standalone_enhanced_batch_uses_enhanced_traces_and_replays(self):
        attempt = {**self.saved["policies"]["enhanced"]["P01"], "status": "ok",
                   "workflow": "enhanced", "stage_seconds": {"reranking": 0.25}}
        enhanced = Mock(return_value={"outcome": "answered"})
        labels = {"P01": {"group": "document", "expected_abstention": False}}
        with TemporaryDirectory() as directory, patch(
            "rag_workflow_lab.evaluation.runner.read_attempt", return_value=attempt
        ) as read:
            output = run_batch(None, {"P01": "Question"}, {"enhanced": enhanced}, Path(directory) / "enhanced-run",
                               {"prices": self.saved["prices"]}, case_labels=labels)
            saved = json.loads(output.read_text())
            runtime = json.loads(output.with_name("runtime_summary.json").read_text())

        enhanced.assert_called_once_with("Question", run_id="enhanced-run", question_id="P01")
        self.assertEqual(read.call_args.args[1:4], ("enhanced-run", "enhanced", "P01"))
        self.assertEqual(list(runtime), ["summary"])
        self.assertEqual(runtime["summary"]["enhanced"]["component_seconds"]["reranking"], 0.25)
        grades = {"enhanced": {"P01": {"full_correctness": 1, "abstained": False}}}
        self.assertEqual(replay_comparison(saved, grades)["summary"]["enhanced"]["complete_answers"], 1)

    def test_router_comparisons_rotate_first_attempt_and_use_distinct_trace_runs(self):
        def attempt(writer, run_id, workflow, question_id, seconds):
            policy = run_id.removeprefix("matched-")
            self.assertEqual(workflow, policy if policy in POLICIES else "routed")
            call = {"name": "router_decision", "elapsed_seconds": 0.25, "usage": None}
            calls = [call, call] if question_id in ("P01", "P02") else [call]
            return {"trace_id": f"{run_id}-{question_id}", "status": "ok", "workflow": "enhanced",
                    "elapsed_seconds": seconds, "model_calls": calls if workflow == "routed" else []}

        for version_set, versions in (*ROUTER_COMPARISONS.items(), ("enhanced-rerankers", ENHANCED_RERANKER_PAIR)):
            with self.subTest(version_set=version_set):
                questions = {f"P0{i}": f"Question {i}" for i in range(1, len(versions) + 1)}
                labels = {qid: {"target_workflow": "enhanced"} for qid in questions}
                workflows = dict.fromkeys(versions, lambda *_args, **_kwargs: {})
                with TemporaryDirectory() as directory, patch(
                    "rag_workflow_lab.evaluation.runner.read_attempt", side_effect=attempt
                ) as read:
                    output = run_batch(None, questions, workflows, Path(directory) / "matched",
                                       {"prices": self.saved["prices"]}, case_labels=labels)
                    summary = json.loads(output.with_name("runtime_summary.json").read_text())["summary"]

                for i, qid in enumerate(questions):
                    trace_runs = [call.args[1] for call in read.call_args_list if call.args[3] == qid]
                    self.assertEqual(trace_runs[0], f"matched-{versions[i]}")
                    self.assertEqual(set(trace_runs), {f"matched-{version}" for version in versions})
                for version in versions:
                    if version in POLICIES:
                        self.assertNotIn("target_route_matches", summary[version])
                        self.assertEqual(summary[version]["questions"], len(questions))
                        continue
                    self.assertEqual(summary[version]["target_route_matches"], len(questions))
                    self.assertEqual(summary[version]["median_router_seconds"],
                                     0.375 if len(questions) == 4 else 0.5)

    def test_recovery_retries_only_failed_attempts_and_preserves_other_records(self):
        policies = ROUTER_COMPARISONS["v10-all"]
        questions = {"P01": "Question 1", "P02": "Question 2"}
        labels = {qid: {"expected_abstention": False} for qid in questions}
        previous = {
            "run_id": "original", "prices": self.saved["prices"],
            "questions": {qid: {"question": question, **labels[qid]} for qid, question in questions.items()},
            "policies": {policy: {qid: {"trace_id": f"{policy}-{qid}", "status": "ok", "workflow": policy,
                                        "elapsed_seconds": 2, "model_calls": []} for qid in questions}
                         for policy in policies},
        }
        previous["policies"]["simple"]["P02"]["status"] = "error"
        previous["policies"]["router_v10_conditional"]["P01"]["status"] = "error"
        workflows = {policy: Mock(return_value={"outcome": "answered"}) for policy in policies}

        def attempt(writer, run_id, workflow, question_id, seconds):
            return {"trace_id": f"{run_id}-{question_id}", "status": "ok", "workflow": workflow,
                    "elapsed_seconds": seconds, "model_calls": []}

        with TemporaryDirectory() as directory, patch(
            "rag_workflow_lab.evaluation.runner.read_attempt", side_effect=attempt,
        ) as read:
            output = run_batch(None, questions, workflows, Path(directory) / "recovered",
                               {"prices": self.saved["prices"]}, case_labels=labels, previous=previous)
            saved = json.loads(output.read_text())
            summary = json.loads(output.with_name("runtime_summary.json").read_text())["summary"]

        self.assertEqual(read.call_count, 2)
        self.assertEqual(workflows["simple"].call_args.args, (questions["P02"],))
        self.assertEqual(workflows["router_v10_conditional"].call_args.args, (questions["P01"],))
        workflows["enhanced"].assert_not_called()
        workflows["agentic"].assert_not_called()
        self.assertEqual(saved["policies"]["enhanced"], previous["policies"]["enhanced"])
        self.assertEqual(saved["policies"]["simple"]["P01"], previous["policies"]["simple"]["P01"])
        self.assertEqual(previous["policies"]["simple"]["P02"]["status"], "error")
        self.assertEqual(saved["recovery"]["replaced_trace_ids"]["simple"], {"P02": "simple-P02"})
        self.assertTrue(all(row["questions"] == 2 and row["failed_attempts"] == 0 for row in summary.values()))
