"""Fixed document-tool call, evidence checks and a source-backed answer."""

from dataclasses import asdict
from hashlib import sha256
from importlib.resources import files

from rag_workflow_lab.evidence import THRESHOLD, assess_evidence
from rag_workflow_lab.llm import build_answer_input, generate_text
from rag_workflow_lab.retrieval import HYBRID_CANDIDATES, RERANK_CANDIDATES, RRF_K
from rag_workflow_lab.source_context import VERSION as SOURCE_CONTEXT_VERSION, attach_source_context
from rag_workflow_lab.tool_selection import PROMPT_VERSION as SELECTOR_PROMPT_VERSION
from rag_workflow_lab.tools.retrieval import TOOL_DEFINITION, TOOL_VERSION, make_search_documents
from rag_workflow_lab.tracing import (
    finish_span, finish_trace, generate_with_trace, start_span, start_trace, update_trace_configuration,
    validate_citations_with_trace,
)
from rag_workflow_lab.validation import CITATION_VERSION, validate_citations
from rag_workflow_lab.workflows import answer_evidence, answer_evidence_v3
from rag_workflow_lab.workflows.enhanced_tools import ANSWER_PROMPT_VERSION as TOOL_ANSWER_PROMPT_VERSION
from rag_workflow_lab.workflows.enhanced_tools import excluded_tools, prepare_tool_context, tool_workflow_version


PROMPT_VERSION = "answer_v1"
SCHEMA_ANSWER_PROMPT_VERSION = "answer_tools_v2"
INDEX_ANSWER_PROMPT_VERSION = "answer_tools_v3"
PLAN_ANSWER_PROMPT_VERSION = "answer_tools_v4"
BACKUP_ANSWER_PROMPT_VERSION = "answer_tools_v5"
STATISTICS_ANSWER_PROMPT_VERSION = "answer_tools_v6"
RUNTIME_MODES = ("baseline", "threshold")


def prepare_context(connection, embedder, index_id: str, question: str, score_passage,
                    *, mode: str, writer=None, trace_id=None, reranker_settings=None) -> dict:
    """Retrieve documents and apply the selected document policy."""
    if mode not in RUNTIME_MODES:
        raise ValueError(f"Enhanced runtime mode must be one of {RUNTIME_MODES}.")
    search_documents = make_search_documents(connection, embedder, index_id, score_passage,
                                            writer=writer, trace_id=trace_id, reranker_settings=reranker_settings)
    matches = search_documents(question)
    if writer is None:
        check = assess_evidence(question, matches, mode=mode)
    else:
        span_id = start_span(writer, trace_id, "validation", "document_gate", {
            "question": question, "mode": mode, "threshold": THRESHOLD,
            "chunk_ids": [match["chunk_id"] for match in matches],
        })
        try:
            check = assess_evidence(question, matches, mode=mode)
        except Exception as exc:
            finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Document gate failed."})
            raise
        finish_span(writer, span_id, outputs=check)
    return {"context": matches if check["allowed"] else [],
            "retrieved_chunks": matches, "evidence_check": check}


def answer_question(connection, embedder, client, generator, index_id: str, question: str,
                    score_passage, *, mode: str, writer=None, reranker_settings=None,
                    run_id=None, question_id=None, configuration=None, trace_id=None,
                    tool_index_id: str | None = None, replica_state_id: str | None = None,
                    schema_state_id: str | None = None, table_index_state_id: str | None = None,
                    plan_state_id: str | None = None, backup_state_id: str | None = None,
                    statistics_state_id: str | None = None, evidence_prompt_version: str | None = None,
                    finalize_trace=True) -> dict:
    """Optionally record the entire workflow using a separate autocommit writer.

    The caller supplies the loaded scorer's settings; no model identity is inferred.
    Without a writer, the existing untraced behavior is preserved.
    """
    if mode not in RUNTIME_MODES:
        raise ValueError(f"Enhanced runtime mode must be one of {RUNTIME_MODES}.")
    has_tool_state = any(state is not None for state in (
        replica_state_id, schema_state_id, table_index_state_id, plan_state_id, backup_state_id, statistics_state_id,
    ))
    if (tool_index_id is not None) != has_tool_state:
        raise ValueError("Tool-enabled Enhanced requires a tool index and at least one sandbox state.")
    if tool_index_id is not None and mode != "threshold":
        raise ValueError("Tool-enabled Enhanced requires the document threshold.")
    tools_enabled = tool_index_id is not None
    prompt_version = PROMPT_VERSION
    if tools_enabled:
        prompt_version = SCHEMA_ANSWER_PROMPT_VERSION if schema_state_id is not None else TOOL_ANSWER_PROMPT_VERSION
    if table_index_state_id is not None:
        prompt_version = INDEX_ANSWER_PROMPT_VERSION
    if plan_state_id is not None:
        prompt_version = PLAN_ANSWER_PROMPT_VERSION
    if backup_state_id is not None:
        prompt_version = BACKUP_ANSWER_PROMPT_VERSION
    if statistics_state_id is not None:
        prompt_version = STATISTICS_ANSWER_PROMPT_VERSION
    tool_options = {"tool_index_id": tool_index_id, "replica_state_id": replica_state_id,
                    "schema_state_id": schema_state_id, "table_index_state_id": table_index_state_id,
                    "plan_state_id": plan_state_id, "backup_state_id": backup_state_id,
                    "statistics_state_id": statistics_state_id}
    if writer is None:
        if trace_id is not None:
            raise ValueError("Reusing an Enhanced trace requires its writer connection.")
        return _answer_question(connection, embedder, client, generator, index_id, question, score_passage,
                                mode=mode, prompt_version=prompt_version,
                                evidence_prompt_version=evidence_prompt_version, **tool_options)
    if writer is connection or not writer.autocommit:
        raise ValueError("Tracing requires a separate autocommit writer connection.")
    if reranker_settings is None:
        raise ValueError("Traced Enhanced answers require the loaded scorer's reranker settings.")
    reranker = {key: reranker_settings[key] for key in ("model_id", "revision", "device", "dtype", "max_tokens", "instruction")}
    settings = embedder.settings
    tool_configuration = ({"workflow_version": tool_workflow_version(schema_state_id, table_index_state_id, plan_state_id,
                                                                   backup_state_id, statistics_state_id),
                           "tool_path": {**tool_options, "candidate_limit": 3,
                                         "exclude_tools": list(excluded_tools(replica_state_id, schema_state_id, table_index_state_id,
                                                                             plan_state_id, backup_state_id, statistics_state_id)),
                                         "selection": "one_luna_pass", "selector_prompt_version": SELECTOR_PROMPT_VERSION,
                                         "argument_validation": "candidate_and_schema",
                                         "tool_failure_policy": "use_available_sources",
                                         "source_context_version": SOURCE_CONTEXT_VERSION if backup_state_id is not None else None,
                                         "document_gate_only": True,
                                         "execution": "one_call_per_tool_in_selection_order"}} if tools_enabled else {})
    trace_configuration = {
        **(configuration or {}), "generator": asdict(generator) if generator is not None else None,
        **tool_configuration,
        "embedding": {key: getattr(settings, key) for key in ("model_id", "revision", "dimensions", "device", "max_tokens")},
        "retrieval": {"index_id": index_id, "method": "hybrid", "candidates_per_method": HYBRID_CANDIDATES,
                      "rrf_k": RRF_K, "rerank_candidates": RERANK_CANDIDATES, "context_limit": 5},
        "reranker": {**reranker, "batch_size": 1}, "evidence_mode": mode, "threshold": THRESHOLD,
        "document_tool": {"version": TOOL_VERSION, "definition": TOOL_DEFINITION, "selection": "fixed_python"},
        "answer_prompt_version": prompt_version,
        "citation_validation": CITATION_VERSION,
    }
    if evidence_prompt_version:
        trace_configuration["answer_evidence_version"] = evidence_prompt_version
    if trace_id is None:
        trace_id = start_trace(writer, question, "enhanced", run_id=run_id, question_id=question_id,
                               configuration=trace_configuration)
    else:
        update_trace_configuration(writer, trace_id, trace_configuration)
    try:
        result = _answer_question(connection, embedder, client, generator, index_id, question, score_passage,
                                  mode=mode, prompt_version=prompt_version, writer=writer, trace_id=trace_id,
                                  reranker_settings=reranker, evidence_prompt_version=evidence_prompt_version,
                                  **tool_options)
    except Exception as exc:
        finish_trace(writer, trace_id, error={"type": type(exc).__name__, "message": "Enhanced workflow failed."})
        raise
    error = None if result["ok"] else {
        "type": "EnhancedOutputError", "message": "Answer output was invalid or incomplete.",
    }
    if result["citation_validation"] is not None and not result["citation_validation"]["valid"]:
        error = {"type": "CitationValidationError", "message": "Answer cites labels outside the supplied sources."}
    if finalize_trace:
        finish_trace(writer, trace_id, answer=result["answer"], error=error)
    if evidence_prompt_version:
        result["trace_error"] = error
    return {"trace_id": trace_id, **result}


def _answer_question(connection, embedder, client, generator, index_id, question, score_passage,
                     *, mode, prompt_version, writer=None, trace_id=None, reranker_settings=None,
                     tool_index_id=None, replica_state_id=None, schema_state_id=None, table_index_state_id=None,
                     plan_state_id=None, backup_state_id=None, statistics_state_id=None,
                     evidence_prompt_version=None) -> dict:
    """Generate from accepted context; normal evidence rejection returns a fixed abstention."""
    tools_enabled = tool_index_id is not None
    prepared = prepare_context(connection, embedder, index_id, question, score_passage,
                               mode=mode, writer=writer, trace_id=trace_id, reranker_settings=reranker_settings)
    if backup_state_id is not None:
        prepared["context"] = attach_source_context(connection, index_id, prepared["context"], writer=writer, trace_id=trace_id)
    if tools_enabled:
        prepared = prepare_tool_context(connection, embedder, client, generator, question, prepared,
                                        tool_index_id, replica_state_id, schema_state_id=schema_state_id,
                                        table_index_state_id=table_index_state_id, plan_state_id=plan_state_id,
                                        backup_state_id=backup_state_id, statistics_state_id=statistics_state_id,
                                        writer=writer, trace_id=trace_id)
    prompt, sources = ((prepared["answer_prompt"], prepared["evidence_sources"]) if tools_enabled else
                       build_answer_input(question, prepared["context"]))
    if not sources:
        evidence = answer_evidence.NO_EVIDENCE if evidence_prompt_version else {}
        return {**prepared, "ok": True, "outcome": "abstained", "answer": answer_evidence.NO_EVIDENCE["answer"],
                **evidence, "sources": [], "generation": None, "citation_validation": None}

    instructions = files("rag_workflow_lab").joinpath(f"prompts/{prompt_version}.md").read_text(encoding="utf-8")
    options = {}
    reviewed = evidence_prompt_version == answer_evidence_v3.VERSION
    if evidence_prompt_version and not reviewed:
        instructions = answer_evidence.add_instructions(instructions, evidence_prompt_version)
        options["text_format"] = answer_evidence.FORMATS[evidence_prompt_version]
    if reviewed:
        response = answer_evidence_v3.generate_reviewed_answer(client, generator, prompt=prompt,
                                                              instructions=instructions, writer=writer, trace_id=trace_id)
    elif writer is None:
        response = generate_text(client, generator, instructions=instructions, prompt=prompt, **options)
    else:
        response = generate_with_trace(writer, trace_id, "answer", client, generator,
                                       instructions=instructions, prompt=prompt, **options)
    if evidence_prompt_version and not reviewed:
        response = answer_evidence.unpack(response, version=evidence_prompt_version, prompt=prompt,
                                          writer=writer, trace_id=trace_id)
    ok = (response["status"] == "completed" and bool(response["answer"].strip())
          and response.get("evidence_status") != answer_evidence_v3.REPAIR_REQUIRED)
    validation = None
    if ok:
        validation = (validate_citations(response["answer"], sources) if writer is None
                      else validate_citations_with_trace(writer, trace_id, response["answer"], sources))
        ok = validation["valid"]
    evidence = {key: response[key] for key in ("evidence_status", "missing_evidence_type") if key in response}
    if reviewed:
        evidence.update({key: response[key] for key in ("requirements", "supported_abstention", "initial_candidate")
                         if key in response})
    outcome = ("abstained" if evidence.get("evidence_status") == answer_evidence.INSUFFICIENT
               or evidence.get("supported_abstention") else "answered") if ok else "error"
    return {**prepared, **evidence, "ok": ok, "outcome": outcome,
            "citation_validation": validation,
            "answer": response["answer"], "sources": sources, "generation": {
                "prompt_version": prompt_version,
                "instructions_sha256": sha256(instructions.encode()).hexdigest(),
                "instructions": instructions, "prompt": prompt, "generator": asdict(generator),
                "service_tier": "default", "store": False, "response": response,
            }}
