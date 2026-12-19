"""Raw-SQL trace writers and explicit retrieval/reranking/model-call wrappers."""

from hashlib import sha256
from dataclasses import asdict
import json
from uuid import uuid4

from rag_workflow_lab.embeddings import QUERY_PREFIX
from rag_workflow_lab.llm import generate_text
from rag_workflow_lab.retrieval import (
    HYBRID_CANDIDATES, RERANK_CANDIDATES, RRF_K, rerank_candidates, retrieve, retrieve_hybrid,
)
from rag_workflow_lab.validation import CITATION_VERSION, validate_citations


MAX_MODEL_REQUEST_ATTEMPTS = 2


def _json(value):
    return json.dumps(value, allow_nan=False) if value is not None else None


def start_trace(connection, question: str, workflow: str, *, run_id=None, question_id=None, configuration=None) -> str:
    """Insert a question attempt; the caller controls the writer transaction."""
    trace_id = str(uuid4())
    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO traces (trace_id, run_id, question_id, workflow, question, configuration)
            VALUES (%s, %s, %s, %s, %s, %s::jsonb)
        """, (trace_id, run_id, question_id, workflow, question, _json(configuration or {})))
    return trace_id


def finish_trace(connection, trace_id: str, *, answer=None, error=None, if_open=False) -> None:
    """Finish an open trace once. A caller can leave a finished trace untouched."""
    with connection.cursor() as cursor:
        cursor.execute("""
            UPDATE traces SET finished_at = clock_timestamp(), status = %s,
                              final_answer = %s, error = %s::jsonb
            WHERE trace_id = %s AND status = 'running'
        """, ("error" if error is not None else "ok", answer, _json(error), trace_id))
        if cursor.rowcount != 1 and not if_open:
            raise ValueError("Trace is missing or already finished.")


def update_trace_configuration(connection, trace_id: str, configuration: dict) -> None:
    """Merge workflow metadata into an open trace."""
    with connection.cursor() as cursor:
        cursor.execute("""
            UPDATE traces SET configuration = configuration || %s::jsonb
            WHERE trace_id = %s AND status = 'running'
        """, (_json(configuration), trace_id))
        if cursor.rowcount != 1:
            raise ValueError("Trace is missing or already finished.")


def start_span(connection, trace_id: str, kind: str, name: str, inputs: dict, *, parent_span_id=None) -> str:
    """Insert one operation; a parent must belong to the same trace."""
    span_id = str(uuid4())
    with connection.cursor() as cursor:
        cursor.execute("""
            INSERT INTO spans (span_id, trace_id, parent_span_id, kind, name, inputs)
            VALUES (%s, %s, %s, %s, %s, %s::jsonb)
        """, (span_id, trace_id, parent_span_id, kind, name, _json(inputs)))
    return span_id


def finish_span(connection, span_id: str, *, outputs=None, usage=None, cost=None, error=None) -> None:
    """Finish an operation; unknown usage/cost remain SQL NULL."""
    with connection.cursor() as cursor:
        cursor.execute("""
            UPDATE spans SET finished_at = clock_timestamp(), status = %s,
                             outputs = %s::jsonb, usage = %s::jsonb,
                             cost = %s::jsonb, error = %s::jsonb
            WHERE span_id = %s AND status = 'running'
        """, ("error" if error is not None else "ok", _json(outputs), _json(usage),
              _json(cost), _json(error), span_id))
        if cursor.rowcount != 1:
            raise ValueError("Span is missing or already finished.")


def generate_with_trace(writer, trace_id, name, client, generator, *, instructions, prompt,
                        text_format=None, tools=None, parent_span_id=None, return_on_request_error=False,
                        sources=None, incomplete_error_type="IncompleteResponse", on_request_error=None,
                        max_attempts=MAX_MODEL_REQUEST_ATTEMPTS) -> dict | None:
    """Record each model request and retry a connection error once when budget allows."""
    inputs = {"instructions": instructions, "prompt": prompt, "generator": asdict(generator),
              "instructions_sha256": sha256(instructions.encode()).hexdigest(),
              "service_tier": "default", "store": False}
    if text_format is not None:
        inputs["text_format"] = text_format
    if tools is not None:
        inputs.update(tools=tools, tool_choice="auto", parallel_tool_calls=True)
    if sources is not None:
        inputs["sources"] = sources
    options = {"text_format": text_format}
    if tools is not None:
        options["tools"] = tools
    for attempt in range(1, max_attempts + 1):
        if writer is not None:
            span_id = start_span(writer, trace_id, "llm", name, {**inputs, "request_attempt": attempt},
                                 parent_span_id=parent_span_id)
        try:
            result = generate_text(client, generator, instructions=instructions, prompt=prompt, **options)
        except Exception as exc:
            if writer is not None:
                finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Model request failed."})
            if attempt < max_attempts and _is_connection_error(exc):
                continue
            if on_request_error is not None:
                on_request_error(exc)
            if return_on_request_error:
                return None
            raise
        if writer is not None:
            ok = result["status"] == "completed" and bool(result["answer"].strip() or result.get("tool_calls"))
            error = None if ok else {
                "type": incomplete_error_type, "message": "No completed, nonempty response was returned.",
            }
            finish_span(writer, span_id, outputs={key: value for key, value in result.items() if key != "usage"},
                        usage=result["usage"], error=error)
        return {**result, "request_attempts": attempt}


def _is_connection_error(exc: Exception) -> bool:
    # Generation is optional in offline installs. APITimeoutError is a connection error.
    try:
        from openai import APIConnectionError
    except ImportError:
        return False
    return isinstance(exc, APIConnectionError)


def validate_citations_with_trace(writer, trace_id, answer: str, sources: list[dict]) -> dict:
    """Record a deterministic post-answer check; unknown labels preserve the raw answer."""
    span_id = start_span(writer, trace_id, "validation", "answer_citations", {
        "version": CITATION_VERSION, "answer": answer,
        "source_labels": [source["label"] for source in sources],
    })
    result = validate_citations(answer, sources)
    error = None if result["valid"] else {
        "type": "CitationValidationError", "message": "Answer cites labels outside the supplied sources.",
    }
    finish_span(writer, span_id, outputs=result, error=error)
    return result


def _rerank_trace_chunks(candidates):
    return [{**{key: match[key] for key in (
        "chunk_id", "snapshot_id", "source_id", "title", "url", "token_count", "text",
        "distance", "text_score", "dense_rank", "full_text_rank", "rrf_score",
    ) if key in match}, "metadata": {"heading_path": match["metadata"]["heading_path"]}}
        for match in candidates]


def retrieve_reranked_with_trace(connection, writer, embedder, index_id, question, score_passage,
                                *, trace_id, reranker_settings, parent_span_id=None,
                                candidate_limit=RERANK_CANDIDATES, retrieval_span_name="hybrid_retrieval",
                                rerank_span_name="rerank") -> list[dict]:
    """Record fused candidates and the full reranked order under the workflow's trace."""
    if writer is connection or not writer.autocommit:
        raise ValueError("Tracing requires a separate autocommit writer connection.")
    span_id = start_span(writer, trace_id, "retrieval", retrieval_span_name, {
        "question": question, "index_id": index_id, "candidates_per_method": HYBRID_CANDIDATES,
        "rrf_k": RRF_K, "limit": candidate_limit,
        "query_input_sha256": sha256((QUERY_PREFIX + question).encode()).hexdigest(),
    }, parent_span_id=parent_span_id)
    try:
        candidates = retrieve_hybrid(connection, embedder, index_id, question, limit=candidate_limit)
    except Exception as exc:
        finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Hybrid retrieval failed."})
        raise
    # Explicit fields exclude gold annotations or arbitrary caller metadata.
    chunks = _rerank_trace_chunks(candidates)
    finish_span(writer, span_id, outputs={"chunks": chunks})
    span_id = start_span(writer, trace_id, "reranking", rerank_span_name, {
        "question": question, "candidates": chunks, "reranker": reranker_settings,
        "passage_format": "heading_path joined by ' > ', then two newlines, then whole text",
        "limit": 5,
    }, parent_span_id=parent_span_id)
    try:
        ranked = rerank_candidates(question, candidates, score_passage)
    except Exception as exc:
        finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Reranking failed."})
        raise
    finish_span(writer, span_id, outputs={
        "ranking": [{"chunk_id": match["chunk_id"], "rrf_rank": match["rrf_rank"],
                     "reranker_score": match["reranker_score"]} for match in ranked],
        "selected_chunk_ids": [match["chunk_id"] for match in ranked[:5]],
    })
    return ranked[:5]


def retrieve_with_trace(connection, writer, embedder, index_id: str, question: str, limit: int = 5,
                        *, trace_id=None, run_id=None, question_id=None, configuration=None,
                        span_name="dense_retrieval") -> tuple[list[dict], str]:
    """Record one dense retrieval using a separate autocommit writer.

    Logging errors abort the call rather than silently dropping observations.
    Only explicit safe fields are recorded; driver/exception messages are omitted.
    An existing trace_id stays open for its owning workflow to finish.
    """
    if writer is connection or not writer.autocommit:
        raise ValueError("Tracing requires a separate autocommit writer connection.")
    owns_trace = trace_id is None
    if owns_trace:
        settings = embedder.settings
        trace_id = start_trace(writer, question, "dense_retrieval", run_id=run_id,
                               question_id=question_id, configuration={
            **(configuration or {}),
            "embedding": {"model_id": settings.model_id, "revision": settings.revision,
                          "dimensions": settings.dimensions, "device": settings.device,
                          "max_tokens": settings.max_tokens},
            "retrieval": {"index_id": index_id, "method": "dense", "limit": limit,
                          "distance_metric": "cosine"},
        })
    span_id = start_span(writer, trace_id, "retrieval", span_name, {
        "question": question, "index_id": index_id, "limit": limit,
        "query_input_sha256": sha256((QUERY_PREFIX + question).encode()).hexdigest(),
    })
    try:
        matches = retrieve(connection, embedder, index_id, question, limit=limit)
    except Exception as exc:
        error = {"type": type(exc).__name__, "message": "Dense retrieval failed."}
        finish_span(writer, span_id, error=error)
        if owns_trace:
            finish_trace(writer, trace_id, error=error)
        raise
    chunks = [{"rank": rank, **{key: match[key] for key in (
        "chunk_id", "snapshot_id", "source_id", "url", "title", "token_count", "distance",
    )}} for rank, match in enumerate(matches, 1)]
    finish_span(writer, span_id, outputs={"score_type": "cosine_distance", "chunks": chunks})
    if owns_trace:
        finish_trace(writer, trace_id)
    return matches, trace_id
