"""Bounded additional tools followed by one joint document/tool sufficiency check."""

from rag_workflow_lab.evidence import MIXED_PROMPT_VERSION, QUOTE_CHECK_VERSION, assess_mixed_evidence
from rag_workflow_lab.llm import build_mixed_answer_input
from rag_workflow_lab.store import get_replica_lag_state
from rag_workflow_lab.tool_retrieval import TOOL_LIMIT, rank_tools
from rag_workflow_lab.tool_selection import execute_selected_tools, select_tools
from rag_workflow_lab.tools.database import TOOL_DEFINITION, TOOL_VERSION, make_get_replica_lag
from rag_workflow_lab.tracing import finish_span, start_span


WORKFLOW_VERSION = "enhanced_tools_v1"
ANSWER_PROMPT_VERSION = "answer_tools_v1"


def prepare_tool_context(connection, embedder, client, generator, question: str, documents: dict,
                         tool_index_id: str, replica_state_id: str, *, writer=None, trace_id=None) -> dict:
    """A rejected document gate empties documents only; additional tools still run."""
    state = get_replica_lag_state(connection, replica_state_id)
    registry = {"get_replica_lag": {"definition": TOOL_DEFINITION, "version": TOOL_VERSION,
                                   "function": make_get_replica_lag(connection, replica_state_id),
                                   "provenance": {"data_classification": "synthetic", **state}}}
    inputs = {"question": question, "index_id": tool_index_id, "limit": TOOL_LIMIT,
              "exclude_tools": ["search_documents"], "include_planned": False}
    span_id = start_span(writer, trace_id, "retrieval", "tool_discovery", inputs) if writer is not None else None
    try:
        ranked = rank_tools(connection, embedder, tool_index_id, question, exclude_tools=("search_documents",))
        query = ranked.pop("query")
        candidates = ranked["hybrid"][:TOOL_LIMIT]
    except Exception as exc:
        if writer is not None:
            finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Tool discovery failed."})
        raise
    if writer is not None:
        finish_span(writer, span_id, outputs={"rankings": ranked, "candidates": candidates,
                                            "query_input_sha256": query.input_sha256, "token_count": query.token_count})
    selection = select_tools(client, generator, question, documents["context"], candidates, registry,
                             documents["evidence_check"], writer=writer, trace_id=trace_id)
    prepared = {**documents, "workflow_version": WORKFLOW_VERSION,
                "document_gate": documents["evidence_check"], "tool_candidates": candidates,
                "tool_selection": selection, "tool_results": []}
    if not selection["ok"]:
        return {**prepared, "context": [], "evidence_check": {"allowed": False, "decision": "error",
                                                              "error": selection["error"]}}
    results = execute_selected_tools(selection, registry, writer=writer, trace_id=trace_id)
    prompt, sources = build_mixed_answer_input(question, documents["context"], results)
    inputs = {"question": question, "source_labels": [source["label"] for source in sources],
              "document_gate": prepared["document_gate"], "prompt_version": MIXED_PROMPT_VERSION,
              "quote_validation": QUOTE_CHECK_VERSION}
    span_id = start_span(writer, trace_id, "validation", "combined_evidence_check", inputs) if writer is not None else None
    try:
        check = assess_mixed_evidence(question, sources, client=client, generator=generator,
                                      writer=writer, trace_id=trace_id, parent_span_id=span_id)
    except Exception as exc:
        if writer is not None:
            finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Joint evidence check failed."})
        raise
    if writer is not None:
        error = {"type": "EvidenceCheckError", "message": "Joint evidence check failed validation."} if check["decision"] == "error" else None
        finish_span(writer, span_id, outputs=check, error=error)
    return {**prepared, "context": documents["context"] if check["allowed"] else [],
            "tool_results": results, "evidence_sources": sources, "answer_prompt": prompt, "evidence_check": check}
