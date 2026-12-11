"""Execute bounded additional tools and assemble the answer sources."""

from collections.abc import Callable
from types import ModuleType
from typing import NamedTuple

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


class _ToolBinding(NamedTuple):
    state_id: str | None
    module: ModuleType
    read_state: Callable
    make_tool: Callable
    required_card_label: str | None = None
    record_origin: str | None = None


def _tool_bindings(replica_state_id, schema_state_id, table_index_state_id,
                   plan_state_id, backup_state_id, statistics_state_id) -> tuple[_ToolBinding, ...]:
    return (
        _ToolBinding(replica_state_id, database, get_replica_lag_state, database.make_get_replica_lag),
        _ToolBinding(schema_state_id, table_schema, get_table_schema_state, table_schema.make_inspect_table_schema,
                     required_card_label="schema inspection"),
        _ToolBinding(table_index_state_id, table_indexes, get_table_index_state, table_indexes.make_list_table_indexes,
                     required_card_label="table index listing"),
        _ToolBinding(plan_state_id, query_plan, get_query_plan_state, query_plan.make_explain_query,
                     required_card_label="query plan"),
        _ToolBinding(backup_state_id, backup_run, get_backup_run_state, backup_run.make_get_backup_run,
                     required_card_label="backup run"),
        _ToolBinding(statistics_state_id, table_statistics, get_table_statistics_state,
                     table_statistics.make_get_table_statistics, required_card_label="table statistics",
                     record_origin="authored"),
    )


def _excluded_tools(bindings: tuple[_ToolBinding, ...]) -> tuple[str, ...]:
    excluded = ["search_documents"]
    for tool in bindings:
        if tool.state_id is None:
            excluded.append(tool.module.TOOL_DEFINITION["name"])
    return tuple(excluded)


def excluded_tools(replica_state_id: str | None, schema_state_id: str | None,
                   table_index_state_id: str | None = None, plan_state_id: str | None = None,
                   backup_state_id: str | None = None, statistics_state_id: str | None = None) -> tuple[str, ...]:
    bindings = _tool_bindings(replica_state_id, schema_state_id, table_index_state_id,
                             plan_state_id, backup_state_id, statistics_state_id)
    return _excluded_tools(bindings)


def prepare_tool_context(connection, embedder, client, generator, question: str, documents: dict,
                         tool_index_id: str, replica_state_id: str | None, *, schema_state_id: str | None = None,
                         table_index_state_id: str | None = None, plan_state_id: str | None = None,
                         backup_state_id: str | None = None, statistics_state_id: str | None = None,
                         writer=None, trace_id=None) -> dict:
    """A rejected document gate empties documents only; additional tools still run."""
    bindings = _tool_bindings(replica_state_id, schema_state_id, table_index_state_id,
                             plan_state_id, backup_state_id, statistics_state_id)
    registry = {}
    for tool in bindings:
        if tool.state_id is None:
            continue
        state = tool.read_state(connection, tool.state_id)
        definition = tool.module.TOOL_DEFINITION
        provenance = {"data_classification": "synthetic"}
        if tool.record_origin is not None:
            provenance["record_origin"] = tool.record_origin
        registry[definition["name"]] = {
            "definition": definition,
            "version": tool.module.TOOL_VERSION,
            "function": tool.make_tool(connection, tool.state_id),
            "provenance": {**provenance, **state},
        }
    exclude = _excluded_tools(bindings)
    inputs = {"question": question, "index_id": tool_index_id, "limit": TOOL_LIMIT,
              "exclude_tools": list(exclude), "include_planned": False}
    span_id = start_span(writer, trace_id, "retrieval", "tool_discovery", inputs) if writer is not None else None
    try:
        ranked = rank_tools(connection, embedder, tool_index_id, question, exclude_tools=exclude)
        available = {item["tool_name"] for item in ranked["dense"]}
        for tool in bindings:
            if tool.state_id is not None and tool.required_card_label is not None:
                if tool.module.TOOL_DEFINITION["name"] not in available:
                    raise ValueError(f"The tool index has no enabled {tool.required_card_label} card.")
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
                "tool_selection": selection}
    results = (execute_selected_tools(selection, registry, writer=writer, trace_id=trace_id, reader=connection,
                                      continue_on_error=True)
               if selection["ok"] else [])
    prompt, sources = build_mixed_answer_input(question, documents["context"], results)
    return {**prepared, "tool_results": results, "evidence_sources": sources, "answer_prompt": prompt}
