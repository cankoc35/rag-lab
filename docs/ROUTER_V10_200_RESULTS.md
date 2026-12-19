# Matched 200-question Router V10 evaluation

**Date:** 2026-12-19. The combined run `evaluation-20261218T233634083577Z`
contains 800 attempts on the fixed 200-question manifest. All 91 connection
failures from the first run were recovered; the other 709 records were retained
unchanged. All selected traces were verified against PostgreSQL. Standalone
Simple and Agentic use the same answer-status policy as Router V10; Agentic
uses controller V5. Enhanced uses its current standalone 0.6B reranker and
Agentic document search uses 4B.

## Scoring

A single editorial reviewer read all four saved answers against each question's
reference answer and explicit requirements. Award 1 when the answer addresses
every required fact and contains no material contradiction; award 0 when a
required detail is absent or incorrect. Accept equivalent expressions and units.
Mark semantic abstention when the answer withholds a requested fact because
evidence is missing. A partially supported response can abstain from a missing
fact. A definitive negative conclusion or an explicitly verified absence in a
frozen record can be a complete answer. Score semantic correctness independently
of the technical validation result and citation formatting. This review has no
independent second annotator. The 200 cases have already informed development.

The local results directory contains the original combined `comparison.json`,
the 200-row `editorial_review.tsv` (four judgments and failure notes per row,
in Simple, Enhanced, Agentic, Router order), `judgments.json` and replayed
`summary.json`. The reference manifest is unchanged. The raw comparison and
original failed traces remain available. No new model requests were required
for grading. Offline replay validated the 800 judgment records and reproduced
the aggregate totals.

## Overall results

| Workflow | Correct / 200 | Accuracy | Abstention F1 | API requests | Tokens | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 120 | 60.0% | 0.609 | 200 | 470,242 | $0.045142 | 1.13 s | 1.67 s |
| Enhanced | 169 | 84.5% | 0.921 | 398 | 1,264,193 | $0.166139 | 9.04 s | 14.07 s |
| Always Agentic | 181 | 90.5% | 0.958 | 484 | 1,188,890 | $0.130137 | 37.62 s | 87.71 s |
| Router V10 | 162 | 81.0% | 0.971 | 569 | 1,081,380 | $0.115719 | 2.53 s | 68.86 s |

All four arms have 200 completed traces. Among the 35 insufficient-evidence
questions, Simple correctly abstains 35 times, Enhanced 35, Agentic 34, and
Router 33. On the other 165 questions, they abstain incorrectly 45, 6, 2 and
0 times respectively. A proper abstention can still lose a completeness point
when it omits a required explanation.

Compared with Always Agentic, V10 saves 11.08% in estimated API cost, 93.27%
in median latency, 21.49% in p95 latency, and 9.04% in tokens. It makes 17.56%
more model requests, including 200 Router decisions costing $0.026439275.
Accuracy is 9.5 percentage points lower. The cost estimates use the retained
and recovered attempts with complete usage. The discarded failed attempts
have incomplete usage and their full overhead is unknown.

## Accuracy by question group and dataset split

| Group | Questions | Simple | Enhanced | Always Agentic | Router |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single document | 87 | 74 | 79 | 81 | 73 |
| Multiple documents | 33 | 17 | 20 | 26 | 20 |
| Direct tool | 15 | 2 | 15 | 15 | 14 |
| Document plus tool | 15 | 0 | 12 | 13 | 12 |
| Dependent tools | 15 | 0 | 11 | 15 | 14 |
| Insufficient evidence | 35 | 27 | 32 | 31 | 29 |

| Dataset split | Simple | Enhanced | Always Agentic | Router |
| --- | ---: | ---: | ---: | ---: |
| Original 120 | 96/120 | 104/120 | 108/120 | 94/120 |
| Added 80 | 24/80 | 65/80 | 73/80 | 68/80 |

On the original 120 cases, V10 costs $0.06676639 against Agentic's
$0.081746905. On the added 80, V10 costs $0.048953055 against Agentic's
$0.048389785. The added cases include more tool-dependent questions and route
61/80 to Agentic. Both subsets have been used during development.

## Initial routes and paired correctness

| Initial V10 choice | Count | V10 correct | Simple correct | Enhanced correct | Always Agentic correct |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 99 | 72 | 73 | 82 | 87 |
| Agentic | 101 | 90 | 47 | 87 | 94 |

V10 starts Simple on 49.5% and Agentic on 50.5% of the questions. N005 and
N032 escalate from Simple to Agentic; the final proportions are 48.5% Simple
and 51.5% Agentic. Enhanced runs only as a fixed comparison arm. V10 chooses
Agentic on all 35 insufficient-evidence cases, 14 of 15 direct-tool cases,
13 of 15 document-plus-tool cases and 14 of 15 dependent-tool cases.

In the 99 initial Simple routes, V10 costs $0.041469460 compared with
$0.066871865 for Always Agentic. It gains three correct answers relative to
Agentic and loses 18. In the 101 initial Agentic routes, V10 costs $0.074249985
against $0.063264825; it gains two correct answers and loses six. Both arms
now use the matching Agentic controller and answer-status policy.

V10 alone beats Always Agentic on P02, P115, N004, N025 and N071. Always
Agentic succeeds where V10 fails on 24 questions. A different successful
standalone workflow exists for 28 of V10's 38 failures. The hindsight upper
bound from the three recorded fixed-workflow answers is 189/200; this is an
offline diagnostic, not a production routing policy. On 99 Simple routes,
standalone Simple and Router agree on correctness for 88 cases; Router gains
five and loses six relative to standalone Simple. Selecting Simple often
reduces cost but can leave requested content incomplete, while even an
identical base workflow can produce different amounts of detail across calls.

The results establish observed tradeoffs on this development benchmark.
They support continuing the investigation of completeness and routing
decisions before selecting a final runtime policy or claiming thesis results.
