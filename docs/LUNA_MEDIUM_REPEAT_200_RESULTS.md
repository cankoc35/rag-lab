# Router V11 Joint and Always Agentic medium repeat

**Reviewed:** 2026-12-21. The repeat
`evaluation-20261220T174135867732Z` completed 400/400 scheduled attempts
on the same 200 cases as the
[first medium run](LUNA_MEDIUM_200_RESULTS.md).
All 400 final traces succeeded and all hosted requests have recorded
usage. One editorial reviewer applied the existing full-correctness
and semantic abstention rubric to every answer.

## Results

| Workflow | First correct/200 | Repeat correct/200 | Mean accuracy | Change |
| --- | ---: | ---: | ---: | ---: |
| Always Agentic | 185 | 181 | 91.50% | -4 |
| Router V11 Joint | 182 | 181 | 90.75% | -1 |

| Workflow | Run | Estimated API cost | API calls | Median | p95 | Abstention F1 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Always Agentic | First | $0.147129 | 484 | 40.15 s | 102.82 s | 0.986 |
| Always Agentic | Repeat | $0.143471 | 492 | 41.65 s | 92.05 s | 0.986 |
| Router V11 Joint | First | $0.149705 | 392 | 6.37 s | 47.60 s | 1.000 |
| Router V11 Joint | Repeat | $0.150051 | 390 | 6.47 s | 42.79 s | 1.000 |

The two repeat policies tie at 90.5% full correctness. The Router
reduces hosted calls by 20.73%, median latency by 84.46%, p95 by
53.51%, and total timed attempts by 72.01% relative to Always Agentic.
Its estimated API cost is 4.59% higher. The total estimated API cost
of the repeat is $0.293522.

The repeat records 1,268,667 tokens for Agentic and 1,321,668 for Router,
including 16,541 and 34,484 reasoning tokens respectively. Reasoning
tokens are already included in reported output usage. Router calls the
document-search tool 26 times versus 197 in Always Agentic, in addition
to its own initial retrieval for every question.

## Two-run aggregate

Each policy has 400 scored attempts across two executions of the same
200 questions. Latency statistics below use all 400 measured attempts
per policy.

| Workflow | Correct/400 | Accuracy | API calls | Total estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Always Agentic | 366 | 91.50% | 976 | $0.290600 | 41.13 s | 100.76 s |
| Router V11 Joint | 363 | 90.75% | 782 | $0.299756 | 6.45 s | 47.07 s |

Across both executions, Router has 0.75 percentage points lower accuracy,
19.88% fewer calls, 84.32% lower median latency and 3.15% higher estimated
API cost. These runs demonstrate a consistent latency and request-count
benefit with a small observed accuracy difference. The larger Router
token usage makes API cost savings uncertain for this configuration.

## Route stability and paired answers

The repeat independently selects Simple for 113 questions (56.5%) and
Agentic for 87 (43.5%), matching the aggregate counts of the first run.
Initial and final routes agree. Only two individual choices change:
P27 from Agentic to Simple and N065 from Simple to Agentic. Thus, 198
out of 200 route choices agree across executions.

| Final route | First correct / selected | Repeat correct / selected |
| --- | ---: | ---: |
| Simple | 96/113 | 97/113 |
| Agentic | 86/87 | 84/87 |

| Paired repeat scores | Questions |
| --- | ---: |
| Both correct | 173 |
| Router correct only | 8 |
| Agentic correct only | 8 |
| Both incorrect | 11 |

| Workflow | Wrong to correct | Correct to wrong | Still incorrect |
| --- | ---: | ---: | ---: |
| Always Agentic | 1 | 5 | 14 |
| Router V11 Joint | 3 | 4 | 15 |

Router recovers P09, P21 and P82, but regresses on P64, P74, N058
and N070. The 15 repeat Router failures that were also incorrect in the
first medium run are P03, P23, P47, P53, P77, P84, P102, P105,
P109, P111, P114, P117, P122, N040 and N045.
These remain development cases. The earlier
[failure analysis](ROUTER_V11_MEDIUM_FAILURE_ANALYSIS.md) explains
the repeated evidence-coverage and answer-completeness problems.

## Repeat accuracy by question group

| Group | Questions | Always Agentic | Router |
| --- | ---: | ---: | ---: |
| Single document | 87 | 79 | 76 |
| Multiple documents | 33 | 27 | 28 |
| Direct tool | 15 | 15 | 15 |
| Document + tool | 15 | 14 | 14 |
| Dependent tools | 15 | 15 | 15 |
| Insufficient evidence | 35 | 31 | 33 |

## Verification and interpretation

The read-only PostgreSQL audit compared 800 attempts across the two
runs and matched all saved records. All model requests use
`gpt-6-luna` with medium reasoning effort. All 200 initial Router
candidate rankings, chunk IDs, decision prompts, instructions and
structured output schemas match exactly. The generator, dataset and
document reference hashes, reranker configurations, prompt hashes,
pricing tables and library versions also match.

Git HEAD differs between the runs; the first recorded a dirty worktree,
while the repeat recorded a clean worktree. The committed diff includes
evaluation-launcher and reporting changes. Exact historical code identity
cannot be established from a dirty-worktree record. The repeat alternates
two policies, whereas the first rotates four, which can affect API cache
and timing. Both evaluations use the same questions, including cases used
during development. Report these as repeated development benchmark results,
with a single editorial review per response, and keep the original
question-level results.

The repeat provides the requested evidence for presentation. An
appropriate claim is that Router V11 Joint retains comparable observed
full correctness while substantially reducing latency and hosted request
counts. Its API cost is slightly higher. Local model time is included
in end-to-end latency. Neither the workflow implementation nor the
default model setting changed during scoring.

Artifacts under `outputs/evaluation/evaluation-20261220T174135867732Z/`:
`comparison.json`, `runtime_summary.json`, `run_integrity.json`,
`judgments.json`, `editorial_review.tsv`, `summary.json` and
`medium_repeat_comparison.json`.
