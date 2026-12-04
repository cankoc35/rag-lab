"""Inspect one table in an application-selected frozen schema state."""

import re

from rag_workflow_lab.store import get_table_schema, get_table_schema_state


TOOL_VERSION = "inspect_table_schema_v1"
TOOL_DEFINITION = {
    "type": "function",
    "name": "inspect_table_schema",
    "description": "Return the columns and constraints of one table in the selected sandbox schema.",
    "parameters": {
        "type": "object",
        "properties": {
            "table_name": {"type": "string", "description": "Schema-qualified table name, for example atlas_app.orders."},
        },
        "required": ["table_name"],
        "additionalProperties": False,
    },
    "strict": True,
}
TABLE_NAME = re.compile(r"[a-z_][a-z_0-9]*\.[a-z_][a-z_0-9]*")


def is_table_name(value: object) -> bool:
    return isinstance(value, str) and TABLE_NAME.fullmatch(value) is not None


def make_inspect_table_schema(connection, state_id: str):
    """Bind a read-only connection and a known state to the tool callable."""
    if not connection.read_only:
        raise ValueError("Schema inspection requires a read-only connection.")
    get_table_schema_state(connection, state_id)

    def inspect_table_schema(table_name: str) -> dict:
        if not is_table_name(table_name):
            raise ValueError("Expected a lower-case schema-qualified table name.")
        return get_table_schema(connection, state_id, table_name)

    return inspect_table_schema
