"""Validate and import one frozen synthetic table schema fixture."""

import argparse
import json
from pathlib import Path

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import save_table_schema_fixture
from rag_workflow_lab.table_fixtures import load_table_fixture, nonempty_text
from rag_workflow_lab.tools.table_schema import is_table_name


ROOT = Path(__file__).resolve().parents[1]
CONSTRAINT_TYPES = ("primary_key", "foreign_key", "unique", "check")


def validate_table(table: dict) -> None:
    if (not isinstance(table, dict) or set(table) != {"table_name", "columns", "constraints"}
            or not is_table_name(table["table_name"]) or not isinstance(table["columns"], list)
            or not table["columns"] or not isinstance(table["constraints"], list)):
        raise ValueError("Invalid table schema entry.")
    columns, constraints = set(), set()
    for column in table["columns"]:
        if (not isinstance(column, dict) or set(column) != {"name", "data_type", "nullable", "default"}
                or not nonempty_text(column["name"]) or column["name"] in columns
                or not nonempty_text(column["data_type"]) or type(column["nullable"]) is not bool
                or (column["default"] is not None and not nonempty_text(column["default"]))):
            raise ValueError(f"Invalid or duplicate column in {table['table_name']}.")
        columns.add(column["name"])
    for constraint in table["constraints"]:
        if (not isinstance(constraint, dict) or set(constraint) != {"name", "type", "definition"}
                or not nonempty_text(constraint["name"]) or constraint["name"] in constraints
                or constraint["type"] not in CONSTRAINT_TYPES or not nonempty_text(constraint["definition"])):
            raise ValueError(f"Invalid or duplicate constraint in {table['table_name']}.")
        constraints.add(constraint["name"])


def load_fixture(path: Path) -> tuple[dict, str]:
    """Check the fixture shape before opening a database connection."""
    return load_table_fixture(path, validate_table)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=ROOT / "data/sandbox/table_schema_v1.json")
    args = parser.parse_args(argv)
    try:
        fixture, digest = load_fixture(args.fixture)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Table schema fixture is invalid: {exc}\n")
    import psycopg

    try:
        with psycopg.connect(**load_database_settings().connect_kwargs(), options="-c statement_timeout=5000") as connection:
            save_table_schema_fixture(connection, fixture, digest)
    except (psycopg.Error, ValueError):
        parser.exit(2, "Table schema import failed; no changes committed. Check schema, settings and fixture conflicts.\n")
    print(json.dumps({"status": "imported", "fixture_sha256": digest, "states": len(fixture["states"]),
                      "tables": sum(len(state["tables"]) for state in fixture["states"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
