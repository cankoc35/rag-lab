# Luna reasoning-effort comparison

**Reviewed:** 2026-12-21. The same 200-question benchmark is used for
all comparisons. The none reference is the scored standalone run
`evaluation-20261218T233634083577Z` and the mean of the three V11 Joint
none Router runs (178, 177 and 176 correct). Low and first medium use
the complete four-policy evaluations. The medium presentation repeat
includes Always Agentic and Router V11 Joint only.

## Matched 200-question results

| Workflow | Reasoning | Correct | API calls | Est. API cost | Median | p95 | Abstention F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | none | 120/200 (60%) | 200 | $0.045142 | 1.13 s | 1.67 s | 0.609 |
| Simple | low | 127/200 (63.5%) | 201 | $0.065374* | 0.99 s | 1.54 s | 0.609 |
| Simple | medium | 125/200 (62.5%) | 200 | $0.070758 | 1.09 s | 2.51 s | 0.593 |
| Enhanced | none | 169/200 (84.5%) | 398 | $0.166139 | 9.04 s | 14.07 s | 0.921 |
| Enhanced | low | 162/200 (81%) | 394 | $0.166097 | 9.74 s | 13.54 s | 0.897 |
| Enhanced | medium | 168/200 (84%) | 392 | $0.171156 | 9.45 s | 14.73 s | 0.933 |
| Always Agentic | none | 181/200 (90.5%) | 484 | $0.130137 | 37.62 s | 87.71 s | 0.958 |
| Always Agentic | low | 175/200 (87.5%) | 454 | $0.118389* | 43.10 s | 72.92 s | 0.958 |
| Always Agentic | medium | 185/200 (92.5%) | 484 | $0.147129 | 40.15 s | 102.82 s | 0.986 |
| Router V11 Joint | none | 177/200 (88.5%) | 383.33 | $0.123862 | 6.58 s | 45.46 s | 0.995 |
| Router V11 Joint | low | 181/200 (90.5%) | 381 | $0.127321* | 6.23 s | 38.46 s | 1.000 |
| Router V11 Joint | medium | 182/200 (91%) | 392 | $0.149705 | 6.37 s | 47.60 s | 1.000 |

*Low costs are available-usage subtotals for Simple, Agentic and Router.
Their four combined failed or timed-out requests have missing usage;
full costs are unknown. Agentic N003 has a terminal connection error
and receives a zero correctness score. All first medium final attempts
succeed with complete usage. The none Router statistics are means of
per-run metrics.

## Router versus Always Agentic

| Reasoning | Router minus Agentic correct answers | Fewer API calls | Lower median latency | API cost change |
| --- | ---: | ---: | ---: | ---: |
| none | -4 | 20.80% | 82.50% | -4.82% |
| low | +6 | 16.08% | 85.54% | +7.55%* |
| medium, first run | -3 | 19.01% | 84.15% | +1.75% |
| medium, repeat | 0 | 20.73% | 84.46% | +4.59% |

*Low cost change compares reported-usage subtotals; the full relative
cost is unknown.

## Medium repeat

| Workflow | First correct/200 | Repeat correct/200 | Mean accuracy |
| --- | ---: | ---: | ---: |
| Always Agentic | 185 | 181 | 91.50% |
| Router V11 Joint | 182 | 181 | 90.75% |

Across the two medium runs, Router uses 19.88% fewer API calls,
reduces pooled median latency by 84.32%, and has 3.15% higher estimated
API cost. It scores 0.75 percentage points below Always Agentic.

The Router scores 177/200 on average with none, 181/200 with low,
and 181.5/200 on average with medium. The low setting is a promising
trade-off for Router development, but it has only one completed run
and contains missing request usage. For presentation, report both
medium executions and the full cost/latency/accuracy trade-off.
The different numbers of repeated runs, development reuse of the
questions, and potential cache/timing differences limit inference
about reasoning effort alone.

Source reports: [low](LUNA_LOW_200_RESULTS.md),
[medium](LUNA_MEDIUM_200_RESULTS.md), and
[medium repeat](LUNA_MEDIUM_REPEAT_200_RESULTS.md).
