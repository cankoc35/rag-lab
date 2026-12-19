"""Dense retrieval and one evidence-backed answer, recorded under one trace."""

from dataclasses import asdict
from hashlib import sha256
from importlib.resources import files
import json

from rag_workflow_lab.llm import build_answer_input
from rag_workflow_lab.tracing import (
    finish_trace, generate_with_trace, retrieve_with_trace, start_trace, update_trace_configuration,
    validate_citations_with_trace,
)
from rag_workflow_lab.validation import CITATION_VERSION
from rag_workflow_lab.workflows import answer_evidence, answer_evidence_v3, answer_status


PROMPT_VERSION = "answer_v1"


def answer_question(connection, writer, embedder, client, generator, index_id: str, question: str,
                    *, run_id=None, question_id=None, configuration=None, trace_id=None,
                    evidence_prompt_version: str | None = None, finalize_trace=True, retrieved_matches=None,
                    question_requirements=(), answer_candidate=None) -> dict:
    """Use only the raw question and retrieved chunks; callers own clients/connections."""
    if writer is connection or not writer.autocommit:
        raise ValueError("Tracing requires a separate autocommit writer connection.")
    instructions = files("rag_workflow_lab").joinpath(f"prompts/{PROMPT_VERSION}.md").read_text(encoding="utf-8")
    reviewed = evidence_prompt_version == answer_evidence_v3.VERSION
    status_mode = evidence_prompt_version in answer_status.VERSIONS
    if evidence_prompt_version and not (reviewed or status_mode):
        instructions = answer_evidence.add_instructions(instructions, evidence_prompt_version)
    traced_instructions = (answer_evidence.add_instructions(instructions, evidence_prompt_version)
                           if reviewed or status_mode else instructions)
    settings = embedder.settings
    trace_configuration = {
        **(configuration or {}), "generator": asdict(generator),
        "embedding": {"model_id": settings.model_id, "revision": settings.revision,
                      "dimensions": settings.dimensions, "device": settings.device,
                      "max_tokens": settings.max_tokens},
        "retrieval": {"index_id": index_id, "method": "dense", "limit": 5, "distance_metric": "cosine"},
        "answer_prompt": {"version": PROMPT_VERSION, "sha256": sha256(traced_instructions.encode()).hexdigest()},
        "citation_validation": CITATION_VERSION,
        "context_policy": "All retrieved chunks, whole and untruncated; no final token budget selected.",
    }
    if evidence_prompt_version:
        trace_configuration["answer_prompt"]["evidence_version"] = evidence_prompt_version
    if answer_candidate is not None:
        trace_configuration["answer_prompt"].update(
            source="router_decision", candidate_version=answer_candidate["prompt_version"],
            candidate_sha256=answer_candidate["prompt_sha256"],
        )
    if retrieved_matches is not None:
        trace_configuration["retrieval"]["reused_router_retrieval"] = True
        if any("reranker_score" in match for match in retrieved_matches):
            trace_configuration["retrieval"]["method"] = "hybrid_reranked"
            trace_configuration["retrieval"].pop("distance_metric")
    if trace_id is None:
        trace_id = start_trace(writer, question, "simple", run_id=run_id, question_id=question_id,
                               configuration=trace_configuration)
    else:
        update_trace_configuration(writer, trace_id, trace_configuration)
    matches = retrieved_matches
    if matches is None:
        try:
            matches, _ = retrieve_with_trace(connection, writer, embedder, index_id, question, trace_id=trace_id)
        except Exception as exc:
            finish_trace(writer, trace_id, error={"type": type(exc).__name__, "message": "Simple retrieval failed."})
            raise

    prompt, sources = build_answer_input(question, matches)
    if question_requirements:
        prompt = json.dumps({**json.loads(prompt), "question_requirements": question_requirements}, ensure_ascii=False)
    if evidence_prompt_version and not sources:
        result = {**answer_evidence.NO_EVIDENCE, "trace_id": trace_id, "sources": sources,
                  "ok": True, "outcome": "abstained", "citation_validation": None, "trace_error": None}
        if reviewed or status_mode:
            result["context"] = matches
        if finalize_trace:
            finish_trace(writer, trace_id, answer=result["answer"])
        return result

    def finish_failed_request(exc):
        error = {"type": type(exc).__name__, "message": "Answer generation failed."}
        finish_trace(writer, trace_id, error=error)

    if status_mode:
        result = answer_status.generate_answer(client, generator, prompt=prompt, instructions=instructions,
                                               sources=sources, writer=writer, trace_id=trace_id,
                                               version=evidence_prompt_version, candidate=answer_candidate)
    elif reviewed:
        result = answer_evidence_v3.generate_reviewed_answer(client, generator, prompt=prompt,
                                                            instructions=instructions, writer=writer, trace_id=trace_id)
    else:
        result = generate_with_trace(writer, trace_id, "answer", client, generator, instructions=instructions,
                                     prompt=prompt, sources=sources, incomplete_error_type="IncompleteAnswer",
                                     on_request_error=finish_failed_request,
                                     text_format=answer_evidence.FORMATS.get(evidence_prompt_version))
        if evidence_prompt_version:
            try:
                result = answer_evidence.unpack(result, version=evidence_prompt_version, prompt=prompt,
                                                writer=writer, trace_id=trace_id)
            except ValueError as exc:
                finish_failed_request(exc)
                raise

    ok = (result["status"] == "completed" and bool(result["answer"].strip())
          and result.get("evidence_status") != answer_evidence_v3.REPAIR_REQUIRED)
    error = None if ok else {"type": "IncompleteAnswer", "message": "No completed, nonempty answer was returned."}
    validation = result.get("citation_validation") if status_mode else None
    if ok and not status_mode:
        try:
            validation = validate_citations_with_trace(writer, trace_id, result["answer"], sources)
        except Exception as exc:
            finish_trace(writer, trace_id, answer=result["answer"],
                         error={"type": type(exc).__name__, "message": "Citation validation failed."})
            raise
        ok = validation["valid"]
        error = None if ok else {
            "type": "CitationValidationError", "message": "Answer cites labels outside the supplied sources.",
        }
    if finalize_trace:
        finish_trace(writer, trace_id, answer=result["answer"], error=error)
    if evidence_prompt_version:
        result["outcome"] = ("abstained" if result.get("evidence_status") == answer_evidence.INSUFFICIENT
                             or result.get("supported_abstention")
                             else "answered") if ok else "error"
        result["trace_error"] = error
    if reviewed or status_mode:
        result["context"] = matches
    return {"trace_id": trace_id, "sources": sources, "ok": ok, "citation_validation": validation, **result}
