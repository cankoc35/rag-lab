# Correct standalone answers and failed routed answers

**Review date:** 2026-12-18

## Scope and method

Compare each incorrect routed attempt with the saved standalone answer to the
same question. A match means the initially selected workflow, the final
workflow after fallback, or both produced a fully correct standalone answer.
Use the 4B Enhanced baseline for the earlier routers and the 0.6B Enhanced
baseline for v7. Simple and Agentic use the same saved baseline for all five
policies. This is a diagnostic of observed answers, not a ground-truth route
label or a claim that the workflow would always succeed.

All five completed, scored 200-question routed policies are included. The
incomplete v6/0.6B and v8 runs are outside this review; the owner wants to
investigate before continuing. All 56 matching routed attempts and their 116 standalone
records were read from saved outputs and verified against PostgreSQL.
No new model request was made. The raw answers, tool calls, full traces,
judgments, and original question requirements are in the ignored local
artifact `outputs/evaluation/routed-failure-analysis-20261218/records.json`.

| Policy | Incorrect answers | Initial workflow had correct standalone answer | Final workflow had correct standalone answer | Either condition |
| --- | ---: | ---: | ---: | ---: |
| V5 original, 4B | 34 | 5 | 5 | 5 |
| V5 checklist, 4B | 33 | 11 | 9 | 12 |
| V5 direct fallback, 4B | 31 | 15 | 15 | 16 |
| V6 direct fallback, 4B | 34 | 12 | 13 | 14 |
| V7 evidence-aware, 0.6B | 31 | 8 | 7 | 9 |
| Total attempts | 163 | 51 | 49 | 56 |

There are 29 distinct question IDs across the 56 attempts. Both conditions
hold in 44 attempts, only the initial condition in seven, and only the final
condition in five. The earlier oracle diagnostic reported 12 final-workflow
matches for v6 using the smaller Enhanced baseline. The same-profile 4B
comparison here includes N004, resulting in 13.

## What the traces show

Of the 49 final-workflow matches, 19 are Simple, 10 Enhanced, and 20 Agentic.
All 19 Simple attempts used exactly the same dense chunk IDs as standalone
Simple. All 10 Enhanced attempts used the same reranked top-five chunk IDs
and passed identical document selection results; six also had the same
sandbox tool outputs. Nine of 20 Agentic final attempts used identical tool
calls and outputs to the successful standalone attempt. The remaining 11
had a different sequence, query, or tool output. Final-answer generation
and fallback behavior therefore explain many failures beyond retrieval or
initial workflow selection.

### Correct initial answers replaced after fallback

An editorial re-read of the first structured answer identified 15 attempts
across eight questions that appear complete under the existing rubric before
fallback. The original final-answer judgments remain intact. The v5-direct
N038 initial answer is a near-equivalent absence explanation to its graded
standalone answer; review such borderline wording consistently before any
final-study scoring changes.

| Question | Policies where the initial answer was complete or equivalent | Trigger / consequence |
| --- | --- | --- |
| P115 | V7 | A derived predicate-implication conclusion had no verbatim quote. Agentic replaced the declared predicate with the different frozen index predicate. |
| P125 | V5 checklist | Correctly withheld an unavailable URI and identified the logical repository label. Fallback ran an unsupported job/date lookup and lost the label explanation. |
| N004 | V5 checklist, V7 | The correct 135-minute and 4-second hypothetical calculations had no source quote for user-supplied numbers. Agentic contradicted the restore verdict or withheld lag. |
| N031 | V5 direct, V6 | The initial answer correctly combined the 24-hour rule, completion time and integrity result. Unverified time/arithmetic or JSON quotes caused fallback; Agentic discarded the policy context. |
| N038 | V5 checklist, V5 direct | The backup result establishes the absence of a peak-rate measurement. Missing requested fact triggered a fallback, which omitted the elapsed-time explanation. |
| N049 | V6, V7 | The initial answer correctly calculated 18 minutes and a three-minute miss. The 02:30 notification time came from the question. Agentic later said yes despite computing a miss. |
| N070 | V5 direct | The initial answer used the correct completion timestamp and failed integrity check. Fallback replaced completion time with snapshot reference time. |
| N071 | V5 checklist, V5 direct, V6, V7 | The initial answer correctly reported invalidity from the index tool and the required before-and-after measures. A noncontiguous quote with an ellipsis failed verification. Agentic did not retain the original index result. |

### Why the evidence checklist can reject a correct answer

The routed Simple and Enhanced answer request uses `answer_evidence_v2`.
Its JSON has a final answer plus a list of required facts. Each fact has a
single source label and an exact quote. `check_requirements` in
[`answer_evidence.py`](../src/rag_workflow_lab/workflows/answer_evidence.py)
checks the quote against the source text using `source_quote`. A missing
quote, a quote that joins noncontiguous text, or an asserted missing-evidence
type makes the whole checklist insufficient. The validator checks quote
membership, not complete coverage of the user's request, logical entailment,
or consistency of the final answer.

On N071, the first Enhanced attempt already obtained the correct frozen
index record. The checklist attempted to quote the index name followed by
an ellipsis and `"valid": false`. That is not a contiguous source passage.
Python marked it unverified. On N031, the 02:20 planned time was a premise in
the question, and the eight-minute age was computed, so neither should need
a verbatim document quote. On N038, the correct answer is that peak throughput
is unavailable. A missing peak measurement can be an adequately supported
abstention rather than a reason to start another workflow.

In these cases the router treats any insufficient checklist as a reason to
start fallback. [`router.py`](../src/rag_workflow_lab/workflows/router.py)
passes the original question and the tool registry to `agentic.answer_with_trace`;
it does not pass the already obtained document chunks, tool results, or the
initial answer. The same trace ID is used, but the Agentic controller starts
with fresh evidence. This permits duplicated calls and loss of useful facts.

The opposite error also occurs. The checklist reports `sufficient` when the
model lists and quotes only a subset of the needed facts. P04 omitted the
fully replayed idle-standby case even though that explanation was in its
retrieved chunk. P83 quoted the full phrase covering parsing, rewriting, and
planning but the answer omitted rewriting. P111 omitted the documented-need
condition in all three later policies. Python verified the listed quotes but
did not compare the final answer with the complete source-backed requirements.

## All matching questions and observed causes

Labels: `5O` = V5 original, `5C` = V5 checklist, `5D` = V5 direct fallback,
`6` = V6 direct fallback, `7` = V7 evidence-aware. `S`, `E`, and `A` denote
Simple, Enhanced, and Agentic. An arrow indicates a fallback from the initial
workflow to the final one. Each row identifies one or more saved failures.

| ID | Question topic | Routed attempts | Observed failure and evidence |
| --- | --- | --- | --- |
| P04 | NULL replay lag | 6:S | The same dense chunk explicitly describes the idle standby; the answer omitted that explanation and the checklist passed. |
| P09 | Replica rule | 5O:E, 5D:E | Original omitted the reporting role; direct fallback version omitted ATLAS-REPORTING-LAG. The reranked chunks and replica tool result match the correct Enhanced run. |
| P21 | Hash index | 5C:S→E | Simple lacked the relevant evidence; Enhanced found the Hash chunk but omitted the explicit `=` operator. The standalone Enhanced answer was scored correct despite nearly equivalent wording. This is a scoring-consistency review case. |
| P58 | Device foreign key | 5D:S | Same dense chunks; gave NO ACTION and no cascade but left the device-to-customer reference implicit. |
| P67 | Backup and drill prerequisites | 6:S, 7:E | Both had the maintenance-policy clause that schedules are insufficient and missing records block approval. Both answers omitted it. Their checklists passed. |
| P68 | Plan rows and billing states | 5D:A, 6:S→A | The plan showed `billed IS NOT TRUE` and the lower bound. Agentic omitted the explicit false/NULL interpretation. The successful standalone used the same plan result. V6 also had the billing explanation in the initial documents. |
| P69 | Asynchronous replay lag | 5D:E, 6:S, 7:S | Correctly rejected an overall health guarantee but omitted application correctness, durability and promotion safety. The source contained those exclusions and the checklists passed. |
| P83 | EXPLAIN execution time | 5C:S, 6:S, 7:S | Same document and verified quote explicitly exclude parsing, rewriting and planning. All three answers omitted rewriting. |
| P84 | Multicolumn GiST | 5O:S, 5D:S, 6:S | Same multicolumn-index chunk. All omitted the supported any-subset search behavior. |
| P89 | Category partial indexes | 5D:S | Same example includes `mytable (category, data)`; answer omitted the specific composite-index alternative. |
| P94 | Read Committed UPDATE | 5C:S, 6:S | Same transaction-isolation chunk; described the committed-update case but omitted ignoring a committed deletion. V7 corrected this case. |
| P102 | Largest table footprint | 5O:E, 5D:E→A, 7:S→A | The Atlas inventory contains the associated indexes and auxiliary storage clause. Initial answers omitted it. V5D and V7 additionally failed a fabricated ellipsis quote for 6.2 GB, then Agentic omitted the same clause. V7 attempted four rejected statistics lookups for a documented reference question. |
| P106 | Customer lookup parameters | 5D:A | Same correct plan result; called the timestamp a lower bound without making it inclusive. |
| P111 | Approved routine VACUUM | 5D:S, 6:S, 7:S | Same maintenance chunks; omitted the documented cleanup/statistics need. The model's checklist did not include that condition. |
| P115 | SELECT list vs declared index predicate | 5C:E→A, 5D:A, 6:S, 7:S→A | V6 omitted the verified WHERE filters. V5C/V5D/V7 used the distinct frozen `billed = false` metadata in place of the declared `billed IS NOT TRUE` predicate. The V7 initial Simple answer was substantially complete before its inference quote failed. |
| P120 | ANALYZE and exact cardinality | 5C:S | Same vacuum chunk explicitly describes random sampling; answer omitted that explanation. Checklist passed. |
| P121 | Nullable CHECK and UNIQUE | 5C:S→E | Initial source labels/quotes failed and Enhanced retrieved the same chunks as its correct standalone attempt. The explicit PostgreSQL default NULL-uniqueness rule is absent from these answer prompts; withholding that rule is a grounding limitation. The correct standalone answer may draw on prior knowledge. |
| P125 | Repository URI | 5C:S→E | Initial answer correctly withheld URI and named the fictional label. The gate rejected all fallback documents (max 0.9167); Enhanced invoked `get_backup_run` with the repository as a job and an invented date, then lost the necessary explanation. |
| P127 | Scan with different parameters/state | 5D:A | Same plan result correctly labelled the recorded customer 42017 and different state. The opening answer falsely attributed its Index Scan to customer 42 before acknowledging the mismatch. |
| N004 | Restore and lag targets | 5O:E, 5C:E→A, 6:E, 7:S→A | Repeated verdict/arithmetic contradiction. V5C/V7 produced the correct initial answer but treated user-supplied values as missing source quotes. V6 hit the 1,000-output-token limit while generating structured JSON. V7's fallback also used an irrelevant `reporting` lookup returning not_found. |
| N014 | Foreign-key target and row estimate | 5O:A, 5C:A | Schema correctly identified `atlas_app.customers`, but subsequent `get_table_statistics` calls were rejected. The December 16 foreign-key-target grounding fix addresses this historical rejection type; retest on current code rather than widen validation blindly. |
| N023 | Reporting role and index creation | 5C:S→E | Read-only policy and no-index-creation condition available. The model withheld the separate DDL approval requirement instead of combining the role and inspection clauses. Same reranked chunks as correct Enhanced. |
| N031 | Maintenance backup age | 5D:E→A, 6:E→A | Correct initial result: success, passed integrity, 02:12 completion, eight-minute age and 24-hour threshold. Quote verification rejected user-provided time, derived age or structured fields. Agentic repeated the run lookup without the policy and withheld the verdict. |
| N038 | Peak archive throughput | 5C:E→A, 5D:E→A | Correct absence of a peak-rate measurement triggered unnecessary fallback. The repeated backup lookup gave the same record; final answer omitted why total bytes and duration cannot establish a peak. |
| N049 | Backup notification deadline | 6:E→A, 7:E→A | Correct initial calculation: 18 minutes from assumed detection, three minutes late. No source quote for the question's 02:30 notification time triggered fallback. Agentic answered yes despite computing that the deadline was missed. |
| N058 | Shared-buffer hit rate | 6:A | Same stored plan lacks shared hit/read counters; the answer withheld the rate but omitted which counters were needed. |
| N070 | Backup age and integrity | 5D:E→A | Initial answer correctly used completion at 01:37 and failed integrity. Fallback used snapshot reference 01:01 instead, yielding the wrong age. |
| N071 | Invalid index and speedup evidence | 5C:E→A, 5D:E→A, 6:E→A, 7:E→A | All four initial Enhanced attempts had the actual invalid index record. Ellipsis quotes failed verification. Each Agentic fallback rejected a `list_table_indexes(atlas_app.orders)` call and searched the reference catalog instead, losing the known invalidity. |
| N074 | Query plan and table statistics | 5D:A | An early `explain_query(Q-ATLAS-UNBILLED)` call was rejected. The controller found the catalog SQL and table statistics but did not retry the plan lookup after discovering the query ID. |

## Proposed repairs in priority order

1. **Evidence checklist v3.** Distinguish source facts, explicit question
   premises, and conclusions derived from verified premises. Support multiple
   exact quotes for one requirement and precise references to fields of
   structured tool outputs. Separate genuinely unavailable evidence from
   invalid citation formatting and an appropriately supported abstention.
   Keep actual source membership checks. Do not accept arbitrary fuzzy
   matches or use the evaluation's expected answers in runtime. Target N004,
   N031, N049, N070, N071, P115, P125 and N038.
2. **Preserve evidence across fallback.** Pass the already accepted chunks
   and successful tool results with provenance into Agentic's initial context.
   Pass the first candidate answer and unresolved requirements as well. Use
   these as existing evidence, not as verified final claims; the controller
   may gather additional evidence and revise the answer. Validate new tool
   arguments from the same grounded context. Avoid repeating a completed
   tool lookup when the result already covers the question. Target N031,
   N071, P115, P125 and N038.
3. **Answer completeness and consistency.** In the existing answer request,
   require the final answer to cover each verified requirement and preserve
   relevant conditions, exceptions, named concepts and exact units. Where
   warranted, test a selective independent answer verifier that sees the
   question, candidate answer and actual sources. A repair is appropriate
   for an omission or self-contradiction with adequate evidence; escalation
   is appropriate for a genuinely missing obtainable fact. This avoids
   treating all answer failures as new retrieval problems. Target P04, P67,
   P83, P84, P89, P94, P106, P111, P120, N058 and N127.
4. **Deterministic comparisons and time calculations.** Keep explicit
   question-supplied hypothetical values distinct from frozen observations.
   Derive numeric comparisons and elapsed time with Python from verified
   operands and field identities; ensure the final verdict agrees with the
   comparison. Distinguish completion time from snapshot reference time.
   Target N004, N049 and N070. Consider a compact structured response or a
   separate bounded repair when output is incomplete; N004 hit the configured
   1,000-output-token limit.
5. **Agentic dependency and source-scope checks.** Verify the existing
   foreign-key-target fix on N014. When the controller has a rejected dependent
   call, expose the reason and permit a retry after acquiring the missing
   identifier. Keep the distinction between reference documentation and
   frozen sandbox records in the controller and answer prompts. Target N074,
   N071, P115 and P127. Check retrieval coverage explicitly for P121 rather
   than rewarding an unsupported answer from model prior knowledge.

Before conducting a new 200-question run, evaluate the first two proposed
changes independently on development diagnostics. Use the same model profiles,
sources and rubric; report additional requests, wall time and costs, and
inspect false fallbacks and complete answers. The earlier 200 cases have
been used repeatedly for development analysis, so use fresh questions for
final evaluation. Audit rubric consistency (P21 is a specific example)
without silently changing the saved grades. The review itself did not start
a benchmark. The owner subsequently approved the
[versioned v9 repair implementation](STATUS.md#reviewed-and-evidence-preserving-router-v9--2026-12-18).
