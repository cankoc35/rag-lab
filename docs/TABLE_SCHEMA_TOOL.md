# Table schema inspection — v1

**Status (2026-12-04):** Revision `0005` is applied to the local application DB.
The frozen fixture is imported and the read-only callable is verified against
the permanent data. Catalog v1.1.0 enables the tool in `enhanced_tools_v3`.

## Input and scope

The tool reads metadata for one table from a selected synthetic sandbox state.
Its only model-visible argument is `table_name`, a string such as
`atlas_app.orders`. V1 accepts lower-case, unquoted `schema.table` names with
ASCII letters, digits and underscores, beginning each part with a letter or
underscore. Reject malformed names and extra arguments before the lookup.
An explicit `schema.table.column` reference in the question or accepted sources
also grounds the corresponding `schema.table` argument.

The application binds the read-only connection and a known `state_id`. Match
the exact `(state_id, table_name)` pair with bound SQL parameters. The model
supplies neither the state nor SQL. If the table name cannot be resolved from
the question or permitted evidence, skip this call and ask for the table name
or state which input is missing.

## Result

| Field | Meaning |
| --- | --- |
| `state_id` | Application-selected sandbox state |
| `table_name` | Exact schema-qualified name supplied to the tool |
| `status` | `available` for a matching table, `not_found` for no match in the selected state |
| `columns` | In table order. Each item contains `name`, `data_type`, `nullable` (boolean) and `default` (SQL expression text or JSON null when there is no default). |
| `constraints` | Ordered by name. Each item contains `name`, `type` (`primary_key`, `foreign_key`, `unique` or `check`) and `definition` (SQL definition text). |

When no table matches, return `not_found` with empty `columns` and `constraints`.
This reports the scope of the selected fixture. Unknown state is a configuration
error, and DB failures propagate as execution errors. The tool returns table
metadata only. Index properties belong to [list_table_indexes](TABLE_INDEXES_TOOL.md).

The same contract, state and fixture provenance apply to Enhanced and Agentic.
When tracing is active, the tool span records the validated argument, tool and
fixture versions, selected state and result. The actual tool result is eligible
for citation as evidence.

## Frozen data and development checks

The [fixture](../data/sandbox/table_schema_v1.json), version `1.0.0`, contains
three tables in `atlas-schema-v1-a`: `atlas_app.customers`, `atlas_app.devices`
and `atlas_app.orders`. These are synthetic deployed-state records kept outside
the indexed corpus. The [Atlas query catalog](../data/corpus/synthetic/atlas-expanded-v1/atlas_query_catalog.md)
describes a separate reference schema. Its `orders.created_at` is `timestamptz`
while the fixture uses `timestamp without time zone`. Its `billed` definition
omits a default while the fixture sets `false` and still allows NULL.

The [development cases](../data/evaluation/dev/table_schema_questions_v1.json)
pin the fixture hash and the catalog document version, hash and section. For
successful lookups, gold specifies the relevant fields from the full tool
result. Match reference columns and constraints by `name`. For `not_found`,
both lists must be empty. The question and permitted evidence enter the workflow;
expected calls, evidence and answers stay in evaluation. These cases use
their own file and require a future runner.

| Case | What it checks |
| --- | --- |
| SC01 | Deployed `orders.created_at` type. Reuses the T32 discovery question with an answer reference. |
| SC02 | `orders.billed` allows NULL and defaults to `false`. |
| SC03 | `devices.customer_id` references `customers.customer_id`. |
| SC04 | Report the documented and deployed timestamp types using both sources. |
| SC05 | An absent table yields `not_found`; the answer reports the selected-state limit. |
| SC06 | Missing table name requires clarification and no tool call. Reuses T28's question text. |

The six cases are targeted development checks. SC01 and SC04 share the same
schema field. The 32-case discovery set and 120-question document set retain
their existing scopes and versions.

## Storage and verification

[Migration `0005`](../migrations/versions/0005_create_table_schema_states.py)
stores each frozen state as one row in `table_schema_states`. A JSONB object
holds table metadata by qualified name, with fixture/version/hash and document
state recorded beside it. The [importer](../scripts/import_table_schema.py)
validates and hashes the fixture before connecting. An identical reimport is
accepted. Conflicting state metadata or content aborts the whole transaction.
Table definitions are stored as metadata text only.

The [tool factory](../src/rag_workflow_lab/tools/table_schema.py) binds a known
state on a read-only connection. Enhanced passes the state and fixture
provenance to its shared executor, which traces the arguments and exact result.
See the [storage integration tests](../tests/integration/test_table_schema_store.py).

All 385 offline unit tests and 66 DB integration tests passed. The new DB tests
cover the reference lookups, absent table, missing-argument validation, state
isolation, import rollback, tracing and session-local downgrade. They check SQL
and argument behavior. No model call or generated answer was evaluated.

**Deployment verification:** Direct read-back matched all fields of the three
tables in `atlas-schema-v1-a`, including after an identical reimport. The five
tool-call cases matched permanent data, and the missing-table-name case rejected
an unsupported argument without calling the tool. The 66 DB integration tests
passed again. Row counts and content hashes matched across all nine existing
data tables. No model calls or permanent traces were added.

## Enhanced verification

SC01 ran with the imported v1.1.0 tool index, both sandbox states, real PostgreSQL,
local `nomic-ai/nomic-embed-text-v1.5` and `Qwen/Qwen3-Reranker-4B`. The 0.95
document gate accepted five chunks. Hybrid tool discovery ranked
`inspect_table_schema` first and `get_replica_lag` second. The stubbed selector
called `inspect_table_schema` with `atlas_app.orders`. SQL returned `timestamp
without time zone` for `created_at`. The stubbed answer cited `[S6]`, which
mapped to that SQL result and passed citation validation. The trace used
temporary tables. A separate integration test covers a rejected document gate
and schema evidence cited as `[S1]`. Both checks used model stubs for hosted
selection and generation. The later live check is recorded below.

## Live SC01 check

On 2026-12-04, one owner-authorized [SC01 run](COMMANDS.md#schema-inspection-via-enhanced)
used `gpt-6-luna` with schema state `atlas-schema-v1-a` and replica state
`atlas-lag-v1-b`. The document gate accepted five chunks (maximum score
`0.9994252138224351`). Tool discovery ranked `inspect_table_schema` first and
`get_replica_lag` second. Luna called only `inspect_table_schema` with
`table_name=atlas_app.orders`. The SQL result matched the pinned sandbox fixture.

> The synthetic schema inspection records `created_at` as `timestamp without time zone` [S6]. The reference DDL instead declares it as `timestamptz` [S1], so the sources conflict; the declared type in the DDL is `timestamptz`.

`[S6]` maps to the schema tool result. `[S1]` maps to the `LOCAL-QUERY-CATALOG`
chunk that declares `timestamptz`. Both labels are valid. The answer includes
the two correct source facts, but ends with the reference DDL value in response
to a question about the sandbox schema. Treat SC01 as only partially correct
despite the operational `answered` status. The next check should cover source
precedence when the question explicitly asks for deployed metadata.

Run `enhanced-tools-20261204T162412971304Z`, trace
`9cf27619-1680-4712-812a-648e6f9c5a87`. Read-back verified the exact SQL result,
answer inputs and citations. Two hosted calls used 5,132 input and 85 output
tokens. The run added one trace and ten successful spans and took 35.47 seconds
per question, with model loading recorded separately. Raw report:
`outputs/answers/enhanced-tools-20261204T162412971304Z.json`.

## Answer prompt update

[answer_tools_v2](../src/rag_workflow_lab/prompts/answer_tools_v2.md) is selected
when a schema state is bound. A question about the deployed schema uses the
matching schema-tool value as the answer. The reference DDL remains a separate
source for documented definitions and comparisons. Missing deployed facts are
reported as missing. Replica-only and document-only runs keep their earlier
answer prompts.

The offline SC01 replay preserved the exact model input evidence and selector
input from the live run. It re-read the fixture through PostgreSQL and checked
the new instructions with a stubbed answer citing `[S6]`. The integration test
also verifies prompt version and hash in the trace.

## Live SC01 prompt comparison

On 2026-12-04, an owner-authorized repeat used `answer_tools_v2` with the same
question, document/tool indexes, model files/settings and both sandbox states.
PostgreSQL read-back confirmed that the selector input matched exactly. The
five document sources and the schema evidence in the answer input matched
after excluding the per-call provider ID. Luna selected `inspect_table_schema`
for `atlas_app.orders` and returned:

> In the selected sandbox schema, `atlas_app.orders.created_at` is declared as `timestamp without time zone` [S6]. The documented reference definition instead specifies `timestamptz` [S1].

The answer meets SC01's expected sandbox value and keeps the documented value
separate. `[S6]` maps to the verified SQL result, and `[S1]` maps to the same
reference DDL chunk as before. This is one paired development check.

Run `enhanced-tools-20261204T163111177351Z`, trace
`7dbe44ea-32b3-48b8-bf97-47c9bfc85325`. It added one trace and ten successful
spans. The two requests used 5,229 input and 69 output tokens and the question
took 30.01 seconds excluding model loading. The previous report is preserved.
Raw follow-up report: `outputs/answers/enhanced-tools-20261204T163111177351Z.json`.

## Live SC04 document and schema comparison

On 2026-12-04, one owner-authorized run asked whether the deployed type of
`atlas_app.orders.created_at` matches the Atlas query catalog and requested both
types. It used `gpt-6-luna` and `answer_tools_v2` with the same indexes,
model settings and both sandbox states as the SC01 follow-up. The document
gate accepted five chunks (maximum score `0.9974688886906717`). The model
selected `inspect_table_schema` for `atlas_app.orders` and answered:

> No. The deployed `created_at` type is `timestamp without time zone` [S6]; the Atlas query catalog reference definition is `timestamptz` [S1].

The answer meets the SC04 reference. Read-back matched `[S6]` to the actual
SQL result and `[S1]` to the pinned `LOCAL-QUERY-CATALOG` chunk containing the
reference DDL. The answer supplied both values with separate citations. This is
one development check of document-plus-tool answering.

Run `enhanced-tools-20261204T163756201758Z`, trace
`a4c51ba2-0612-44dc-86c2-24716b579f0d`. All ten spans completed. Two hosted
calls used 5,253 input and 64 output tokens. The question took 30.53 seconds
excluding model loading. Raw report:
`outputs/answers/enhanced-tools-20261204T163756201758Z.json`.
