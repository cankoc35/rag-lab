# Luna low reasoning on the 200-question benchmark

**Reviewed:** 2026-12-20. Run `evaluation-20261219T212641029577Z`
completed all 800 scheduled attempts across Simple, Enhanced, Agentic
and Router V11 Joint. There are 799 successful final attempts and one
terminal API connection error (Agentic N003). The earlier two incomplete
Router-only directories are separate executions.

## Results

| Workflow | None correct/200 | Low correct/200 | Accuracy change | Low abstention F1 |
| --- | ---: | ---: | ---: | ---: |
| Simple | 120 | 127 | +3.5 pp | 0.609 |
| Enhanced | 169 | 162 | -3.5 pp | 0.897 |
| Always Agentic | 181 | 175 | -3.0 pp | 0.958 |
| Router V11 Joint | 177 (mean) | 181 | +2.0 pp | 1.000 |

The standalone `none` baseline is the scored matched run
`evaluation-20261218T233634083577Z`. For V11 Joint, the `none` reference
is the mean of the [three earlier runs](ROUTER_V11_THREE_RUN_RESULTS.md),
whose scores are 178, 177 and 176. The `low` Router has the highest
accuracy among the four arms in this execution (90.5%). It also matches
the earlier Always Agentic score of 181/200. The `low` Always Agentic
result includes the terminal N003 error as a zero.

| Workflow | None API calls | Low API calls | None API cost | Low reported-usage cost | None median | Low median | Low p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 200 | 201 | $0.045142 | $0.065374* | 1.13 s | 0.99 s | 1.54 s |
| Enhanced | 398 | 394 | $0.166139 | $0.166097 | 9.04 s | 9.74 s | 13.54 s |
| Always Agentic | 484 | 454 | $0.130137 | $0.118389* | 37.62 s | 43.10 s | 72.92 s |
| Router V11 Joint | 383.33 | 381 | $0.123862 | $0.127321* | 6.58 s | 6.23 s | 38.46 s |

*Reported-usage cost is calculated from the recorded pricing buckets for
requests with usage. Simple N005 and Router P117 each have one timed-out
request with missing usage; Agentic N003 has two connection-error requests
with missing usage. The original runtime summary preserves unknown full
costs as null. The total available-usage estimate is $0.477181 across
the four arms; any cost from the four requests without usage is unknown.

| Workflow | Low requests | Total reported tokens | Reported reasoning tokens | Total timed attempts |
| --- | ---: | ---: | ---: | ---: |
| Simple | 201 | 471,199 | 996 | 3 min 58 s |
| Enhanced | 394 | 1,254,351 | 3,138 | 33 min 03 s |
| Always Agentic | 454 | 1,002,377 | 1,425 | 127 min 05 s |
| Router V11 Joint | 381 | 1,211,844 | 5,097 | 31 min 15 s |

Reasoning tokens are included in the reported output-token totals and
priced as output. The prior `none` runs recorded zero reasoning tokens.
The cost change also depends on cache and output usage, beyond reasoning
tokens alone.

## Router trade-off

Compared with Always Agentic at `low`, the Router answers six more questions
correctly, uses 73 fewer API requests (16.08%), and reduces median latency
by 85.54%, p95 by 47.26%, and total timed attempts by 75.41%. The Router's
recorded-usage cost is 7.55% higher than Agentic's recorded-usage cost.
Full cost differences remain unknown because of the missing usage fields.
Compared with the three-run Router `none` mean, correctness rises by
four questions and the recorded-usage cost rises by 2.79%.

Router model choice, initial dispatch and final workflow agree on
115 Simple (57.5%) and 85 Agentic (42.5%) questions. There are no Enhanced
routes under V11 Joint. The Simple routes have 99/115 correct answers;
the Agentic routes have 82/85 correct answers. The Router executes 16
document-search tools versus 161 in standalone Agentic. Its initial
document retrieval provides evidence for direct Agentic routing as well
as for Simple.

| Paired `low` outcome | Count |
| --- | ---: |
| Router and Always Agentic correct | 165 |
| Router correct only | 16 |
| Always Agentic correct only | 10 |
| Both incorrect | 9 |

## Correctness by question group (`low`)

| Group | Questions | Simple | Enhanced | Agentic | Router |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single document | 87 | 77 | 75 | 78 | 76 |
| Multiple documents | 33 | 21 | 20 | 26 | 28 |
| Direct tool | 15 | 2 | 14 | 15 | 15 |
| Document + tool | 15 | 0 | 13 | 12 | 14 |
| Dependent tools | 15 | 0 | 9 | 15 | 15 |
| Insufficient evidence | 35 | 27 | 31 | 29 | 33 |

Relative to the third `none` Router run, seven answers recover and two
regress. Of the 18 persistently wrong questions across all three `none`
runs, the `low` Router recovers N030 (obtains the actual recorded index
predicate through Agentic) and N058 (names both missing buffer counters).
N049 also recovers compared with runs 2 and 3: the answer uses the actual
02:12 completion time and correctly states the three-minute miss.
Sixteen persistent failures remain. P63 and N038, which passed all three
`none` runs, omit a required explanation in the new answer.

Question-level judgments and paired outcomes for all four arms are
saved in the report.
The largest standalone limitations remain missing recorded facts in
Simple and incomplete multi-step evidence collection in Enhanced.
Enhanced's dependent-tool group scores 9/15 versus 11/15 in the earlier
`none` run.

## Verification and next step

All 800 low attempts and all 200 attempts of the third Router `none` run
matched their PostgreSQL traces in a read-only session. Every new
hosted request records `gpt-6-luna` with effort `low`, including retries.
All 200 initial Router candidate rankings, selected chunk IDs, prompt
text, instructions and structured schemas match the third `none` run.
The dataset, document scope, prices, local reranking profiles and common
prompt hashes match the saved relevant baseline. The earlier standalone
baseline has a different Git HEAD and the recent Router baseline has the
same HEAD; all record dirty working trees, so exact historical code
identity is not established.

One editorial reviewer applied the unchanged full-correctness and semantic
abstention rubric to all 800 answers. The comparison is descriptive
because the same 200 questions have informed development, the standalone
baseline and low policy each have only one complete evaluation, and
the earlier Router baseline has three. The single terminal Agentic
connection error was not rerun during review. The model's answer
status, technical trace status, and semantic abstention judgments remain
separate. No new hosted calls or workflow changes were made.

Retain `low` as a promising Router experimental setting, and investigate
the remaining quality failures before a final protocol decision. The
saved results support a Router accuracy/latency gain in this particular
run, with uncertainty about the exact cost comparison.

Artifacts are in `outputs/evaluation/evaluation-20261219T212641029577Z/`:
the original `comparison.json`, `runtime_summary.json`, verified
`run_integrity.json`, `judgments.json`, `editorial_review.tsv`,
`summary.json` and `low_comparison.json`. Earlier runs and their scores
are preserved.
