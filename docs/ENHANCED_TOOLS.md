# Tool-enabled Enhanced RAG

**Updated:** 2026-12-11. `enhanced_tools_v8` adds recorded table statistics as
the seventh capability. Backup-bound paths include verified source identity
context. Versions v2–v8 generate directly from assembled sources. The historical
v1 runs below used a sufficiency call. Three additional proposals are optional.

## Approved flow

1. Run `search_documents` exactly once: hybrid/RRF → Qwen → up to five chunks.
2. Apply **0.95 only to document evidence**. If the maximum selected Qwen score
   is at least 0.95, keep all five; otherwise accepted document context is empty.
   Rejected chunks remain in logs. Only accepted chunks enter selection and generation.
   Backup-bound paths attach verified same-snapshot source identity metadata
   to these chunks before tool selection. [Source context](SOURCE_CONTEXT.md)
3. Discover up to three additional enabled tools using hybrid retrieval.
   Exclude completed document search and tools without a bound state before
   ranking and limiting in both SQL queries.
4. One Luna Responses API function-selection request receives the question,
   accepted documents and candidate contracts. It may choose zero to three calls.
5. Python checks each selection against the retrieved candidates and its argument
   contract. It enforces unique call IDs and function/argument pairs, the
   three-call limit, required string arguments, and tool-specific formats and
   enums. Values may be normalized by the model without appearing verbatim in
   the question or the documents.
   The application binds the database state.
6. Execute valid calls in order. The same tool can run with different arguments
   within the three-call limit. Rejected calls are logged.
   Each execution uses a separate transaction or savepoint so a SQL failure
   leaves the remaining calls usable.
7. Assemble accepted documents and successful tool results. An incomplete or
   failed selection still passes the accepted documents to generation. An empty
   source list returns a fixed abstention.
8. Generate directly from the assembled sources, then run citation-label
   validation. The answer prompt asks the model to report insufficient evidence
   when the supplied sources cannot answer the question.

The document gate never disables tools. Tool evidence has no Qwen threshold.
An unavailable/not_found observation or null value is not zero. Sources share
stable `S1`, `S2`, … labels with explicit `document`/`tool` kinds. Tool sources
preserve call IDs, arguments, versions, state/fixture provenance and timestamps.

The additional capabilities are `get_replica_lag`, `inspect_table_schema`,
`list_table_indexes`, `explain_query`, `get_backup_run` and `get_table_statistics`.
Document search is fixed. Three optional cards remain planned. Concurrency and
dependent-call planning are not implemented. Arguments requiring another call's
result cannot be selected in this one-pass workflow. Agentic remains separate.

## Files and versions

| Responsibility | Implementation |
| --- | --- |
| Document path and answer ownership | [enhanced.py](../src/rag_workflow_lab/workflows/enhanced.py) |
| Additional tools and source assembly | [enhanced_tools.py](../src/rag_workflow_lab/workflows/enhanced_tools.py) |
| Selection, argument checks and dispatch | [tool_selection.py](../src/rag_workflow_lab/tool_selection.py) |
| Discovery with completed-tool exclusions | [tool_retrieval.py](../src/rag_workflow_lab/tool_retrieval.py), [store.py](../src/rag_workflow_lab/store.py) |
| Mixed-source labeling and Responses calls | [llm.py](../src/rag_workflow_lab/llm.py) |
| Document gate | [evidence.py](../src/rag_workflow_lab/evidence.py) |
| Prompts | `tool_selection_v5`, `answer_tools_v1` for replica-only, `answer_tools_v2` with a schema state, `answer_tools_v3` with an index state, `answer_tools_v4` with a plan state, `answer_tools_v5` with a backup state, `answer_tools_v6` with a statistics state |

Pass `tool_index_id` and at least one of `replica_state_id`, `schema_state_id`,
`table_index_state_id`, `plan_state_id`, `backup_state_id` or `statistics_state_id`
to `enhanced.answer_question()` using `mode="threshold"`. Catalog v1.5.0 enables
all seven capabilities; older collections retain their original statuses.
With no tool index or state,
`threshold` and `baseline` run document-only. The runner
validates resource IDs before model loads. [Commands](COMMANDS.md#tool-enabled-enhanced-rag).

For a question about the deployed schema, [answer_tools_v2](../src/rag_workflow_lab/prompts/answer_tools_v2.md)
asks the model to lead with the matching tool result and label reference DDL
separately. The answer trace retains the instructions and their hash.
[answer_tools_v3](../src/rag_workflow_lab/prompts/answer_tools_v3.md) extends
that rule to indexes and distinguishes an empty index list from a missing
table entry.
[answer_tools_v4](../src/rag_workflow_lab/prompts/answer_tools_v4.md) adds
authored-plan provenance, nested scan interpretation and planner cost units.
[answer_tools_v5](../src/rag_workflow_lab/prompts/answer_tools_v5.md) adds
backup outcomes, archive checks and the evidence required for recovery claims.
[answer_tools_v6](../src/rag_workflow_lab/prompts/answer_tools_v6.md) adds
table-statistics units, partial/missing records and table-versus-plan estimates.
The [live two-tool check](TABLE_STATISTICS_TOOL.md#live-two-tool-check--2026-12-06)
verified that distinction with all seven capabilities available.

Traces record `document_gate`, backup-enabled `source_context`, `tool_discovery`, `tool_selection`, `tool_arguments`,
actual calls, generation and citations. Native
function definitions/call outputs and separate usage are saved. The native API's
`parallel_tool_calls` flag allows multiple proposals; Python execution is sequential.

## Historical v1 verification — 2026-12-02

**392 offline unit tests and 62 DB integration tests passed**, plus Ruff `F` and
locked CLI help. Four new full-flow DB checks use actual tool SQL/traces in
temporary tables with model stubs: rejected documents with a tool-only answer,
five accepted documents plus tool evidence, null observation/abstention, and
rejection of a second document search. Ten permanent-table fingerprints and
eight protected source/config/report files are unchanged. No actual Nomic/Qwen,
hosted request, permanent trace write or migration ran for this increment.
Audit: `outputs/validation/enhanced-mixed-evidence-20261202/verification.json`.

The 32-question discovery report and old controls remain unchanged. Its T16/T17
misses describe the original all-card condition; completed document search now
belongs to workflow state, not additional-tool slots. Do not relabel that report
as a score for the new integrated workflow.

## First live check — 2026-12-02

Question: `What replay lag is recorded for atlas-replica-01?`
Bound synthetic state: `atlas-lag-v1-b`, expected recorded value **12 seconds**.

- Document search ran once. Maximum Qwen score **0.998286** passed 0.95,
  retaining five documents, labeled S1–S5.
- Tool discovery returned `get_replica_lag`; Luna selected it once with
  `replica_id="atlas-replica-01"`. Actual SQL returned 12.0 seconds and its
  observation timestamp. This tool source was S6.
- Joint sufficiency returned `sufficient`, quoting the actual S6 value/entity.
  Both quotes passed literal attribution checks. The final answer reported
  **12.0 seconds**, its observation time and synthetic provenance, citing S6.
- Three hosted requests: selection, checker, answer. Usage: **6,743 input +
  171 output = 6,914 tokens**. Cost is not inferred from token counts.
- Question execution: **31.81 s**, excluding startup; Qwen scoring **21.94 s**.
  Nomic/Qwen loads were **4.15/21.96 s**, recorded separately.
- Fresh DB read-back matches all prompts, responses, usage, call IDs/results,
  quote/citation checks and parent/order relationships. **One new trace and
  twelve successful spans**; totals **28 traces/61 spans**. Eight non-trace
  tables, prior trace/span rows, protected inputs and runtime code are unchanged.

Run: `enhanced-tools-20261202T200843222560Z`.
Trace: `d5ce58f4-59a1-4491-9133-311843cf8e42`.
Raw report: `outputs/answers/enhanced-tools-20261202T200843222560Z.json`.
Audit and read-only verifier: `outputs/validation/enhanced-tools-live-20261202/`.
No application code, migration or experiment setting changed for this check.
Application test suites were not repeated; the saved run passed the independent
read-back verifier.

This first execution checks mixed evidence, not general answer accuracy.
Its document gate passed. The subsequent check below covers natural document
rejection and tool-only generation; unavailable observations remain model-stub tested.

## Live tool-only check — 2026-12-02

Question: `Return the stored observation_id, observed_at and replay_lag_seconds
for replica_id atlas-replica-01 in the selected frozen state.`
The state/indexes/models/prompts and **0.95 cutoff are unchanged**.

- The normal document path ran once, scoring twenty candidates and returning
  five. Maximum Qwen score **0.665411** failed 0.95; accepted context was empty.
  No context was manually cleared and no retrieval/model call was stubbed.
- Luna's selector received **zero document sources**, selected `get_replica_lag`
  once with the exact replica ID, and actual SQL returned the frozen observation.
- Checker and answer inputs contained **only tool source S1**. Sufficiency
  returned `sufficient`; four literal quotes passed attribution checks.
- The answer correctly reported `atlas-lag-v1-b-01`, `2026-11-29T09:00:00Z`
  and **12.0 seconds**, explicitly referring to the frozen state and citing S1.
- Three hosted requests used **1,852 input + 243 output = 2,095 tokens**.
  Question time **31.25 s**, excluding **3.10/6.28 s** Nomic/Qwen loads;
  reranking **26.04 s**. These are one-run timings.
- Independent DB read-back verifies empty selector documents, tool-only
  checker/answer sources, actual result, exact requests/responses/usage, quote
  and citation validation, call order and span parents. All twelve new spans
  and the new trace succeeded. Totals: **29 traces/73 spans**. Eight non-trace
  tables, all prior trace/span rows and protected inputs/runtime code are unchanged.

Run: `enhanced-tools-20261202T201803089713Z`.
Trace: `c8e46b4d-f05b-4ab7-9573-d6138962cd95`.
Raw report: `outputs/answers/enhanced-tools-20261202T201803089713Z.json`.
Read-only verifier/audit: `outputs/validation/enhanced-tool-only-live-20261202/`.
No application code, setting or migration changed; application suites were not
repeated. This targeted branch check is not an answer-quality benchmark or a
paired comparison with the first, differently worded question.

## Live NULL/no-row checks — 2026-12-02

The owner authorized both follow-ups. The exact field-lookup question from the
available state-b tool-only run was reused. Only the bound observation state
changed; corpus/indexes, models, prompts and 0.95 cutoff stayed unchanged.
Both runs again rejected documents at max Qwen **0.665411** and invoked the
lag tool once. The selector had no document sources; the checker saw only S1.

| State | Actual SQL result | Sufficiency | Workflow outcome | Question time, excluding loads |
| --- | --- | --- | --- | ---: |
| `atlas-lag-v1-d` | `unavailable`; ID/time present, lag NULL | `partial` | Normal abstention; generation skipped | 29.08 s |
| `atlas-lag-v1-e` | `not_found`; all requested fields NULL | `insufficient` | Normal abstention; generation skipped | 30.14 s |

Each checker supplied four valid literal S1 quotes and recorded the missing
facts. Neither run reused state-b's 12 seconds, treated NULL as zero, or invented
a measurement. The user-facing response in both was the fixed abstention:
`The supplied evidence is insufficient to answer this question.` The detailed
reason remains in the assessment/trace; there was no final-answer API call or
citation-validation span.

Each case used two hosted calls (selection/checker), one successful trace and
ten successful spans. Combined usage: **2,449 input + 385 output = 2,834 tokens**
across **four hosted requests**. DB totals: **31 traces/93 spans**. Independent
read-back matches exact requests/responses/usage, actual results, source labels,
quotes, parent/order relationships and skipped generation. Eight non-trace
tables, all prior trace/span rows, protected inputs and runtime code are unchanged.
No application code, setting or migration changed; application suites were not
repeated. This is targeted state coverage, not a general accuracy estimate.

Reports:

- NULL: `outputs/answers/enhanced-tools-20261202T202337899288Z.json`.
- No row: `outputs/answers/enhanced-tools-20261202T202435216278Z.json`.
- Read-only verifier/audit: `outputs/validation/enhanced-unavailable-live-20261202/`.

The [live SC01 schema-inspection check](TABLE_SCHEMA_TOOL.md#live-sc01-check)
documents the v3 tool and answer behavior separately from these paid v1 checks.
