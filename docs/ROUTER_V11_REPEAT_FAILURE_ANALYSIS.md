# Router V11 repeated failure analysis

**Date:** 2026-12-19. This review compares the two 200-question joint-answer
V11 runs, `evaluation-20261219T134226545463Z` and
`evaluation-20261219T175510230066Z`. Accuracy is 178/200 and 177/200,
respectively. The scoring requirements and grades remain unchanged.

The union of the failed question IDs contains 27 questions. All 54
question attempts were verified against their PostgreSQL traces. The review
examined the original questions, reference requirements, initial retrieved
chunks, model requirement assessments, final routes, tool results and
answers. The initial retrieval and routing model inputs match across runs.
See the [repeat results](ROUTER_V11_REPEAT_RESULTS.md) for provenance limits.

## Findings

| Primary failure in both runs | Count | IDs |
| --- | ---: | --- |
| Required detail omitted from otherwise sufficient retrieved evidence | 10 | P03, P21, P23, P53, P84, P105, P109, P111, P114, P122 |
| Required document detail outside the selected five chunks | 4 | P47, P58, P77, N045 |
| Recorded-state requirement classified as document evidence | 1 | N030 |
| Correct abstention with an incomplete explanation | 2 | N040, N058 |
| Incorrect time calculation or timestamp selection | 1 | N070 |
| Total | 18 | |

Fifteen of the persistent failures finish through Simple; three finish
through Agentic. In the repeat, 20 of the 23 incorrect answers are marked
`answered` and three are marked `insufficient_evidence`. The latter
three withhold unavailable values correctly, but their explanations omit
a required distinction. A fallback that uses the status alone cannot
detect the twenty answered failures.

The earlier standalone Agentic run answers nine of the 18 persistent
failures correctly. Enhanced answers five and Simple answers two.
Nine fail across all four observed policies (both V11 runs and the earlier
fixed-workflow comparison). Among all 23 repeat failures, Always Agentic
answers fourteen correctly; Router answers ten questions that Always
Agentic misses. Selecting between saved outputs with hindsight would give
191/200, but there is no demonstrated runtime policy for this selection.

## Persistent failures

The source labels below are the original per-attempt labels. They refer to
the same five initial chunks in both runs.

| ID | What failed | Trace evidence | Proposed repair |
| --- | --- | --- | --- |
| P03 | Planner-time recognition and the distinction between eligibility and actual planner choice are omitted. | S2 states planning-time recognition; S4/S5 explain planner choice. | Preserve conditions and qualifications in the same-call answer fragments. |
| P21 | The answer names Hash and equality but drops the exact `=` operator. | S2 and both Router findings contain it. | Render the supported finding directly. |
| P23 | The answer names ACCESS EXCLUSIVE but omits the restriction on concurrent table use. | S3 contains the consequence; neither finding preserves it. | Include operational consequences of named restrictions. |
| P47 | The answer omits the reporting replica identity required by the inventory reference. | The inventory chunk is RRF rank 1 but reranked rank 6. | Treat entity identity as a requirement and recover the complementary chunk. |
| P53 | The answer explains parent ANALYZE but omits that child partitions are processed by autovacuum. | S3/S4 contain the distinction. | Preserve both sides of the comparison. |
| P58 | The answer omits the exact foreign-key relationship and referential-integrity consequence. | S1 includes the DDL. The chunk stating the default NO ACTION rule is RRF rank 13, outside the ten-candidate scoring pool. | Preserve schema identifiers and retrieve the missing general rule. |
| P77 | The answer compares 6 seconds with 5 but omits the distinct WAL processing milestones. | The monitoring chunk is RRF rank 12; S1 defines the local threshold but not the requested technical distinction. | Treat the technical explanation as a separate document requirement. |
| P84 | The answer explains first-column selectivity but omits supported searches over any subset of GiST columns. | S1 contains both statements. | Preserve the supported rule and its limitation together. |
| P105 | The answer excludes cross-state observations but omits the current-deployment boundary. | S1 distinguishes reference state from current deployment; S3 supplies observation identity. | Retain evidence-state qualifiers. |
| P109 | Schedule, isolated target and overwrite policy are correct; archive verification and restore approval responsibilities are omitted. | S1 specifies those responsibilities. | Review question/rubric alignment and retain directly relevant procedural conditions. |
| P111 | The policy intent is answered but the need to verify the actual setting is omitted. | S1 specifies both intended and actual-setting requirements. | Preserve policy versus observation boundaries. |
| P114 | The answer rejects overwrite authority and names the approver but omits the backup operator's archive verification/supply scope. | S2 defines the operator's permitted role. | Preserve permitted and prohibited responsibilities together. |
| P122 | The answer compares isolation guarantees but omits the local Repeatable Read reporting-export profile; the repeat improves retry details. | S1 contains both local transaction profiles. | Include both sides of a relevant profile comparison; review the rubric scope. |
| N030 | The answer uses the declared index predicate for the actual recorded index. | S2 declares `billed IS NOT TRUE`; neither run calls `list_table_indexes`, which returns `billed = false` for the frozen index. | Separate requested recorded state from document definitions before dispatch. |
| N040 | The answer correctly withholds actual transaction isolation but omits the distinction with intended transaction policy. | Both runs call `explain_query`; the actual setting is absent, and the dedicated Atlas transaction-profile chunk is also absent. | State missing field and policy-versus-observation boundary; search for complementary policy if needed. |
| N045 | The answer rejects cascade but does not identify NO ACTION as the default. | S1 establishes the declared foreign key; S4 discusses possible delete actions, while the explicit default rule is reranked rank 9. | Recover the exact default rule. |
| N058 | The answer correctly withholds the hit rate but omits the necessary shared-read counter. | `explain_query` returns no shared-hit or shared-read counters. | Explain which inputs are missing for the requested measurement. |
| N070 | Both answers correctly reject the prerequisite for age and integrity, but the first miscalculates age and the repeat selects the snapshot timestamp. | `get_backup_run` returns completion 2026-11-30 01:37 UTC, snapshot reference 01:01 UTC and failed integrity. At 2026-12-06 02:00 UTC, completion age is six days and 23 minutes. | Bind the computation to the timestamp required by the specific policy, then verify arithmetic. |

The [earlier failure-localization report](ROUTER_V11_200_FAILURE_ANALYSIS.md)
contains the saved retrieval probes for P47, P58, P77 and N045. Expanding
the rerank pool from ten to twenty with the same five-chunk output did
not recover any of the four missing chunks in the final context.
Reviewer-formulated focused searches recovered all four in the top five.
The runtime Router must discover those gaps itself.

## Nine questions whose scores changed

| ID | First → repeat | Observed change |
| --- | --- | --- |
| P09 | 0 → 1 | The repeat answer includes the exact ATLAS-REPORTING-LAG identifier. |
| P82 | 0 → 1 | The repeat finding and answer include the extra filter cost. |
| P89 | 0 → 1 | The repeat finding and answer specify the composite index on category and data. |
| N071 | 0 → 1 | Agentic switches from document search to `list_table_indexes` and reports the actual invalid flag. |
| P05 | 1 → 0 | Both Routers recognize the missing document rule and select Agentic. The first Agentic searches the multicolumn B-tree documentation and calls the recorded-plan tool. The repeat calls only the recorded-plan tool for a different predicate, leaving the general B-tree rule incomplete. |
| P94 | 1 → 0 | The repeat answer drops the ignored-row consequence for a committed deletion, present in S1. |
| P102 | 1 → 0 | The answer drops the inclusion of index and auxiliary storage in total footprint, present in S1. |
| N049 | 1 → 0 | The first answer triggers Agentic and obtains the recorded 02:12 completion. The repeat uses the documented 02:00 target as if it were actual completion and does not transfer to Agentic. |
| N079 | 1 → 0 | Both Agentic runs retrieve the same table-wide estimate and correctly withhold the exact NULL count. The repeat omits the schema nullability distinction, available in its initial evidence. |

N049 exposes a dependency-classification problem. The question supplies
the notification time and the relation between detection and completion,
but it does not supply the completion timestamp. The first Router
incorrectly marks the relation as a supported question premise, then its
answer reports the missing timestamp. Agentic repairs that answer.
The repeat marks the same timestamp as document-supported and substitutes
the policy deadline. The requested timestamp must be a separate
`sandbox_record` requirement. The actual interval is 18 minutes,
three minutes beyond the notification target.

## Proposed implementation sequence

### 1. Improve requirement-linked answer generation

Start with the joint V11 response. Replace the independently composed
Simple answer with concise user-facing answer fragments associated with
the model's question-derived requirements and their citations. Render
those fragments in Python without a semantic heuristic or another
mandatory model request. Ask the model to retain exact identifiers,
operators, contrasting conditions, consequences and evidence boundaries
when they belong to the question. This addresses evidence lost between
the finding and answer, and may reduce incomplete findings.

For instance, P21's existing finding already identifies Hash and the
`=` operator. A fragment produced from that finding can retain both.
P53 also shows why improved extraction is necessary: the missing child
processing detail never enters the finding. An output-assembly change
alone cannot recover an omitted or misclassified requirement.

Keep technical checks for valid labels, valid structured data and
completed output. Do not make a rule based on literal resemblance
between expected and produced answers.

### 2. Separate evidence scope and dependencies before claiming coverage

In the existing Router request, distinguish explicitly supplied premises,
document definitions and recorded observations. Require atomic findings if
a comparison or calculation combines multiple evidence sources. A relation
between facts does not provide each operand's value. Include source kind
and stable source identity with the chunks so the model can distinguish
reference evidence from tool evidence.

For N030, the catalog predicate and frozen index predicate are different
requirements. For N049, the policy deadline and actual completion are
different evidence. The existing Python rule in
`workflows/router.py::validate_requirements` already forces a classified
`sandbox_record` requirement to remain unsupported, leading to Agentic.
Improve the structured classification first. This guard cannot detect a
request that the model still misclassifies.

### 3. Make evidence recovery specific to the unresolved requirement

Use the current gap and focused query fields. When Agentic receives a
document gap, let it search for the missing mechanism or exact rule.
When it receives a recorded-state gap, it should consider the relevant
sandbox tool. It must reassess the unresolved requirements after a tool
call; a result for another predicate or state cannot close that gap.
P05 demonstrates this difference in otherwise identical routing inputs.

Keep document retrieval available as an Agentic tool and retain all seven
current tools. Optionally compare the existing ranks 6–10 for document
gaps against the focused search path. Measure context-token and latency
cost before expanding all initial contexts. The current wider-candidate
probe does not support an unconditional pool increase.

### 4. Improve Agentic final explanations and calculations

Use the existing model calls for an explicit missing-field explanation
and reconsider any unresolved requirement before finishing. Keep useful
partial facts. A tool that establishes the absence of a field supports
an abstention and must not be forced to yield an unavailable value.

For time comparisons, first identify the policy and its required
timestamp field; then use a small deterministic calculation capability
if the model still makes mistakes. The first N070 result demonstrates
arithmetic error with correct operands, while the repeat demonstrates
wrong operand selection. A calculator alone cannot fix the latter.
Treat a new calculator tool as a separate experiment after validating
the field selection.

### 5. Review the rubric separately

Several current zero scores are materially correct answers to the
literal question with extra rubric requirements omitted. P109, for
example, explicitly asks for schedule, target and overwrite permission,
which both runs answer. P21 asks for an equality-only index and whether
it handles a range, which both answers cover, but its rubric also
requires the literal equality operator. P122 explicitly asks about order
creation; its rubric additionally requires the reporting-export profile.

These examples warrant a question/rubric alignment audit, independent
of workflow changes. Keep the current full-correctness numbers and
untouched original references. Consider a separate claim-coverage or
literal-question correctness measure, defined before use and applied
consistently to every policy, and use aligned unseen questions for final
confirmation. Do not tune runtime prompts to hidden expected facts or
modify grades just for Router.

## Next development test

Use the 18 persistent failures, the five regressions, the four recoveries
and a small set of previously successful controls. Start with the
same-call requirement-linked answer and evidence-scope changes as
separately measurable increments. Compare each against saved V11 using
the unchanged rubric, route counts, calls, API cost, median and p95
latency. Inspect whether failure localization changes, not just the total
score. Use new paraphrases and unseen cases for subsequent confirmation.

The 18 failures are a development diagnostic. Recovering any specific
number of them is a hypothesis, not an observed improvement. No runtime
changes, hosted calls, score changes or new model tests were made during
this audit. The read-only trace audit is saved locally at
`outputs/evaluation/evaluation-20261219T175510230066Z/repeat_failure_trace_audit.json`.
