"""Choose a workflow and optionally retry when it reports insufficient evidence."""

from importlib.resources import files
import json
from time import perf_counter
from typing import Literal

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.llm import generate_text
from rag_workflow_lab.tracing import finish_trace, generate_with_trace, start_trace, update_trace_configuration
from rag_workflow_lab.workflows import agentic, answer_evidence, enhanced, simple


PROMPT_VERSION = "router_v5"
SIMPLE_AGENTIC_PROMPT_VERSION = "router_simple_agentic_v1"
DEFAULT_EVIDENCE_PROMPT_VERSION = answer_evidence.CHECKLIST_VERSION
WORKFLOWS = ("simple", "enhanced", "agentic")


def choose_workflow(client, generator: GeneratorSettings, question: str, *, writer=None, trace_id=None,
                    prompt_version: str = PROMPT_VERSION) -> dict:
    """Return the chosen workflow and the overhead of the routing decision."""
    if not question.strip():
        raise ValueError("The router requires a nonempty question.")

    started = perf_counter()
    instructions = files("rag_workflow_lab").joinpath(f"prompts/{prompt_version}.md").read_text(encoding="utf-8")
    choices = ("simple", "agentic") if prompt_version == SIMPLE_AGENTIC_PROMPT_VERSION else WORKFLOWS
    text_format = {
        "type": "json_schema",
        "name": "workflow_choice",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"workflow": {"type": "string", "enum": list(choices)}},
            "required": ["workflow"],
            "additionalProperties": False,
        },
    }
    request = {"instructions": instructions, "prompt": question, "text_format": text_format}
    if writer is None:
        response = generate_text(client, generator, **request)
    else:
        response = generate_with_trace(writer, trace_id, "router_decision", client, generator, **request)
    if response["status"] != "completed":
        raise ValueError("The router response did not complete.")
    choice = json.loads(response["answer"])
    if not isinstance(choice, dict) or choice.get("workflow") not in choices:
        raise ValueError("The router did not return a supported workflow.")
    return {
        "workflow": choice["workflow"],
        "prompt_version": prompt_version,
        "model": response["model"],
        "usage": response["usage"],
        "elapsed_seconds": perf_counter() - started,
    }


def answer_question(connection, writer, embedder, client, generator: GeneratorSettings, index_id: str,
                    question: str, *, run_id=None, question_id=None, enhanced_options: dict | None = None,
                    agentic_registry: dict | None = None, prompt_version: str = PROMPT_VERSION,
                    evidence_fallback=True, evidence_prompt_version=DEFAULT_EVIDENCE_PROMPT_VERSION,
                    simple_document_fallback: Literal["agentic", "enhanced"] = "agentic") -> dict:
    """Run the routing decision and all workflow attempts under the same trace.

    Enhanced options supply its scorer, reranker settings and any tool state bindings.
    The Agentic registry supplies all tools available for that run.
    By default, insufficient evidence in Simple or Enhanced permits one Agentic fallback.
    """
    if writer is connection or not writer.autocommit:
        raise ValueError("Tracing requires a separate autocommit writer connection.")

    trace_id = start_trace(writer, question, "routed", run_id=run_id, question_id=question_id,
                           configuration={"router": {"prompt_version": prompt_version}})
    try:
        decision = choose_workflow(client, generator, question, writer=writer, trace_id=trace_id,
                                   prompt_version=prompt_version)
    except Exception as exc:
        finish_trace(writer, trace_id, error={"type": type(exc).__name__, "message": "Router decision failed."})
        raise
    selected = decision["workflow"]
    routing = {
        "prompt_version": decision["prompt_version"], "selected_workflow": selected,
        "elapsed_seconds": decision["elapsed_seconds"],
    }
    if evidence_fallback:
        routing.update(evidence_fallback=True, evidence_prompt_version=evidence_prompt_version,
                       simple_document_fallback=simple_document_fallback, final_workflow=selected)

    def run_workflow(workflow, *, finalize_trace):
        options = ({"evidence_prompt_version": evidence_prompt_version, "finalize_trace": finalize_trace}
                   if evidence_fallback else {})
        if workflow == "simple":
            return simple.answer_question(connection, writer, embedder, client, generator, index_id, question,
                                          trace_id=trace_id, **options)
        if workflow == "enhanced":
            if enhanced_options is None:
                raise ValueError("The routed Enhanced workflow requires Enhanced options.")
            return enhanced.answer_question(connection, embedder, client, generator, index_id, question,
                                            mode="threshold", writer=writer, trace_id=trace_id,
                                            **enhanced_options, **options)
        if agentic_registry is None:
            raise ValueError("The routed Agentic workflow requires a tool registry.")
        return agentic.answer_with_trace(writer, trace_id, client, generator, question, agentic_registry,
                                         reader=connection)

    try:
        update_trace_configuration(writer, trace_id, {"router": routing})
        defer = evidence_fallback and selected != "agentic"
        result = run_workflow(selected, finalize_trace=not defer)
        if defer:
            if result["ok"] and result.get("evidence_status") == answer_evidence.INSUFFICIENT:
                missing_type = result["missing_evidence_type"]
                fallback = simple_document_fallback if selected == "simple" and missing_type == "document" else "agentic"
                available = enhanced_options is not None if fallback == "enhanced" else agentic_registry is not None
                routing.update(initial_evidence_status=answer_evidence.INSUFFICIENT,
                               missing_evidence_type=missing_type)
                if available:
                    routing["final_workflow"] = fallback
                update_trace_configuration(writer, trace_id, {"router": routing})
                if available:
                    result = run_workflow(fallback, finalize_trace=True)
                    return {**result, "routing": {**decision, **routing}}
            finish_trace(writer, trace_id, answer=result["answer"], error=result["trace_error"])
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": f"Routed {routing.get('final_workflow', selected)} workflow failed."}
        finish_trace(writer, trace_id, error=error, if_open=True)
        raise
    return {**result, "routing": {**decision, **routing} if evidence_fallback else decision}
