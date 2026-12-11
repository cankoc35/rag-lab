"""Read the saved trace for an evaluation attempt."""

from rag_workflow_lab.evaluation.metrics import priced_tokens


def read_attempt(writer, run_id: str, policy: str, question_id: str, elapsed_seconds: float) -> dict | None:
    """Summarize a finalized trace while keeping its original answer and ID."""
    row = writer.execute("""
        SELECT trace_id, status, final_answer, configuration, error FROM traces
        WHERE run_id = %s AND workflow = %s AND question_id = %s
        """, (run_id, policy, question_id)).fetchone()
    if row is None:
        return None
    trace_id, status, answer, configuration, error = row
    spans = writer.execute("""
        SELECT kind, name, status, usage, inputs, outputs,
               EXTRACT(EPOCH FROM finished_at - started_at)::double precision
        FROM spans
        WHERE trace_id = %s ORDER BY started_at, span_id
        """, (trace_id,)).fetchall()

    calls, tools = [], []
    for kind, name, span_status, usage, inputs, outputs, seconds in spans:
        if kind == "llm":
            calls.append({"name": name, "status": span_status, "elapsed_seconds": seconds, "usage": usage,
                          "priced_tokens": priced_tokens(usage) if usage is not None else None})
        elif kind == "tool":
            tools.append({"name": name, "status": span_status, "elapsed_seconds": seconds,
                          "arguments": inputs.get("arguments"), "output": outputs})
    return {
        "trace_id": str(trace_id), "status": status, "answer": answer, "configuration": configuration, "error": error,
        "workflow": configuration.get("router", {}).get("selected_workflow") if policy == "routed" else policy,
        "elapsed_seconds": elapsed_seconds, "model_calls": calls, "tools": tools,
    }
