# Local processing time in the medium evaluations

Reviewed 2026-12-21. The offline comparison uses persisted PostgreSQL
spans for the 1,200 attempts in the first 800-attempt medium run and the
400-attempt Router/Agentic repeat. No inference or hosted request was
executed during this analysis.

## Measurement

For each attempt, merge the time intervals of local retrieval, reranking,
tool execution, context assembly and validation spans. Use the duration
of their union. This avoids counting a document-search tool span and its
nested retrieval and reranking spans twice. All seven registered tool
capabilities use local models or frozen PostgreSQL data. Measure hosted
LLM span time separately.

The measured local elapsed time is a proxy for demand on the local
machine. It includes local I/O, database queries, model inference and
other recorded processing. It does not measure CPU/GPU utilization,
compute-hours per device, power or energy, and it excludes local work
outside the measured spans and shared model setup.

### Timing reconciliation

All 1,200 saved trace IDs have completed spans. In the first medium run,
Router P123 has a recorded document-search span of 876.18 s, while the
attempt's end-to-end elapsed time is 176.21 s. The union of all spans
is 889.27 s, exceeding the measured attempt by 713.06 s. The cause of
the clock discrepancy is unverified. Use a timing-consistency tolerance
of 0.1 s to detect discrepancies above small measurement and clock
differences. P123 is the only flagged attempt.

Exclude P123 from all four arms of the first run for this local-time
comparison. Include all 200 questions for both arms of the repeat.
Retain the original answer, accuracy, cost and end-to-end latency
results. The exclusion applies only to the local-time analysis.

## First medium run (199 matched questions per policy)

| Workflow | Total recorded local time | Mean local time / question |
| --- | ---: | ---: |
| Simple | 9.91 s | 0.050 s |
| Enhanced | 1,451.12 s | 7.29 s |
| Always Agentic | 7,779.18 s | 39.09 s |
| Router V11 Joint | 1,720.79 s | 8.65 s |

## Medium repeat (200 matched questions per policy)

| Workflow | Total recorded local time | Mean local time / question |
| --- | ---: | ---: |
| Always Agentic | 7,617.19 s | 38.09 s |
| Router V11 Joint | 1,662.70 s | 8.31 s |

## Pooled Router versus Always Agentic

Use 399 matched question attempts per policy across the two medium runs.

| Workflow | Total local time | Mean local time / question | Median local time / question |
| --- | ---: | ---: | ---: |
| Always Agentic | 4.277 h (15,396.37 s) | 38.59 s | 38.10 s |
| Router V11 Joint | 0.940 h (3,383.49 s) | 8.48 s | 3.55 s |

Router reduces the recorded local processing time by **78.02%** on this
matched set. If a constant hourly local-machine rate is explicitly
assumed, multiplying these totals by the rate estimates a local
processing-time cost proxy. This is not a direct measurement of energy,
GPU occupancy or billed hardware cost. For a dedicated machine charged
throughout a request, use the complete end-to-end interval and the
actual reservation rate instead. Keep paid API cost separate.

The question-level interval unions, matched summaries and flagged trace
are saved in
`outputs/evaluation/evaluation-20261220T174135867732Z/local_processing_time.json`.

## Presentation decision

The owner selected total recorded local processing time as the hardware-time
comparison metric across all four workflows. Apply the interval-union method
to the three full medium runs after completion. Compare matched question
attempts and report the timing consistency exclusions. Keep measured local
time in seconds or hours and report monetary API cost separately.

## Full medium repetition check — 2026-12-22

The second full medium run (`evaluation-20261221T150758708470Z`)
completed with 800 successful attempts. All 200 questions per policy
passed the recorded timing-consistency check.

| Workflow | Total recorded local time | Mean local time / question |
| --- | ---: | ---: |
| Simple | 9.30 s | 0.047 s |
| Enhanced | 1,224.17 s | 6.12 s |
| Always Agentic | 7,067.48 s | 35.34 s |
| Router V11 Joint | 1,214.21 s | 6.07 s |

Router uses 82.82% less recorded local processing time than Always
Agentic in this run. The third full run finalized all 800 attempts but
72 failed during hosted model calls. Two additional timing flags were found in
that run (Enhanced P97 and Agentic P46). The owner confirmed API credit
ran out and declined further credit, so the incomplete run stays outside
the primary aggregate. The [two complete full-run comparison](LUNA_TWO_FULL_MEDIUM_RESULTS.md)
uses 399 matched attempts per policy and shows an 80.23% Router reduction
in recorded local processing time versus Always Agentic. The verified trace statuses,
request statuses, interval unions, timing flags and matched subsets
are recorded in
`outputs/evaluation/evaluation-20261221T183138637664Z/medium_repeat_integrity.json`.
