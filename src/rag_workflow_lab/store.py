"""Raw-SQL database checks, immutable storage and index-scoped chunk search."""

from dataclasses import dataclass
from datetime import timezone
import json

from rag_workflow_lab.config import DatabaseSettings
from rag_workflow_lab.embeddings import DIMENSIONS, EmbeddingResult


class DatabaseCheckError(RuntimeError):
    """A database check failed; messages omit driver details and credentials."""


@dataclass(frozen=True)
class DatabaseCheckResult:
    """Verified server/extension versions, without connection credentials."""

    postgresql_version: str
    pgvector_version: str
    read_only: bool


def check_database(settings: DatabaseSettings) -> DatabaseCheckResult:
    """Run read-only SQL checks, loading Psycopg only on explicit invocation.

    Connection timeout comes from settings; each statement has a five-second
    timeout. Connection/cursor contexts close resources on success or failure.
    """
    try:
        import psycopg
    except ImportError:
        raise DatabaseCheckError(
            "Psycopg is unavailable. Install the 'database' optional dependencies "
            "and run with that Python environment."
        ) from None

    try:
        with psycopg.connect(
            **settings.connect_kwargs(), options="-c statement_timeout=5000"
        ) as connection:
            connection.read_only = True
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                if cursor.fetchone() != (1,):
                    raise DatabaseCheckError("PostgreSQL did not return the expected connectivity result.")

                cursor.execute("SELECT version(), current_setting('transaction_read_only')")
                version = cursor.fetchone()
                if version is None or len(version) != 2 or not isinstance(version[0], str) or not version[0].strip():
                    raise DatabaseCheckError("PostgreSQL did not return a server version.")
                if version[1] != "on":
                    raise DatabaseCheckError("PostgreSQL did not confirm a read-only transaction.")

                cursor.execute(
                    "SELECT extversion FROM pg_catalog.pg_extension WHERE extname = %s",
                    ("vector",),
                )
                extension = cursor.fetchone()
                if extension is None:
                    raise DatabaseCheckError("Required extension 'vector' is not installed in the configured database.")
                if len(extension) != 1 or not isinstance(extension[0], str) or not extension[0].strip():
                    raise DatabaseCheckError("PostgreSQL did not return a version for extension 'vector'.")

                result = DatabaseCheckResult(
                    postgresql_version=version[0], pgvector_version=extension[0], read_only=True,
                )
    except psycopg.Error:
        # Driver errors can contain connection information; never echo them.
        raise DatabaseCheckError(
            "PostgreSQL check failed. Verify the service, POSTGRES_* settings "
            "and database permissions."
        ) from None
    return result


def save_snapshots(connection, snapshots: list[dict]) -> None:
    """Save snapshot records; the caller owns the transaction.

    Repeated identical records are accepted. Changed records with an existing
    ID raise ValueError so the caller can roll back the whole import.
    The legacy downloaded_at column stores captured_at for local snapshots.
    """
    with connection.cursor() as cursor:
        for snapshot in snapshots:
            source = snapshot["source"]
            acquired_at = snapshot["captured_at"] if source.get("format") == "markdown" else snapshot["downloaded_at"]
            cursor.execute("""
                INSERT INTO source_snapshots
                    (snapshot_id, source_id, title, url, sha256, downloaded_at)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (snapshot_id) DO UPDATE
                SET snapshot_id = EXCLUDED.snapshot_id
                WHERE (source_snapshots.source_id, source_snapshots.title,
                       source_snapshots.url, source_snapshots.sha256,
                       source_snapshots.downloaded_at)
                    = (EXCLUDED.source_id, EXCLUDED.title, EXCLUDED.url,
                       EXCLUDED.sha256, EXCLUDED.downloaded_at)
            """, (snapshot["snapshot_id"], source["source_id"], source["title"],
                  source["url"], snapshot["sha256"], acquired_at))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored snapshot differs: {snapshot['snapshot_id']}")


def save_chunks(connection, chunks: list[dict]) -> None:
    """Save exact chunk inputs and remaining fields as JSONB metadata."""
    from psycopg.types.json import Jsonb

    columns = {"chunk_id", "snapshot_id", "text", "embedding_text", "token_count"}
    with connection.cursor() as cursor:
        for chunk in chunks:
            metadata = {key: value for key, value in chunk.items() if key not in columns}
            cursor.execute("""
                INSERT INTO chunks
                    (chunk_id, snapshot_id, text, embedding_text, token_count, metadata)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (chunk_id) DO UPDATE
                SET chunk_id = EXCLUDED.chunk_id
                WHERE (chunks.snapshot_id, chunks.text, chunks.embedding_text,
                       chunks.token_count, chunks.metadata)
                    = (EXCLUDED.snapshot_id, EXCLUDED.text, EXCLUDED.embedding_text,
                       EXCLUDED.token_count, EXCLUDED.metadata)
            """, (chunk["chunk_id"], chunk["snapshot_id"], chunk["text"],
                  chunk["embedding_text"], chunk["token_count"], Jsonb(metadata)))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored chunk differs: {chunk['chunk_id']}")


def save_embedding_index(connection, index: dict) -> None:
    """Save immutable model/corpus settings; the caller owns the transaction."""
    from psycopg.types.json import Jsonb

    if index["dimensions"] != DIMENSIONS:
        raise ValueError("Embedding indexes must use 768 dimensions.")
    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO embedding_indexes
                (index_id, model_id, model_revision, dimensions, chunk_set_sha256, settings)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (index_id) DO UPDATE
            SET index_id = EXCLUDED.index_id
            WHERE (embedding_indexes.model_id, embedding_indexes.model_revision,
                   embedding_indexes.dimensions, embedding_indexes.chunk_set_sha256,
                   embedding_indexes.settings)
                = (EXCLUDED.model_id, EXCLUDED.model_revision, EXCLUDED.dimensions,
                   EXCLUDED.chunk_set_sha256, EXCLUDED.settings)
        """, (index["index_id"], index["model_id"], index["model_revision"],
              index["dimensions"], index["chunk_set_sha256"], Jsonb(index["settings"])))
        if cursor.rowcount != 1:
            raise ValueError(f"Stored embedding index differs: {index['index_id']}")


def save_embeddings(connection, index_id: str, embeddings: list[tuple[str, EmbeddingResult]]) -> None:
    """Save (chunk_id, document result) pairs without changing existing records.

    Input hashes must match stored chunk inputs. The caller owns the transaction.
    """
    with connection.cursor() as cursor:
        cursor.execute("SELECT model_id, model_revision, dimensions FROM embedding_indexes WHERE index_id = %s", (index_id,))
        index = cursor.fetchone()
        if index is None:
            raise ValueError(f"Unknown embedding index: {index_id}")
        for chunk_id, result in embeddings:
            if result.task != "document" or (result.model_id, result.model_revision, len(result.vector)) != index:
                raise ValueError(f"Embedding model, revision, dimensions or task mismatch: {chunk_id}")
            # Text casting avoids an extra pgvector adapter dependency.
            vector = json.dumps(result.vector, allow_nan=False)
            cursor.execute("""
                INSERT INTO chunk_embeddings (index_id, chunk_id, input_sha256, embedding)
                SELECT %s, chunk_id, %s, %s::vector FROM chunks
                WHERE chunk_id = %s
                  AND encode(sha256(convert_to(embedding_text, 'UTF8')), 'hex') = %s
                ON CONFLICT (index_id, chunk_id) DO UPDATE
                SET chunk_id = EXCLUDED.chunk_id
                WHERE chunk_embeddings.input_sha256 = EXCLUDED.input_sha256
                  AND chunk_embeddings.embedding = EXCLUDED.embedding
            """, (index_id, result.input_sha256, vector, chunk_id, result.input_sha256))
            if cursor.rowcount != 1:
                raise ValueError(f"Missing chunk, input hash mismatch or conflicting embedding: {chunk_id}")


def save_tool_embeddings(connection, rows: list[dict]) -> None:
    """Save validated tool rows immutably; the caller owns the transaction."""
    from psycopg.types.json import Jsonb

    with connection.cursor() as cursor:
        for row in rows:
            cursor.execute("""
                INSERT INTO tool_embeddings
                    (index_id, tool_name, tool_version, status, card_text, embedding_text,
                     input_schema, output_fields, catalog_id, catalog_version, catalog_sha256,
                     model_id, model_revision, adapter_version, settings, artifact_sha256,
                     input_sha256, token_count, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
                ON CONFLICT (index_id, tool_name) DO UPDATE SET tool_name = EXCLUDED.tool_name
                WHERE (tool_embeddings.tool_version, tool_embeddings.status, tool_embeddings.card_text,
                       tool_embeddings.embedding_text, tool_embeddings.input_schema, tool_embeddings.output_fields,
                       tool_embeddings.catalog_id, tool_embeddings.catalog_version, tool_embeddings.catalog_sha256,
                       tool_embeddings.model_id, tool_embeddings.model_revision, tool_embeddings.adapter_version,
                       tool_embeddings.settings, tool_embeddings.artifact_sha256, tool_embeddings.input_sha256,
                       tool_embeddings.token_count, tool_embeddings.embedding)
                    = (EXCLUDED.tool_version, EXCLUDED.status, EXCLUDED.card_text,
                       EXCLUDED.embedding_text, EXCLUDED.input_schema, EXCLUDED.output_fields,
                       EXCLUDED.catalog_id, EXCLUDED.catalog_version, EXCLUDED.catalog_sha256,
                       EXCLUDED.model_id, EXCLUDED.model_revision, EXCLUDED.adapter_version,
                       EXCLUDED.settings, EXCLUDED.artifact_sha256, EXCLUDED.input_sha256,
                       EXCLUDED.token_count, EXCLUDED.embedding)
            """, (row["index_id"], row["tool_name"], row["tool_version"], row["status"], row["card_text"],
                  row["embedding_text"], Jsonb(row["input_schema"]), Jsonb(row["output_fields"]),
                  row["catalog_id"], row["catalog_version"], row["catalog_sha256"], row["model_id"],
                  row["model_revision"], row["adapter_version"], Jsonb(row["settings"]), row["artifact_sha256"],
                  row["input_sha256"], row["token_count"], json.dumps(row["embedding"], allow_nan=False)))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored tool embedding differs: {row['tool_name']}")
        cursor.execute("SELECT count(*) FROM tool_embeddings WHERE index_id = %s", (rows[0]["index_id"],))
        if cursor.fetchone()[0] != len(rows):
            raise ValueError("Stored tool index contains unexpected tools.")


def get_tool_embedding_index(connection, index_id: str) -> dict:
    """Read one uniform tool collection's provenance; reject absent or mixed metadata."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT DISTINCT index_id, model_id, model_revision, adapter_version,
                   catalog_id, catalog_version, catalog_sha256, artifact_sha256, settings
            FROM tool_embeddings WHERE index_id = %s
        """, (index_id,))
        rows = cursor.fetchall()
    if len(rows) != 1:
        raise ValueError("Unknown or inconsistent tool embedding index.")
    return rows[0]


def tool_is_enabled(connection, index_id: str, tool_name: str) -> bool:
    """Check runtime eligibility in the selected collection without model inference."""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT EXISTS (SELECT 1 FROM tool_embeddings
                           WHERE index_id = %s AND tool_name = %s AND status = 'enabled')
        """, (index_id, tool_name))
        return cursor.fetchone()[0]


def search_tools_dense(connection, index_id: str, query_vector: tuple[float, ...],
                       limit: int = 10, *, include_planned: bool = False, exclude_tools: tuple[str, ...] = ()) -> list[dict]:
    """Read cosine-ranked tool cards; planned descriptions require explicit opt-in."""
    if limit < 1 or len(query_vector) != DIMENSIONS or not any(query_vector):
        raise ValueError("Expected a positive limit and a nonzero 768-dimensional query vector.")
    vector = json.dumps(query_vector, allow_nan=False)
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT tool_name, tool_version, status, card_text, input_schema, output_fields,
                   embedding <=> %s::vector AS distance
            FROM tool_embeddings
            WHERE index_id = %s AND (%s OR status = 'enabled')
              AND NOT (tool_name = ANY(%s))
            ORDER BY distance, tool_name LIMIT %s
        """, (vector, index_id, include_planned, list(exclude_tools), limit))
        return cursor.fetchall()


def search_tools_full_text(connection, index_id: str, question: str,
                           limit: int = 10, *, include_planned: bool = False, exclude_tools: tuple[str, ...] = ()) -> list[dict]:
    """Read tool cards matching any English question lexeme, with deterministic ties."""
    if limit < 1:
        raise ValueError("Result limit must be positive.")
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            WITH query AS (
                SELECT string_agg(quote_literal(term), ' | ')::tsquery AS value
                FROM unnest(tsvector_to_array(to_tsvector('english', %s))) AS terms(term)
            )
            SELECT tool_name, tool_version, status, card_text, input_schema, output_fields,
                   ts_rank_cd(to_tsvector('english', card_text), query.value) AS text_score
            FROM tool_embeddings CROSS JOIN query
            WHERE index_id = %s AND (%s OR status = 'enabled')
              AND NOT (tool_name = ANY(%s))
              AND to_tsvector('english', card_text) @@ query.value
            ORDER BY text_score DESC, tool_name LIMIT %s
        """, (question, index_id, include_planned, list(exclude_tools), limit))
        return cursor.fetchall()


def get_embedding_index(connection, index_id: str) -> dict:
    """Read the selected index metadata without committing or opening a connection."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT index_id, model_id, model_revision, dimensions, chunk_set_sha256, settings
            FROM embedding_indexes WHERE index_id = %s
        """, (index_id,))
        index = cursor.fetchone()
    if index is None:
        raise ValueError(f"Unknown embedding index: {index_id}")
    return index


def search_chunks(connection, index_id: str, query_vector: tuple[float, ...], limit: int = 5) -> list[dict]:
    """Return source-linked chunks ordered by cosine distance (lower is closer).

    Uses an existing connection without committing. An empty or unknown index
    returns no matches. The caller must use the selected index's embedding model.
    """
    if limit < 1:
        raise ValueError("Result limit must be positive.")
    if len(query_vector) != DIMENSIONS or not any(query_vector):
        raise ValueError("Query vector must have 768 dimensions and be nonzero.")
    vector = json.dumps(query_vector, allow_nan=False)

    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT c.chunk_id, c.snapshot_id, c.text, c.token_count, c.metadata,
                   s.source_id, s.title, s.url,
                   e.embedding <=> %s::vector AS distance
            FROM chunk_embeddings AS e
            JOIN chunks AS c ON c.chunk_id = e.chunk_id
            JOIN source_snapshots AS s ON s.snapshot_id = c.snapshot_id
            WHERE e.index_id = %s
            ORDER BY distance, c.chunk_id
            LIMIT %s
        """, (vector, index_id, limit))
        return cursor.fetchall()


def search_chunks_full_text(connection, index_id: str, question: str, limit: int = 5) -> list[dict]:
    """Search chunk bodies for any English lexeme from the raw question.

    Return source-linked matches by text_score descending, then chunk ID.
    Empty/stop-word queries or unknown indexes return no matches. The caller
    owns the connection and transaction; no model or database writes are used.
    """
    if limit < 1:
        raise ValueError("Result limit must be positive.")

    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            WITH query AS (
                SELECT string_agg(quote_literal(term), ' | ')::tsquery AS value
                FROM unnest(tsvector_to_array(to_tsvector('english', %s))) AS terms(term)
            )
            SELECT c.chunk_id, c.snapshot_id, c.text, c.token_count, c.metadata,
                   s.source_id, s.title, s.url,
                   ts_rank_cd(to_tsvector('english', c.text), query.value) AS text_score
            FROM chunk_embeddings AS e
            JOIN chunks AS c ON c.chunk_id = e.chunk_id
            JOIN source_snapshots AS s ON s.snapshot_id = c.snapshot_id
            CROSS JOIN query
            WHERE e.index_id = %s
              AND to_tsvector('english', c.text) @@ query.value
            ORDER BY text_score DESC, c.chunk_id
            LIMIT %s
        """, (question, index_id, limit))
        return cursor.fetchall()


def save_replica_lag_fixture(connection, fixture: dict, fixture_sha256: str) -> None:
    """Save a validated fixture immutably; the caller commits or rolls back."""
    with connection.cursor() as cursor:
        for state in fixture["states"]:
            cursor.execute("""
                INSERT INTO replica_lag_states
                    (state_id, fixture_id, fixture_version, fixture_sha256, document_state)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (state_id) DO UPDATE SET state_id = EXCLUDED.state_id
                WHERE (replica_lag_states.fixture_id, replica_lag_states.fixture_version,
                       replica_lag_states.fixture_sha256, replica_lag_states.document_state)
                    = (EXCLUDED.fixture_id, EXCLUDED.fixture_version, EXCLUDED.fixture_sha256, EXCLUDED.document_state)
            """, (state["state_id"], fixture["fixture_id"], fixture["fixture_version"],
                  fixture_sha256, fixture["document_state"]))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored replica-lag state differs: {state['state_id']}")
            for row in state["observations"]:
                cursor.execute("""
                    INSERT INTO replica_lag_observations
                        (observation_id, state_id, replica_id, replay_lag_seconds, observed_at)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (observation_id) DO UPDATE SET observation_id = EXCLUDED.observation_id
                    WHERE (replica_lag_observations.state_id, replica_lag_observations.replica_id,
                           replica_lag_observations.replay_lag_seconds, replica_lag_observations.observed_at)
                        IS NOT DISTINCT FROM (EXCLUDED.state_id, EXCLUDED.replica_id,
                                              EXCLUDED.replay_lag_seconds, EXCLUDED.observed_at)
                """, (row["observation_id"], state["state_id"], row["replica_id"],
                      row["replay_lag_seconds"], row["observed_at"]))
                if cursor.rowcount != 1:
                    raise ValueError(f"Stored replica-lag observation differs: {row['observation_id']}")


def get_replica_lag_state(connection, state_id: str) -> dict:
    """Validate the application-selected state, including states with no observations."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT state_id, fixture_id, fixture_version, fixture_sha256, document_state
            FROM replica_lag_states WHERE state_id = %s
        """, (state_id,))
        state = cursor.fetchone()
    if state is None:
        raise ValueError("Unknown replica-lag state.")
    return state


def get_replica_lag_observation(connection, state_id: str, replica_id: str) -> dict:
    """Read one exact state/resource pair and retain missing-data provenance."""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT observation_id, replay_lag_seconds, observed_at
            FROM replica_lag_observations WHERE state_id = %s AND replica_id = %s
        """, (state_id, replica_id))
        row = cursor.fetchone()
    observation_id, value, observed_at = row if row is not None else (None, None, None)
    status = "not_found" if row is None else "unavailable" if value is None else "available"
    return {"state_id": state_id, "replica_id": replica_id, "status": status,
            "observation_id": observation_id, "replay_lag_seconds": value,
            "observed_at": observed_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z") if observed_at else None}


def save_table_schema_fixture(connection, fixture: dict, fixture_sha256: str) -> None:
    """Save complete states immutably in the caller's transaction."""
    from psycopg.types.json import Jsonb

    with connection.cursor() as cursor:
        for state in fixture["states"]:
            tables = {
                table["table_name"]: {
                    "columns": table["columns"],
                    "constraints": sorted(table["constraints"], key=lambda constraint: constraint["name"]),
                }
                for table in state["tables"]
            }
            cursor.execute("""
                INSERT INTO table_schema_states
                    (state_id, fixture_id, fixture_version, fixture_sha256, document_state, tables)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (state_id) DO UPDATE SET state_id = EXCLUDED.state_id
                WHERE (table_schema_states.fixture_id, table_schema_states.fixture_version,
                       table_schema_states.fixture_sha256, table_schema_states.document_state,
                       table_schema_states.tables)
                    = (EXCLUDED.fixture_id, EXCLUDED.fixture_version, EXCLUDED.fixture_sha256,
                       EXCLUDED.document_state, EXCLUDED.tables)
            """, (state["state_id"], fixture["fixture_id"], fixture["fixture_version"],
                  fixture_sha256, fixture["document_state"], Jsonb(tables)))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored table schema state differs: {state['state_id']}")


def get_table_schema_state(connection, state_id: str) -> dict:
    """Return provenance for the application-selected schema state."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT state_id, fixture_id, fixture_version, fixture_sha256, document_state
            FROM table_schema_states WHERE state_id = %s
        """, (state_id,))
        state = cursor.fetchone()
    if state is None:
        raise ValueError("Unknown table schema state.")
    return state


def get_table_schema(connection, state_id: str, table_name: str) -> dict:
    """Return the one table's metadata from the selected frozen state."""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT tables -> %s::text FROM table_schema_states WHERE state_id = %s
        """, (table_name, state_id))
        row = cursor.fetchone()
    if row is None:
        raise ValueError("Unknown table schema state.")
    table = row[0]
    result = {"state_id": state_id, "table_name": table_name}
    if table is None:
        return {**result, "status": "not_found", "columns": [], "constraints": []}
    return {**result, "status": "available", **table}


def save_table_indexes_fixture(connection, fixture: dict, fixture_sha256: str) -> None:
    """Save each frozen index state atomically in the caller's transaction."""
    from psycopg.types.json import Jsonb

    with connection.cursor() as cursor:
        for state in fixture["states"]:
            tables = {table["table_name"]: sorted(table["indexes"], key=lambda index: index["name"])
                      for table in state["tables"]}
            cursor.execute("""
                INSERT INTO table_index_states
                    (state_id, fixture_id, fixture_version, fixture_sha256, document_state, tables)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (state_id) DO UPDATE SET state_id = EXCLUDED.state_id
                WHERE (table_index_states.fixture_id, table_index_states.fixture_version,
                       table_index_states.fixture_sha256, table_index_states.document_state,
                       table_index_states.tables)
                    = (EXCLUDED.fixture_id, EXCLUDED.fixture_version, EXCLUDED.fixture_sha256,
                       EXCLUDED.document_state, EXCLUDED.tables)
            """, (state["state_id"], fixture["fixture_id"], fixture["fixture_version"],
                  fixture_sha256, fixture["document_state"], Jsonb(tables)))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored table index state differs: {state['state_id']}")


def get_table_index_state(connection, state_id: str) -> dict:
    """Read provenance for an application-selected index state."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT state_id, fixture_id, fixture_version, fixture_sha256, document_state
            FROM table_index_states WHERE state_id = %s
        """, (state_id,))
        state = cursor.fetchone()
    if state is None:
        raise ValueError("Unknown table index state.")
    return state


def get_table_indexes(connection, state_id: str, table_name: str) -> dict:
    """Distinguish an explicit empty index list from a missing table entry."""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT tables -> %s::text FROM table_index_states WHERE state_id = %s
        """, (table_name, state_id))
        row = cursor.fetchone()
    if row is None:
        raise ValueError("Unknown table index state.")
    indexes = row[0]
    return {"state_id": state_id, "table_name": table_name,
            "status": "not_found" if indexes is None else "available",
            "indexes": [] if indexes is None else indexes}


def save_table_statistics_fixture(connection, fixture: dict, fixture_sha256: str) -> None:
    """Save immutable statistics states in the caller's transaction."""
    from psycopg.types.json import Jsonb

    with connection.cursor() as cursor:
        for state in fixture["states"]:
            tables = {table["table_name"]: {key: value for key, value in table.items() if key != "table_name"}
                      for table in state["tables"]}
            cursor.execute("""
                INSERT INTO table_statistics_states
                    (state_id, fixture_id, fixture_version, fixture_sha256, document_state, tables)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (state_id) DO UPDATE SET state_id = EXCLUDED.state_id
                WHERE (table_statistics_states.fixture_id, table_statistics_states.fixture_version,
                       table_statistics_states.fixture_sha256, table_statistics_states.document_state,
                       table_statistics_states.tables)
                    = (EXCLUDED.fixture_id, EXCLUDED.fixture_version, EXCLUDED.fixture_sha256,
                       EXCLUDED.document_state, EXCLUDED.tables)
            """, (state["state_id"], fixture["fixture_id"], fixture["fixture_version"],
                  fixture_sha256, fixture["document_state"], Jsonb(tables)))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored table statistics state differs: {state['state_id']}")


def get_table_statistics_state(connection, state_id: str) -> dict:
    """Read fixture provenance for an application-selected statistics state."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT state_id, fixture_id, fixture_version, fixture_sha256, document_state
            FROM table_statistics_states WHERE state_id = %s
        """, (state_id,))
        state = cursor.fetchone()
    if state is None:
        raise ValueError("Unknown table statistics state.")
    return state


def get_table_statistics(connection, state_id: str, table_name: str) -> dict:
    """Preserve unknown estimates, zero values and missing records separately."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT tables -> %s::text FROM table_statistics_states WHERE state_id = %s", (table_name, state_id))
        row = cursor.fetchone()
    if row is None:
        raise ValueError("Unknown table statistics state.")
    statistics = row[0]
    values = statistics if statistics is not None else dict.fromkeys(("estimated_rows", "pages", "total_bytes", "recorded_at"))
    return {"state_id": state_id, "table_name": table_name,
            "status": "not_found" if statistics is None else "available", **values}


def save_query_plans_fixture(connection, fixture: dict, fixture_sha256: str) -> None:
    """Save complete immutable states in the caller's transaction."""
    from psycopg.types.json import Jsonb

    with connection.cursor() as cursor:
        for state in fixture["states"]:
            plans = {plan["query_id"]: {key: value for key, value in plan.items() if key != "query_id"}
                     for plan in state["plans"]}
            cursor.execute("""
                INSERT INTO query_plan_states
                    (state_id, fixture_id, fixture_version, fixture_sha256, document_state, plan_origin, plans)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (state_id) DO UPDATE SET state_id = EXCLUDED.state_id
                WHERE (query_plan_states.fixture_id, query_plan_states.fixture_version,
                       query_plan_states.fixture_sha256, query_plan_states.document_state,
                       query_plan_states.plan_origin, query_plan_states.plans)
                    = (EXCLUDED.fixture_id, EXCLUDED.fixture_version, EXCLUDED.fixture_sha256,
                       EXCLUDED.document_state, EXCLUDED.plan_origin, EXCLUDED.plans)
            """, (state["state_id"], fixture["fixture_id"], fixture["fixture_version"], fixture_sha256,
                  fixture["document_state"], fixture["plan_origin"], Jsonb(plans)))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored query plan state differs: {state['state_id']}")


def get_query_plan_state(connection, state_id: str) -> dict:
    """Read provenance for the application-selected plan state."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT state_id, fixture_id, fixture_version, fixture_sha256, document_state, plan_origin
            FROM query_plan_states WHERE state_id = %s
        """, (state_id,))
        state = cursor.fetchone()
    if state is None:
        raise ValueError("Unknown query plan state.")
    return state


def get_query_plan(connection, state_id: str, query_id: str) -> dict:
    """Read the fixed parameters and full JSON plan for one query."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT plans -> %s::text FROM query_plan_states WHERE state_id = %s", (query_id, state_id))
        row = cursor.fetchone()
    if row is None:
        raise ValueError("Unknown query plan state.")
    result = {"state_id": state_id, "query_id": query_id}
    if row[0] is None:
        return {**result, "status": "not_found", "parameters": None, "plan": None, "recorded_at": None}
    return {**result, "status": "available", **row[0]}


def save_backup_runs_fixture(connection, fixture: dict, fixture_sha256: str) -> None:
    """Save immutable backup states atomically in the caller's transaction."""
    from psycopg.types.json import Jsonb

    with connection.cursor() as cursor:
        for state in fixture["states"]:
            runs = {row["job_id"] + "/" + row["run_date"]: {
                key: value for key, value in row.items() if key not in ("job_id", "run_date")
            } for row in state["runs"]}
            cursor.execute("""
                INSERT INTO backup_run_states
                    (state_id, fixture_id, fixture_version, fixture_sha256, document_state, record_origin, runs)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (state_id) DO UPDATE SET state_id = EXCLUDED.state_id
                WHERE (backup_run_states.fixture_id, backup_run_states.fixture_version,
                       backup_run_states.fixture_sha256, backup_run_states.document_state,
                       backup_run_states.record_origin, backup_run_states.runs)
                    = (EXCLUDED.fixture_id, EXCLUDED.fixture_version, EXCLUDED.fixture_sha256,
                       EXCLUDED.document_state, EXCLUDED.record_origin, EXCLUDED.runs)
            """, (state["state_id"], fixture["fixture_id"], fixture["fixture_version"], fixture_sha256,
                  fixture["document_state"], fixture["record_origin"], Jsonb(runs)))
            if cursor.rowcount != 1:
                raise ValueError(f"Stored backup run state differs: {state['state_id']}")


def get_backup_run_state(connection, state_id: str) -> dict:
    """Read provenance for the selected backup state."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT state_id, fixture_id, fixture_version, fixture_sha256, document_state, record_origin
            FROM backup_run_states WHERE state_id = %s
        """, (state_id,))
        state = cursor.fetchone()
    if state is None:
        raise ValueError("Unknown backup run state.")
    return state


def get_backup_run(connection, state_id: str, job_id: str, run_date: str) -> dict:
    """Read one exact job/date record, preserving missing fields."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT runs -> %s::text FROM backup_run_states WHERE state_id = %s",
                       (job_id + "/" + run_date, state_id))
        row = cursor.fetchone()
    if row is None:
        raise ValueError("Unknown backup run state.")
    result = {"state_id": state_id, "job_id": job_id, "run_date": run_date}
    if row[0] is None:
        return {**result, "status": "not_found", **dict.fromkeys((
            "run_id", "started_at", "completed_at", "snapshot_reference_time", "exit_status",
            "archive_bytes", "archive_sha256", "integrity_check",
        ))}
    return {**result, **row[0]}


def get_source_context_evidence(connection, index_id: str, snapshot_id: str, chunk_id: str) -> dict | None:
    """Read supporting source text within the selected document index."""
    from psycopg.rows import dict_row

    with connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT s.source_id, s.sha256 AS source_sha256, c.text
            FROM chunks c JOIN source_snapshots s USING (snapshot_id)
            JOIN chunk_embeddings e USING (chunk_id)
            WHERE e.index_id = %s AND c.snapshot_id = %s AND c.chunk_id = %s
        """, (index_id, snapshot_id, chunk_id))
        return cursor.fetchone()
