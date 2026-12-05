# Table index listing — v1

**Status (2026-12-05):** Live IX04 verified both table tools. Live IX02 verified
the comparison of documented and sandbox index definitions. Live IX03 verified
a tool-only answer about an invalid index. Migration `0006`, the fixture and
catalog v1.2.0 are deployed locally.

## Input and scope

`list_table_indexes_v1` reads index metadata for one sandbox table. It accepts
one `table_name` string such as `atlas_app.orders`, using the same lower-case,
unquoted `schema.table` format as [schema inspection](TABLE_SCHEMA_TOOL.md#input-and-scope).
Reject extra arguments and malformed names. When the question and accepted
evidence leave the table unresolved, skip the call and identify the missing
table name.

The application binds a read-only database connection and a known `state_id`.
Look up the exact `(state_id, table_name)` pair using bound SQL parameters.
Both Enhanced and Agentic should use the same state, fixture and contract. A
query plan remains separate evidence for whether PostgreSQL chose an index.

## Result

| Field | Meaning |
| --- | --- |
| `state_id` | Application-selected sandbox state |
| `table_name` | Exact schema-qualified table name supplied to the tool |
| `status` | `available` for a known table, `not_found` for no table entry in this state |
| `indexes` | Index records ordered by name. Each record includes `name`, `method`, `key_columns`, `predicate`, `unique` and `valid`. |

`key_columns` preserves index key order. V1 fixtures use ordinary column keys.
`predicate` contains the stored partial-index condition as text, or JSON null
for an unconditional index. `unique` and `valid` are booleans. The listing
includes indexes backing primary keys and unique constraints. Preserve invalid
indexes and report their recorded validity. Index definitions are metadata.

A known table with zero indexes returns `available` and an empty list. A table
without an entry in the selected fixture returns `not_found` and an empty list.
An unknown state is a configuration error. Database failures propagate as tool
errors. Tracing should retain the argument, exact result, tool version, state ID
and fixture hash. The response can cite that tool result.

## Frozen fixture and development cases

The [index fixture](../data/sandbox/table_indexes_v1.json), version `1.0.0`, has
eight index records for four table entries in `atlas-schema-v1-a`. Orders,
customers and devices share that deployment ID with the pinned
[schema fixture](../data/sandbox/table_schema_v1.json). Their backing indexes
match the primary-key and unique constraints. `atlas_app.orders_staging` has
an explicit empty list in the index fixture. These records are synthetic
deployment evidence outside the indexed corpus.

The [Atlas query catalog](../data/corpus/synthetic/atlas-expanded-v1/atlas_query_catalog.md#declared-secondary-indexes)
declares `idx_atlas_orders_unbilled_created` with `billed IS NOT TRUE`. The
frozen state instead records `idx_atlas_orders_billed_false_created` with
`billed = false`. The different names and predicates make it possible to test
whether the answer separates the reference definition from the deployed index.

| Case | Expected behavior |
| --- | --- |
| IX01 | Preserve the B-tree access method and `(customer_id, created_at)` key order. |
| IX02 | Reuse T17. Compare the declared index in the document with the exact deployed records. |
| IX03 | Return the existing `idx_atlas_orders_total_amount` record as invalid. |
| IX04 | Reuse T26. Combine schema and index metadata for `atlas_app.customers` from the same frozen state. The two lookups are independent. |
| IX05 | Return `available` and an empty list for `atlas_app.orders_staging`. |
| IX06 | Return `not_found` for `atlas_app.order_archive` within the selected state. |
| IX07 | Leave the call list empty when the table name is missing and identify the missing argument. |

The [development cases](../data/evaluation/dev/table_indexes_questions_v1.json)
pin both fixtures and the reference document. Match expected tool calls by
name and arguments, and evidence records by index, column or constraint name.
Keep key column order. For IX04, check both complete name lists for the
requested columns, constraints and indexes. For IX02, compare the named
absence against the complete deployed list. For IX05 and IX06, require an empty
list and the expected status. The ordering of independent tool calls is free.
Expected calls, evidence and answers stay in evaluation. T17 and T26 keep their
existing discovery references. These cases are prepared for development checks.

## Storage and local verification

[Migration `0006`](../migrations/versions/0006_create_table_index_states.py)
creates `table_index_states`. It stores one row per state with the fixture
version and SHA-256 hash and a JSONB map of table names to index records. The
[importer](../scripts/import_table_indexes.py) accepts identical reimports and
rolls back conflicting imports. The [tool factory](../src/rag_workflow_lab/tools/table_indexes.py)
binds a read-only connection and a known state.

A fresh read-only connection verified the fixture hash and every stored record
after deployment. The tool returned two indexes for `atlas_app.customers`, one
for `atlas_app.devices`, five for `atlas_app.orders` and zero for
`atlas_app.orders_staging`. It returned `not_found` for `atlas_app.order_archive`.
The existing schema fixture still matches its pinned hash in the shared state.

## Enhanced verification

`enhanced_tools_v4` binds `--table-index-state-id atlas-schema-v1-a` for
`list_table_indexes`. Use `--schema-state-id atlas-schema-v1-a` as well when
both schema and index metadata should be available. The model supplies only
`table_name`. Python checks the qualified name against the question and accepted
chunks before it runs the call. `answer_tools_v3` handles index evidence and
keeps documented definitions separate.

[Catalog v1.2.0](../data/tools/catalog_v1_2.json) enables the index card. The
artifact `outputs/tool_embeddings/20261204T180906402431Z/tool_embeddings.json`
was imported and verified, including exact float32 vectors. Its collection ID is
`tools-ae5ede788daec56d23ce1449c6f2363f763fa995bdb8d1ebb2d82bdacd1017ce`.

The local check covered IX01–IX07 with the imported collection, cached
`nomic-ai/nomic-embed-text-v1.5`, real hybrid tool discovery and SQL. Tool
discovery ranked `list_table_indexes` first in all seven cases. Stubbed
selection and answers exercised real evidence assembly, citation labels and
temporary traces. IX02 used the stored reference chunk as controlled document
input. IX04 executed both table tools. IX07 executed no tool and returned the
fixed abstention with no accepted evidence. It did not return a clarification.
See the [run command](COMMANDS.md#table-index-listing-via-enhanced).

## Live IX04 multi-tool check — 2026-12-05

One owner-authorized run asked for the deployed columns, constraints and indexes
of `atlas_app.customers` in `atlas-schema-v1-a`. The document gate accepted five
chunks (maximum reranker score `0.9976403393179369`). Hybrid tool discovery ranked
`list_table_indexes` first and `inspect_table_schema` second. `gpt-6-luna`
selected both for `atlas_app.customers` in one request. Python executed schema
inspection first, followed by index listing.

The answer cited `[S6]` for `customer_id bigint NOT NULL`, `external_code text
NOT NULL`, and the corresponding primary-key and unique constraints. It cited
`[S7]` for the two valid, unique B-tree indexes, their columns and the absence
of predicates. Read-back matched the answer sources and trace outputs to both
committed SQL results and their fixture hashes. The answer meets the IX04
reference. This is one development case.

Run `enhanced-tools-20261205T155021892178Z`, trace
`a69d3ff1-ed47-43bf-90c7-14d27cce8ebc`. All eleven spans completed. Two hosted
requests used 5,495 input and 193 output tokens. The question took 33.70 seconds
excluding model loading, including 28.23 seconds for reranking. Raw report
`outputs/answers/enhanced-tools-20261205T155021892178Z.json`.

## Live IX02 document and tool comparison — 2026-12-05

One owner-authorized run asked whether the partial index declared for the
unbilled order queue exists in the sandbox. It used the IX04 document/tool
indexes, both table states and `answer_tools_v3`. The question was passed as
raw text. Expected calls and answers remained in evaluation.

The document gate accepted five chunks with maximum score `0.9924227587321393`.
Discovery ranked `list_table_indexes` first and `inspect_table_schema` second.
`gpt-6-luna` selected only `list_table_indexes(table_name="atlas_app.orders")`.
The table name was grounded in the accepted document evidence.

The answer correctly reported that the documented index
`idx_atlas_orders_unbilled_created` with predicate `billed IS NOT TRUE` is absent
from the sandbox state. It cited the documented definition with `[S1]` and the
recorded `idx_atlas_orders_billed_false_created` with predicate `billed = false`
with `[S6]`. The answer meets IX02's reference.

Independent PostgreSQL read-back matched `[S1]` to the stored chunk
`LOCAL-QUERY-CATALOG-8f7b5a276af3736db3d4caecdd3fcb59327c9a4bd8662b220c0a31c657b83e38`
and `[S6]` to the complete five-index result for `atlas_app.orders`. Arguments,
fixture provenance, prompts, tool outputs and citation validation matched the
report. All ten spans completed. This is one development case.

Run `enhanced-tools-20261205T155608648821Z`, trace
`72dee18f-2151-4238-aab8-e9e7b02b669f`. Two hosted calls used 6,760 input and
108 output tokens. The question took 33.33 seconds excluding model loading,
including 28.25 seconds for reranking. Raw report
`outputs/answers/enhanced-tools-20261205T155608648821Z.json`.

## Live IX03 invalid-index check — 2026-12-05

One owner-authorized run asked whether `idx_atlas_orders_total_amount` exists
on `atlas_app.orders` and whether it is marked valid in the selected sandbox.
It used the same indexes, table states and `answer_tools_v3` as IX02. The
question was supplied as raw text.

The document gate rejected all five retrieved chunks with maximum score
`0.8984105540811842`. Both hosted requests received zero document sources.
Discovery ranked `list_table_indexes` first and `inspect_table_schema` second.
`gpt-6-luna` selected only `list_table_indexes(table_name="atlas_app.orders")`.
The answer correctly reported that the index exists and is marked invalid
(`valid: false`), citing the actual tool result as `[S1]`.

PostgreSQL read-back matched the complete five-index tool result, fixture
provenance, model inputs and output, citation source and all ten successful
spans. The answer meets the IX03 reference. This is one development case that
also verifies a tool-only answer after document-gate rejection.

Run `enhanced-tools-20261205T160749974314Z`, trace
`a76d7d6b-15ff-473b-9615-f23eddba0911`. Two hosted calls used 1,642 input and
65 output tokens. The question took 28.79 seconds excluding model loading,
including 23.74 seconds for reranking. Raw report
`outputs/answers/enhanced-tools-20261205T160749974314Z.json`.
