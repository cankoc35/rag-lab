# Router V11 failure localization and improvement proposals

**Date:** 2026-12-19. The graded run
`evaluation-20261219T134226545463Z` has 22 incorrect answers.
All 22 stored attempts were matched to PostgreSQL and their routing
requirements, selected chunks, ten scored candidates, tool calls and answer
outputs were inspected against the unchanged reference requirements.
The saved failure audit also includes the earlier fixed-workflow answers.
The original [200-question scores](ROUTER_V11_200_RESULTS.md) are unchanged.

## Where the failures occur

| Primary observed failure | Count | Question IDs |
| --- | ---: | --- |
| Requirements/finding omissions despite available selected evidence | 12 | P03, P09, P23, P53, P82, P84, P89, P105, P109, P111, P114, P122 |
| Final answer omits a fact already present in the Router's finding | 1 | P21 |
| Document evidence missing from selected five chunks | 4 | P47, P58, P77, N045 |
| Recorded-state question misclassified as document-supported | 1 | N030 |
| Agentic selects the wrong evidence-access tool | 1 | N071 |
| Correct abstention with incomplete explanation | 2 | N040, N058 |
| Incorrect arithmetic with correct source values | 1 | N070 |
| Total | 22 | |

These are editorial primary causes; an individual failure can have
additional contributing causes. Eighteen failures initially route to Simple.
The four initial Agentic failures are N040, N058, N070 and N071. There
are no technical response failures among these 22 attempts. Twenty return
the model status `answered`; N040 and N058 return
`insufficient_evidence`. Therefore a generic status-triggered fallback
cannot detect most of these failures.

Always Agentic succeeds on twelve V11 failures. Eight concern findings or
output omissions (P09, P21, P53, P82, P84, P89, P111, P114), three concern
missing document evidence (P47, P58, N045), and one concerns the wrong
evidence scope (N030). Conversely, V11 succeeds on nine questions failed
by Always Agentic. This supports targeted repairs instead of treating every
incorrect Simple answer as a wrong route. The union of saved V11 and
Agentic correct responses is 190/200, a hindsight selection bound rather
than a predicted new-run result.

## 1. Available evidence was omitted

All twelve P cases with full annotated top-five support, plus P105 whose
missing detail is in an available chunk, have enough selected evidence to
answer the specific omitted detail.

| Question | Evidence in the actual five selected chunks | Where the detail disappeared |
| --- | --- | --- |
| P03 | S4 explicitly describes planner choice even when an index is usable. | Requirement assessment stops at predicate implication. |
| P09 | S1 explicitly names ATLAS-REPORTING-LAG. | Finding describes the applicable policy without its identifier. |
| P21 | S2 includes the explicit equals operator; the Router finding includes it too. | Final answer omits the operator. |
| P23 | S3 connects ACCESS EXCLUSIVE to the restriction on concurrent table use. | Finding names the lock without its consequence. |
| P53 | S3 explicitly says autovacuum processes table partitions. | Finding explains missing parent ANALYZE but omits child processing. |
| P82 | The bitmap example explains that evaluating the extra filter increases cost slightly. | Finding describes fetched/output rows but omits cost. |
| P84 | S1 permits GiST searches over any subset of indexed columns. | Finding focuses on first-column selectivity. |
| P89 | The selected partial-index discussion recommends one composite index on category and data. | Finding describes a larger index without its composite keys. |
| P105 | S1 states the current-deployment boundary and independent observation identities. | Finding stops at version compatibility. |
| P109 | S1 states operator checksum verification and schema-owner approvals. | Findings cover only schedule, target and prohibited overwrite. |
| P111 | S1 instructs confirming actual autovacuum settings and matching statistics. | Finding reports policy intent only. |
| P114 | S2 defines the archive supply and verification responsibility. | Findings cover overwrite permissions and approvals only. |
| P122 | S1 defines the two local profiles; S3 describes Serializable monitoring and retries. | Finding omits the reporting profile and possible retry. |

**Rubric boundary:** Several stricter requirements go beyond the
literal question's narrowly expressed request. P109, for example, asks
for the drill schedule, target and overwrite policy, all of which V11
answers correctly. Its existing rubric additionally requires the operator's
archive check and the schema owner's approvals. P21 requires the explicit
`=` operator, though the answer correctly identifies Hash as equality-only.
Keep the same grading rules for all recorded arms. A separate
question/rubric alignment review could revise ambiguous cases before a future
evaluation, preserving these scores and applying revisions consistently.

## 2. Missing document evidence

| Question | Missing detail | RRF rank before reranking | Position after 0.6B reranking of ten candidates |
| --- | --- | ---: | ---: |
| P47 | Inventory identity of the reporting replica | 1 | 6 |
| P58 | PostgreSQL default NO ACTION constraint behavior | 13 | Outside candidate pool |
| P77 | Specific write/flush/replay milestones | 12 | Outside candidate pool |
| N045 | PostgreSQL default ON DELETE NO ACTION | 6 | 9 |

For P58 and P77, the historical same-index RRF@20 evidence records place
the missing annotated chunks at ranks 13 and 12. Both are absent from the
actual top-ten candidate lists. P47 and N045's missing information is present
in the scored ten candidates but falls below the five-chunk context cutoff.
In all four cases the Router marked the available evidence sufficient
despite the gap. P58 also omits the exact foreign-key columns despite their
presence in S1.

A read-only local diagnostic reran the raw questions with twenty RRF
candidates and the pinned 0.6B reranker, using the same index and instructions.

| Question | Missing chunk rank with 10 candidates | Missing chunk rank with 20 candidates | 20-candidate reranking time |
| --- | ---: | ---: | ---: |
| P47 | 6 | 6 | 6.48 s |
| P58 | Absent | 8 | 6.06 s |
| P77 | Absent | 9 | 5.83 s |
| N045 | 9 | 11 | 6.19 s |

Expanding the candidate pool alone does not place any of these four chunks
in the final top five. With twenty candidates and a ten-chunk context, three
would enter the context. The broader ranking takes approximately six seconds
per question in this small local test. It does not measure answer accuracy.
The initial diagnosis supports focused retrieval and context selection
rather than an unconditional larger candidate pool.

A second local diagnostic used a focused search question for the missing
information in each of these four cases, with the existing ten RRF
candidates and 0.6B scoring. The queries were formulated by the reviewer
after inspecting each failure; they were not produced by the deployed Router.

| Question | Focused search | Missing chunk's new rank | Local retrieval + reranking |
| --- | --- | ---: | ---: |
| P47 | Atlas reporting replica identity and operational role | 3 | 2.59 s |
| P58 | PostgreSQL default foreign-key deletion action when references remain | 1 | 4.13 s |
| P77 | PostgreSQL write_lag and replay_lag processing milestones | 3 | 3.34 s |
| N045 | PostgreSQL default ON DELETE action when referencing rows remain | 1 | 4.10 s |

All four missing chunks are recovered within the five-chunk context when
searching for the missing fact. This establishes that the corpus and existing
retrieval components can recover them under focused input. The Router still
needs to identify these missing facts and generate effective searches at
runtime; the diagnostic does not measure that ability.

## 3. Recorded-state errors and other Agentic failures

- **N030: Incorrect initial route.** The question asks about a catalog query
  and the index actually recorded in the sandbox. V11 marks both requirements
  as supported document facts. S2 declares `billed IS NOT TRUE`, whereas
  the correct frozen index predicate is `billed = false`. The former accepts
  NULL and the latter does not. V11 selects Simple and calls no tool.
  The saved Enhanced and Agentic successes use `list_table_indexes`.
- **N071: Correct initial route, wrong tool.** The Router correctly flags
  validity as an unsupported sandbox-record requirement. Agentic receives
  all seven tools and the gap, but calls `search_documents` only, then
  reports the answer sufficient. The selected chunks mention
  `atlas_app.orders`; no tool validation rejection occurs. The earlier
  Enhanced and V10 answers call `list_table_indexes(table_name="atlas_app.orders")`
  and find the index with `valid=false`. Both document and recorded inventory
  must be represented without confusing their provenance.
- **N040 and N058: Correct abstention, incomplete explanation.** Agentic
  invokes `explain_query` correctly. The returned frozen plan contains
  neither actual transaction isolation (N040) nor shared-hit/read counters
  (N058). N040 omits why documented transaction profiles cannot establish
  actual execution state; its initial chunks do not include the dedicated
  Atlas transaction profile. N058 says the buffer statistics are missing,
  without naming both counters needed to calculate a hit rate. Neither
  mistake warrants inventing a value.
- **N070: Arithmetic.** The correct backup tool returns completion at
  2026-11-30 01:37 UTC and failed integrity. The planned start is
  2026-12-06 02:00 UTC; the elapsed duration is six days and 23 minutes.
  V11 reports 25 minutes while correctly rejecting the prerequisite for
  both age and integrity. The recorded input and route are correct.

## Proposed fixes in priority order

1. **Use a requirement-linked answer representation in the same request.**
   Improve V11's requirement extraction to retain exact identifiers,
   operators, relevant exceptions, source-state boundaries and consequences
   of named constraints/permissions. For supported requirements, produce
   concise user-facing answer fragments with source labels and let Python
   assemble those fragments rather than ask Luna to independently rewrite a
   separate free-text answer. This directly targets P21's loss between
   finding and answer and the widespread omissions in the findings. Python
   checks response structure and citation labels; Luna judges semantic
   support. Keep the existing sufficient-status and one-fallback behavior.
   This is a proposed same-call alternative, with no mandatory second
   hosted request.
2. **Clarify evidence scope and missing information.** Provide source kind
   (reference document), source identifier and state with each Router chunk.
   In the structured decision, classify the requested evidence scope from
   the question before assessing candidate support; isolate actual recorded
   values from documented definitions. A requirement identified as frozen
   state must lead to Agentic before any document-only answer is accepted.
   Existing evidence-type validation can enforce the structured signal,
   but cannot correct a model that misclassifies the question. Evaluate
   paraphrases of documented-versus-recorded questions offline and in a
   small live test, without embedding evaluation answers or question-specific
   rules in the prompt.
3. **Use adaptive evidence recovery.** Assess whether each relevant entity,
   rule or mechanism is covered by the five chunks. For a missing document
   detail, supply a focused search suggestion and let Agentic retrieve
   complementary evidence. Compare using the already scored ranks 6–10
   or a broader rerank candidate pool only for genuine coverage gaps.
   Avoid automatically sending every question through a larger reranker
   budget.
4. **Strengthen observation-tool handoff.** For each unresolved record
   requirement, indicate the needed evidence category (e.g., deployed
   schema, index inventory, backup record, statistics or recorded plan) in
   the routing assessment. Tell Agentic that a reference-document lookup
   cannot resolve a recorded-state requirement; use a relevant record tool
   when available and stop only once it is resolved or its absence is
   established. Clarify the `list_table_indexes` description to mention
   validity, predicate and uniqueness. All tools remain available and the
   model chooses calls. Only consider an index-name lookup interface if
   resolving the owning table repeatedly causes failures.
5. **Improve abstention specificity and arithmetic.** In the existing final
   answer request, distinguish missing fields from absent records and state
   the exact inputs required to establish a requested value. For calculations
   compare a small deterministic date/time or numeric computation capability
   with the existing model-only calculation. This uses actual observed
   values and explicit question premises; it does not use evaluation answers
   or try to enforce semantic correctness in Python.

Use the 22 failed questions plus successful matched controls as a development
diagnostic. Change the first proposal first, preserving the current joint
variant and grading rules. Then examine the evidence-scope and retrieval
repairs separately. Do not retune the model to the gold responses; compare
on the unchanged development questions and confirm the chosen policy on a
separate unseen set. The same-call answer and the full Agentic menu remain
the architectural constraints.

Local artifacts: `outputs/evaluation/evaluation-20261219T134226545463Z/`
contains `v11_failure_trace_audit.json` and
`v11_failure_candidate20_probe.json` and
`v11_failure_focused_query_probe.json`. No hosted calls or workflow
modifications were made during this failure review.
