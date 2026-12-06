"""Validate and import one frozen synthetic table-statistics fixture."""

import argparse
from datetime import datetime
import json
import math
from pathlib import Path

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import save_table_statistics_fixture
from rag_workflow_lab.table_fixtures import load_table_fixture
from rag_workflow_lab.tools.table_schema import is_table_name


ROOT = Path(__file__).resolve().parents[1]
FIELDS = {"table_name", "estimated_rows", "pages", "total_bytes", "recorded_at"}


def validate_table(table: dict) -> None:
    if not isinstance(table, dict) or set(table) != FIELDS or not is_table_name(table["table_name"]):
        raise ValueError("Invalid table statistics entry.")
    estimate = table["estimated_rows"]
    if estimate is not None and (type(estimate) not in (int, float) or not math.isfinite(estimate) or estimate < 0):
        raise ValueError("Row estimates must be finite and nonnegative, or null when unknown.")
    for field in ("pages", "total_bytes"):
        if type(table[field]) is not int or table[field] < 0:
            raise ValueError(f"{field} must be a nonnegative integer.")
    captured = table["recorded_at"]
    if not isinstance(captured, str) or not captured.endswith("Z"):
        raise ValueError("recorded_at must be a UTC timestamp ending in Z.")
    datetime.fromisoformat(captured)


def load_fixture(path: Path) -> tuple[dict, str]:
    return load_table_fixture(path, validate_table)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=ROOT / "data/sandbox/table_statistics_v1.json")
    args = parser.parse_args(argv)
    try:
        fixture, digest = load_fixture(args.fixture)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Table statistics fixture is invalid: {exc}\n")
    import psycopg

    try:
        with psycopg.connect(**load_database_settings().connect_kwargs(), options="-c statement_timeout=5000") as connection:
            save_table_statistics_fixture(connection, fixture, digest)
    except (psycopg.Error, ValueError):
        parser.exit(2, "Table statistics import failed; no changes committed. Check schema, settings and fixture conflicts.\n")
    print(json.dumps({"status": "imported", "fixture_sha256": digest, "states": len(fixture["states"]),
                      "records": sum(len(state["tables"]) for state in fixture["states"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
