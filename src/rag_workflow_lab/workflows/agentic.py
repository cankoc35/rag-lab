"""Python orchestration for Agentic RAG."""

from dataclasses import asdict
from datetime import datetime
from importlib.resources import files
import json
import re

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.llm import build_mixed_answer_input, evidence_text, generate_text
from rag_workflow_lab.tool_selection import execute_selected_tools, validate_tool_arguments
from rag_workflow_lab.tools.table_schema import is_table_name
from rag_workflow_lab.tracing import (
    MAX_MODEL_REQUEST_ATTEMPTS, finish_span, finish_trace, generate_with_trace, start_span, update_trace_configuration,
)
from rag_workflow_lab.validation import validate_citations
from rag_workflow_lab.workflows import answer_evidence, answer_evidence_v3, answer_status


ACTION_INSTRUCTIONS = (
    "Choose a tool if you need evidence for the question. "
    "Use identifiers supplied in the question or returned by tools. "
    "If a required identifier is missing, say what you need."
)
ANSWER_PROMPT_VERSION = "answer_v1"
CONTROLLER_PROMPT_VERSION = "agentic_controller_v4"
REVIEWED_CONTROLLER_VERSION = "agentic_controller_v5"
MAX_MODEL_CALLS = 5
MAX_TOOLS_PER_TURN = 3
TOOL_EVIDENCE_VERSION = "agentic_tool_evidence_v2"


def answer_question(client, generator: GeneratorSettings, question: str, registry: dict, *,
                    writer=None, trace_id=None, reader=None, reviewed=False, status_mode=False, initial_context=None,
                    status_version=answer_status.VERSION) -> dict:
    """Run bounded tool selection and return the cited answer with the tool results."""
    tools = [entry["definition"] for entry in registry.values()]
    preserve_evidence = reviewed or status_mode
    controller_version = REVIEWED_CONTROLLER_VERSION if preserve_evidence else CONTROLLER_PROMPT_VERSION
    prompt_file = files("rag_workflow_lab").joinpath(f"prompts/{controller_version}.md")
    instructions = prompt_file.read_text(encoding="utf-8")
    if status_mode:
        instructions = answer_evidence.add_instructions(instructions, status_version)
    history = [{"role": "user", "content": question}]
    evidence = [question]
    decisions, tool_results, sources = [], [], []
    seen_call_ids = set()
    chunks = []
    prior_answer = None
    question_requirements = []
    if initial_context is not None:
        chunks = list(initial_context["chunks"])
        tool_results = list(initial_context["tool_results"])
        question_requirements = initial_context.get("question_requirements", [])
        existing, sources = build_mixed_answer_input(question, chunks, tool_results)
        payload = json.loads(existing)
        if "answer" in initial_context:
            prior_answer = {"reviewed_candidate": initial_context["answer"],
                            "initial_candidate": initial_context.get("initial_candidate")}
            payload.update(candidate_answer=initial_context["answer"],
                           initial_candidate=initial_context.get("initial_candidate"),
                           candidate_requirements=initial_context["requirements"])
        if question_requirements:
            payload["question_requirements"] = question_requirements
        history = [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]
        evidence.extend(evidence_text(chunk) for chunk in chunks)
        for result in tool_results:
            evidence.extend(_observation_evidence(result))
            if isinstance(result["result"], dict) and result["result"].get("status") != "not_found":
                evidence.extend(str(value) for value in result["arguments"].values())
        seen_call_ids.update(result["call_id"] for result in tool_results)

    def execute_calls(calls, outputs):
        nonlocal sources
        pending = []
        for call in calls:
            previous = next((result for result in tool_results if result["tool_name"] == call["name"]
                             and result["arguments"] == call["arguments"]), None) if preserve_evidence else None
            if previous is None:
                pending.append(call)
                continue
            source = next(source for source in sources if source.get("call_id") == previous["call_id"])
            outputs[call["call_id"]] = {"label": source["label"], **previous, "reused": True}
            if writer is not None:
                reuse_span = start_span(writer, trace_id, "validation", "agentic_reused_tool",
                                        {"name": call["name"], "arguments": call["arguments"]})
                finish_span(writer, reuse_span, outputs={"original_call_id": previous["call_id"],
                                                         "source_label": source["label"]})
        results = execute_selected_tools({"ok": True, "calls": pending}, registry,
                                         writer=writer, trace_id=trace_id, reader=reader, continue_on_error=True)
        first_new_source = len(chunks) + len(tool_results)
        tool_results.extend(results)
        _, sources = build_mixed_answer_input(question, chunks, tool_results)
        for result, source in zip(results, sources[first_new_source:], strict=True):
            outputs[result["call_id"]] = {"label": source["label"], **result}
            evidence.extend(_observation_evidence(result))
        return results

    requests_left = MAX_MODEL_CALLS
    turn = 0
    # Reserve one request for a final answer when the controller uses its remaining turns.
    while requests_left > 1:
        turn += 1
        response = generate_with_trace(
            writer, trace_id, f"agentic_turn_{turn}", client, generator,
            instructions=instructions, prompt=list(history), tools=tools,
            text_format=answer_status.FORMAT if status_mode else None,
            max_attempts=min(MAX_MODEL_REQUEST_ATTEMPTS, requests_left - 1),
        )
        requests_left -= response["request_attempts"]
        if response["status"] != "completed" or not response["tool_calls"]:
            if (reviewed and sources) or status_mode:
                answer = generate_final_answer(client, generator, question, tool_results, writer=writer,
                                               trace_id=trace_id, chunks=chunks, reviewed=reviewed, status_mode=status_mode,
                                               candidate=response, prior_answer=prior_answer, status_version=status_version,
                                               question_requirements=question_requirements)
            else:
                answer = _answer_result(response, sources, controller_version)
            break

        rejected = {}
        decision = _validate_action(response, tools, "\n".join(evidence), rejected=rejected)
        turn_ids = {call["call_id"] for call in response["tool_calls"]}
        if seen_call_ids & turn_ids:
            raise ValueError("Tool call IDs must be unique across turns.")
        seen_call_ids.update(turn_ids)
        calls = decision["validated_calls"]
        for call in calls[MAX_TOOLS_PER_TURN:]:
            rejected[call["call_id"]] = (
                f"Turn limit reached ({MAX_TOOLS_PER_TURN} tool calls). Repropose this call if still needed."
            )
        decision["validated_calls"] = calls[:MAX_TOOLS_PER_TURN]
        if writer is not None and rejected:
            span_id = start_span(writer, trace_id, "validation", "agentic_tool_arguments", {"turn": turn})
            finish_span(writer, span_id, outputs={"rejected_calls": rejected},
                        error={"type": "ToolValidationError", "message": "Some tool calls were rejected."})
        outputs = {}
        results = execute_calls(decision["validated_calls"], outputs)
        remaining = MAX_TOOLS_PER_TURN - len(decision["validated_calls"])
        if preserve_evidence and results and rejected and remaining:
            # A model-proposed dependent call can become grounded after a successful lookup.
            retry = {**response, "tool_calls": [call for call in response["tool_calls"] if call["call_id"] in rejected]}
            recovered = _validate_action(retry, tools, "\n".join(evidence), rejected={})["validated_calls"][:remaining]
            if recovered:
                execute_calls(recovered, outputs)
                decision["validated_calls"].extend(recovered)
                for call in recovered:
                    rejected.pop(call["call_id"], None)
                if writer is not None:
                    span_id = start_span(writer, trace_id, "validation", "agentic_revalidated_arguments", {"turn": turn})
                    finish_span(writer, span_id, outputs={"recovered_calls": recovered})
        decisions.append(decision)
        history.extend(response["output"])
        for call in response["tool_calls"]:
            call_id = call["call_id"]
            tool_output = outputs.get(call_id)
            if tool_output is None:
                tool_output = {"status": "error", "message": rejected.get(call_id, "Tool execution failed.")}
                if preserve_evidence:
                    tool_output.update(tool_name=call["name"],
                                       guidance="Retry after obtaining the missing identifier from evidence if this lookup is still needed.")
            history.append({
                "type": "function_call_output", "call_id": call_id,
                "output": json.dumps(tool_output, ensure_ascii=False, allow_nan=False),
            })
    else:
        answer = generate_final_answer(client, generator, question, tool_results, writer=writer,
                                       trace_id=trace_id, max_attempts=requests_left, chunks=chunks, reviewed=reviewed,
                                       status_mode=status_mode, prior_answer=prior_answer, status_version=status_version,
                                       question_requirements=question_requirements)

    return {**answer, "tool_decisions": decisions, "tool_results": tool_results}


def answer_with_trace(writer, trace_id, client, generator: GeneratorSettings, question: str, registry: dict,
                      *, reader=None, reviewed=False, status_mode=False, initial_context=None,
                      status_version=answer_status.VERSION) -> dict:
    """Run Agentic on an open trace and finish it with the answer outcome."""
    update_trace_configuration(writer, trace_id, {
        "generator": asdict(generator),
        "controller_prompt_version": REVIEWED_CONTROLLER_VERSION if reviewed or status_mode else CONTROLLER_PROMPT_VERSION,
        "answer_prompt_version": ANSWER_PROMPT_VERSION,
        "max_model_calls": MAX_MODEL_CALLS,
        "max_tools_per_turn": MAX_TOOLS_PER_TURN,
        "max_model_request_attempts": MAX_MODEL_REQUEST_ATTEMPTS,
        "tool_failure_policy": "return_error_to_controller",
        "tool_evidence_version": TOOL_EVIDENCE_VERSION,
        "tools": {name: {"version": entry["version"], "provenance": entry["provenance"]}
                  for name, entry in registry.items()},
    })
    if reviewed:
        update_trace_configuration(writer, trace_id, {"answer_evidence_version": answer_evidence_v3.VERSION,
                                                       "answer_review_version": answer_evidence_v3.REVIEW_VERSION,
                                                       "max_review_requests": 1})
    if status_mode:
        update_trace_configuration(writer, trace_id, {"answer_evidence_version": status_version,
                                                       "answer_review_version": answer_status.REVIEW_VERSION,
                                                       "answer_review_policy": "technical_validation_only",
                                                       "max_review_requests": 1})
    result = answer_question(client, generator, question, registry, writer=writer, trace_id=trace_id, reader=reader,
                             reviewed=reviewed, status_mode=status_mode, initial_context=initial_context,
                             status_version=status_version)
    if result.get("review_status"):
        update_trace_configuration(writer, trace_id, {"answer_review_status": result["review_status"]})
    error = None if result["ok"] else {
        "type": "AgenticOutputError", "message": "The model returned an incomplete or invalid answer.",
    }
    finish_trace(writer, trace_id, answer=result["answer"], error=error)
    return {**result, "trace_id": trace_id, "error": error}


def propose_first_action(client, generator: GeneratorSettings, question: str, tools: list[dict]) -> dict:
    """Request one model decision and validate its proposed calls before execution."""
    response = generate_text(
        client,
        generator,
        instructions=ACTION_INSTRUCTIONS,
        prompt=question,
        tools=tools,
    )
    if response["status"] != "completed":
        raise ValueError("Agentic first decision did not complete.")
    return _validate_action(response, tools, question)


def _validate_action(response: dict, tools: list[dict], evidence: str, *, rejected: dict[str, str] | None = None) -> dict:
    available = {tool["name"]: tool["parameters"] for tool in tools}
    calls, seen_ids = [], set()
    for call in response["tool_calls"]:
        name, call_id = call["name"], call["call_id"]
        if not isinstance(call_id, str) or not call_id.strip() or call_id in seen_ids:
            raise ValueError("Tool call IDs must be nonempty and unique.")
        seen_ids.add(call_id)
        try:
            if name not in available:
                raise ValueError(f"Tool was not offered to the model: {name}.")
            # Document search accepts a reformulated query; sandbox identifiers need evidence.
            known_text = None if name == "search_documents" else evidence
            arguments = validate_tool_arguments(name, call["arguments"], available[name], known_text)
        except ValueError as exc:
            if rejected is None:
                raise
            rejected[call_id] = str(exc)
            continue
        calls.append({"call_id": call_id, "name": name, "arguments": arguments})
    return {**response, "validated_calls": calls}


def run_first_action(client, generator: GeneratorSettings, question: str, registry: dict) -> dict:
    """Run one model decision and execute at most one validated call from the registry."""
    tools = [entry["definition"] for entry in registry.values()]
    decision = propose_first_action(client, generator, question, tools)
    return _execute_action(decision, registry)


def propose_next_action(client, generator: GeneratorSettings, question: str, first_action: dict,
                        registry: dict) -> dict:
    """Send the first tool result to the model and validate the next proposal."""
    if len(first_action["tool_results"]) != 1:
        raise ValueError("A follow-up decision requires one executed tool result.")
    observation, = first_action["tool_results"]
    result = observation["result"]
    tool_output = {"type": "function_call_output", "call_id": observation["call_id"],
                   "output": json.dumps(result, ensure_ascii=False, allow_nan=False)}
    tools = [entry["definition"] for entry in registry.values()]
    response = generate_text(
        client, generator, instructions=ACTION_INSTRUCTIONS,
        prompt=[{"role": "user", "content": question}, *first_action["output"], tool_output],
        tools=tools,
    )
    if response["status"] != "completed":
        raise ValueError("Agentic follow-up decision did not complete.")

    return _validate_action(response, tools, "\n".join([question, *_observation_evidence(observation)]))


def run_next_action(client, generator: GeneratorSettings, question: str, first_action: dict,
                    registry: dict) -> dict:
    """Use the first result to propose and execute at most one follow-up tool call."""
    decision = propose_next_action(client, generator, question, first_action, registry)
    return _execute_action(decision, registry)


def generate_final_answer(client, generator: GeneratorSettings, question: str, tool_results: list[dict], *,
                          writer=None, trace_id=None, max_attempts=MAX_MODEL_REQUEST_ATTEMPTS,
                          chunks=(), reviewed=False, status_mode=False, candidate=None, prior_answer=None,
                          status_version=answer_status.VERSION, question_requirements=()) -> dict:
    """Generate a final answer from executed tools and validate its citation labels."""
    prompt, sources = build_mixed_answer_input(question, chunks, tool_results)
    response = None
    if sources or (status_mode and candidate is not None):
        instructions = files("rag_workflow_lab").joinpath(f"prompts/{ANSWER_PROMPT_VERSION}.md").read_text(encoding="utf-8")
        if question_requirements:
            prompt = json.dumps({**json.loads(prompt), "question_requirements": question_requirements}, ensure_ascii=False)
        if reviewed or status_mode:
            if prior_answer is not None:
                prompt = json.dumps({**json.loads(prompt), "prior_answer": prior_answer}, ensure_ascii=False)
        if status_mode:
            response = answer_status.generate_answer(client, generator, prompt=prompt, instructions=instructions,
                                                     sources=sources, writer=writer, trace_id=trace_id,
                                                     candidate=candidate, max_attempts=max_attempts, version=status_version)
        elif reviewed:
            response = answer_evidence_v3.generate_reviewed_answer(
                client, generator, prompt=prompt, instructions=instructions, writer=writer, trace_id=trace_id,
                candidate=candidate["answer"] if candidate is not None else None, max_attempts=max_attempts,
            )
            if response.get("evidence_status") == answer_evidence_v3.REPAIR_REQUIRED and candidate is not None:
                original = _answer_result(candidate, sources, REVIEWED_CONTROLLER_VERSION)
                if original["ok"]:
                    return {**original, "review_status": answer_evidence_v3.REPAIR_REQUIRED}
        else:
            response = generate_with_trace(writer, trace_id, "answer", client, generator,
                                           instructions=instructions, prompt=prompt, max_attempts=max_attempts)
    return _answer_result(response, sources, ANSWER_PROMPT_VERSION)


def _answer_result(response: dict | None, sources: list[dict], prompt_version: str) -> dict:
    generation = None if response is None else {"prompt_version": prompt_version, "response": response}
    if response is None or (not sources and response["status"] == "completed" and "model_answer_status" not in response):
        return {"ok": True, "outcome": "abstained", "sources": sources, "generation": generation,
                "citation_validation": None, "answer": "The supplied evidence is insufficient to answer this question."}
    completed = response["status"] == "completed" and bool(response["answer"].strip())
    validation = None
    if completed:
        validation = (response["citation_validation"] if "model_answer_status" in response
                      else validate_citations(response["answer"], sources))
    ok = (validation is not None and validation["valid"]
          and response.get("evidence_status") != answer_evidence_v3.REPAIR_REQUIRED)
    outcome = ("abstained" if response.get("supported_abstention") or
               response.get("evidence_status") == answer_evidence_v3.INSUFFICIENT else "answered") if ok else "error"
    return {"ok": ok, "outcome": outcome, "sources": sources,
            "answer": response["answer"] if ok else None, "citation_validation": validation, "generation": generation}


def _execute_action(decision: dict, registry: dict) -> dict:
    calls = decision["validated_calls"]
    if len(calls) > 1:
        raise ValueError("The Agentic exercise supports only one tool call per decision.")
    results = execute_selected_tools({"ok": True, "calls": calls}, registry)
    return {**decision, "tool_results": results}


def _observation_evidence(observation: dict) -> list[str]:
    name, result = observation["tool_name"], observation["result"]
    if name == "search_documents":
        return [evidence_text(chunk) for chunk in result]
    if name == "explain_query" and result["status"] == "available":
        evidence = [table for plan in result["plan"] for table in _plan_tables(plan["Plan"])]
        for value in result.get("parameters", {}).values():
            if not isinstance(value, str):
                continue
            try:
                date = datetime.fromisoformat(value).date().isoformat()
            except ValueError:
                continue
            if value.startswith(date):
                evidence.append(date)
        return evidence
    if name == "inspect_table_schema" and result["status"] == "available":
        targets = []
        for constraint in result.get("constraints", ()):
            if constraint["type"] != "foreign_key":
                continue
            match = re.match(r"FOREIGN KEY\s*\([^)]*\)\s+REFERENCES\s+([^\s(]+)",
                             constraint["definition"], re.IGNORECASE)
            if match and is_table_name(match[1]):
                targets.append(match[1])
        return targets
    return []


def _plan_tables(node: dict) -> list[str]:
    tables = []
    if "Schema" in node and "Relation Name" in node:
        tables.append(f"{node['Schema']}.{node['Relation Name']}")
    for child in node.get("Plans", []):
        tables.extend(_plan_tables(child))
    return tables
