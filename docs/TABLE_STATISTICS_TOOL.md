# Recorded table statistics — v1

**Status (2026-12-06):** Migration `0009`, three states/six records and catalog
v1.5.0 are deployed. `get_table_statistics_v1` is the seventh enabled tool.
Enhanced v8 binds `--statistics-state-id`; the other three proposals are optional.

## Input and result

The model supplies only `table_name`, a lower-case, unquoted `schema.table`
name such as `atlas_app.orders`. The application binds a known state and
read-only connection. The lookup uses bound SQL parameters for the
exact `(state_id, table_name)` pair. A missing table name must be resolved from
the question or accepted evidence before execution.

| Result field | Meaning |
| --- | --- |
| `state_id` | Application-selected frozen state. |
| `table_name` | Exact qualified table name requested. |
| `status` | `available` when a statistics record exists, including partial or zero values; `not_found` when no record exists in this state. |
| `estimated_rows` | Nonnegative, possibly fractional live-row estimate with `pg_class.reltuples` meaning. Null means unknown; it never means zero. |
| `pages` | Nonnegative integer planner page estimate with `pg_class.relpages` meaning. This fixture assumes 8192-byte pages. |
| `total_bytes` | Nonnegative integer with `pg_total_relation_size` meaning, including indexes and TOAST storage. |
| `recorded_at` | UTC capture timestamp for this authored observation; not the last ANALYZE time. |

These meanings follow PostgreSQL 18's
[`pg_class` documentation](https://www.postgresql.org/docs/18/catalog-pg-class.html)
and [object-size functions](https://www.postgresql.org/docs/18/functions-admin.html#FUNCTIONS-ADMIN-DBSIZE).
PostgreSQL's unknown `reltuples` sentinel is -1; the tool contract represents
an unknown estimate as null. Row and page estimates may lag the table's
current contents. `pages * 8192` is not a total-size calculation: it excludes
index/TOAST contributions and uses a planner estimate.

A missing record returns `not_found` with all four observation fields null.
It does not prove the table is absent from the deployment. An unknown state
is a configuration error. A known record with an unknown row estimate still
returns its page estimate, total bytes and timestamp. All-zero values are a
recorded estimate and footprint, not a fresh `COUNT(*)` result.

## Frozen fixture

[Fixture v1.0.0](../data/sandbox/table_statistics_v1.json) contains three states
and six records. Values are authored synthetic observations outside the
retrieval corpus. No statistics were collected from the application's own DB.

| State | Records |
| --- | --- |
| `atlas-schema-v1-a` | Five tables. Orders has an 80000-row estimate, 4000 pages and 50331648 bytes. Devices has an unknown row estimate but known sizes. Orders staging has recorded zero values. |
| `atlas-statistics-v1-b` | Orders has a 160000.5-row estimate, 8000 pages and 100663296 bytes. |
| `atlas-statistics-v1-empty` | No statistics records. |

The first state shares its deployment identity with the schema, index and plan
fixtures. The alternate state is a separate scenario, not a measured growth
history; no other tool state is implied for it.

The [Atlas inventory](../data/corpus/synthetic/atlas-expanded-v1/atlas_inventory.md)
declares a 1.1 GB reference allocation for orders, where GB is decimal. The
statistics fixture deliberately supplies a different, snapshot-bound footprint.
Keep the allocation and recorded size separate. Neither the inventory nor the
query catalog supplies observed row counts. Existing corpus questions and
answers keep their original document-only scope.

## Development cases

[ST01–ST10](../data/evaluation/dev/table_statistics_questions_v1.json) pin the
statistics fixture, supporting index/plan fixtures, inventory and preparation
catalog v1.4.0. Runtime uses v1.5.0; the reference pins remain unchanged.
They are separate from the 120 document questions and the original
32 discovery questions. Expected calls, results, quotes and answers are gold
for evaluation only. They must not be passed to retrieval or model selection.

| Case | Check |
| --- | --- |
| ST01 | Orders row estimate, pages, bytes and capture time; no exact-count claim. |
| ST02 | Unknown row estimate with available size evidence. |
| ST03 | Recorded zero values, distinct from missing or unknown. |
| ST04 | No statistics for the requested table in a known state. |
| ST05 | The same ST01 question under another state; preserve fractional estimates. |
| ST06 | A known state with no statistics records. |
| ST07 | Unresolved table name and no accepted evidence; zero calls. |
| ST08 | Document allocation compared with the recorded total bytes. |
| ST09 | Statistics plus plan: whole-table estimate versus filtered plan-row estimate. |
| ST10 | Statistics plus index listing for the same customer table and state. |

For ST09, 80000 estimated table rows and 24 estimated plan-output rows describe
different quantities. Statistics and a recorded plan can inform an explanation;
they do not establish why the planner chose a scan, prove its optimality or
supply measured latency. ST10's independent calls may be selected together;
the current Enhanced executor runs calls in selection order.

## Storage and Enhanced integration

[Migration `0009`](../migrations/versions/0009_create_table_statistics_states.py)
creates `table_statistics_states`: one row per state, fixture provenance and a
JSONB map keyed by table name. The [importer](../scripts/import_table_statistics.py)
validates metrics, UTC timestamps, unique states/tables and the common fixture
envelope. Identical imports preserve content; conflicting batches roll back.

The [callable](../src/rag_workflow_lab/tools/table_statistics.py) requires a
read-only connection and a known state. Python validates qualified table names
and literal grounding before execution. Enhanced v8 uses `answer_tools_v6`,
which preserves estimate/unknown/zero meanings and separates total-table rows
from a plan's filtered row estimate. Tool sources and spans retain the exact
arguments, result, fixture hash and authored/synthetic provenance.

[Catalog v1.5.0](../data/tools/catalog_v1_5.json) preserves all ten card texts
and enables seven capabilities. Three optional descriptions remain planned
and are excluded from runtime discovery. Its ten locally embedded vectors
were imported and verified exactly as float32 values. Collection ID:
`tools-0e44ca7c7454d12a61c4916dd91498090271845c859b7a45617af3350182a9f5`.
Artifact: `outputs/tool_embeddings/20261206T165417921339Z/tool_embeddings.json`.

## Verification — 2026-12-06

425 unit and 87 PostgreSQL integration tests passed. ST01–ST10 passed with
model stubs and actual SQL, including mixed document/tool evidence, two-tool
calls, citation mappings and temporary traces. These establish execution
behavior, not generated-answer quality.

Independent permanent-table read-back matched all three states, six records,
nine tool-required lookups and the new catalog/vector payloads. Existing public
table contents and 50 corpus/evaluation/fixture/catalog files were unchanged,
excluding the expected Alembic revision and new collection. The dev README
was updated to describe this increment. Audit:
`outputs/validation/table-statistics-20261206/verification.json`.

Local discovery used `nomic-ai/nomic-embed-text-v1.5` and all six additional
enabled cards, excluding the completed document search. Dense, full-text and
hybrid each found the complete required set in the top three for all nine
tool-required cases. ST07 has no recall grade. These are small development
checks, not held-out measurements or a general accuracy estimate.

See [run and storage commands](COMMANDS.md#recorded-table-statistics-via-enhanced).
The current tool scope stops at seven; further tool expansion is optional.

## Live two-tool check — 2026-12-06

One `gpt-6-luna` run used the unchanged ST09 question with all seven runtime
capabilities bound. Discovery offered `explain_query`, `get_table_statistics`
and `list_table_indexes`. The model selected statistics and plan inspection.
The 0.95 document gate rejected context at maximum Qwen score 0.911180.

The answer correctly distinguished 80000 whole-table estimated rows from 24
filtered plan-output rows. It labeled both authored/synthetic and preserved
their state and capture time. S1 maps to statistics; S2 maps to the recorded
plan. Independent SQL read-back matched both results, model inputs, the answer,
citations and all twelve successful spans. Earlier public rows remain unchanged.

Run `enhanced-tools-20261206T170234777418Z`, trace
`7f4e5fd2-28d0-4966-994d-38086e759ae5`. Two hosted requests used 2645 input
and 164 output tokens (2809 total). Question time was 36.52 seconds excluding
model loading, with 30.79 seconds of reranking. This is one development check.
Report: `outputs/answers/enhanced-tools-20261206T170234777418Z.json`.
Audit: `outputs/validation/table-statistics-20261206/live_verification.json`.
