"""One model selection pass, then validated application-owned function calls."""

from hashlib import sha256
from importlib.resources import files
import json
import re

from rag_workflow_lab.llm import build_answer_input, evidence_text, generate_text
from rag_workflow_lab.tool_retrieval import TOOL_LIMIT
from rag_workflow_lab.tools.backup_run import is_job_id, is_run_date
from rag_workflow_lab.tools.table_schema import is_table_name
from rag_workflow_lab.tracing import finish_span, generate_with_trace, start_span


PROMPT_VERSION = "tool_selection_v3"
# Keep the two row-estimate descriptions consistent with native Agentic tool calling.
ROW_ESTIMATE_TOOLS = {"explain_query", "get_table_statistics"}


def select_tools(client, generator, question: str, documents: list[dict], candidates: list[dict],
                 registry: dict, document_gate: dict, *, writer=None, trace_id=None) -> dict:
    """Offer only retrieved, implemented contracts; validate all calls before any executes."""
    definitions = []
    for candidate in candidates:
        name = candidate["tool_name"]
        entry = registry.get(name)
        if (name == "search_documents" or entry is None or candidate["status"] != "enabled"
                or candidate["tool_version"] != entry["version"]
                or candidate["input_schema"] != entry["definition"]["parameters"]):
            raise ValueError("Tool candidate does not match an eligible application contract.")
        definition = entry["definition"]
        description = definition["description"] if name in ROW_ESTIMATE_TOOLS else candidate["card_text"]
        definitions.append({**definition, "description": description})
    if len(definitions) > TOOL_LIMIT or len({item["name"] for item in definitions}) != len(definitions):
        raise ValueError("Expected at most three distinct tool candidates.")
    if not definitions:
        return {"ok": True, "calls": [], "decision": "no_candidates", "response": None}
    if client is None or generator is None:
        raise ValueError("Tool selection requires a caller-owned client and generator settings.")

    document_input, _ = build_answer_input(question, documents)
    prompt = json.dumps({**json.loads(document_input), "document_search_completed": True,
                         "document_gate": document_gate}, ensure_ascii=False, indent=2)
    instructions = files("rag_workflow_lab").joinpath(f"prompts/{PROMPT_VERSION}.md").read_text(encoding="utf-8")
    request = {"instructions": instructions, "prompt": prompt, "tools": definitions}
    response = (generate_text(client, generator, **request) if writer is None else
                generate_with_trace(writer, trace_id, "tool_selection", client, generator, **request))
    result = {"ok": False, "calls": [], "prompt_version": PROMPT_VERSION,
              "instructions_sha256": sha256(instructions.encode()).hexdigest(),
              "instructions": instructions, "prompt": prompt, "response": response}
    if response["status"] != "completed" or not (response["answer"].strip() or response["tool_calls"]):
        return {**result, "error": "Tool selection did not return a completed response."}
    span_id = (start_span(writer, trace_id, "validation", "tool_arguments", {
        "candidate_names": [candidate["tool_name"] for candidate in candidates],
        "raw_calls": response["tool_calls"], "limit": TOOL_LIMIT,
    }) if writer is not None else None)
    try:
        calls = validate_calls(response["tool_calls"], candidates, question, documents)
    except (ValueError, KeyError, TypeError) as exc:
        if writer is not None:
            finish_span(writer, span_id, outputs={"valid": False},
                        error={"type": "ToolSelectionError", "message": str(exc)})
        return {**result, "error": str(exc)}
    if writer is not None:
        finish_span(writer, span_id, outputs={"valid": True, "calls": calls})
    return {**result, "ok": True, "calls": calls, "decision": "selected" if calls else "no_calls"}


def validate_calls(raw_calls: list[dict], candidates: list[dict], question: str, documents: list[dict]) -> list[dict]:
    """V1 contracts use required string arguments, grounded literally in question/documents."""
    if len(raw_calls) > TOOL_LIMIT:
        raise ValueError("Too many selected tool calls.")
    available = {item["tool_name"]: item for item in candidates}
    known_text = question + "\n" + "\n".join(evidence_text(item) for item in documents)
    calls, names, ids = [], set(), set()
    for call in raw_calls:
        name, call_id = call["name"], call["call_id"]
        if name not in available or name == "search_documents" or name in names:
            raise ValueError("Selected tools must be distinct eligible candidates.")
        if not isinstance(call_id, str) or not call_id.strip() or call_id in ids:
            raise ValueError("Tool call IDs must be nonempty and unique.")
        arguments = validate_tool_arguments(name, call["arguments"], available[name]["input_schema"], known_text)
        calls.append({"call_id": call_id, "name": name, "arguments": arguments})
        names.add(name)
        ids.add(call_id)
    return calls


def validate_tool_arguments(name: str, raw_arguments: str, schema: dict, known_text: str | None) -> dict:
    """Decode required string arguments and check literal grounding when text is supplied."""
    arguments = json.loads(raw_arguments)
    if not isinstance(arguments, dict) or set(arguments) != set(schema["required"]):
        raise ValueError("Tool arguments must exactly match the required contract.")
    for key, value in arguments.items():
        parameter = schema["properties"][key]
        # A qualified column also identifies its table.
        table_tool = name in ("inspect_table_schema", "list_table_indexes", "get_table_statistics")
        column_suffix = r"(?:\.[a-z_][a-z_0-9]*)?" if table_tool else ""
        if (parameter["type"] != "string" or not isinstance(value, str) or not value.strip()
                or ("enum" in parameter and value not in parameter["enum"])
                or (table_tool and not is_table_name(value))
                or (name == "get_backup_run" and key == "job_id" and not is_job_id(value))
                or (name == "get_backup_run" and key == "run_date" and not is_run_date(value))
                or (known_text is not None and re.search(
                    r"(?<![\w.-])" + re.escape(value) + column_suffix + r"(?![\w-]|\.\w)", known_text) is None)):
            raise ValueError("Tool argument is invalid or unsupported by the question/documents.")
    return arguments


def execute_selected_tools(selection: dict, registry: dict, *, writer=None, trace_id=None) -> list[dict]:
    """Run the validated bounded batch in selection order; tool outputs do not trigger replanning."""
    if not selection["ok"]:
        raise ValueError("Cannot execute an invalid tool selection.")
    results = []
    for call in selection["calls"]:
        entry = registry[call["name"]]
        inputs = {"call_id": call["call_id"], "version": entry["version"],
                  "arguments": call["arguments"], "provenance": entry["provenance"]}
        span_id = start_span(writer, trace_id, "tool", call["name"], inputs) if writer is not None else None
        try:
            value = entry["function"](**call["arguments"])
        except Exception as exc:
            if writer is not None:
                finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Selected tool failed."})
            raise
        if writer is not None:
            finish_span(writer, span_id, outputs=value)
        results.append({"call_id": call["call_id"], "tool_name": call["name"], "tool_version": entry["version"],
                        "arguments": call["arguments"], "provenance": entry["provenance"], "result": value})
    return results
