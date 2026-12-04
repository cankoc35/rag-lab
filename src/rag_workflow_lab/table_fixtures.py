"""Read the common envelope for frozen table-metadata fixtures."""

from collections.abc import Callable
from hashlib import sha256
import json
from pathlib import Path


def nonempty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def load_table_fixture(path: Path, validate_table: Callable[[dict], None]) -> tuple[dict, str]:
    """Validate fixture metadata, state IDs and per-state table names before import."""
    raw = path.read_bytes()
    fixture = json.loads(raw)
    fields = {"schema_version", "fixture_id", "fixture_version", "data_classification", "document_state", "states"}
    if (not isinstance(fixture, dict) or set(fixture) != fields
            or type(fixture["schema_version"]) is not int or fixture["schema_version"] != 1
            or fixture["data_classification"] != "synthetic"
            or not all(nonempty_text(fixture[key]) for key in ("fixture_id", "fixture_version", "document_state"))
            or not isinstance(fixture["states"], list) or not fixture["states"]):
        raise ValueError("Invalid table fixture header.")
    state_ids = set()
    for state in fixture["states"]:
        if (not isinstance(state, dict) or set(state) != {"state_id", "tables"}
                or not nonempty_text(state["state_id"]) or state["state_id"] in state_ids
                or not isinstance(state["tables"], list)):
            raise ValueError("Invalid or duplicate table fixture state.")
        state_ids.add(state["state_id"])
        table_names = set()
        for table in state["tables"]:
            validate_table(table)
            if table["table_name"] in table_names:
                raise ValueError(f"Duplicate table in {state['state_id']}: {table['table_name']}")
            table_names.add(table["table_name"])
    return fixture, sha256(raw).hexdigest()
