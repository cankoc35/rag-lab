"""Read one table's statistics from an application-selected frozen state."""

from rag_workflow_lab.store import get_table_statistics, get_table_statistics_state
from rag_workflow_lab.tools.table_schema import is_table_name


TOOL_VERSION = "get_table_statistics_v1"
TOOL_DEFINITION = {
    "type": "function",
    "name": "get_table_statistics",
    "description": (
        "Read recorded statistics for a named sandbox table. "
        "The row estimate covers the entire table before any query-specific filters. "
        "The result also includes estimated pages, total bytes and capture time."
    ),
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


def make_get_table_statistics(connection, state_id: str):
    """Bind a read-only connection and a known state; callers own the connection."""
    if not connection.read_only:
        raise ValueError("Table statistics require a read-only connection.")
    get_table_statistics_state(connection, state_id)

    def read_table_statistics(table_name: str) -> dict:
        if not is_table_name(table_name):
            raise ValueError("Expected a lower-case schema-qualified table name.")
        return get_table_statistics(connection, state_id, table_name)

    return read_table_statistics
