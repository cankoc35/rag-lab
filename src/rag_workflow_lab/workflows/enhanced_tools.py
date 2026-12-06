"""Execute bounded additional tools and assemble the answer sources."""

from rag_workflow_lab.llm import build_mixed_answer_input
from rag_workflow_lab.store import (
    get_backup_run_state, get_query_plan_state, get_replica_lag_state, get_table_index_state, get_table_schema_state,
    get_table_statistics_state,
)
from rag_workflow_lab.tool_retrieval import TOOL_LIMIT, rank_tools
from rag_workflow_lab.tool_selection import execute_selected_tools, select_tools
from rag_workflow_lab.tools import backup_run, database, query_plan, table_indexes, table_schema, table_statistics
from rag_workflow_lab.tracing import finish_span, start_span


ANSWER_PROMPT_VERSION = "answer_tools_v1"


def tool_workflow_version(schema_state_id: str | None, table_index_state_id: str | None = None,
                          plan_state_id: str | None = None, backup_state_id: str | None = None,
                          statistics_state_id: str | None = None) -> str:
    if statistics_state_id is not None:
        return "enhanced_tools_v8"
    if backup_state_id is not None:
        return "enhanced_tools_v7"
    if plan_state_id is not None:
        return "enhanced_tools_v5"
    if table_index_state_id is not None:
        return "enhanced_tools_v4"
    return "enhanced_tools_v2" if schema_state_id is None else "enhanced_tools_v3"


def excluded_tools(replica_state_id: str | None, schema_state_id: str | None,
                   table_index_state_id: str | None = None, plan_state_id: str | None = None,
                   backup_state_id: str | None = None, statistics_state_id: str | None = None) -> tuple[str, ...]:
    excluded = ["search_documents"]
    if replica_state_id is None:
        excluded.append("get_replica_lag")
    if schema_state_id is None:
        excluded.append("inspect_table_schema")
    if table_index_state_id is None:
        excluded.append("list_table_indexes")
    if plan_state_id is None:
        excluded.append("explain_query")
    if backup_state_id is None:
        excluded.append("get_backup_run")
    if statistics_state_id is None:
        excluded.append("get_table_statistics")
    return tuple(excluded)


def prepare_tool_context(connection, embedder, client, generator, question: str, documents: dict,
                         tool_index_id: str, replica_state_id: str | None, *, schema_state_id: str | None = None,
                         table_index_state_id: str | None = None, plan_state_id: str | None = None,
                         backup_state_id: str | None = None, statistics_state_id: str | None = None,
                         writer=None, trace_id=None) -> dict:
    """A rejected document gate empties documents only; additional tools still run."""
    registry = {}
    if replica_state_id is not None:
        state = get_replica_lag_state(connection, replica_state_id)
        registry["get_replica_lag"] = {"definition": database.TOOL_DEFINITION, "version": database.TOOL_VERSION,
                                       "function": database.make_get_replica_lag(connection, replica_state_id),
                                       "provenance": {"data_classification": "synthetic", **state}}
    if schema_state_id is not None:
        state = get_table_schema_state(connection, schema_state_id)
        registry["inspect_table_schema"] = {"definition": table_schema.TOOL_DEFINITION, "version": table_schema.TOOL_VERSION,
                                            "function": table_schema.make_inspect_table_schema(connection, schema_state_id),
                                            "provenance": {"data_classification": "synthetic", **state}}
    if table_index_state_id is not None:
        state = get_table_index_state(connection, table_index_state_id)
        registry["list_table_indexes"] = {"definition": table_indexes.TOOL_DEFINITION, "version": table_indexes.TOOL_VERSION,
                                          "function": table_indexes.make_list_table_indexes(connection, table_index_state_id),
                                          "provenance": {"data_classification": "synthetic", **state}}
    if plan_state_id is not None:
        state = get_query_plan_state(connection, plan_state_id)
        registry["explain_query"] = {"definition": query_plan.TOOL_DEFINITION, "version": query_plan.TOOL_VERSION,
                                     "function": query_plan.make_explain_query(connection, plan_state_id),
                                     "provenance": {"data_classification": "synthetic", **state}}
    if backup_state_id is not None:
        state = get_backup_run_state(connection, backup_state_id)
        registry["get_backup_run"] = {"definition": backup_run.TOOL_DEFINITION, "version": backup_run.TOOL_VERSION,
                                      "function": backup_run.make_get_backup_run(connection, backup_state_id),
                                      "provenance": {"data_classification": "synthetic", **state}}
    if statistics_state_id is not None:
        state = get_table_statistics_state(connection, statistics_state_id)
        registry["get_table_statistics"] = {
            "definition": table_statistics.TOOL_DEFINITION, "version": table_statistics.TOOL_VERSION,
            "function": table_statistics.make_get_table_statistics(connection, statistics_state_id),
            "provenance": {"data_classification": "synthetic", "record_origin": "authored", **state},
        }
    exclude = excluded_tools(replica_state_id, schema_state_id, table_index_state_id, plan_state_id,
                             backup_state_id, statistics_state_id)
    inputs = {"question": question, "index_id": tool_index_id, "limit": TOOL_LIMIT,
              "exclude_tools": list(exclude), "include_planned": False}
    span_id = start_span(writer, trace_id, "retrieval", "tool_discovery", inputs) if writer is not None else None
    try:
        ranked = rank_tools(connection, embedder, tool_index_id, question, exclude_tools=exclude)
        available = {item["tool_name"] for item in ranked["dense"]}
        if schema_state_id is not None and "inspect_table_schema" not in available:
            raise ValueError("The tool index has no enabled schema inspection card.")
        if table_index_state_id is not None and "list_table_indexes" not in available:
            raise ValueError("The tool index has no enabled table index listing card.")
        if plan_state_id is not None and "explain_query" not in available:
            raise ValueError("The tool index has no enabled query plan card.")
        if backup_state_id is not None and "get_backup_run" not in available:
            raise ValueError("The tool index has no enabled backup run card.")
        if statistics_state_id is not None and "get_table_statistics" not in available:
            raise ValueError("The tool index has no enabled table statistics card.")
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
    prepared = {**documents, "workflow_version": tool_workflow_version(schema_state_id, table_index_state_id, plan_state_id,
                                                                    backup_state_id, statistics_state_id),
                "document_gate": documents["evidence_check"], "tool_candidates": candidates,
                "tool_selection": selection, "tool_results": []}
    if not selection["ok"]:
        return prepared
    results = execute_selected_tools(selection, registry, writer=writer, trace_id=trace_id)
    prompt, sources = build_mixed_answer_input(question, documents["context"], results)
    return {**prepared, "tool_results": results, "evidence_sources": sources, "answer_prompt": prompt}
