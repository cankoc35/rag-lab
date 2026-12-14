# PostgreSQL tracing

**Updated:** 2026-12-02. Migration `0002` provides the existing `traces` and
`spans` tables. Retrieval-only, Simple and LLM-only tracing have historical live
checks. Enhanced tracing now passes offline, session-local PostgreSQL tests and
a three-question live runner/read-back check. No new migration is required. MLflow
is not used. Document-tool and standalone replica-lag tool tracing are
implemented. Tool-enabled Enhanced passes model-stub/real-SQL checks and live
mixed-evidence/tool-only runs with independent trace read-back. Router instrumentation remains future work.

## Implementation files

- [0002_create_tracing_tables.py](../migrations/versions/0002_create_tracing_tables.py): raw-SQL upgrade/downgrade.
- [tracing.py](../src/rag_workflow_lab/tracing.py): four writers and explicit retrieval/reranking/LLM wrappers.
- [tools/retrieval.py](../src/rag_workflow_lab/tools/retrieval.py): query-only document tool with retrieval/reranking child spans.
- [tools/database.py](../src/rag_workflow_lab/tools/database.py): application-bound replica-lag tool with optional caller-owned tracing.
- [enhanced.py](../src/rag_workflow_lab/workflows/enhanced.py): optionally owns one Enhanced question trace, including evidence decisions.
- [validation.py](../src/rag_workflow_lab/validation.py): shared post-answer citation membership checks, without model calls.
- [check_retrieval.py](../scripts/check_retrieval.py): optional `--trace` integration.
- [simple.py](../src/rag_workflow_lab/workflows/simple.py): owns the question trace through retrieval and one LLM call.
- [run_simple_rag.py](../scripts/run_simple_rag.py): opt-in single/batch answers, per-question traces linked by a shared run ID.
- [Writer tests](../tests/unit/test_tracing.py), [Enhanced tests](../tests/unit/test_enhanced_tracing.py) and [post-migration DB tests](../tests/integration/test_tracing_store.py).

Offline SQL previews are saved locally as
`outputs/validation/tracing-schema-0002/upgrade.sql` and `downgrade.sql`.
The upgrade was applied through Alembic; the downgrade remains an offline preview.

## Enhanced runtime — 2026-12-03

Current Enhanced runs record the document score decision as `document_gate`.
Tool-enabled `enhanced_tools_v2` records discovery, selection, argument checks,
and actual tool calls. Assembled sources appear in the `answer` span's prompt.
Completed answers have an `answer_citations` span. Empty sources skip answer
generation. Earlier v1 traces contain the separate checker spans described below.

## Tool-enabled Enhanced — 2026-12-02

Version `enhanced_tools_v1` uses the existing trace schema:

| Stage | Recorded evidence |
| --- | --- |
| `search_documents` (`tool`) | One document search with hybrid/reranking children |
| `document_gate` | Maximum Qwen score, 0.95 cutoff and accepted document context; rejection does not finish the workflow |
| `tool_discovery` | Query hash/token count, full component rankings, candidates and completed-tool exclusions |
| `tool_selection` | Exact native function schemas/settings saved before the request; raw output/call IDs/arguments and separate usage |
| `tool_arguments` | Whole-batch validation before any dispatch |
| Actual tool call | Call ID/version/arguments, application-bound state/fixture provenance and exact result |
| `combined_evidence_check` | Joint document/tool assessment, owning its checker LLM child |
| Answer and `answer_citations` | Raw generation/usage and citation membership over both source kinds |

The root records the workflow version and bound resource IDs. A sufficient path
can make three hosted requests: selector, joint checker, answer. Rejected documents
can still lead to all three through tool evidence. Empty combined evidence skips
checker/generation. API `parallel_tool_calls` allows multiple proposals; Python
execution remains sequential in v1. Preserve source labels by selection order.

Four new full-flow DB checks use model stubs and real SQL/traces in temporary
tables; all 62 DB tests pass. No public trace rows, migration or paid requests
were created for this increment. [Guide](ENHANCED_TOOLS.md).

The subsequent owner-authorized live run
`enhanced-tools-20261202T200843222560Z` adds one successful trace and twelve
successful spans. Exactly one document search and one actual lag call occurred;
selection/checker/answer used three hosted requests. Fresh read-back matches
their exact prompts/responses/usage, native call IDs/arguments/results and stage
order/parent links. The answer cites tool source S6 for 12 seconds. Eight other
tables and all old trace/span rows are unchanged; totals are 28 traces/61 spans.
Audit: `outputs/validation/enhanced-tools-live-20261202/verification.json`.

The subsequent `enhanced-tools-20261202T201803089713Z` verifies natural gate
rejection (max Qwen 0.665411, cutoff unchanged). Selector inputs contain zero
documents; checker/answer inputs contain only actual tool source S1. All requests,
responses, usage, literal quotes, call order/results and citation checks match
fresh DB read-back. One additional trace/twelve successful spans; totals **29/73**.
Older rows and eight non-trace tables are unchanged.
Audit: `outputs/validation/enhanced-tool-only-live-20261202/verification.json`.

NULL/no-row follow-ups `enhanced-tools-20261202T202337899288Z` and
`enhanced-tools-20261202T202435216278Z` each have one successful trace and ten
successful spans. Both include one document search, one lag call and two LLM
calls (selection/checker). Partial/insufficient assessments are normal abstentions;
there is no `answer` or `answer_citations` span. Exact requests/responses/usage,
actual results, literal quotes, order and parent links match independent read-back.
The fixed insufficient-evidence answer is persisted on each successful root.
Totals **31 traces/93 spans**; prior rows and eight non-trace tables are unchanged.
Audit: `outputs/validation/enhanced-unavailable-live-20261202/verification.json`.

## Tables

Replica-lag calls use the same trace schema. Passing `writer`/`trace_id` to
`make_get_replica_lag()` records `tool:get_replica_lag` with tool version,
replica argument, selected state/fixture provenance and exact result. NULL or
absent observations finish normally; SQL failures record sanitized errors and
propagate. No model usage/cost is assigned. This wrapper is tested using
session-local tables and is now invoked by the tool-enabled Enhanced path.

| Table | Columns |
| --- | --- |
| `traces` | `trace_id UUID` primary key; optional `run_id`/`question_id`; `workflow`, `question`; `started_at`/`finished_at`; `status`; optional `final_answer`; `configuration JSONB`; optional `error JSONB` |
| `spans` | `span_id UUID` primary key; `trace_id`; optional `parent_span_id`; `kind`, `name`; `started_at`/`finished_at`; `status`; `inputs JSONB`; optional `outputs`, `usage`, `cost`, `error` JSONB |

Every question attempt has a new UUID. Dataset `question_id` stays stable across
attempts; the checker's `run_id` identifies the batch containing six traces.
An index on `(run_id, started_at)` supports batch inspection. Spans reference
their trace; a composite parent foreign key requires the parent to belong to
the same trace. A span cannot parent itself.

Status is `running`, `ok` or `error`. Running records have no finish timestamp;
completed records have one. Times use `clock_timestamp()`. Duration can be
calculated from finish minus start. No extension or existing corpus-table
change is required. Downgrade drops spans, then traces; it does not drop corpus
tables or pgvector.

## Writer and retrieval behavior

`start_trace()`, `finish_trace()`, `start_span()` and `finish_span()` use an
existing connection and parameterized raw SQL. They do not connect or commit.
Finish operations only update `running` records; repeated completion or a
missing ID raises `ValueError`. Unknown outputs/usage/cost/errors stay SQL NULL,
not zero or JSON null. JSON serialization rejects nonfinite numbers.

`retrieve_with_trace(reader, writer, embedder, index_id, question, ...)` returns
`(matches, trace_id)`. It requires a separate autocommit writer so a retrieval
rollback does not erase observations. It records one complete `dense_retrieval`
trace and one retrieval span, preserving the existing search results. Inputs
include raw question, index, requested limit and exact prefixed-query hash.
Configuration includes safe embedding/retrieval settings and caller-supplied
dataset/index/code provenance. Outputs contain ordered chunk/source/snapshot
IDs, URLs/titles, token counts and cosine distances. Whole documents, connection
objects and credentials are not serialized.

Retrieval exceptions finish both records as `error` and are re-raised. Stored
error details contain exception type and a fixed safe message, not raw driver
messages. Logging failures abort the diagnostic call; they are not silently
ignored. A writer failure can leave a partial `running` record for inspection.
There is no automatic logging retry or background queue.

Standalone calls complete a retrieval-only trace. Supplying `trace_id` leaves
that existing trace open for its workflow owner, including on retrieval errors.
Simple starts its own `simple` trace and records retrieval followed by one LLM
span. The latter's inputs contain exact instructions/input, source-label map,
generator settings and request policy. Outputs retain response/model IDs,
completion status, text and incomplete reason; usage keeps the provider's full
payload. A partial/empty reply marks the span and root `error` while preserving
returned text/usage. Provider exceptions use sanitized messages without retries.
Completed, nonempty Simple replies now also get an `answer_citations` span;
unknown source labels fail that span/root without changing the LLM span's status.

The current context sends all five retrieved chunks, whole and untruncated;
no separate context span or final numeric token budget is introduced. Source
labels S1–S5 are runtime citations, distinct from gold E1/E2 annotations.
Gold stays outside the workflow/model input. Unknown cost stays SQL NULL;
the P04 validation report records a separate token-price estimate with its
basis. Cache-write/read counts are subsets of input, not extra tokens to add
to totals. No tool spans are claimed.

## Checker modes

`--method dense` remains the default and supports `--trace`. The newer
`--method full-text` and `--method hybrid` diagnostics are read-only/untraced; combining either with
`--trace` is rejected before service access. Instrumentation for the eventual
Enhanced workflow has its own tracing path described below; these diagnostic
CLI restrictions are unchanged.

The existing command without `--trace` still uses read-only SQL and writes only
its JSON report. No trace connection or DB records are created. JSON has
`read_only: true`, `retrieval_read_only: true`, `tracing_enabled: false`.

With `0002` applied, append `--trace` to the locked
checker command in [the retrieval guide](COMMANDS.md#retrieval-without-answer-generation).
The checker opens a second autocommit connection and links each question record's `trace_id` to
the same batch `run_id` in JSON and PostgreSQL. Retrieval stays read-only;
the overall report has `read_only: false`, `retrieval_read_only: true` and
`tracing_enabled: true`. Cutoff coverage/gold comparisons remain outside tracing.

## Enhanced workflow — 2026-11-26

`enhanced.answer_question(..., mode=..., writer=..., reranker_settings=...,
run_id=..., question_id=..., configuration=...)` owns one `enhanced` trace.
The writer must be separate from retrieval and use autocommit. Omitting it
preserves the existing untraced Python API. Tracing requires the caller-loaded
scorer's `model_id`, `revision`, `device`, `dtype`, `max_tokens` and `instruction`;
identity is not inferred from an opaque callback. The caller supplies safe
dataset/code provenance through `configuration`. Model loading stays outside
the workflow, so these span durations exclude model startup.

| Span name | Kind | Recorded operation |
| --- | --- | --- |
| `search_documents` | `tool` | Query-only arguments, bound index, tool version and exact returned top-five chunks; parent of hybrid retrieval and reranking |
| `hybrid_retrieval` | `retrieval` | Question/index, embedding-input hash, RRF settings and ordered fused top-20 candidates with full text, headings and component scores/ranks |
| `rerank` | `reranking` | Exact candidate passages/settings, complete ranking/scores and selected top-five IDs; uses the same scoring function as untraced retrieval |
| `evidence_check` | `validation` | Mode/threshold, selected IDs, gate/checker decision, raw assessment and verified quotes; owns the optional checker child |
| `sufficiency_check` | `llm` | Child of `evidence_check`; exact checker instructions/JSON input/schema/settings, raw response and provider usage |
| `answer` | `llm` | Exact `answer_v1` instructions/JSON input with S1–S5, settings, raw response and provider usage |
| `answer_citations` | `validation` | Raw completed answer, available source labels, validator version, cited/unknown labels and membership result; no model call |

With the 29 November document adapter, a combined gate rejection creates four
spans and makes no hosted call. Checker rejection creates five spans and one
hosted call. Acceptance followed by a completed, nonempty answer creates seven
spans and two hosted calls, including the tool and post-answer citation check.
Incomplete answers skip that check. Empty context
also skips the checker/answer. Independent controls keep their prior behavior.
No LLM span is created for a skipped call. Normal evidence rejection completes
the root as `ok` with the fixed abstention; this measures execution, not quality.

Malformed checker output marks `evidence_check` and the root `error`; a completed
provider response may still have an `ok` LLM child. Incomplete model output or a
provider exception marks the active LLM span and root `error`. Error messages
are sanitized; no retries are added. Each LLM input span is persisted before
the paid request. Logging failures abort rather than returning success and may
leave a partial `running` record if the writer becomes unavailable.

Usage belongs to the two LLM spans separately. Validation outputs preserve the
assessment/response for inspection, but have no additional usage charge. Unknown
usage/cost remain SQL NULL. Span timestamps provide separate retrieval, reranking,
checker and answer durations. The parent tool includes retrieval/reranking and
parent validation includes its LLM child; do not add parent and child durations.
Root configuration records `search_documents_v1`, its definition and
`selection="fixed_python"`; the schema is not an LLM-presented catalog yet.

Verification: **290 offline unit tests** and **7 tracing DB tests** passed.
The new DB case covers acceptance, checker rejection, invalid checker JSON,
incomplete answers and gate rejection using session-local table clones and
stubbed retrieval/model calls. No public trace rows, corpus changes, migration,
Qwen inference or hosted requests were needed for those tests.

The subsequent [live runner](../scripts/run_enhanced_rag.py) always enables
tracing and completed P07/P30/P19 in one batch: five/four/three spans and
two/one/zero hosted calls respectively. A fresh DB read-back matches exact
requests, raw responses, usage, source quotes and parent links. All twelve spans
and three traces are `ok`; two traces represent normal abstention. This historical
26 November run predates `answer_citations` and `search_documents`; its rows/reports remain unchanged. Corpus
fingerprints are unchanged. Public totals are 27 traces/49 spans as of this
26 November check. Raw run `enhanced-20261126T205344979041Z` is under
`outputs/answers/`; audit and verification source are
`outputs/validation/enhanced-live-20261126.json` and
`outputs/validation/verify-enhanced-live-20261126.py`. Full answer accuracy and
semantic grounding remain separate work. [Commands](COMMANDS.md#enhanced-rag).

## Citation-label validation — 2026-11-28

`citation_labels_v1` checks `[S1]`, adjacent labels and comma/semicolon groups
such as `[S1, S2]` against the supplied source labels, with exact case/spelling.
It allows no-citation text and ignores other reference formats. It does not
check factual support, coverage or entailment. LLM-only has no source-validation
step. Simple/Enhanced apply it only after completed, nonempty model answers;
fixed Enhanced gate/checker abstentions and incomplete responses return
`citation_validation=null` and add no citation span.

The `answer_citations` span holds the raw answer and available labels in inputs,
and version/validity/cited/unknown labels in outputs. Unknown labels mark this
span/root `error` with `CitationValidationError`; the already completed LLM span
remains `ok`. The raw text, provider status and usage are retained. No relabeling
or retry is attempted. Validation usage/cost stay NULL. Logging failures abort.
Untraced Enhanced calls return the same check without writing spans.

**317 offline unit tests and 7 tracing DB tests passed**. The temporary-table
cases distinguish provider completion from invalid citations in both workflows.
Fourteen saved generated RAG answers also pass an offline replay; two fixed
abstentions are skipped. Audit: `outputs/validation/citation-replay-20261128.json`.
No new hosted request, local model inference, migration or public trace write ran.

## Historical verification

- During preparation, 114 offline unit tests passed, including lifecycle, safe payloads, NULL usage,
  writer separation, logging failure and checker trace-link checks.
- Both directions rendered with Alembic `--sql` using a synthetic password and
  parsed with pglast 8.7. This checks SQL syntax, not live constraint execution.
- The preparation check without tracing preserved prior ranks and all corpus
  fingerprints/counts at `(4, 49, 1, 49)`.
- On the owner's instruction, `alembic upgrade 0002` applied the reviewed DDL.
  Four tracing DB tests then passed using session-local table clones, checking
  round trips, parent isolation, immutable completion and retrieval rollback.
- One real cached-Nomic query, P04, ran through `retrieve_with_trace()` at
  `limit=5`. A fresh read-only connection confirmed one `ok` trace and one `ok`
  span, exact input/output payloads and matching ranks/distances. Annotated
  P04-E1/E2 chunks are ranked 1/2. Usage, cost and final answer remain SQL NULL
  because this was retrieval only. The corpus/index fingerprints are unchanged.
- On 2026-11-17, Simple P04 added one `ok` trace with `ok` retrieval/LLM spans.
  A fresh read-only check confirmed full prompt/chunk text, valid S1/S2 mapping,
  answer/usage and unchanged corpus/older records. Public totals: two traces,
  three spans. Both mandatory requirements and optional guidance passed
  post-run editorial review. This is not a benchmark or prior-knowledge control.
  Trace: `0a5c1437-8383-4702-b9a7-e676a24ddbee`; report and validation use
  `simple-P04-20261117T172725743636Z.json` under `outputs/answers/` and
  `outputs/validation/` respectively.
- 135 offline unit tests and 20 local DB integration tests passed, including
  completed/incomplete Simple trace round trips in temporary tables.
- The owner then ran the full P01–P06 Simple answer batch:
  `simple-20261117T183619008413Z`. A fresh read-only check verified six new
  completed traces and 12 spans, exact inputs/full chunk text, response IDs,
  answers and usage. Public totals are eight traces/15 spans, with unchanged
  corpus and older records. Validation and a separate `-review.json` record
  are under `outputs/validation/`; raw answers are under `outputs/answers/`.
  Editorial review found P03/P05 partial; a trace's `ok` status indicates
  successful execution, not semantic correctness.
- The separate full-ranking six-question `check_retrieval.py --trace` batch
  has not run. LLM-only uses one `llm_only` trace and one LLM span
  per question; `inputs.prompt` is the raw question and `inputs.sources` is
  empty. The DB connection is solely a trace writer. Completed/incomplete
  round trips passed in temporary tables. The later live P01–P06 control added
  six traces/six LLM spans, independently verified against raw inputs,
  prompt/settings, answers and usage. Public totals then reached 14 traces/21
  spans; older rows and corpus/index fingerprints were unchanged. Cost remains
  NULL. See the [paired comparison](LLM_ONLY_COMPARISON.md).
  Tool spans remain future work. See [STATUS](STATUS.md).

Application/test record: `outputs/validation/tracing-schema-0002/applied-2026-11-16.json`.
Trace ID: `db808e0d-76ed-4148-9996-2a8988cc4ce7`.
Earlier preparation evidence remains in `prepared-2026-11-16.json` in that directory.
JSON experiment records remain available independently of any UI, and all
trace records stay outside corpus ingestion and sandbox-tool access.
