"""Read a frozen plan for an allowlisted Atlas query."""

from rag_workflow_lab.store import get_query_plan, get_query_plan_state


QUERY_IDS = ("Q-ATLAS-CUSTOMER-LOOKUP", "Q-ATLAS-DEVICE-RANGE", "Q-ATLAS-UNBILLED")
TOOL_VERSION = "explain_query_v1"
TOOL_DEFINITION = {
    "type": "function",
    "name": "explain_query",
    "description": (
        "Read the recorded EXPLAIN plan for an allowlisted query in the selected sandbox state. "
        "It identifies scanned relations and gives each plan node's estimated output rows "
        "after its conditions are applied."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "query_id": {
                "type": "string", "enum": list(QUERY_IDS),
                "description": "Allowlisted Atlas query ID; parameter values are fixed by the selected state.",
            },
        },
        "required": ["query_id"],
        "additionalProperties": False,
    },
    "strict": True,
}


def make_explain_query(connection, state_id: str):
    """Bind a read-only connection and a known state."""
    if not connection.read_only:
        raise ValueError("Query plan inspection requires a read-only connection.")
    get_query_plan_state(connection, state_id)

    def explain_query(query_id: str) -> dict:
        if query_id not in QUERY_IDS:
            raise ValueError("Expected an allowlisted Atlas query ID.")
        return get_query_plan(connection, state_id, query_id)

    return explain_query
