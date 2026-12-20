# Router V11 repeat benchmark

**Date:** 2026-12-19. Both joint-answer V11 runs completed all 200
questions with zero terminal errors. The repeat used the same launcher,
without an intervening experiment change.

## Results

| Metric | First V11 | Repeat V11 | Earlier Always Agentic |
| --- | ---: | ---: | ---: |
| Fully correct | 178/200 | 177/200 | 181/200 |
| Accuracy | 89.0% | 88.5% | 90.5% |
| Abstention F1 | 0.986 | 1.000 | 0.958 |
| API calls | 387 | 384 | 484 |
| Total tokens | 1,248,248 | 1,225,625 | 1,188,890 |
| Estimated API cost | $0.122814 | $0.124209 | $0.130137 |
| Median latency | 7.58 s | 5.60 s | 37.62 s |
| p95 latency | 49.93 s | 38.66 s | 87.71 s |
| Total timed attempts | 42 min 25 s | 30 min 18 s | 124 min 36 s |

The repeat has one fewer fully correct answer, three fewer API requests,
1.14% higher estimated API cost, and 28.58% lower total timed latency
than the first run. Different cached-token and output-token usage affects
estimated API cost. Compared with the earlier Always Agentic arm, the
repeat loses four fully correct answers but reduces requests by 20.66%,
estimated API cost by 4.55%, median latency by 85.12%, and p95 by 55.92%.

The two V11 runs have a descriptive mean accuracy of 88.75% (range
88.5–89.0%). Both exceed the earlier Enhanced (169/200) and Router V10
(162/200) scores. Two executions on the same development-exposed benchmark
are insufficient to establish a stable expected accuracy.

## Paired outcomes and routes

| Paired outcome | Questions |
| --- | ---: |
| Correct in both | 173 |
| Correct only in first | 5 |
| Correct only in repeat | 4 |
| Incorrect in both | 18 |

- Recovered: P09, P82, P89, N071.
- Regressed: P05, P94, P102, N049, N079.
- Persistently incorrect: P03, P21, P23, P47, P53, P58, P77, P84, P105,
  P109, P111, P114, P122, N030, N040, N045, N058, N070.

N071 now obtains the recorded invalid index flag. N049 stops with a
Simple answer and uses the wrong completion time for the notification
calculation. The first execution successfully transferred N049 to Agentic.
The other regressions omit required details.

The model's initial workflow choice is identical across all 200 questions:
119 Simple (59.5%) and 81 Agentic (40.5%). The first run's coverage-based
dispatch transferred N023 to Agentic, and its subsequent evidence fallback
transferred N049 to Agentic. The repeat dispatches and completes both with
Simple. Final route counts are 117 Simple / 83 Agentic in the first run
and 119 Simple / 81 Agentic in the repeat. Enhanced is outside the V11
routing policy.

| Question group | Count | First correct | Repeat correct |
| --- | ---: | ---: | ---: |
| Single document | 87 | 76 | 76 |
| Multiple documents | 33 | 27 | 27 |
| Direct tool | 15 | 15 | 15 |
| Document plus tool | 15 | 12 | 12 |
| Dependent tools | 15 | 15 | 15 |
| Insufficient evidence | 35 | 33 | 32 |

Semantic abstention correctly detects all 35 insufficient-evidence
questions in the repeat, with no false positives. Three abstentions
(N040, N058, N079) are incomplete under the full-correctness rubric.

## Verification and interpretation

All 400 attempts were matched to their PostgreSQL traces in a read-only
session. All 200 paired initial reranking outputs, selected chunk IDs
and Router model inputs match. Recorded prompt, dataset, reranker-profile,
library-version and pricing metadata match. The first run records Git
HEAD `d8a2330` and the repeat records `efb3dd3`; both record dirty working
trees. This limits claims of historical code identity.

The final answer text differs in 197 pairs, while nine pairs change
binary correctness. Identical initial inputs and unchanged model routing
choices support continued work on the persistent completeness and
evidence-scope problems identified in the
[first failure analysis](ROUTER_V11_200_FAILURE_ANALYSIS.md).

One editorial reviewer graded the repeat against the unchanged
requirements. No independent second review, hosted scoring request,
or pipeline modification was made. Runtime abstention and semantic
abstention are kept separate.

## Artifacts

- First: `outputs/evaluation/evaluation-20261219T134226545463Z/`
- Repeat: `outputs/evaluation/evaluation-20261219T175510230066Z/`

The repeat contains the original `comparison.json`, read-back
`run_integrity.json`, `judgments.json`, `editorial_review.tsv`,
`summary.json` and `repeat_comparison.json`. The last file preserves
per-question paired correctness, route changes and comparison metrics.
The first run and its scores are preserved.
