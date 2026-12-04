"""Validate and import one frozen synthetic table index fixture."""

import argparse
import json
from pathlib import Path

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import save_table_indexes_fixture
from rag_workflow_lab.table_fixtures import load_table_fixture, nonempty_text
from rag_workflow_lab.tools.table_schema import is_table_name


ROOT = Path(__file__).resolve().parents[1]
INDEX_FIELDS = {"name", "method", "key_columns", "predicate", "unique", "valid"}


def validate_table(table: dict) -> None:
    if (not isinstance(table, dict) or set(table) != {"table_name", "indexes"}
            or not is_table_name(table["table_name"]) or not isinstance(table["indexes"], list)):
        raise ValueError("Invalid table index entry.")
    names = set()
    for index in table["indexes"]:
        if (not isinstance(index, dict) or set(index) != INDEX_FIELDS
                or not nonempty_text(index["name"]) or index["name"] in names
                or not nonempty_text(index["method"])
                or not isinstance(index["key_columns"], list) or not index["key_columns"]
                or not all(nonempty_text(column) for column in index["key_columns"])
                or (index["predicate"] is not None and not nonempty_text(index["predicate"]))
                or type(index["unique"]) is not bool or type(index["valid"]) is not bool):
            raise ValueError(f"Invalid or duplicate index in {table['table_name']}.")
        names.add(index["name"])


def load_fixture(path: Path) -> tuple[dict, str]:
    return load_table_fixture(path, validate_table)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=ROOT / "data/sandbox/table_indexes_v1.json")
    args = parser.parse_args(argv)
    try:
        fixture, digest = load_fixture(args.fixture)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Table index fixture is invalid: {exc}\n")
    import psycopg

    try:
        with psycopg.connect(**load_database_settings().connect_kwargs(), options="-c statement_timeout=5000") as connection:
            save_table_indexes_fixture(connection, fixture, digest)
    except (psycopg.Error, ValueError):
        parser.exit(2, "Table index import failed; no changes committed. Check schema, settings and fixture conflicts.\n")
    tables = [table for state in fixture["states"] for table in state["tables"]]
    print(json.dumps({"status": "imported", "fixture_sha256": digest, "states": len(fixture["states"]),
                      "tables": len(tables), "indexes": sum(len(table["indexes"]) for table in tables)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
