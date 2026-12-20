# Luna medium reasoning on the 200-question benchmark

**Reviewed:** 2026-12-20. Run `evaluation-20261220T125134562341Z`
completed 800/800 attempts with `gpt-6-luna` at medium reasoning effort.
All final attempts succeeded technically. One editorial reviewer scored
each answer against the existing full-correctness and semantic abstention
rubric.

## Answer quality

| Workflow | None correct/200 | Low correct/200 | Medium correct/200 | Medium accuracy | Medium abstention F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 120 | 127 | 125 | 62.5% | 0.593 |
| Enhanced | 169 | 162 | 168 | 84.0% | 0.933 |
| Always Agentic | 181 | 175 | 185 | 92.5% | 0.986 |
| Router V11 Joint | 177 (mean) | 181 | 182 | 91.0% | 1.000 |

The none reference uses the saved standalone run
`evaluation-20261218T233634083577Z` and the three Router runs
(178, 177 and 176 correct). See the
[low comparison](LUNA_LOW_200_RESULTS.md) for their provenance.
Medium Agentic gains ten correct answers over low, including recovery
of N003, which had a terminal API connection error at low. Medium Router
gains one correct answer over low and five over its none mean.

## Efficiency

| Workflow | None API cost | Low API cost* | Medium API cost | Medium API calls | Medium median | Medium p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | $0.045142 | $0.065374 | $0.070758 | 200 | 1.09 s | 2.51 s |
| Enhanced | $0.166139 | $0.166097 | $0.171156 | 392 | 9.45 s | 14.73 s |
| Always Agentic | $0.130137 | $0.118389 | $0.147129 | 484 | 40.15 s | 102.82 s |
| Router V11 Joint | $0.123862 | $0.127321 | $0.149705 | 392 | 6.37 s | 47.60 s |

*Low costs are reported-usage subtotals. Four requests across Simple,
Agentic and Router lack usage, so exact low costs remain unknown.
All medium requests have recorded usage. The medium total estimated API
cost is $0.538748. Local computation is included in latency.

| Workflow | Medium total tokens | Low reasoning tokens* | Medium reasoning tokens | Medium total timed attempts |
| --- | ---: | ---: | ---: | ---: |
| Simple | 481,460 | 996 | 11,096 | 4 min 20 s |
| Enhanced | 1,240,079 | 3,138 | 21,478 | 33 min 24 s |
| Always Agentic | 1,285,317 | 1,425 | 17,420 | 146 min 12 s |
| Router V11 Joint | 1,329,010 | 5,097 | 32,621 | 42 min 52 s |

*Low reasoning tokens use the available usage records. Reasoning tokens
are part of the reported output-token totals. The none runs report zero
reasoning tokens.

## Router trade-off

At medium, Router V11 Joint has three fewer complete answers than
Always Agentic (91.0% versus 92.5%). It uses 92 fewer hosted calls
(19.0%), reduces median latency by 84.1%, p95 by 53.7%, and total timed
attempts by 70.7%. Its estimated API cost is 1.75% higher. The Router
makes 30 document-search tool calls versus 204 in Always Agentic,
in addition to its own initial retrieval for each question.

The initial and final routes agree: Simple 113/200 (56.5%), Agentic
87/200 (43.5%), Enhanced 0/200. The Simple route scores 96/113 and the
Agentic route scores 86/87. Of the 18 incorrect Router answers, 17 use
Simple and one uses Agentic.

| Paired medium outcome | Count |
| --- | ---: |
| Both correct | 175 |
| Router correct only | 7 |
| Always Agentic correct only | 10 |
| Both incorrect | 8 |

## Correctness by question group (medium)

| Group | Questions | Simple | Enhanced | Agentic | Router |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single document | 87 | 76 | 78 | 81 | 76 |
| Multiple documents | 33 | 20 | 21 | 29 | 27 |
| Direct tool | 15 | 2 | 14 | 15 | 15 |
| Document + tool | 15 | 0 | 13 | 14 | 15 |
| Dependent tools | 15 | 0 | 12 | 15 | 15 |
| Insufficient evidence | 35 | 27 | 30 | 31 | 34 |

## Changes from low

| Workflow | Wrong to correct | Correct to wrong | Net change |
| --- | ---: | ---: | ---: |
| Simple | 1 | 3 | -2 |
| Enhanced | 14 | 8 | +6 |
| Always Agentic | 12 | 2 | +10 |
| Router V11 Joint | 4 | 3 | +1 |

For Router, P58, P63, N038 and N070 recover. P09, P102 and P117 regress.
Four of the 18 failures shared by all three none Router runs now pass
(P58, N030, N058 and N070). Fourteen remain. In the medium comparison
the ten questions that Always Agentic answers correctly while Router
fails are P09, P21, P47, P53, P77, P84, P102, P111, P114 and N045.
All ten went through Simple.

A common failure is omission of a required fact, such as the
ATLAS-REPORTING-LAG identifier (P09), equality operator (P21), or
default NO ACTION foreign-key deletion behavior (N045). Use these
cases to examine the requirement coverage and the joint Simple answer.
Do not infer from routing alone that all retrieved evidence supported
the complete answer.

## Verification and next step

A read-only PostgreSQL audit matched all 1,600 saved low and medium
attempts with their traces. Every hosted medium request records
`gpt-6-luna` with medium effort. All 200 initial Router candidate
rankings, selected chunk IDs, prompt text, instructions and structured
schemas match the low run. The dataset, prices, reranker settings,
library versions and prompt hashes also match. The two runs have
different Git HEADs and both record dirty working trees. Exact
historical code identity is not established.

Reuse the existing judgments for matched comparisons. The low and
medium runs each represent a single execution, and these development
questions have informed earlier changes. Medium yields the best
observed Agentic and Router accuracy; low remains a promising Router
trade-off. The medium Router's one additional correct answer over low
is accompanied by a higher reported-usage cost and p95 latency. A
focused analysis of the ten Simple routes on which medium Agentic
succeeds is the next development step. Keep the pilot model setting
unchanged until the owner selects the final policy.

Artifacts are in `outputs/evaluation/evaluation-20261220T125134562341Z/`:
`comparison.json`, `runtime_summary.json`, `run_integrity.json`,
`judgments.json`, `editorial_review.tsv`, `summary.json` and
`medium_comparison.json`. Previous runs and their judgments are
preserved. No new hosted calls were made during scoring.
