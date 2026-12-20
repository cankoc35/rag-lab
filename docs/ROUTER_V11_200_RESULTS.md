# Router V11 joint-answer evaluation on 200 questions

**Date:** 2026-12-19. Run `evaluation-20261219T134226545463Z` completed all
200 questions with zero terminal errors. A read-only verification matched all
200 saved attempts to their PostgreSQL traces, checked the prompt, dataset and
Router reranker configuration hashes, and verified the routing evidence
handoffs. All 117 direct Simple answers were produced in one hosted request
and passed technical validation. No new hosted requests were needed for review.

## Scoring and comparison

The same question manifest, document dataset, frozen sandbox state and price
schedule are used for the comparison with
[the scored V10 run](ROUTER_V10_200_RESULTS.md). The baseline arms were
recorded earlier and use their recorded versions and settings. V11 uses
hybrid RRF top-ten retrieval, `Qwen/Qwen3-Reranker-0.6B` for the initial
five chunks, `router_v11_joint` and the `answer_status_v2` policy.

One editorial reviewer assessed all 200 final answers against their original
reference answers and requirements. Full correctness requires all mandatory
facts and no material contradiction; equivalent expressions are accepted.
Semantic abstention is graded separately from the workflow's reported status,
including a partially answered question with an explicit evidence limitation.
There is no independent second reviewer. These 200 questions have informed
development, so the results are descriptive and do not establish held-out quality.

| Workflow | Fully correct / 200 | Accuracy | Abstention F1 | API calls | Tokens | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 120 | 60.0% | 0.609 | 200 | 470,242 | $0.045142 | 1.13 s | 1.67 s |
| Enhanced | 169 | 84.5% | 0.921 | 398 | 1,264,193 | $0.166139 | 9.04 s | 14.07 s |
| Always Agentic | 181 | 90.5% | 0.958 | 484 | 1,188,890 | $0.130137 | 37.62 s | 87.71 s |
| Router V10 | 162 | 81.0% | 0.971 | 569 | 1,081,380 | $0.115719 | 2.53 s | 68.86 s |
| Router V11 joint | 178 | 89.0% | 0.986 | 387 | 1,248,248 | $0.122814 | 7.58 s | 49.93 s |

V11 has 16 more correct answers than V10 and 9 more than Enhanced.
Relative to Always Agentic, it loses three correct answers (1.5 percentage
points) while reducing calls by 20.04%, estimated API cost by 5.63%, median
latency by 79.86%, p95 by 43.08% and total elapsed time by 65.96%. Relative
to V10, it reduces calls by 31.99% and total latency by 27.50%,
with 6.13% higher estimated API cost and a higher median latency.

Semantic abstention identifies all 35 insufficient-evidence questions;
one answerable question (N071) is incorrectly withheld. Thus precision is
35/36 (97.22%), recall 35/35 (100%) and F1 0.986. Two of the 35 abstentions
(N040 and N058) lack required explanations, so 33/35 score fully correct.
The runtime outcome was `abstained` for 33 attempts; P29, P30 and N071 were
additional semantic abstentions despite the runtime outcome `answered`.

## Route distribution and paired scores

| Initial route | Count | V11 correct | Same questions, standalone Agentic correct | V11 API cost | Agentic API cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 118 (59.0%) | 100 | 105 | $0.049792 | $0.078737 |
| Agentic | 82 (41.0%) | 78 | 76 | $0.073022 | $0.051400 |

N049 reported insufficient evidence in the initial joint Simple response and
fell back to Agentic, answering correctly. Final shares: 117 Simple (58.5%),
83 Agentic (41.5%). There were no technical answer-repair requests.
The 200 attempts use 387 hosted requests, including 200 routing requests.
Agentic executed 22 document searches and 82 sandbox tool calls;
three tool calls were rejected during validation and none of the executed
tools failed. The total timed attempts took 42 min 25 s, excluding model setup.

| Question group | Questions | Simple | Enhanced | Always Agentic | V10 | V11 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Single document | 87 | 74 | 79 | 81 | 73 | 76 |
| Multiple documents | 33 | 17 | 20 | 26 | 20 | 27 |
| Direct tool | 15 | 2 | 15 | 15 | 14 | 15 |
| Document plus tool | 15 | 0 | 12 | 13 | 12 | 12 |
| Dependent tools | 15 | 0 | 11 | 15 | 14 | 15 |
| Insufficient evidence | 35 | 27 | 32 | 31 | 29 | 33 |

The original 120 development questions score 104/120; the added 80 score 74/80.
Both subsets have been used during development.

| Paired outcome | V11 vs Always Agentic | V11 vs V10 |
| --- | ---: | ---: |
| Both correct | 169 | 156 |
| V11 correct only | 9 | 22 |
| Earlier arm correct only | 12 | 6 |
| Both incorrect | 10 | 16 |

## Failure analysis

The 22 incomplete judgments comprise 18 initial Simple routes and four
initial Agentic routes. N030 and N071 are recorded-state evidence errors;
N070 contains an incorrect age calculation. The remaining 19 omit one
or more required facts or qualifications. A missing detail may reflect
retrieval or generation; a full per-chunk semantic audit is still needed
before assigning every omission to one stage.

| Question | Route | Editorial failure reason |
| --- | --- | --- |
| P03 | Simple | Omits index eligibility versus planner choice. |
| P09 | Simple | Omits the rule identifier ATLAS-REPORTING-LAG. |
| P21 | Simple | Omits the equality operator `=`. |
| P23 | Simple | Omits concurrent-use restriction of ACCESS EXCLUSIVE. |
| P47 | Simple | Omits identification of the inventory reporting replica. |
| P53 | Simple | Omits autovacuum processing child partitions. |
| P58 | Simple | Omits precise foreign-key relationship and referential-integrity consequence. |
| P77 | Simple | Omits write versus replay lag processing milestones. |
| P82 | Simple | Omits added filter evaluation cost. |
| P84 | Simple | Omits GiST support for conditions on any indexed-column subset. |
| P89 | Simple | Omits the single composite-index alternative. |
| P105 | Simple | Omits observation identity and current-deployment boundary. |
| P109 | Simple | Omits archive verification and restore approval responsibilities. |
| P111 | Simple | Omits requirement to verify the actual autovacuum setting. |
| P114 | Simple | Omits operator archive supply and verification responsibilities. |
| P122 | Simple | Omits reporting-export profile and serialization-failure retry. |
| N030 | Simple | Uses declared billing predicate for the actually recorded index, incorrectly including NULL. |
| N040 | Agentic | Withholds actual isolation level but omits the distinction with Atlas transaction policy. |
| N045 | Simple | Omits explicit default NO ACTION despite correct consequence. |
| N058 | Agentic | Withholds hit rate but omits the missing shared-hit and shared-read counters. |
| N070 | Agentic | Correct timestamps and integrity verdict, but computes age as six days 25 minutes instead of six days 23 minutes. |
| N071 | Agentic | Uses the reference catalog instead of the frozen index inventory and withholds the recorded invalid flag. |

The selected 14-question diagnostic gave 10/14 correct. The corresponding
14 cases in this independent execution retain the same four incorrect
answers (P58, P77, P122 and N030). Larger-scale reruns remain sensitive to
model output variation and are distinct execution samples.

## Artifacts

The raw records and editorial judgments are saved under
`outputs/evaluation/evaluation-20261219T134226545463Z/`:

- `comparison.json`, `runtime_summary.json`: original run and runtime metrics.
- `judgments.json`, `editorial_review.tsv`: binary and abstention judgments.
- `summary.json`, `matched_comparison.json`: replayed quality, resource,
  route, group and paired-comparison statistics.
- `run_integrity.json`: read-back verification of all 200 attempts.

No workflow, corpus, benchmark or previous report was modified during review.

See [the detailed failure-localization follow-up](ROUTER_V11_200_FAILURE_ANALYSIS.md)
for the evidence audits, local retrieval probes and repair proposals.
