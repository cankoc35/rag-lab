"""List one table's indexes from an application-selected frozen state."""

from rag_workflow_lab.store import get_table_index_state, get_table_indexes
from rag_workflow_lab.tools.table_schema import is_table_name


TOOL_VERSION = "list_table_indexes_v1"
TOOL_DEFINITION = {
    "type": "function",
    "name": "list_table_indexes",
    "description": "List the index metadata for one table in the selected sandbox state.",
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


def make_list_table_indexes(connection, state_id: str):
    """Bind a read-only connection and known state; callers own those resources."""
    if not connection.read_only:
        raise ValueError("Table index listing requires a read-only connection.")
    get_table_index_state(connection, state_id)

    def list_table_indexes(table_name: str) -> dict:
        if not is_table_name(table_name):
            raise ValueError("Expected a lower-case schema-qualified table name.")
        return get_table_indexes(connection, state_id, table_name)

    return list_table_indexes
