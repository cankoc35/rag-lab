# Router V11 Joint medium failure analysis

**Reviewed:** 2026-12-20. The
[medium comparison](LUNA_MEDIUM_200_RESULTS.md) scores Router V11 Joint
182/200 and Always Agentic 185/200. This review covers all 18 incorrect
Router answers. It verifies the corresponding 72 attempts across all four
workflows against PostgreSQL and inspects the saved routing input,
requirement findings, selected chunks, answer status, and Agentic tool
results. The existing grades remain unchanged.

## Failure localization

| Primary observed failure | Count |
| --- | ---: |
| Required fact absent from the finding despite being present in selected chunks | 13 |
| Required detail present in the finding but omitted from the final answer | 1 |
| Required document evidence missing from the selected chunks, yet marked sufficient | 3 |
| Correct abstention with an incomplete explanation after Agentic execution | 1 |
| Total | 18 |

In every one of the 17 Simple-routed failures, Luna marks every generated
requirement supported and returns status `answered`. The citation
validation passes. Each attempt uses one hosted request and makes no
fallback. Fourteen of these attempts already have the required document
evidence in their initial five chunks. The important limitation is the
model's requirement extraction and answer coverage.

All ten cases that standalone Agentic answers correctly use the
`search_documents` tool. Each needs only document evidence. Nine use one
document search and P77 uses two. None requires a sandbox observation
tool. For the seven with adequate initial Router evidence, standalone
Agentic's separate answer turn includes details that the joint answer
omits. For the three missing-evidence cases, Agentic obtains a
complementary chunk through document search.

## Ten questions answered correctly by standalone Agentic

Here, S1–S5 are the *Router's* original citation labels for its five
initial chunks. A rerank position is separate from a citation label.

| ID | Missing detail | Evidence in the Router input / Agentic recovery | Primary failure |
| --- | --- | --- | --- |
| P09 | Exact lag-policy identifier ATLAS-REPORTING-LAG | S1 names the rule; S3 identifies the replica. | Finding omits identifier. |
| P21 | Exact equality operator `=` | S2 and Router's second finding explicitly contain it. | Final answer drops supported detail. |
| P47 | Identity atlas-replica-01 | Inventory identity chunk falls to rerank position 6 (RRF position 1). Agentic search includes it. | Missing complementary chunk, incomplete requirement. |
| P53 | Autovacuum processes child partitions | S3 contains child treatment and parent-analysis guidance. | Finding omits one side of comparison. |
| P77 | Written versus written/flushed/applied WAL milestones | S1 gives the limit. The exact field-definition chunk is outside the ten reranked candidates. Agentic's second search recovers it. | Missing mechanism evidence, overclaimed coverage. |
| P84 | GiST supports conditions on any subset of columns | S1 gives that rule and the first-column limitation. | Finding omits supporting rule. |
| P102 | Total footprint includes indexes and auxiliary storage | S1 includes the definition. | Finding omits measurement scope. |
| P111 | Documented maintenance need and actual-setting verification | S1 explicitly contains both. | Findings omit conditions and evidence boundary. |
| P114 | Backup operator may verify and supply an archive | S2 gives permitted and prohibited responsibilities. | Findings omit permitted scope. |
| N045 | Default foreign-key action is NO ACTION | S1 gives schema; S4 gives deletion-action discussion. The explicit default rule is rerank position 9 (RRF position 6). Agentic search includes it. | Missing exact rule, overclaimed coverage. |

The three missing evidence cases do not share a single ranking fix. P47
and N045 lose the decisive chunk at the five-chunk cutoff. P77 needs a
more focused query because the decisive field-definition chunk is absent
from the ten reranked candidates. An earlier
[retrieval probe](ROUTER_V11_200_FAILURE_ANALYSIS.md) also found that
increasing the rerank pool from ten to twenty while retaining five final
chunks did not resolve these types of gaps.

## Eight remaining medium Router failures

| ID | Failure | Evidence location |
| --- | --- | --- |
| P03 | Omits planning-time recognition and usability versus planner selection. | S2 contains planning-time recognition; S5 distinguishes eligibility from selection. |
| P23 | Omits the consequence of ACCESS EXCLUSIVE for concurrent table use. | S3 contains this restriction. |
| P82 | Omits added filter-evaluation cost. | S1 states that the cost increases slightly. |
| P105 | Omits the current-deployment boundary of the snapshot conclusion. | S1 contains the boundary. |
| P109 | Omits the archive-verification and restore-approval responsibilities. | S1 describes both responsibilities. |
| P117 | Omits the distinction from measured speed. | S3 contains the eligibility, selection and speed boundary. |
| P122 | Omits the local Repeatable Read reporting-export profile and serialization-failure retries. | S1 and S3 contain these details. |
| N040 | Correctly withholds actual isolation, but omits the distinction with the intended transaction profile. | Router correctly selects Agentic. The explain_query result has no isolation metadata; the transaction-profile chunk is absent from the initial context. No follow-up document search obtains it. |

In these eight cases, standalone Enhanced succeeds on P82 and P117;
all four workflows fail the other six under the existing full-correctness
rubric. Among the ten cases above, standalone Simple succeeds on P09,
P47, P102 and P111. Different retrieval inputs and answer generation
can therefore change the result even for document-only questions.

The existing rubric sometimes requires an associated detail that the
question does not ask for explicitly. P109, for example, asks for the
restore-drill schedule, destination and overwrite policy, while the
rubric also requires archive and approval responsibilities. P47 requires
the named replica and P21 requires the exact equality operator. These
are genuine omissions under the current rubric, but a separate rubric
alignment review should check whether the required detail is necessary
for a complete answer to each original question. Do not change grades
retroactively based on which workflow passed.

## Proposed next development step

### 1. Preserve supported findings in the joint Simple answer

Luna already returns a requirement list and a separate free-form answer
in one request. For P21, its finding includes the equality operator, but
its separate answer drops it. A candidate structured response should
associate one complete, cited, user-facing answer fragment with each
atomic requirement. Python can assemble the fragments without guessing
semantic correctness. This retains the one-request fast path.

The requirement extraction itself must also retain exact names,
operators, units, both sides of comparisons, applicable conditions and
scope boundaries established by the selected evidence. This is important
for the 13 cases where the required detail never appears in the finding.
The current answer_status_v2 prompt already asks for these details;
simply repeating that instruction is unlikely to be a sufficient
structural change.

### 2. Identify missing document requirements before selecting Simple

The requirement list should separate a policy, referenced entity,
technical mechanism and relevant default rule when a question depends
on them. An incomplete finding should set `supported: false` and
provide a focused search query. The existing Router rule then selects
Agentic, which receives the initial chunks and the unresolved
requirements. For P77, the policy threshold is supported, while the
field-semantics requirement needs an additional search. For P47 and
N045, the existing candidate list also contains complementary evidence
outside the five-chunk context.

Do not force a higher rate of Agentic routes, impose gold-specific
checks, or perform a mandatory second answer review for every question.
The existing technical validation and evidence-status fallback remain
appropriate boundaries; the observed problem is the model's incomplete
coverage decision and final answer.

### 3. Evaluate before adopting the change

Use all 18 failures as a development diagnostic with successful controls
covering document questions, tool questions, and correct abstention.
Compare the candidate to the saved medium outputs and report
full-correctness, route distribution, API requests, token cost, and
latency. A later full matched evaluation must retain the previous
benchmark runs and distinguish development-tuned results from fresh
evaluation evidence.

A new schema or prompt version and any live test remain proposals.
No application code, model setting, grade or experiment configuration
changed during this review. The two ignored artifacts saved with the
medium run are `failure_trace_review.json` (verified trace evidence)
and `failure_localization.json` (question-level classifications and
trace IDs).
