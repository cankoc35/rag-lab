# Proposed shared tool catalog

**Updated:** 2026-11-29. The owner requests at least six tools and would like
to explore ten. The earlier four-tool suggestion is superseded. The
catalog below is not frozen. `search_documents_v1` is implemented and called
by Enhanced's fixed Python path. `get_replica_lag_v1` is implemented and deployed,
with workflow integration pending. The
other eight tools remain proposals.
Agentic registration and model-selected tool calling are not implemented.

## Purpose and shared access

Enhanced and Agentic should use the same tool implementations, permissions,
data snapshots and result contracts. Enhanced follows predefined conditional
Python paths; Agentic chooses calls from observations within explicit bounds.
Enhanced should invoke only relevant branches, rather than every available
tool. Neither workflow may route using question IDs, gold labels or answers.
Branch/argument resolution and final budgets remain open.

Each counted tool must return distinct useful evidence for concrete questions.
Hybrid retrieval and reranking remain internal stages of `search_documents`;
they are not extra tools. The proposed schema and index tools have different
outputs: columns/types/constraints versus index methods/keys/predicates.

## Ten candidates, built in stages

The first six are the proposed initial set; the last four extend diagnostics.
Every database capability is read-only and restricted to the selected sandbox
scope. New observations are synthetic fixtures with explicit version and time,
not production telemetry. The replica-lag contract and fixture are prepared
below; other detailed contracts and DB tables remain to be implemented.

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
matching references. Workflow evidence integration remains pending.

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

## Next small increment

The document adapter and replica-lag SQL/import/tool are implemented and the
fixture is deployed/verified. Next define Enhanced's fixed tool-call conditions,
resource resolution and shared document/tool evidence format with gate/checker
behavior, then add workflow evidence support.
Add the others in tested increments;
reach ten only with supported use cases, rather than aliases or arbitrary
splits. Evidence sufficiency and the 0.95 document gate's interaction with tool
paths still need explicit design; the existing document policy is unchanged.
