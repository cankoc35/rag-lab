"""Create frozen synthetic replica-lag states and observations using raw SQL."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE replica_lag_states (
            state_id TEXT PRIMARY KEY CHECK (btrim(state_id) <> ''),
            fixture_id TEXT NOT NULL,
            fixture_version TEXT NOT NULL,
            fixture_sha256 TEXT NOT NULL CHECK (fixture_sha256 ~ '^[0-9a-f]{64}$'),
            document_state TEXT NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE replica_lag_observations (
            observation_id TEXT PRIMARY KEY CHECK (btrim(observation_id) <> ''),
            state_id TEXT NOT NULL REFERENCES replica_lag_states (state_id),
            replica_id TEXT NOT NULL CHECK (btrim(replica_id) <> ''),
            replay_lag_seconds DOUBLE PRECISION CHECK (
                replay_lag_seconds >= 0 AND replay_lag_seconds < 'Infinity'::DOUBLE PRECISION
            ),
            observed_at TIMESTAMPTZ NOT NULL CHECK (isfinite(observed_at)),
            UNIQUE (state_id, replica_id)
        )
    """)


def downgrade() -> None:
    op.execute("DROP TABLE replica_lag_observations")
    op.execute("DROP TABLE replica_lag_states")
