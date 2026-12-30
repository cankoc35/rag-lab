# Two complete Luna medium evaluations

Reviewed 2026-12-22. Both complete evaluations used the same 200-question
manifest, `gpt-6-luna` with medium reasoning effort, Router V11 Joint,
the 0.6B Enhanced reranker, and the 4B Agentic document-search reranker.
The model, dataset, document, prompt and reranker metadata match. Both
runs contain 800 successful attempts with complete recorded API usage.
The saved first-run judgments were retained. The second run's 800 answers
were reviewed against the same mandatory reference requirements, and the
saved attempts were independently checked against their PostgreSQL traces.

## Scope

| Run | Attempts | Status |
| --- | ---: | --- |
| `evaluation-20261220T125134562341Z` | 800 | Complete, graded |
| `evaluation-20261221T150758708470Z` | 800 | Complete, graded |
| `evaluation-20261221T183138637664Z` | 800 | 728 successful, 72 failed |

The owner confirmed that the API credit was exhausted during the third
run and decided to continue with the saved evidence. Retain its successful
attempts and failed traces for inspection. Exclude that run from the
primary complete-run comparison because of the provider failures and
missing usage. No additional hosted requests were made during this review.

The separate 400-attempt [Agentic/Router medium repeat](LUNA_MEDIUM_REPEAT_200_RESULTS.md)
is additional paired evidence. It is outside the primary four-workflow
aggregate, so all four policies have the same number of observations there.

## Answer quality

Each question receives a binary full-correctness judgment: all mandatory
requirements must be met without a material contradiction. Abstention F1
uses the semantic judgment of whether the answer withholds information.
The aggregates have 400 answer attempts per workflow (two executions of
the same 200 questions, with 35 expected abstentions per execution).

| Workflow | Correct in run 1 | Correct in run 2 | Pooled correct | Accuracy | Abstention F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 125 | 122 | 247/400 | 61.75% | 0.596 |
| Enhanced | 168 | 164 | 332/400 | 83.00% | 0.926 |
| Always Agentic | 185 | 185 | 370/400 | 92.50% | 0.993 |
| Router V11 Joint | 182 | 183 | 365/400 | 91.25% | 1.000 |

These are editorial judgments by a single reviewer. The repeated use of
the same questions estimates run-to-run variability and development-set
performance. It does not supply independent samples of 400 new questions.

## End-to-end latency and API usage

Mean, median and p95 latency pool all 400 attempts per workflow. The p95
uses the nearest-rank definition. Calls, tokens and estimated API cost
are the means per 200-question execution. Cost per call divides total
recorded estimated API cost by total hosted model requests across both
runs, including routed decision calls.

| Workflow | Mean latency (s) | Median (s) | p95 (s) | Calls/run | Tokens/run | API cost/run (USD) | Cost/call (USD) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 1.51 | 1.25 | 2.97 | 200 | 481,955.5 | 0.071006 | 0.000355 |
| Enhanced | 9.67 | 9.42 | 13.06 | 392 | 1,238,732 | 0.170853 | 0.000436 |
| Always Agentic | 41.45 | 38.87 | 94.60 | 488.5 | 1,300,774 | 0.148451 | 0.000304 |
| Router V11 Joint | 11.68 | 6.68 | 42.71 | 386.5 | 1,292,670.5 | 0.147329 | 0.000381 |

Router routes are 229 Simple (57.25%) and 171 Agentic (42.75%) out of 400
attempts. Enhanced is a standalone comparison. The Router delivers 1.25
percentage points lower accuracy than Always Agentic, 71.83% lower mean
latency, 82.80% lower median latency, 54.85% lower p95 latency, 20.88% fewer
model requests, 0.62% fewer tokens and 0.76% lower estimated API cost.
Cost per model request is 25.44% higher for Router. The small API-cost
difference does not establish a substantial monetary saving; the measured
time reduction is much larger. Compared with Enhanced, Router gains 8.25
accuracy points and has 13.77% lower estimated API cost, with higher mean
latency (11.68 versus 9.67 seconds).

## Effect of the question mix

Use this analysis in the paper's **Results and Discussion**. Report the
measured results by question group, then show how the aggregate changes
when more questions require tools.

| Question group | Attempts per workflow | Router used Agentic | Router fully correct | Always Agentic fully correct |
| --- | ---: | ---: | ---: | ---: |
| Document | 240 | 11/240 (4.58%) | 209/240 (87.08%) | 219/240 (91.25%) |
| Requires tools | 90 | 90/90 (100.00%) | 89/90 (98.89%) | 88/90 (97.78%) |
| Insufficient evidence | 70 | 70/70 (100.00%) | 67/70 (95.71%) | 63/70 (90.00%) |

Document questions include single-document and multi-document cases.
Tool questions include direct lookups, document-plus-tool cases, and
dependent tool calls. The route counts use the recorded workflow for each
Router attempt.

| Question mix (document / tool / insufficient evidence) | Router used Agentic | Accuracy (Router / Always Agentic) | Mean end-to-end time (s, Router / Always Agentic) | Estimated API cost per 200 questions (USD, Router / Always Agentic) |
| --- | ---: | ---: | ---: | ---: |
| Observed 120 / 45 / 35 | 42.75% | 91.25% / 92.50% | 11.68 / 41.45 | $0.1473 / $0.1485 |
| Reweighted 80 / 85 / 35 | 61.83% | 93.61% / 93.81% | 12.02 / 35.61 | $0.1645 / $0.1387 |

The second row applies the proposed question counts to the measured group
means in the two complete runs. Both workflows use the same weights.
The estimate assumes that question difficulty and the mix of subtypes
within each group remain similar. It uses saved attempts and no new run.
Under these weights, the Router uses Agentic more often. It retains a
mean latency advantage, the accuracy gap narrows, and its estimated API
cost rises above Always Agentic's. The comparison depends on the types of
questions the system receives.

## Additional paired medium evidence

Including the completed Agentic/Router-only repeat gives three executions
of the same 200 questions for these two policies. The corresponding
two-policy table has 600 attempts per policy and remains separate from
the primary four-policy aggregate.

| Workflow | Correct | Accuracy | Mean latency (s) | Median (s) | Total API calls | Total API cost (USD) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Always Agentic | 551/600 | 91.83% | 41.34 | 39.91 | 1,469 | 0.440372 |
| Router V11 Joint | 546/600 | 91.00% | 11.62 | 6.61 | 1,163 | 0.444709 |

The additional repeat supports the same latency and call-count reductions
with a small accuracy gap and near-equal API cost. Across these three
paired executions, Router has 0.98% higher estimated API cost.

## Local processing time

The [local processing time analysis](LOCAL_PROCESSING_TIME.md) merges
recorded local span intervals to avoid nested-span double counting. Apply
the previously identified Router P123 timing exclusion to all four arms
of run 1 only. This gives 399 matched attempts per workflow.

| Workflow | Total recorded local time (s) | Mean per attempt (s) |
| --- | ---: | ---: |
| Simple | 19.21 | 0.048 |
| Enhanced | 2,675.29 | 6.70 |
| Always Agentic | 14,846.66 | 37.21 |
| Router V11 Joint | 2,935.00 | 7.36 |

Router reduces recorded local elapsed time by 80.23% versus Always
Agentic. These measured durations are the selected local-machine processing
time proxy. They do not quantify energy use or physical hardware utilization.

## Saved artifacts

In `outputs/evaluation/evaluation-20261221T150758708470Z/`, the files
`editorial_review.tsv`, `judgments.json`, `summary.json` and
`two_full_medium_summary.json` contain the second-run review and the
primary aggregate. The third run's `medium_repeat_integrity.json` contains
the trace-status verification, failure locations and local-time calculations.
Use the two complete runs for the presentation and show the historical
none/low and two-policy medium results as separate comparisons.
