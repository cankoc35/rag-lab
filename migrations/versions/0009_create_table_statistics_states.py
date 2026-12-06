"""Store frozen synthetic table statistics using raw SQL."""

from alembic import op


revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE table_statistics_states (
            state_id TEXT PRIMARY KEY CHECK (btrim(state_id) <> ''),
            fixture_id TEXT NOT NULL,
            fixture_version TEXT NOT NULL,
            fixture_sha256 TEXT NOT NULL CHECK (fixture_sha256 ~ '^[0-9a-f]{64}$'),
            document_state TEXT NOT NULL,
            tables JSONB NOT NULL CHECK (jsonb_typeof(tables) = 'object')
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE table_statistics_states")
