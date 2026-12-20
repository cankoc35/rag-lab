# Three Router V11 benchmark executions

**Reviewed:** 2026-12-20. The third joint-answer V11 benchmark
(`evaluation-20261219T185806918708Z`) completed all 200 questions with
zero terminal errors. It uses the same recorded experiment configuration
as the two previous V11 executions.

## Comparison

| Metric | V11 run 1 | V11 run 2 | V11 run 3 | Earlier Always Agentic |
| --- | ---: | ---: | ---: | ---: |
| Fully correct | 178/200 | 177/200 | 176/200 | 181/200 |
| Accuracy | 89.0% | 88.5% | 88.0% | 90.5% |
| Abstention F1 | 0.986 | 1.000 | 1.000 | 0.958 |
| API calls | 387 | 384 | 379 | 484 |
| Total tokens | 1,248,248 | 1,225,625 | 1,205,338 | 1,188,890 |
| Estimated API cost | $0.122814 | $0.124209 | $0.124564 | $0.130137 |
| Median latency | 7.58 s | 5.60 s | 6.58 s | 37.62 s |
| p95 latency | 49.93 s | 38.66 s | 47.79 s | 87.71 s |
| Total timed attempts | 42 min 25 s | 30 min 18 s | 35 min 09 s | 124 min 36 s |
| Final Simple routes | 117 | 119 | 118 | — |
| Final Agentic routes | 83 | 81 | 82 | 200 |

Across the three V11 runs, the mean accuracy is 88.5%, the range is
88.0–89.0%, and the sample standard deviation is 0.5 percentage points.
The mean run has 383.33 API calls, estimated API cost $0.123862, and
mean of the per-run median latencies 6.58 s. Against the earlier
Always Agentic run, these means are four fewer fully correct answers,
20.80% fewer API requests, 4.82% lower estimated API cost, and
82.50% lower median latency. These are descriptive results on the
same development-exposed questions; the earlier fixed workflows have
not been repeated three times.

The third run's semantic abstention detects all 35 insufficient-evidence
questions with no false positives. Thirty-two satisfy full requirements;
N040, N058 and N079 omit explanations. Runtime status is `abstained`
on 33 attempts. P29 and P30 are semantic abstentions marked `answered`
by the workflow.

## Persistent and varying outcomes

| Correctness across runs | Count |
| --- | ---: |
| Correct in all three | 171 |
| Wrong in all three | 18 |
| Variable | 11 |

The 18 persistent failures are exactly the failures identified in the
[two-run failure audit](ROUTER_V11_REPEAT_FAILURE_ANALYSIS.md).
Their primary causes remain the focus for development. Against the second run, P05 and P94 recover, while P82, P117 and P118 regress; thus the
third run has one fewer correct answer overall. The complete eleven
variable cases are:

| ID | Run 1 | Run 2 | Run 3 | Third-run observation |
| --- | ---: | ---: | ---: | --- |
| P05 | 1 | 0 | 1 | The answer explains the B-tree skip-scan possibility. |
| P09 | 0 | 1 | 1 | Includes the exact policy identifier. |
| P82 | 0 | 1 | 0 | Omits the added filter evaluation cost. |
| P89 | 0 | 1 | 1 | Includes the composite-index alternative. |
| P94 | 1 | 0 | 1 | Includes the committed-deletion behavior. |
| P102 | 1 | 0 | 0 | Omits the storage components of total footprint. |
| P117 | 1 | 1 | 0 | Omits the distinction between index eligibility and measured speed. |
| P118 | 1 | 1 | 0 | Omits separate benchmark approval and agreed procedure. |
| N049 | 1 | 0 | 0 | Correct 18-minute delay and three-minute miss, but opens with the contradictory verdict "Yes." |
| N071 | 0 | 1 | 1 | Identifies the invalid recorded index and required performance measurements. |
| N079 | 1 | 0 | 0 | Omits the schema nullability distinction. |

| Question group | Count | Run 1 | Run 2 | Run 3 |
| --- | ---: | ---: | ---: | ---: |
| Single document | 87 | 76 | 76 | 76 |
| Multiple documents | 33 | 27 | 27 | 26 |
| Direct tool | 15 | 15 | 15 | 15 |
| Document plus tool | 15 | 12 | 12 | 12 |
| Dependent tools | 15 | 15 | 15 | 15 |
| Insufficient evidence | 35 | 33 | 32 | 32 |

## Verification

All 600 saved attempts matched PostgreSQL trace records in a read-only
session. The recorded source scope, ten-candidate reranking
outputs, five selected chunk IDs, and complete Router model inputs match
across the three runs. Only P19 changes the model's initial workflow
choice compared with the earlier runs. Coverage dispatch and final
fallback behavior also differ on N023 and N049. The third final route
distribution is 118 Simple (59%) and 82 Agentic (41%).

Recorded question, document, prompt, reranker, library and pricing
metadata match. Runs 2 and 3 record the same Git HEAD, and run 1 records
the previous HEAD; all record dirty working trees. Full historical code
identity therefore cannot be established solely from these records.

An editorial reviewer graded all 200 third-run answers with the same
requirements used for the previous runs. No independent second reviewer,
new hosted requests or workflow-code changes were performed.

The third run's original records, `judgments.json`,
`editorial_review.tsv`, replayed `summary.json`, `run_integrity.json`,
and `three_run_comparison.json` are under
`outputs/evaluation/evaluation-20261219T185806918708Z/`.
Earlier grades and reports are preserved.
