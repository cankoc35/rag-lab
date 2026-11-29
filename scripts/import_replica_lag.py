"""Validate and import one frozen synthetic replica-lag fixture in one transaction."""

import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
import math
from pathlib import Path

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import save_replica_lag_fixture


ROOT = Path(__file__).resolve().parents[1]


def load_fixture(path: Path) -> tuple[dict, str]:
    """Validate the fixed fixture format before opening a database connection."""
    raw = path.read_bytes()
    fixture = json.loads(raw)
    if (set(fixture) != {"schema_version", "fixture_id", "fixture_version", "data_classification",
                         "document_state", "metric", "unit", "states"}
            or fixture["schema_version"] != 1 or fixture["data_classification"] != "synthetic"
            or fixture["metric"] != "reported_replay_lag" or fixture["unit"] != "seconds"
            or any(not isinstance(fixture[key], str) or not fixture[key].strip()
                   for key in ("fixture_id", "fixture_version", "document_state"))
            or not isinstance(fixture["states"], list) or not fixture["states"]):
        raise ValueError("Invalid replica-lag fixture header.")
    state_ids, observation_ids, resource_keys = set(), set(), set()
    for state in fixture["states"]:
        if (set(state) != {"state_id", "observations"} or not isinstance(state["state_id"], str)
                or not state["state_id"].strip() or state["state_id"] in state_ids
                or not isinstance(state["observations"], list)):
            raise ValueError("Invalid or duplicate replica-lag state.")
        state_ids.add(state["state_id"])
        for row in state["observations"]:
            if (set(row) != {"observation_id", "replica_id", "replay_lag_seconds", "observed_at"}
                    or any(not isinstance(row[key], str) or not row[key].strip()
                           for key in ("observation_id", "replica_id", "observed_at"))):
                raise ValueError("Invalid replica-lag observation fields.")
            key = (state["state_id"], row["replica_id"])
            if row["observation_id"] in observation_ids or key in resource_keys:
                raise ValueError("Duplicate replica-lag observation ID or state/replica pair.")
            observation_ids.add(row["observation_id"])
            resource_keys.add(key)
            value = row["replay_lag_seconds"]
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
                raise ValueError("Replica lag must be a finite nonnegative number or null.")
            if datetime.fromisoformat(row["observed_at"].replace("Z", "+00:00")).utcoffset() != timedelta(0):
                raise ValueError("Observation timestamps must use UTC.")
    return fixture, sha256(raw).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=ROOT / "data/sandbox/replica_lag_v1.json")
    args = parser.parse_args(argv)
    try:
        fixture, digest = load_fixture(args.fixture)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Replica-lag fixture is invalid: {exc}\n")
    import psycopg

    try:
        with psycopg.connect(**load_database_settings().connect_kwargs(), options="-c statement_timeout=5000") as connection:
            save_replica_lag_fixture(connection, fixture, digest)
    except (psycopg.Error, ValueError):
        parser.exit(2, "Replica-lag import failed; no changes committed. Check schema, settings and fixture conflicts.\n")
    print(json.dumps({"status": "imported", "fixture_sha256": digest, "states": len(fixture["states"]),
                      "observations": sum(len(state["observations"]) for state in fixture["states"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
