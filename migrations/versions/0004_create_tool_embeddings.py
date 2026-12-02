"""Store versioned tool cards and embeddings separately from document chunks."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE tool_embeddings (
            index_id TEXT NOT NULL CHECK (btrim(index_id) <> ''),
            tool_name TEXT NOT NULL CHECK (btrim(tool_name) <> ''),
            tool_version TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('enabled', 'planned')),
            card_text TEXT NOT NULL,
            embedding_text TEXT NOT NULL,
            input_schema JSONB NOT NULL CHECK (jsonb_typeof(input_schema) = 'object'),
            output_fields JSONB NOT NULL CHECK (jsonb_typeof(output_fields) = 'array'),
            catalog_id TEXT NOT NULL,
            catalog_version TEXT NOT NULL,
            catalog_sha256 TEXT NOT NULL CHECK (catalog_sha256 ~ '^[0-9a-f]{64}$'),
            model_id TEXT NOT NULL,
            model_revision TEXT NOT NULL,
            adapter_version TEXT NOT NULL,
            settings JSONB NOT NULL CHECK (jsonb_typeof(settings) = 'object'),
            artifact_sha256 TEXT NOT NULL CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
            input_sha256 TEXT NOT NULL CHECK (input_sha256 ~ '^[0-9a-f]{64}$'),
            token_count INTEGER NOT NULL CHECK (token_count > 0),
            embedding vector(768) NOT NULL,
            PRIMARY KEY (index_id, tool_name)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE tool_embeddings")
