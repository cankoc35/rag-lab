"""Record a matched development batch and replay comparisons from saved judgments."""

import argparse
from collections import Counter
from decimal import Decimal, InvalidOperation
import json
from math import ceil, isfinite
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

from rag_workflow_lab.evaluation.metrics import PRICE_BUCKETS, summarize_calls
from rag_workflow_lab.evaluation.records import read_attempt


POLICIES = ("simple", "enhanced", "agentic", "routed")


def run_batch(writer, questions: dict[str, str], workflows: dict, directory: Path, metadata: dict,
              *, case_labels: dict | None = None) -> Path:
    """Run the four policies for each question and save finalized attempts."""
    if not questions or set(workflows) != set(POLICIES):
        raise ValueError("Expected questions and all four workflows.")
    directory.mkdir(parents=True)
    output = directory / "comparison.json"
    temporary = directory / "comparison.tmp"
    comparison = {
        **metadata, "run_id": directory.name,
        "questions": {qid: {"question": question, **(case_labels or {}).get(qid, {})}
                      for qid, question in questions.items()},
        "policies": {policy: {} for policy in POLICIES},
    }

    def checkpoint() -> None:
        temporary.write_text(json.dumps(comparison, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temporary.replace(output)

    checkpoint()
    judgments = {policy: {qid: {"full_correctness": None, "abstained": None} if case_labels else None
                          for qid in questions} for policy in POLICIES}
    (directory / "judgments.json").write_text(json.dumps(judgments, indent=2) + "\n", encoding="utf-8")
    for policy in POLICIES:
        for qid, question in questions.items():
            print(f"{policy} {qid}", file=sys.stderr, flush=True)
            started = perf_counter()
            result = {}
            error = None
            try:
                result = workflows[policy](question, run_id=directory.name, question_id=qid)
            except Exception as exc:
                error = exc
            attempt = read_attempt(writer, directory.name, policy, qid, perf_counter() - started)
            if attempt is None or attempt["status"] == "running":
                raise RuntimeError(f"{policy}/{qid} did not finish its trace.") from error
            attempt["outcome"] = "error" if attempt["status"] == "error" else result.get("outcome", "completed")
            comparison["policies"][policy][qid] = attempt
            checkpoint()
    if case_labels:
        runtime = replay_comparison(comparison, runtime_only=True)
        (directory / "runtime_summary.json").write_text(json.dumps(runtime, indent=2) + "\n", encoding="utf-8")
    return output


def summarize_quality(questions: dict, records: dict, judgments: dict) -> dict:
    by_group = {}
    correct = tp = fp = fn = 0
    for qid, question in questions.items():
        judgment = judgments[qid]
        score = judgment.get("full_correctness") if isinstance(judgment, dict) else judgment
        if type(score) is not int or score not in (0, 1):
            raise ValueError(f"{qid} needs a saved 0 or 1 judgment.")
        failed = records[qid].get("status") == "error"
        if failed and score:
            raise ValueError(f"{qid} failed and must receive a correctness score of 0.")
        correct += score
        if "group" in question:
            group = by_group.setdefault(question["group"], {"complete_answers": 0, "questions": 0})
            group["complete_answers"] += score
            group["questions"] += 1
        if "expected_abstention" in question:
            abstained = judgment.get("abstained") if isinstance(judgment, dict) else None
            if type(abstained) is not bool or (abstained and failed):
                raise ValueError(f"{qid} needs a Boolean abstention judgment; errors cannot count as abstentions.")
            expected = question["expected_abstention"]
            tp += expected and abstained
            fp += not expected and abstained
            fn += expected and not abstained

    result = {"complete_answers": correct, "accuracy": correct / len(questions), "by_group": by_group}
    if any("expected_abstention" in question for question in questions.values()):
        result["abstention"] = {
            "true_positives": tp, "false_positives": fp, "false_negatives": fn,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
            "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0,
        }
    return result


def replay_comparison(saved: dict, judgments: dict | None = None, *, runtime_only: bool = False) -> dict:
    """Aggregate per-question judgments and per-call usage with no model access."""
    questions = saved["questions"]
    policies = saved["policies"]
    if not questions or set(policies) != set(POLICIES):
        raise ValueError("Expected a nonempty comparison with all four policies.")
    if judgments is not None and (judgments.keys() != policies.keys()
                                  or any(scores.keys() != questions.keys() for scores in judgments.values())):
        raise ValueError("Judgments must have the same policy and question IDs as the comparison.")
    prices = {bucket: Decimal(saved["prices"][bucket]) for bucket in PRICE_BUCKETS}
    if any(not rate.is_finite() or rate < 0 for rate in prices.values()):
        raise ValueError("Saved API prices must be finite and nonnegative.")

    summary = {}
    router_calls = []
    trace_ids = set()
    for policy in POLICIES:
        records = policies[policy]
        if records.keys() != questions.keys():
            raise ValueError(f"{policy} must have exactly the reference question IDs.")
        times, calls, tools = [], [], []
        stage_seconds = Counter()
        for question_id in questions:
            record = records[question_id]
            trace_id = record["trace_id"]
            if not trace_id or trace_id in trace_ids:
                raise ValueError(f"{policy}/{question_id} needs a unique trace ID.")
            trace_ids.add(trace_id)
            seconds = record["elapsed_seconds"]
            if not isfinite(seconds) or seconds < 0:
                raise ValueError(f"{policy}/{question_id} needs a finite, nonnegative time.")
            times.append(seconds)
            calls.extend(record["model_calls"])
            tools.extend(record.get("tools", []))
            stage_seconds.update(record.get("stage_seconds", {}))
        summary[policy] = {
            "questions": len(questions),
            **summarize_calls(calls, prices),
            "total_seconds": sum(times), "median_seconds": median(times),
            "p95_seconds": sorted(times)[ceil(0.95 * len(times)) - 1],
            "failed_attempts": sum(record.get("status") == "error" for record in records.values()),
            "model_requests_per_question": len(calls) / len(questions),
            "model_requests_histogram": dict(Counter(len(record["model_calls"]) for record in records.values())),
            "tool_calls": dict(Counter(tool["name"] for tool in tools)),
            "tool_execution_errors": sum(tool["status"] == "error" for tool in tools),
            "rejected_tool_calls": sum(record.get("rejected_tool_calls", 0) for record in records.values()),
            "component_seconds": {
                **stage_seconds,
                "document_search_tools": sum((tool["elapsed_seconds"] or 0) for tool in tools
                                             if tool["name"] == "search_documents"),
                "sandbox_tools": sum((tool["elapsed_seconds"] or 0) for tool in tools
                                     if tool["name"] != "search_documents"),
            },
        }
        if not runtime_only:
            grades = records if judgments is None else judgments[policy]
            summary[policy].update(summarize_quality(questions, records, grades))
        if policy == "routed":
            router_calls = [call for call in calls if call["name"] == "router_decision"]

    overhead = summarize_calls(router_calls, prices)
    return {"summary": summary, "router_routes": dict(Counter(
        record.get("workflow") or "unselected" for record in policies["routed"].values()
    )), "router_overhead": {
        "api_requests": overhead["model_requests"], "tokens": overhead["total_tokens"],
        "estimate_usd": overhead["estimate_usd"],
        "total_seconds": sum(call.get("elapsed_seconds") or 0 for call in router_calls),
    }}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comparison", type=Path, help="Saved comparison JSON with per-question run records.")
    review = parser.add_mutually_exclusive_group()
    review.add_argument("--judgments", type=Path, help="Separate JSON file of correctness and abstention judgments.")
    review.add_argument("--runtime-only", action="store_true", help="Report runtime metrics before answer review.")
    args = parser.parse_args(argv)
    try:
        saved = json.loads(args.comparison.read_text(encoding="utf-8"))
        judgments = json.loads(args.judgments.read_text(encoding="utf-8")) if args.judgments else None
        result = replay_comparison(saved, judgments, runtime_only=args.runtime_only)
    except (OSError, ValueError, TypeError, KeyError, InvalidOperation) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
