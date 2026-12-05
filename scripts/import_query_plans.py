"""Validate and atomically import authored synthetic EXPLAIN JSON plans."""

import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
import math
from pathlib import Path

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import save_query_plans_fixture
from rag_workflow_lab.table_fixtures import nonempty_text
from rag_workflow_lab.tools.query_plan import QUERY_IDS


ROOT = Path(__file__).resolve().parents[1]
PARAMETERS = {
    "Q-ATLAS-CUSTOMER-LOOKUP": {"$1", "$2"},
    "Q-ATLAS-DEVICE-RANGE": {"$1", "$2", "$3"},
    "Q-ATLAS-UNBILLED": {"$1"},
}


def validate_node(node: dict) -> None:
    """Check every plan node and reject actual-runtime fields in plain plans."""
    if not isinstance(node, dict) or not nonempty_text(node.get("Node Type")):
        raise ValueError("A plan node needs a Node Type.")
    for key in ("Startup Cost", "Total Cost", "Plan Rows", "Plan Width"):
        value = node.get(key)
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("Plan estimates must be finite nonnegative numbers.")
    if node["Startup Cost"] > node["Total Cost"] or any(key.startswith("Actual ") for key in node):
        raise ValueError("Expected a plain estimated plan.")
    children = node.get("Plans", [])
    if not isinstance(children, list):
        raise ValueError("Plans must be a list.")
    for child in children:
        validate_node(child)


def load_fixture(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes()
    fixture = json.loads(raw)
    fields = {"schema_version", "fixture_id", "fixture_version", "data_classification", "document_state", "plan_origin", "states"}
    if (not isinstance(fixture, dict) or set(fixture) != fields
            or type(fixture["schema_version"]) is not int or fixture["schema_version"] != 1
            or fixture["data_classification"] != "synthetic" or fixture["plan_origin"] != "authored"
            or not all(nonempty_text(fixture[key]) for key in ("fixture_id", "fixture_version", "document_state"))
            or not isinstance(fixture["states"], list) or not fixture["states"]):
        raise ValueError("Invalid query plan fixture header.")
    states = set()
    for state in fixture["states"]:
        if (not isinstance(state, dict) or set(state) != {"state_id", "plans"}
                or not nonempty_text(state["state_id"]) or state["state_id"] in states
                or not isinstance(state["plans"], list)):
            raise ValueError("Invalid or duplicate query plan state.")
        states.add(state["state_id"])
        queries = set()
        for row in state["plans"]:
            if (not isinstance(row, dict) or set(row) != {"query_id", "parameters", "plan", "recorded_at"}
                    or row["query_id"] not in QUERY_IDS or row["query_id"] in queries
                    or not isinstance(row["parameters"], dict) or set(row["parameters"]) != PARAMETERS[row["query_id"]]
                    or not all(type(value) is int or nonempty_text(value) for value in row["parameters"].values())
                    or not nonempty_text(row["recorded_at"])):
                raise ValueError("Invalid or duplicate query plan record.")
            queries.add(row["query_id"])
            if datetime.fromisoformat(row["recorded_at"].replace("Z", "+00:00")).utcoffset() != timedelta(0):
                raise ValueError("Plan timestamps must use UTC.")
            if (not isinstance(row["plan"], list) or len(row["plan"]) != 1
                    or not isinstance(row["plan"][0], dict) or set(row["plan"][0]) != {"Plan"}):
                raise ValueError("Expected one plain EXPLAIN JSON plan.")
            validate_node(row["plan"][0]["Plan"])
    return fixture, sha256(raw).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=ROOT / "data/sandbox/query_plans_v1.json")
    args = parser.parse_args(argv)
    try:
        fixture, digest = load_fixture(args.fixture)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Query plan fixture is invalid: {exc}\n")
    import psycopg

    try:
        with psycopg.connect(**load_database_settings().connect_kwargs(), options="-c statement_timeout=5000") as connection:
            save_query_plans_fixture(connection, fixture, digest)
    except (psycopg.Error, ValueError):
        parser.exit(2, "Query plan import failed; no changes committed. Check schema, settings and fixture conflicts.\n")
    print(json.dumps({"status": "imported", "fixture_sha256": digest, "states": len(fixture["states"]),
                      "plans": sum(len(state["plans"]) for state in fixture["states"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
