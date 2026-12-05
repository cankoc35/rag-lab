"""Store versioned synthetic backup run records using raw SQL."""

from alembic import op


revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE backup_run_states (
            state_id TEXT PRIMARY KEY CHECK (btrim(state_id) <> ''),
            fixture_id TEXT NOT NULL,
            fixture_version TEXT NOT NULL,
            fixture_sha256 TEXT NOT NULL CHECK (fixture_sha256 ~ '^[0-9a-f]{64}$'),
            document_state TEXT NOT NULL,
            record_origin TEXT NOT NULL CHECK (record_origin = 'authored'),
            runs JSONB NOT NULL CHECK (jsonb_typeof(runs) = 'object')
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE backup_run_states")
