"""Estimate a hindsight routing bound from graded, saved workflow attempts."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median

from rag_workflow_lab.evaluation.metrics import summarize_calls
from rag_workflow_lab.evaluation.runner import replay_comparison, summarize_quality


def read_run(directory):
    saved = json.loads((directory / "comparison.json").read_text())
    grades = json.loads((directory / "judgments.json").read_text())
    summary = replay_comparison(saved, grades)
    return saved, grades, summary


def oracle_summary(questions, records, grades, choices, prices, routing=None):
    calls, times = [], []
    for qid in questions:
        calls.extend(records[qid]["model_calls"])
        seconds = records[qid]["elapsed_seconds"]
        if routing is not None:
            calls.extend(call for call in routing[qid]["model_calls"] if call["name"] == "router_decision")
            seconds += routing[qid]["configuration"]["router"]["elapsed_seconds"]
        times.append(seconds)
    return {
        "questions": len(questions), **summarize_quality(questions, records, grades),
        **summarize_calls(calls, prices), "total_seconds": sum(times),
        "median_seconds": median(times), "p95_seconds": sorted(times)[ceil(.95 * len(times)) - 1],
        "selected_workflows": dict(Counter(choices[qid]["selected_workflow"] for qid in questions)),
        "no_correct_workflow": sum(not choices[qid]["correct_workflows"] for qid in questions),
    }


def analyze(questions, policies, judgments, prices, routing, router_grades):
    choices, records, grades = {}, {}, {}
    for qid in questions:
        candidates = {}
        for policy, attempts in policies.items():
            record = attempts[qid]
            cost = summarize_calls(record["model_calls"], prices)["estimate_usd"]
            if cost is None:
                raise ValueError(f"Missing API usage for {policy}/{qid}.")
            candidates[policy] = {
                "trace_id": record["trace_id"], "full_correctness": judgments[policy][qid]["full_correctness"],
                "estimate_usd": cost, "elapsed_seconds": record["elapsed_seconds"],
            }
        correct = [policy for policy, candidate in candidates.items() if candidate["full_correctness"] == 1]
        selected = min(correct or list(candidates), key=lambda policy: (
            Decimal(candidates[policy]["estimate_usd"]), candidates[policy]["elapsed_seconds"], policy,
        ))
        choices[qid] = {"selected_workflow": selected, "correct_workflows": correct, "candidates": candidates}
        records[qid], grades[qid] = policies[selected][qid], judgments[selected][qid]

    def summarize(subset):
        return {
            "oracle": oracle_summary(subset, records, grades, choices, prices),
            "oracle_with_recorded_v6_routing": oracle_summary(subset, records, grades, choices, prices, routing),
        }

    return {
        **summarize(questions),
        "by_split": {split: summarize({qid: row for qid, row in questions.items() if row["split"] == split})
                     for split in sorted({row["split"] for row in questions.values()})},
        "by_group": {group: summarize({qid: row for qid, row in questions.items() if row["group"] == group})
                     for group in sorted({row["group"] for row in questions.values()})},
        "v6_wrong_with_correct_standalone": [qid for qid in questions
                                             if not router_grades[qid]["full_correctness"] and grades[qid]["full_correctness"]],
        "v6_correct_with_no_correct_standalone": [qid for qid in questions
                                                if router_grades[qid]["full_correctness"] and not grades[qid]["full_correctness"]],
        "v6_initial_choice_matches_cheapest_correct": sum(
            routing[qid]["configuration"]["router"]["selected_workflow"] == choice["selected_workflow"]
            for qid, choice in choices.items() if choice["correct_workflows"]),
        "v6_initial_choice_has_correct_record": sum(
            routing[qid]["configuration"]["router"]["selected_workflow"] in choice["correct_workflows"]
            for qid, choice in choices.items()),
        "unique_correct_by_workflow": dict(Counter(choice["correct_workflows"][0] for choice in choices.values()
                                                  if len(choice["correct_workflows"]) == 1)),
        "choices": choices,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="Graded Simple, Enhanced 4B, Agentic and routed run directory.")
    parser.add_argument("enhanced", type=Path, help="Graded standalone Enhanced 0.6B run directory.")
    parser.add_argument("routers", type=Path, help="Graded Router v5/v6 comparison run directory.")
    parser.add_argument("output", type=Path, help="Output JSON path.")
    args = parser.parse_args()
    baseline, baseline_grades, baseline_summary = read_run(args.baseline)
    enhanced, enhanced_grades, enhanced_summary = read_run(args.enhanced)
    routers, router_grades, router_summary = read_run(args.routers)
    for saved in (enhanced, routers):
        for field in ("questions", "questions_sha256", "document_dataset_sha256", "prices"):
            if baseline[field] != saved[field]:
                raise ValueError(f"Run metadata differs: {field}.")
    prices = {key: Decimal(value) for key, value in baseline["prices"].items()}
    questions = baseline["questions"]
    routing = routers["policies"]["router_v6_direct_fallback"]
    v6_grades = router_grades["router_v6_direct_fallback"]
    policies = {name: baseline["policies"][name] for name in ("simple", "enhanced", "agentic")}
    grades = {name: baseline_grades[name] for name in policies}
    large = analyze(questions, policies, grades, prices, routing, v6_grades)
    policies["enhanced"], grades["enhanced"] = enhanced["policies"]["enhanced"], enhanced_grades["enhanced"]
    small = analyze(questions, policies, grades, prices, routing, v6_grades)
    report = {
        "sources": {str(directory): {file: sha256((directory / file).read_bytes()).hexdigest()
                                     for file in ("comparison.json", "judgments.json")}
                    for directory in (args.baseline, args.enhanced, args.routers)},
        "questions_sha256": baseline["questions_sha256"], "prices": baseline["prices"],
        "enhanced_4b": large, "enhanced_06b": small,
        "observed_baselines": {"original": baseline_summary, "enhanced_06b": enhanced_summary,
                               "routers": router_summary},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(args.output)


if __name__ == "__main__":
    main()
