"""Record a matched development batch and replay comparisons from saved judgments."""

import argparse
from decimal import Decimal, InvalidOperation
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

from rag_workflow_lab.evaluation.metrics import PRICE_BUCKETS, summarize_calls
from rag_workflow_lab.evaluation.records import read_attempt


POLICIES = ("simple", "enhanced", "agentic", "routed")


def run_batch(writer, questions: dict[str, str], workflows: dict, directory: Path, metadata: dict) -> Path:
    """Run the four policies for each question and save finalized attempts."""
    if not questions or set(workflows) != set(POLICIES):
        raise ValueError("Expected questions and all four workflows.")
    directory.mkdir(parents=True)
    output = directory / "comparison.json"
    temporary = directory / "comparison.tmp"
    comparison = {
        **metadata, "run_id": directory.name,
        "questions": {qid: {"question": question} for qid, question in questions.items()},
        "policies": {policy: {} for policy in POLICIES},
    }

    def checkpoint() -> None:
        temporary.write_text(json.dumps(comparison, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        temporary.replace(output)

    checkpoint()
    judgments = {policy: dict.fromkeys(questions) for policy in POLICIES}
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
    return output


def replay_comparison(saved: dict, judgments: dict | None = None) -> dict:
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
        scores, times, calls = [], [], []
        for question_id in questions:
            record = records[question_id]
            trace_id = record["trace_id"]
            if not trace_id or trace_id in trace_ids:
                raise ValueError(f"{policy}/{question_id} needs a unique trace ID.")
            trace_ids.add(trace_id)
            score = record.get("full_correctness") if judgments is None else judgments[policy][question_id]
            if type(score) is not int or score not in (0, 1):
                raise ValueError(f"{policy}/{question_id} needs a saved 0 or 1 judgment.")
            seconds = record["elapsed_seconds"]
            if not isfinite(seconds) or seconds < 0:
                raise ValueError(f"{policy}/{question_id} needs a finite, nonnegative time.")
            scores.append(score)
            times.append(seconds)
            calls.extend(record["model_calls"])
        summary[policy] = {
            "complete_answers": sum(scores), "questions": len(questions),
            **summarize_calls(calls, prices),
            "total_seconds": sum(times), "median_seconds": median(times),
        }
        if policy == "routed":
            router_calls = [call for call in calls if call["name"] == "router_decision"]

    overhead = summarize_calls(router_calls, prices)
    return {"summary": summary, "router_overhead": {
        "api_requests": overhead["model_requests"], "tokens": overhead["total_tokens"],
        "estimate_usd": overhead["estimate_usd"],
    }}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("comparison", type=Path, help="Saved comparison JSON with per-question run records.")
    parser.add_argument("--judgments", type=Path, help="Separate JSON file with a 0 or 1 for each policy and question.")
    args = parser.parse_args(argv)
    try:
        saved = json.loads(args.comparison.read_text(encoding="utf-8"))
        judgments = json.loads(args.judgments.read_text(encoding="utf-8")) if args.judgments else None
        result = replay_comparison(saved, judgments)
    except (OSError, ValueError, TypeError, KeyError, InvalidOperation) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
