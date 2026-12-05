"""Store versioned synthetic EXPLAIN plans using raw SQL."""

from alembic import op


revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE query_plan_states (
            state_id TEXT PRIMARY KEY CHECK (btrim(state_id) <> ''),
            fixture_id TEXT NOT NULL,
            fixture_version TEXT NOT NULL,
            fixture_sha256 TEXT NOT NULL CHECK (fixture_sha256 ~ '^[0-9a-f]{64}$'),
            document_state TEXT NOT NULL,
            plan_origin TEXT NOT NULL CHECK (plan_origin = 'authored'),
            plans JSONB NOT NULL CHECK (jsonb_typeof(plans) = 'object')
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE query_plan_states")
