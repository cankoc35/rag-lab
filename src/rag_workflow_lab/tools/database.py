"""Read a frozen replica-lag observation through an application-bound tool."""

from rag_workflow_lab.store import get_replica_lag_observation, get_replica_lag_state
from rag_workflow_lab.tracing import finish_span, start_span


TOOL_VERSION = "get_replica_lag_v1"
TOOL_DEFINITION = {
    "type": "function", "name": "get_replica_lag",
    "description": "Read the reported replay lag in seconds for one replica in the selected observation state.",
    "parameters": {
        "type": "object",
        "properties": {"replica_id": {"type": "string", "description": "Logical replica identifier from the inventory."}},
        "required": ["replica_id"], "additionalProperties": False,
    },
    "strict": True,
}


def make_get_replica_lag(connection, state_id: str, *, writer=None, trace_id=None):
    """Bind a known state and read-only connection; the caller owns resources/trace."""
    if not connection.read_only:
        raise ValueError("Replica-lag tools require a read-only connection.")
    if writer is not None and (writer is connection or not writer.autocommit or trace_id is None):
        raise ValueError("Tracing requires a separate autocommit writer and a trace ID.")
    state = get_replica_lag_state(connection, state_id)

    def get_replica_lag(replica_id: str) -> dict:
        if not isinstance(replica_id, str) or not replica_id.strip():
            raise ValueError("Replica ID must be a nonempty string.")
        span_id = None
        if writer is not None:
            span_id = start_span(writer, trace_id, "tool", "get_replica_lag", {
                "version": TOOL_VERSION, "arguments": {"replica_id": replica_id}, "state": state,
            })
        try:
            result = get_replica_lag_observation(connection, state_id, replica_id)
        except Exception as exc:
            if writer is not None:
                finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Replica-lag lookup failed."})
            raise
        if writer is not None:
            finish_span(writer, span_id, outputs=result)
        return result

    return get_replica_lag
