# Table index listing — v1

**Status (2026-12-04):** Migration `0006` and the fixture are deployed locally.
Enhanced v4 can call the tool with catalog v1.2.0 and a bound index state.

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
These checks establish runtime wiring. Hosted selection and answer quality
remain open. See the [example](COMMANDS.md#table-index-listing-via-enhanced).
