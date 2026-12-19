"""Choose a workflow and optionally retry when it reports insufficient evidence."""

from dataclasses import replace
from hashlib import sha256
from importlib.resources import files
import json
from time import perf_counter
from typing import Literal

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.llm import generate_text
from rag_workflow_lab.retrieval import HYBRID_CANDIDATES, RRF_K
from rag_workflow_lab.tracing import (
    finish_trace, generate_with_trace, retrieve_reranked_with_trace, retrieve_with_trace, start_trace,
    update_trace_configuration,
)
from rag_workflow_lab.workflows import agentic, answer_evidence, answer_evidence_v3, answer_status, enhanced, simple


PROMPT_VERSION = "router_v5"
SIMPLE_AGENTIC_PROMPT_VERSION = "router_simple_agentic_v1"
EVIDENCE_AWARE_PROMPT_VERSION = "router_v7"
EVIDENCE_AWARE_TWO_ROUTE_VERSION = "router_v8"
COVERAGE_PROMPT_VERSION = "router_v11"
JOINT_PROMPT_VERSION = "router_v11_joint"
COVERAGE_PROMPTS = (COVERAGE_PROMPT_VERSION, JOINT_PROMPT_VERSION)
EVIDENCE_AWARE_PROMPTS = (EVIDENCE_AWARE_PROMPT_VERSION, EVIDENCE_AWARE_TWO_ROUTE_VERSION, *COVERAGE_PROMPTS)
TWO_ROUTE_PROMPTS = (SIMPLE_AGENTIC_PROMPT_VERSION, EVIDENCE_AWARE_TWO_ROUTE_VERSION, *COVERAGE_PROMPTS)
ROUTER_CHUNK_LIMIT = 5
ROUTER_RERANK_CANDIDATES = 10
ROUTER_PREVIEW_CHARS = 700
DEFAULT_EVIDENCE_PROMPT_VERSION = answer_evidence.CHECKLIST_VERSION
WORKFLOWS = ("simple", "enhanced", "agentic")
EVIDENCE_TYPES = ("document", "question_premise", "sandbox_record")


def choose_workflow(client, generator: GeneratorSettings, question: str, *, writer=None, trace_id=None,
                    prompt_version: str = PROMPT_VERSION, document_matches=None) -> dict:
    """Return the chosen workflow and the overhead of the routing decision."""
    if not question.strip():
        raise ValueError("The router requires a nonempty question.")

    started = perf_counter()
    prompt_files = files("rag_workflow_lab").joinpath("prompts")
    joint_answer = prompt_version == JOINT_PROMPT_VERSION
    instructions = prompt_files.joinpath(f"{prompt_version}.md").read_text(encoding="utf-8")
    if joint_answer:
        routing_prompt = prompt_files.joinpath(f"{COVERAGE_PROMPT_VERSION}.md").read_text(encoding="utf-8")
        answer_prompt = prompt_files.joinpath(f"{answer_status.COMPLETENESS_VERSION}.md").read_text(encoding="utf-8")
        instructions = f"{routing_prompt.rstrip()}\n\n{answer_prompt.rstrip()}\n\n{instructions}"
        generator = replace(generator, max_output_tokens=max(generator.max_output_tokens, answer_status.MAX_OUTPUT_TOKENS))
    choices = ("simple", "agentic") if prompt_version in TWO_ROUTE_PROMPTS else WORKFLOWS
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
    if prompt_version in COVERAGE_PROMPTS:
        text_format["schema"]["properties"]["requirements"] = {
            "type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "properties": {
                    "fact": {"type": "string"}, "supported": {"type": "boolean"},
                    "evidence_type": {"type": "string", "enum": list(EVIDENCE_TYPES)},
                    "source_labels": {"type": "array", "items": {"type": "string"}},
                    "detail": {"type": "string"}, "search_query": {"type": "string"},
                },
                "required": ["fact", "supported", "evidence_type", "source_labels", "detail", "search_query"],
            },
        }
        text_format["schema"]["required"].append("requirements")
    if joint_answer:
        answer_properties = answer_status.FORMAT["schema"]["properties"]
        text_format["schema"]["properties"].update(answer_properties)
        text_format["schema"]["required"].extend(answer_properties)
    prompt = question
    if prompt_version in EVIDENCE_AWARE_PROMPTS:
        if document_matches is None:
            raise ValueError("Evidence-aware routing requires retrieval results.")
        preview_chars = None if prompt_version in COVERAGE_PROMPTS else ROUTER_PREVIEW_CHARS
        candidates = [{"title": match["title"], "text": match["text"][:preview_chars],
                       "truncated": preview_chars is not None and len(match["text"]) > preview_chars}
                      for match in document_matches[:ROUTER_CHUNK_LIMIT]]
        if prompt_version in COVERAGE_PROMPTS:
            candidates = [{"label": f"S{rank}", **candidate} for rank, candidate in enumerate(candidates, 1)]
        prompt = json.dumps({"question": question, "document_candidates": candidates}, ensure_ascii=False)
    request = {"instructions": instructions, "prompt": prompt, "text_format": text_format}
    if writer is None:
        response = generate_text(client, generator, **request)
    else:
        response = generate_with_trace(writer, trace_id, "router_decision", client, generator, **request)
    if response["status"] != "completed":
        raise ValueError("The router response did not complete.")
    choice = json.loads(response["answer"])
    if not isinstance(choice, dict) or choice.get("workflow") not in choices:
        raise ValueError("The router did not return a supported workflow.")
    result = {
        "workflow": choice["workflow"],
        "prompt_version": prompt_version,
        "model": response["model"],
        "usage": response["usage"],
        "elapsed_seconds": perf_counter() - started,
    }
    if prompt_version in COVERAGE_PROMPTS:
        requirements = validate_requirements(choice.get("requirements"), {item["label"] for item in candidates})
        result.update(requirements=requirements, model_workflow=choice["workflow"])
        if not requirements or any(not item["supported"] for item in requirements):
            result["workflow"] = "agentic"
    if joint_answer and result["workflow"] == "simple":
        result["answer_candidate"] = {
            **response, "answer": json.dumps({"answer": choice.get("answer"), "status": choice.get("status")}),
            "prompt_version": prompt_version, "prompt_sha256": sha256(instructions.encode()).hexdigest(),
        }
    return result


def validate_requirements(requirements, source_labels: set[str]) -> list[dict]:
    """Check the model's evidence references and conservatively route unresolved facts."""
    if not isinstance(requirements, list):
        raise ValueError("The router did not return valid evidence requirements.")
    for item in requirements:
        if (not isinstance(item, dict) or not all(isinstance(item.get(key), str)
                for key in ("fact", "evidence_type", "detail", "search_query"))
                or not item["fact"].strip() or item["evidence_type"] not in EVIDENCE_TYPES
                or type(item.get("supported")) is not bool
                or not isinstance(item.get("source_labels"), list)
                or not all(isinstance(label, str) for label in item["source_labels"])):
            raise ValueError("The router did not return valid evidence requirements.")
        labels = item["source_labels"]
        item["source_labels"] = [label for label in labels if label in source_labels]
        if item["supported"] and item["evidence_type"] == "sandbox_record":
            item.update(supported=False, detail="A matching sandbox tool result is required.")
        if item["supported"] and item["evidence_type"] == "document" and (
                not labels or len(labels) != len(item["source_labels"])):
            item.update(supported=False, detail="Document support is missing or references unavailable sources.")
        if item["supported"] or item["evidence_type"] != "document":
            item["search_query"] = ""
    return requirements


def answer_question(connection, writer, embedder, client, generator: GeneratorSettings, index_id: str,
                    question: str, *, run_id=None, question_id=None, enhanced_options: dict | None = None,
                    agentic_registry: dict | None = None, prompt_version: str = PROMPT_VERSION,
                    evidence_fallback=True, evidence_prompt_version=DEFAULT_EVIDENCE_PROMPT_VERSION,
                    simple_document_fallback: Literal["agentic", "enhanced"] = "agentic",
                    fixed_workflow: Literal["simple", "enhanced", "agentic"] | None = None,
                    router_rerank_options: dict | None = None) -> dict:
    """Run the routing decision and all workflow attempts under the same trace.

    Enhanced options supply its scorer, reranker settings and any tool state bindings.
    The Agentic registry supplies all tools available for that run.
    By default, insufficient evidence in Simple or Enhanced permits one Agentic fallback.
    A fixed workflow reuses a recorded route during a matched evaluation.
    """
    if writer is connection or not writer.autocommit:
        raise ValueError("Tracing requires a separate autocommit writer connection.")
    if fixed_workflow is not None and fixed_workflow not in WORKFLOWS:
        raise ValueError("The fixed workflow must be a supported workflow.")
    coverage_mode = prompt_version in COVERAGE_PROMPTS
    if coverage_mode:
        evidence_prompt_version = answer_status.COMPLETENESS_VERSION
        if fixed_workflow is None and router_rerank_options is None:
            raise ValueError("Router V11 requires the 0.6B reranker.")
    if prompt_version in (EVIDENCE_AWARE_TWO_ROUTE_VERSION, *COVERAGE_PROMPTS) and (
            fixed_workflow == "enhanced" or simple_document_fallback != "agentic"):
        raise ValueError("This Router version supports only Simple and Agentic.")
    reviewed = evidence_prompt_version == answer_evidence_v3.VERSION
    status_mode = evidence_prompt_version in answer_status.VERSIONS
    preserve_evidence = reviewed or status_mode
    if status_mode and prompt_version not in (EVIDENCE_AWARE_TWO_ROUTE_VERSION, *COVERAGE_PROMPTS):
        raise ValueError("The conditional review policy requires Simple-or-Agentic routing.")
    if reviewed and simple_document_fallback != "agentic":
        raise ValueError("Reviewed routing preserves evidence for direct Agentic fallback.")

    trace_id = start_trace(writer, question, "routed", run_id=run_id, question_id=question_id,
                           configuration={"router": {"prompt_version": prompt_version}})
    document_matches = None
    retrieval_seconds = None
    try:
        if fixed_workflow is None:
            if prompt_version in EVIDENCE_AWARE_PROMPTS:
                started = perf_counter()
                if coverage_mode:
                    document_matches = retrieve_reranked_with_trace(
                        connection, writer, embedder, index_id, question, **router_rerank_options,
                        trace_id=trace_id, candidate_limit=ROUTER_RERANK_CANDIDATES,
                        retrieval_span_name="router_hybrid_retrieval", rerank_span_name="router_rerank",
                    )
                else:
                    document_matches, _ = retrieve_with_trace(
                        connection, writer, embedder, index_id, question, limit=ROUTER_CHUNK_LIMIT,
                        trace_id=trace_id, span_name="router_dense_retrieval",
                    )
                retrieval_seconds = perf_counter() - started
            decision = choose_workflow(client, generator, question, writer=writer, trace_id=trace_id,
                                       prompt_version=prompt_version, document_matches=document_matches)
        else:
            decision = {"workflow": fixed_workflow, "prompt_version": prompt_version, "elapsed_seconds": 0.0}
    except Exception as exc:
        finish_trace(writer, trace_id, error={"type": type(exc).__name__, "message": "Router decision failed."})
        raise
    selected = decision["workflow"]
    answer_candidate = decision.pop("answer_candidate", None)
    routing = {
        "prompt_version": decision["prompt_version"], "selected_workflow": selected,
        "elapsed_seconds": decision["elapsed_seconds"],
    }
    question_requirements = decision.get("requirements", [])
    if coverage_mode and "requirements" in decision:
        routing.update(requirements=decision["requirements"], model_workflow=decision["model_workflow"])
    if prompt_version == JOINT_PROMPT_VERSION:
        routing["joint_answer"] = answer_candidate is not None
    if document_matches is not None:
        routing["pre_retrieval"] = {"index_id": index_id, "method": "dense", "limit": ROUTER_CHUNK_LIMIT,
                                    "preview_chars": None if coverage_mode else ROUTER_PREVIEW_CHARS,
                                    "elapsed_seconds": retrieval_seconds,
                                    "chunk_ids": [match["chunk_id"] for match in document_matches]}
        if coverage_mode:
            routing["pre_retrieval"].update(
                method="hybrid_reranked", candidate_limit=ROUTER_RERANK_CANDIDATES,
                candidates_per_method=HYBRID_CANDIDATES, rrf_k=RRF_K,
                reranker=router_rerank_options["reranker_settings"],
            )
            if selected == "agentic":
                routing["agentic_initial_chunk_ids"] = routing["pre_retrieval"]["chunk_ids"]
    if fixed_workflow is not None:
        routing["decision_source"] = "fixed"
    if evidence_fallback:
        routing.update(evidence_fallback=True, evidence_prompt_version=evidence_prompt_version,
                       simple_document_fallback=simple_document_fallback, final_workflow=selected)
    if reviewed:
        routing.update(answer_review_version=answer_evidence_v3.REVIEW_VERSION,
                       reference_validation_version=answer_evidence_v3.VALIDATION_VERSION,
                       answer_output_token_limit=max(generator.max_output_tokens, answer_evidence_v3.MAX_OUTPUT_TOKENS),
                       preserve_fallback_evidence=True)
    if status_mode:
        routing.update(answer_review_version=answer_status.REVIEW_VERSION,
                       answer_review_policy="technical_validation_only",
                       answer_output_token_limit=max(generator.max_output_tokens, answer_status.MAX_OUTPUT_TOKENS),
                       preserve_fallback_evidence=True)

    def run_workflow(workflow, *, finalize_trace, prior=None):
        options = ({"evidence_prompt_version": evidence_prompt_version, "finalize_trace": finalize_trace}
                   if evidence_fallback or coverage_mode else {})
        if workflow == "simple":
            if coverage_mode:
                options["question_requirements"] = question_requirements
            if answer_candidate is not None:
                options["answer_candidate"] = answer_candidate
            return simple.answer_question(connection, writer, embedder, client, generator, index_id, question,
                                          trace_id=trace_id, retrieved_matches=document_matches, **options)
        if workflow == "enhanced":
            if enhanced_options is None:
                raise ValueError("The routed Enhanced workflow requires Enhanced options.")
            return enhanced.answer_question(connection, embedder, client, generator, index_id, question,
                                            mode="threshold", writer=writer, trace_id=trace_id,
                                            **enhanced_options, **options)
        if agentic_registry is None:
            raise ValueError("The routed Agentic workflow requires a tool registry.")
        agentic_options = {}
        if preserve_evidence:
            agentic_options.update(reviewed=reviewed, status_mode=status_mode)
            if prior is not None:
                agentic_options["initial_context"] = {
                    "chunks": prior.get("context", []), "tool_results": prior.get("tool_results", []),
                    "answer": prior.get("answer"), "initial_candidate": prior.get("initial_candidate"),
                    "requirements": prior.get("requirements", []),
                }
            if coverage_mode:
                agentic_options["status_version"] = evidence_prompt_version
                context = agentic_options.setdefault("initial_context", {
                    "chunks": document_matches or [], "tool_results": [],
                })
                context["question_requirements"] = question_requirements
        return agentic.answer_with_trace(writer, trace_id, client, generator, question, agentic_registry,
                                         reader=connection, **agentic_options)

    try:
        update_trace_configuration(writer, trace_id, {"router": routing})
        defer = evidence_fallback and selected != "agentic"
        result = run_workflow(selected, finalize_trace=not defer)
        if defer:
            needs_more = result["ok"] and result.get("evidence_status") == answer_evidence.INSUFFICIENT
            needs_repair = preserve_evidence and (not result["ok"] or
                                         result.get("evidence_status") == answer_evidence_v3.REPAIR_REQUIRED)
            if needs_more or needs_repair:
                missing_type = result.get("missing_evidence_type") or "unknown"
                fallback = simple_document_fallback if selected == "simple" and missing_type == "document" else "agentic"
                available = enhanced_options is not None if fallback == "enhanced" else agentic_registry is not None
                routing.update(initial_evidence_status=(answer_evidence_v3.REPAIR_REQUIRED if needs_repair
                                                        else answer_evidence.INSUFFICIENT),
                               missing_evidence_type=missing_type)
                if available:
                    routing["final_workflow"] = fallback
                    if preserve_evidence:
                        routing["fallback_evidence"] = {
                            "chunk_ids": [chunk["chunk_id"] for chunk in result.get("context", [])],
                            "tool_call_ids": [tool["call_id"] for tool in result.get("tool_results", [])],
                        }
                update_trace_configuration(writer, trace_id, {"router": routing})
                if available:
                    result = run_workflow(fallback, finalize_trace=True, prior=result)
                    return {**result, "routing": {**decision, **routing}}
            finish_trace(writer, trace_id, answer=result["answer"], error=result["trace_error"])
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": f"Routed {routing.get('final_workflow', selected)} workflow failed."}
        finish_trace(writer, trace_id, error=error, if_open=True)
        raise
    return {**result, "routing": {**decision, **routing} if evidence_fallback else decision}
