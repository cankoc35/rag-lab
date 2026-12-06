# Proposed shared tool catalog

**Updated:** 2026-12-06. The current scope is seven tools; reaching ten is
optional. [Catalog v1.5.0](../data/tools/catalog_v1_5.json) enables document
search, replica lag, schema inspection, index listing, recorded plans and backup
runs and [table statistics](TABLE_STATISTICS_TOOL.md). Three optional cards
remain planned and cannot appear in enabled-only runtime discovery.
All ten have [versioned cards](#versioned-catalogs). Dated sections below retain
their earlier implementation boundaries. The final catalog is not frozen.
One-pass model-selected calling is implemented for Enhanced; Agentic registration
and observation-driven replanning are not implemented.

## Purpose and shared access

Enhanced and Agentic should use the same tool implementations, permissions,
data snapshots and result contracts. Enhanced follows predefined conditional
Python paths; Agentic chooses calls from observations within explicit bounds.
Enhanced should invoke only relevant branches, rather than every available
tool. Neither workflow may route using question IDs, gold labels or answers.
The current one-pass calling rules are below; final study budgets remain open.

Each counted tool must return distinct useful evidence for concrete questions.
Hybrid retrieval and reranking remain internal stages of `search_documents`;
they are not extra tools. The proposed schema and index tools have different
outputs: columns/types/constraints versus index methods/keys/predicates.

## Ten candidates, built in stages

The first six are the proposed initial set; the last four extend diagnostics.
Every database capability is read-only and restricted to the selected sandbox
scope. Synthetic fixtures record their version and any relevant observation
time. The first six and table statistics are available in Enhanced. Query
metrics, lock snapshots and maintenance history remain optional proposals.

| Stage | Candidate | Evidence returned | Example question |
| --- | --- | --- | --- |
| Initial | `search_documents` | Whole document chunks with source IDs and retrieval/reranking metadata | What is the reporting-lag policy? |
| Initial | `get_replica_lag` | Selected replica observation, unit, time and missing-data status | Does the recorded lag meet that policy? |
| Initial | `inspect_table_schema` | Columns, types, nullability and constraints from the selected catalog | Is the deployed `billed` column nullable? |
| Initial | `list_table_indexes` | Index methods, key order, predicates and relevant state | Is a suitable multicolumn or partial index present? |
| Initial | `explain_query` | A plan for an allowlisted query ID, without `EXPLAIN ANALYZE` | Which scan and filter does this plan contain? |
| Initial | `get_backup_run` | A specific backup run's recorded outcome and timestamps | Did the requested backup run finish successfully? |
| Extension | `get_table_statistics` | Snapshot-bound row estimates/sizes, labeled with their measurement meaning | Is this table small enough for a sequential scan to be plausible? |
| Extension | `get_query_metrics` | Recorded execution durations and call counts for an allowed query ID | Do observations establish actual latency, beyond planner costs? |
| Extension | `get_lock_snapshot` | Recorded waiting/blocking sessions and affected resources | Is there evidence of a blocking lock? |
| Extension | `get_maintenance_history` | Recorded vacuum/analyze events, times and outcomes | Is there evidence that statistics were refreshed? |

Tool combinations should support diagnosis, not guarantee a cause. For example,
an index/plan question can lead to table-statistics or maintenance inspection
only when the preceding evidence warrants it. Missing records must remain
unknown. A replica-policy question normally needs documents plus one lag
observation even when all ten tools are available.

## Versioned catalogs

[catalog_v1.json](../data/tools/catalog_v1.json) (version 1.0.0, `tool_card_v1`)
has one card per candidate above. Fields: `name`, `version`, `stage`
(`initial`/`extension`), `status` (`enabled`/`planned`), `card` (`purpose`,
`use_when`, `examples`), a strict `input_schema` and `output_fields`. An
enabled card must equal its implementation's `TOOL_VERSION` and
`TOOL_DEFINITION["parameters"]`. Planned schemas and outputs are drafts until
each tool, fixture and contract is implemented. Changing a card requires a
new catalog version. [Catalog v1.1.0](../data/tools/catalog_v1_1.json) enables
`inspect_table_schema` in a separate tool index. All ten card texts and stored
vectors match v1.0.0, which remains pinned by the original diagnostic.

[`card_text()`](../src/rag_workflow_lab/tools/catalog.py) produces the text to
embed: name, purpose, use conditions, argument descriptions and examples. Status,
version, schemas and outputs stay out of retrieval text. Cards contain no
observation values, credentials or evaluation answers. Runtime candidates are
limited to enabled tools. A diagnostic may search all ten cards to measure
discrimination before the remaining tools are built.

[Tool-retrieval references v1](../data/evaluation/dev/tool_retrieval_questions_v1.json)
pin the catalog SHA-256. Dataset v1.1.0 holds 32 questions: document-only, single-tool,
document-plus-tool, multi-tool (including one dependent case), missing-input
and out-of-scope. Each question lists required tools (at most three), optional
tools, missing arguments and a rationale. There are no reference answers.
Question text must not copy card examples.
T32 was appended on 2026-12-01 to check deployed column-type lookup with
`inspect_table_schema`; the original T01–T31 records and catalog are unchanged.

## Implemented document contract — search_documents_v1

[Implementation](../src/rag_workflow_lab/tools/retrieval.py):
`make_search_documents(connection, embedder, index_id, score_passage, ...)`
returns `search_documents(query)`. `TOOL_DEFINITION` describes the query-only
function; the application binds resources and selects the index before use.
The schema rejects extra properties; the callable rejects extra arguments and
empty/non-string queries. Model loading, resource lifetime and trace ownership
stay with the caller.

- **Search:** unchanged dense 20 + English OR full-text 20 → equal RRF (`k=60`)
  → fused top 20 → caller-loaded Qwen scorer → top five. Fewer results, including
  an empty list, are valid. The raw query and whole chunk text are preserved.
- **Output:** JSON-serializable list of chunks: `chunk_id`, `snapshot_id`,
  `source_id`, `title`, `url`, `text`, `token_count`, `metadata.heading_path`,
  `distance`, `text_score`, `dense_rank`, `full_text_rank`, `rrf_score`,
  `rrf_rank` and `reranker_score`. Absent component scores/ranks remain null.
  Other metadata/gold fields are excluded; original matches are not mutated.
- **Boundary:** no threshold, sufficiency check or answer call inside this tool.
  Enhanced applies the existing policies afterward, retaining all five on a
  passing gate. Simple stays on its existing dense baseline.
- **Tracing:** optional separate autocommit writer and caller-owned trace.
  `tool:search_documents` records query/index/version and exact returned chunks;
  hybrid/rerank spans are its children. Operational failures propagate without
  retries; tool errors are sanitized and logging failures abort the call.
- **Selection:** Enhanced calls it once using Python. The definition is recorded
  for provenance; it is not sent as an available tool to Luna yet. Future
  Agentic code can bind the same callable to the same data/model scope.

## Implemented replica-lag tool — get_replica_lag_v1

[REPLICA_LAG_TOOL.md](REPLICA_LAG_TOOL.md) defines `replica_id` input,
application-bound state and explicit measurement/status output. A versioned
fixture contains five states/four records; five separate dev cases pin sources
and expected results. Migration `0003`, the immutable importer, raw-SQL lookup,
callable and optional tracing pass offline and temporary-table DB tests.
Permanent migration/import are complete, with all five read-only tool results
matching references. Workflow evidence integration now passes model-stub/real-SQL
tests and one real Luna/replica-lag check with independent trace read-back.

## Catalog size, calls and decision rounds

Available tools, executed calls and sequential model decisions are different
measurements. Extra tool descriptions can increase model input and selection
ambiguity without requiring extra calls. Repeated decisions, accumulated tool
outputs, repeated retrieval/reranking and dependency chains can increase cost
and latency even with a small catalog. Parallel independent calls have a
different timing profile from dependent calls. These are design considerations,
not measured effects in this project.

BFCL separately evaluates selection among functions, parallel invocations,
multi-step interactions and irrelevant-tool cases; these are useful task-design
examples, not a prescribed tool count for this thesis.
[BFCL categories](https://gorilla.cs.berkeley.edu/blogs/8_berkeley_function_calling_leaderboard.html),
[BFCL multi-step design](https://gorilla.cs.berkeley.edu/blogs/13_bfcl_v3_multi_turn.html).
Anthropic's tool-design guidance likewise emphasizes distinct purposes and
warns that overlapping tools can distract selection.
[Tool-design guidance](https://www.anthropic.com/research/writing-tools-for-agents).

## Proposed evaluation extension

- Include single-tool, document-plus-tool and dependent multi-tool questions,
  conditional branches, irrelevant tools, missing inputs and insufficient data.
  Permit multiple valid tool paths when they establish the same required facts.
- Record presented catalog/version and schema token size where measurable,
  actual calls/arguments/results, model decision rounds, unnecessary/invalid
  calls, prompt/output/cache usage, tool time and end-to-end latency/cost.
  Keep failed and timed-out attempts in the report. Definitions remain to be
  implemented alongside tool-result traces and reference annotations.
- Keep model/settings, document state, data snapshot, output limits and call
  budgets comparable across Enhanced and Agentic. Report answer quality as
  well as efficiency; do not assume the larger catalog helps either workflow.
- A possible six-versus-ten ablation uses exactly the same questions solvable
  by the first six, with four additional tools that are unnecessary for those
  cases and offer no substitute evidence. Questions requiring the extra four
  belong to a separate extended-capability set. This separates selection load
  from changed information access; this ablation is not yet a final protocol.
- Preserve the current 120 document-development questions and their v1.8 scope.
  New tool observations can change answerability, especially for backup or
  runtime-state questions, so use separately versioned tool questions and data.

## Tool retrieval and invocation — 2026-11-29

**Owner decision:** use hybrid tool retrieval alongside document retrieval,
returning **at most three distinct enabled tool candidates**, followed by one
Luna selection/argument-generation pass and execution of the selected calls.
Keep the document context at five chunks. The three-candidate cap supersedes the
earlier five-candidate suggestion; the catalog is intended to contain at most
ten tools. Test tool retrieval separately before trusting downstream selection.
This approves the architecture direction, not a completed tool index/selector
or a frozen thesis protocol. Retrieval discovers candidates; execution remains
application-controlled. Parallel/dependency handling below is a recommendation.

### Primary-source findings

| Source | Relevant finding | Limit for this project |
| --- | --- | --- |
| [ToolLLM](https://arxiv.org/html/2307.16789v2), sections 3.1/3.2 | A trained dense API retriever recommends tools; one experiment supplies its top five APIs to ToolLLaMA for subsequent multi-round decisions. | Supports retrieval-then-use, not a claim that the paper uses RRF or a fixed workflow. |
| [ToolRet, ACL 2025](https://aclanthology.org/2025.findings-acl.1258/) | Evaluates tool retrieval across 43k tools; strong conventional IR performance does not guarantee strong tool retrieval, which affects downstream success. | Our Nomic/RRF settings and top-three cutoff require tool-specific evaluation. |
| [ReWOO](https://arxiv.org/abs/2305.18323) | Separates upfront planning, tool execution and answer synthesis, including explicit evidence dependencies. | A useful architecture example; it does not establish universal Enhanced/Agentic labels or require adopting its full planner. |
| [Anthropic workflow/agent distinction](https://www.anthropic.com/research/building-effective-agents), [LangGraph patterns](https://docs.langchain.com/oss/python/langgraph/workflows-agents) | Predetermined workflows can contain LLM routing; dynamic control of subsequent actions distinguishes their agent examples. | Tool calling or an LLM selector alone does not settle the thesis classification. |

### Enhanced direction and implementation boundary

Implemented as `enhanced_tools_v1` for the two enabled capabilities; eight other
cards remain planned. [Full flow and verification](ENHANCED_TOOLS.md).

1. Maintain a versioned tool catalog separate from document chunks. Embed one
   concise card per executable tool: name, purpose, appropriate use, input
   argument names and small examples. Store canonical input/output schemas and
   tool version alongside it. Code, credentials, connections, observation values
   and evaluation answers are not catalog retrieval text.
2. Retrieve five document chunks and up to three distinct enabled tool IDs using
   separate search spaces. Three candidates do not imply three executions, and
   document/tool candidate limits need not match. A completed automatic
   `search_documents` call is excluded before both additional-tool SQL limits
   and cannot be selected again.
3. One selector call receives the question, relevant document evidence/permitted
   context and retrieved tool schemas. Luna may select zero, one, two or three
   candidate tools with grounded arguments, or report missing inputs. An empty call list is
   valid for document-only questions. No question IDs or gold fields guide it.
4. Python validates candidate membership, registered name, input schema, resource
   scope and explicit call budgets, then invokes application-bound callables.
   Do not evaluate retrieved/generated code or accept arbitrary SQL. Execute
   selected calls in selection order, once per tool, with at most three distinct
   calls. Concurrency and dependent-call planning remain future work.
   Observation-driven replanning is excluded from this bounded Enhanced path.
5. Feed documents and actual results to sufficiency and answer generation with
   source provenance. Record candidate IDs/scores, selector request/output,
   selected calls, argument validation, results, timing and usage. This adds one
   selector model call. No end-to-end quality/cost advantage has been measured.

### Recommended parallel execution policy

- Run selected tools concurrently only when all arguments are available and no
  call needs another call's result. Proposed initial limits: one execution per
  selected candidate and at most three simultaneous calls; these call budgets
  are recommendations, separate from the approved three-candidate retrieval cap.
- The proposed `inspect_table_schema` and `list_table_indexes` tools can run
  together when the same table identity is already known. Resolving the replica
  from document retrieval before `get_replica_lag` is a dependency and must wait.
  Parallelism is an execution choice, not observation-driven replanning.
- Give each concurrent DB call its own read-only connection and preserve the
  same bound fixture/document state. Psycopg serializes queries sharing one
  connection; async tasks alone do not provide parallel DB execution.
  [Psycopg concurrent operations](https://www.psycopg.org/psycopg3/docs/advanced/async.html).
- Record separate call IDs/spans, arguments, results/errors and durations.
  Preserve successful results if another call fails; operational failures must
  remain errors, not ordinary missing-data decisions. Keep source-label ordering
  stable by planned call order rather than completion order. Use batch wall time
  for latency, not a sum of overlapping spans. Timeout/failure aggregation details
  remain to be designed; no automatic retry/replanning policy is introduced.
- Do not parallelize shared local model inference merely because DB tools can
  run concurrently. Give Enhanced/Agentic comparable resource/concurrency budgets
  before attributing latency differences to control policy.

For a later Agentic comparison, define observation-driven reselection/replanning
within bounds and keep underlying tools/data access comparable. If Agentic can
repeat tool discovery, expose and measure that capability explicitly. These are
working operational definitions; papers may call upfront planners agents too.

With only six to ten tools, retain an all-tools-present baseline to test whether
retrieval helps. The runtime candidate cap remains three; the all-tools condition
is a separate proposed diagnostic. Measure required-tool Recall@3 and full-set
coverage, final selection
and argument correctness, unnecessary/invalid calls, answer quality and cost/time.
Permit alternative valid tool sets. Excluding a required tool from the retrieved
pool can constrain the selector before it begins. Do not transfer the document
Qwen 0.95 cutoff to tool-card relevance. The owner confirmed on 2 December:
0.95 applies only to document context; tool discovery/execution continue without
accepted documents. Sufficiency checks documents plus actual tool results
together afterward, allowing tool-only answers.

### Local card embeddings — 2026-12-01

[embed_tool_catalog.py](../scripts/embed_tool_catalog.py) and its lock reuse the
existing pinned Nomic document adapter/dependency resolution. All ten complete
`card_text` inputs are embedded with one document prefix; status/version are
saved as metadata. The real run yields ten distinct normalized 768-dimensional
vectors, 94–161 tokens, without truncation. Local artifact:
`outputs/tool_embeddings/20261201T152133823698Z/tool_embeddings.json`.
Names/versions/statuses, exact input text/hash, token/vector data and
catalog/model/runtime/code provenance are preserved. No tool, DB, query
embedding or retrieval evaluation runs. Eight planned cards remain descriptions
only; this artifact does not make them callable.

### Storage migration — 2026-12-01

The owner approved a separate table in the same PostgreSQL database.
[Migration 0004](../migrations/versions/0004_create_tool_embeddings.py) was
applied by the owner. The table now contains all ten saved vectors; DB revision
remains `0004`.

| Stored information | Columns |
| --- | --- |
| Collection/tool identity | `index_id`, `tool_name`, `tool_version`, `status` |
| Card and canonical contract | `card_text`, `embedding_text`, `input_schema`, `output_fields` |
| Catalog source | `catalog_id`, `catalog_version`, `catalog_sha256` |
| Embedding provenance | `model_id`, `model_revision`, `adapter_version`, `settings` |
| Saved artifact/input | `artifact_sha256`, `input_sha256`, `token_count` |
| Dense vector | `embedding vector(768)` |

The primary key is `(index_id, tool_name)`: one tool per versioned embedding
collection. This index ID is independent of document indexes. Existing document
tables are unchanged. Status is `enabled` or `planned`; runtime retrieval must
filter enabled cards, while diagnostics may include all ten. Settings preserve
the saved model/runtime configuration. The importer checks the pinned catalog
before taking schemas from it. Migration creates storage only; the separate
saved-vector import and first hybrid retrieval diagnostic are now complete. Rollback drops
only `tool_embeddings`. [Preview commands](COMMANDS.md#tool-embedding-schema).

### Saved-vector importer — 2026-12-01

[import_tool_embeddings.py](../scripts/import_tool_embeddings.py) checks artifact
version, catalog identity/hash, complete card membership, exact texts/prefixes,
input hashes, tool/model versions, token range and finite normalized vectors
before DB access. Settings preserve the artifact's source metadata. The collection
ID is `tools-` plus its raw-file SHA-256. Parameterized
[`save_tool_embeddings()`](../src/rag_workflow_lab/store.py) rejects changed rows
or unexpected tools; the CLI owns the atomic transaction. Identical repeats
preserve content. [Commands](COMMANDS.md#import-tool-embeddings).

All ten cards are committed (two enabled/eight planned). Read-back verifies exact
metadata and float32 vectors; a second import keeps ten rows and all fingerprints.
The nine other public tables are unchanged. No model or tool ran; planned cards
remain descriptions. **357 offline and nine temporary-table DB tests passed.**
Audit: `outputs/validation/tool-embedding-import-20261201/verification.json`.

### Hybrid discovery — 2026-12-01

[Tool retrieval](TOOL_RETRIEVAL.md) is implemented: one Nomic query embedding,
cosine + English full-text OR, equal-weight RRF (`k=60`), then at most three
candidates. Both SQL queries filter enabled cards by default; the diagnostic
explicitly includes planned descriptions. No tool execution or Luna call.
On thirty tool-required questions, full required-set @3 is 27/30 dense, 26/30
full-text and 28/30 RRF. Two no-tool cases are separate. RRF misses T16/T17 with
`search_documents` fourth. The subsequent workflow excludes completed document
search from additional-tool slots; the original diagnostic stays unchanged.
No cards, questions or candidate cap were changed after observing results.

## Next small increment

The integrated path passes 392 offline and 62 temporary-table DB tests with
model stubs and actual SQL/traces. One real Luna tool-enabled run now also passes
independent trace read-back. Tool-only and NULL/no-row live checks now also pass;
see [results and limits](ENHANCED_TOOLS.md#live-nullno-row-checks--2026-12-02).
The [schema-inspection tool](TABLE_SCHEMA_TOOL.md) reads verified fixture data
from revision `0005` and is registered in Enhanced with a bound schema state.
The [live SC01 check](TABLE_SCHEMA_TOOL.md#live-sc01-check) selected the right
tool and exposed an answer-source precedence issue. The
[updated prompt](TABLE_SCHEMA_TOOL.md#live-sc01-prompt-comparison) led with the
sandbox value in the matched real Luna repeat and labeled the reference DDL
separately. The [SC04 comparison](TABLE_SCHEMA_TOOL.md#live-sc04-document-and-schema-comparison)
also cited the deployed and documented types separately. The
[`list_table_indexes` contract, fixture and development cases](TABLE_INDEXES_TOOL.md)
are deployed locally. The [recorded-plan tool](EXPLAIN_QUERY_TOOL.md) is also
deployed with fixture provenance and live checks. The
[backup-run tool](BACKUP_RUN_TOOL.md) is now deployed as well. [Catalog v1.4.0](../data/tools/catalog_v1_4.json)
enables six capabilities including fixed document search. Its new collection
is imported. Older collections remain available for their original checks.
The [table-statistics tool](TABLE_STATISTICS_TOOL.md) is deployed in Enhanced
v8 with catalog v1.5.0. Seven capabilities are enabled. The other three tools
are optional; next propose Agentic control over the same seven interfaces.
Concurrency, dependent planning and Agentic remain separate work. Historical
document-only controls and discovery reports remain unchanged.
