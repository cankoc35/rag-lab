# Database migrations

Alembic manages schema versions. Write raw SQL inside `upgrade()` and
`downgrade()` with `op.execute()`. Application queries use Psycopg without an ORM.

The environment reads `POSTGRES_*` through `load_database_settings()`;
load your local `.env` explicitly with `uv run --env-file .env`.
SQLAlchemy is used only for migration connections. ORM metadata and
autogeneration are not configured.

Revision files belong in `migrations/versions/`. The existing
`sql/retrieval/000_extensions.sql` remains Docker's extension bootstrap;
the comment-only `001_initial.sql` is an earlier scaffold, not an Alembic revision.

Revision [0001](versions/0001_create_retrieval_tables.py) was applied on
2026-11-07. It creates the four retrieval tables and enables `vector` if absent.
Downgrade removes the tables in reverse dependency order and keeps `vector`,
which may already belong to the Docker bootstrap or other database objects.

`chunks.metadata` preserves heading/anchor/block information and chunking/
tokenizer provenance from the existing chunk artifacts. `embedding_indexes.settings`
records adapter, prefix, normalization and runtime settings. Its
`chunk_set_sha256` identifies the fixed collection of chunk IDs and input hashes.
Current vector storage is fixed at 768 dimensions.

Local Markdown import reuses this schema. The legacy `downloaded_at` column
stores the source acquisition time: HTTP download time for official docs and
the manifest's `captured_at` for local Atlas snapshots. Atlas import needed no
new migration at that stage.

Application was explicitly authorized by the owner; database revision, tables,
keys and vector dimensions were verified. The tables were initially empty;
the later corpus import/indexing populated them.

Revision [0002](versions/0002_create_tracing_tables.py) was applied on
2026-11-16 following the owner's instruction, superseding the prior review hold.
It adds question `traces` and operation `spans` with JSONB payloads, lifecycle
checks and parent-span isolation. That upgrade set the database revision to `0002`.
Four tracing DB tests passed and one real P04 retrieval trace/span is committed
and verified. Corpus/index records are unchanged. See the
[tracing guide](../docs/TRACING_PLAN.md) for code, tests and verification details.

See [the setup guide](../docs/POSTGRES_SETUP.md#alembic-migrations) for commands.

Revision [0003](versions/0003_create_replica_lag_tables.py) was **applied** on
2026-11-29 following the owner's instruction. That deployment set the
application DB to `0003`. It creates `replica_lag_states` and `replica_lag_observations`, preserving
empty states and immutable fixture provenance. Numeric lag must be finite and
nonnegative, with NULL permitted. One observation per state/replica is allowed.
Downgrade drops observations before states, without touching retrieval/tracing.
Migration DDL and downgrade pass session-local temporary-table tests.

The separate [import_replica_lag.py](../scripts/import_replica_lag.py) run
committed five states/four observations. All five read-only tool checks match
references, and existing corpus/index/trace table fingerprints are unchanged.
See the
[contract](../docs/REPLICA_LAG_TOOL.md) and [commands](../docs/COMMANDS.md#replica-lag-fixture).

Revision [0004](versions/0004_create_tool_embeddings.py) was **applied by the owner**
(2026-12-01). Read-only verification confirms repository/application DB `0004`.
It creates only `tool_embeddings`, independent of document chunk storage, with
one row per `(index_id, tool_name)`. Each row preserves the tool contract/status,
catalog/model/input provenance, settings, token count and `vector(768)`.
Downgrade drops only this table. The ten existing vectors remain in their local
artifact and are now imported with [import_tool_embeddings.py](../scripts/import_tool_embeddings.py).

Upgrade/rollback SQL renders offline. Four opt-in DB tests execute the real
DDL only on session-local temporary tables, covering round-trip, constraints,
collection isolation and downgrade. At that preparation checkpoint, public-table
fingerprints and revision `0003` were unchanged. Previews/audit:
`outputs/validation/tool-embedding-schema-0004/`.
Immediately after application, the table had zero rows; all 19 columns, `vector(768)`, primary
key and ten CHECK constraints match the migration. The eight prior application
tables are unchanged; only the Alembic revision and new table differ.
Verification: `outputs/validation/tool-embedding-migration-0004-applied/verification.json`.
The subsequent importer committed ten rows and verified an identical repeat,
without another migration. Import audit:
`outputs/validation/tool-embedding-import-20261201/verification.json`.
See the [storage map](../docs/TOOL_CATALOG.md#storage-migration--2026-12-01)
and [commands](../docs/COMMANDS.md#tool-embedding-schema).

Revision [0006](versions/0006_create_table_index_states.py) was applied locally
on 2026-12-04. It adds `table_index_states` for versioned sandbox index metadata.
Read-back verified the Atlas fixture after import. See the
[deployment notes](../docs/TABLE_INDEXES_TOOL.md#storage-and-local-verification).

Revision [0007](versions/0007_create_query_plan_states.py) was applied locally
on 2026-12-05. It adds `query_plan_states` for versioned authored EXPLAIN JSON
examples. Three states and four plan records were imported and verified. See
the [tool contract](../docs/EXPLAIN_QUERY_TOOL.md) and
[commands](../docs/COMMANDS.md#recorded-query-plan-storage).

Revision [0008](versions/0008_create_backup_run_states.py) was applied locally
on 2026-12-05. It adds `backup_run_states` for versioned authored backup records.
Three states and six run records were imported and verified. See the
[tool contract](../docs/BACKUP_RUN_TOOL.md) and
[commands](../docs/COMMANDS.md#recorded-backup-run-storage).

Revision [0009](versions/0009_create_table_statistics_states.py) was applied
locally on 2026-12-06. It adds `table_statistics_states` for immutable synthetic
row/page estimates and total bytes. Three states/six records were imported and
verified. See the [contract](../docs/TABLE_STATISTICS_TOOL.md) and
[commands](../docs/COMMANDS.md#recorded-table-statistics-storage).
