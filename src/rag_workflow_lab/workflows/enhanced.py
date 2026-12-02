"""Fixed document-tool call, evidence checks and a source-backed answer."""

from dataclasses import asdict
from hashlib import sha256
from importlib.resources import files

from rag_workflow_lab.evidence import (
    MIXED_PROMPT_VERSION, MODES, PROMPT_VERSION as CHECKER_PROMPT_VERSION,
    QUOTE_CHECK_VERSION, THRESHOLD, assess_evidence,
)
from rag_workflow_lab.llm import build_answer_input, generate_text
from rag_workflow_lab.retrieval import HYBRID_CANDIDATES, RERANK_CANDIDATES, RRF_K
from rag_workflow_lab.tool_selection import PROMPT_VERSION as SELECTOR_PROMPT_VERSION
from rag_workflow_lab.tools.retrieval import TOOL_DEFINITION, TOOL_VERSION, make_search_documents
from rag_workflow_lab.tracing import (
    finish_span, finish_trace, generate_with_trace, start_span, start_trace,
    validate_citations_with_trace,
)
from rag_workflow_lab.validation import CITATION_VERSION, validate_citations
from rag_workflow_lab.workflows.enhanced_tools import ANSWER_PROMPT_VERSION as TOOL_ANSWER_PROMPT_VERSION
from rag_workflow_lab.workflows.enhanced_tools import WORKFLOW_VERSION, prepare_tool_context


PROMPT_VERSION = "answer_v1"


def prepare_context(connection, embedder, index_id: str, question: str, score_passage,
                    *, mode: str, client=None, generator=None, writer=None, trace_id=None,
                    reranker_settings=None, validation_name: str = "evidence_check") -> dict:
    """Return usable context only when the selected policy allows generation."""
    if mode not in MODES:
        raise ValueError(f"Evidence mode must be one of {MODES}.")
    search_documents = make_search_documents(connection, embedder, index_id, score_passage,
                                            writer=writer, trace_id=trace_id, reranker_settings=reranker_settings)
    matches = search_documents(question)
    if writer is None:
        check = assess_evidence(question, matches, mode=mode, client=client, generator=generator)
    else:
        span_id = start_span(writer, trace_id, "validation", validation_name, {
            "question": question, "mode": mode, "threshold": THRESHOLD,
            "chunk_ids": [match["chunk_id"] for match in matches],
            "prompt_version": CHECKER_PROMPT_VERSION, "quote_validation": QUOTE_CHECK_VERSION,
        })
        try:
            check = assess_evidence(question, matches, mode=mode, client=client, generator=generator,
                                    writer=writer, trace_id=trace_id, parent_span_id=span_id)
        except Exception as exc:
            finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Evidence check failed."})
            raise
        error = None if check["decision"] != "error" else {
            "type": "EvidenceCheckError", "message": "Evidence check returned invalid or incomplete output.",
        }
        finish_span(writer, span_id, outputs=check, error=error)
    return {"context": matches if check["allowed"] else [],
            "retrieved_chunks": matches, "evidence_check": check}


def answer_question(connection, embedder, client, generator, index_id: str, question: str,
                    score_passage, *, mode: str, writer=None, reranker_settings=None,
                    run_id=None, question_id=None, configuration=None,
                    tool_index_id: str | None = None, replica_state_id: str | None = None) -> dict:
    """Optionally record the entire workflow using a separate autocommit writer.

    The caller supplies the loaded scorer's settings; no model identity is inferred.
    Without a writer, the existing untraced behavior is preserved.
    """
    if mode not in MODES:
        raise ValueError(f"Evidence mode must be one of {MODES}.")
    if (tool_index_id is None) != (replica_state_id is None):
        raise ValueError("Tool-enabled Enhanced requires both a tool index and a replica observation state.")
    if tool_index_id is not None and mode != "threshold_sufficiency":
        raise ValueError("Tool-enabled Enhanced uses document threshold followed by joint sufficiency.")
    tool_options = {"tool_index_id": tool_index_id, "replica_state_id": replica_state_id}
    if writer is None:
        return _answer_question(connection, embedder, client, generator, index_id, question, score_passage,
                                mode=mode, **tool_options)
    if writer is connection or not writer.autocommit:
        raise ValueError("Tracing requires a separate autocommit writer connection.")
    if reranker_settings is None:
        raise ValueError("Traced Enhanced answers require the loaded scorer's reranker settings.")
    reranker = {key: reranker_settings[key] for key in ("model_id", "revision", "device", "dtype", "max_tokens", "instruction")}
    settings = embedder.settings
    tools_enabled = tool_index_id is not None
    tool_configuration = ({"workflow_version": WORKFLOW_VERSION,
                           "tool_path": {**tool_options, "candidate_limit": 3, "exclude_tools": ["search_documents"],
                                         "selection": "one_luna_pass", "selector_prompt_version": SELECTOR_PROMPT_VERSION,
                                         "document_gate_only": True, "joint_sufficiency": True,
                                         "execution": "one_call_per_tool_in_selection_order"}} if tools_enabled else {})
    trace_id = start_trace(writer, question, "enhanced", run_id=run_id, question_id=question_id, configuration={
        **(configuration or {}), "generator": asdict(generator) if generator is not None else None,
        **tool_configuration,
        "embedding": {key: getattr(settings, key) for key in ("model_id", "revision", "dimensions", "device", "max_tokens")},
        "retrieval": {"index_id": index_id, "method": "hybrid", "candidates_per_method": HYBRID_CANDIDATES,
                      "rrf_k": RRF_K, "rerank_candidates": RERANK_CANDIDATES, "context_limit": 5},
        "reranker": {**reranker, "batch_size": 1}, "evidence_mode": mode, "threshold": THRESHOLD,
        "document_tool": {"version": TOOL_VERSION, "definition": TOOL_DEFINITION, "selection": "fixed_python"},
        "answer_prompt_version": TOOL_ANSWER_PROMPT_VERSION if tools_enabled else PROMPT_VERSION,
        "checker_prompt_version": MIXED_PROMPT_VERSION if tools_enabled else CHECKER_PROMPT_VERSION,
        "quote_validation": QUOTE_CHECK_VERSION,
        "citation_validation": CITATION_VERSION,
    })
    try:
        result = _answer_question(connection, embedder, client, generator, index_id, question, score_passage,
                                  mode=mode, writer=writer, trace_id=trace_id, reranker_settings=reranker, **tool_options)
    except Exception as exc:
        finish_trace(writer, trace_id, error={"type": type(exc).__name__, "message": "Enhanced workflow failed."})
        raise
    error = None if result["ok"] else {
        "type": "EnhancedOutputError", "message": "Evidence check or answer output was invalid or incomplete.",
    }
    if result["citation_validation"] is not None and not result["citation_validation"]["valid"]:
        error = {"type": "CitationValidationError", "message": "Answer cites labels outside the supplied sources."}
    finish_trace(writer, trace_id, answer=result["answer"], error=error)
    return {"trace_id": trace_id, **result}


def _answer_question(connection, embedder, client, generator, index_id, question, score_passage,
                     *, mode, writer=None, trace_id=None, reranker_settings=None,
                     tool_index_id=None, replica_state_id=None) -> dict:
    """Generate from accepted context; normal evidence rejection returns a fixed abstention."""
    tools_enabled = tool_index_id is not None
    options = {"validation_name": "document_gate"} if tools_enabled else {}
    prepared = prepare_context(connection, embedder, index_id, question, score_passage,
                               mode="threshold" if tools_enabled else mode, client=client, generator=generator,
                               writer=writer, trace_id=trace_id, reranker_settings=reranker_settings, **options)
    if tools_enabled:
        prepared = prepare_tool_context(connection, embedder, client, generator, question, prepared,
                                        tool_index_id, replica_state_id, writer=writer, trace_id=trace_id)
    check = prepared["evidence_check"]
    if not check["allowed"]:
        error = check["decision"] == "error"
        return {**prepared, "ok": not error, "outcome": "error" if error else "abstained",
                "answer": None if error else "The supplied evidence is insufficient to answer this question.",
                "sources": [], "generation": None, "citation_validation": None}

    prompt_version = TOOL_ANSWER_PROMPT_VERSION if tools_enabled else PROMPT_VERSION
    instructions = files("rag_workflow_lab").joinpath(f"prompts/{prompt_version}.md").read_text(encoding="utf-8")
    prompt, sources = ((prepared["answer_prompt"], prepared["evidence_sources"]) if tools_enabled else
                       build_answer_input(question, prepared["context"]))
    if writer is None:
        response = generate_text(client, generator, instructions=instructions, prompt=prompt)
    else:
        response = generate_with_trace(writer, trace_id, "answer", client, generator,
                                       instructions=instructions, prompt=prompt)
    ok = response["status"] == "completed" and bool(response["answer"].strip())
    validation = None
    if ok:
        validation = (validate_citations(response["answer"], sources) if writer is None
                      else validate_citations_with_trace(writer, trace_id, response["answer"], sources))
        ok = validation["valid"]
    return {**prepared, "ok": ok, "outcome": "answered" if ok else "error",
            "citation_validation": validation,
            "answer": response["answer"], "sources": sources, "generation": {
                "prompt_version": prompt_version,
                "instructions_sha256": sha256(instructions.encode()).hexdigest(),
                "instructions": instructions, "prompt": prompt, "generator": asdict(generator),
                "service_tier": "default", "store": False, "response": response,
            }}
