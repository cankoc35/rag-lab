"""Bind document search to application-owned resources; expose only query text."""

from rag_workflow_lab.retrieval import retrieve_reranked
from rag_workflow_lab.tracing import finish_span, retrieve_reranked_with_trace, start_span


TOOL_VERSION = "search_documents_v1"
TOOL_DEFINITION = {
    "type": "function",
    "name": "search_documents",
    "description": "Search the selected document corpus and return up to five whole chunks with source IDs and scores.",
    "parameters": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "Nonempty document search text."}},
        "required": ["query"],
        "additionalProperties": False,
    },
    "strict": True,
}


def make_search_documents(connection, embedder, index_id: str, score_passage,
                          *, writer=None, trace_id=None, reranker_settings=None):
    """Return search_documents(query); keep DB/index/model selection outside tool arguments.

    The caller owns resources and the optional trace. Evidence checks and answer
    generation remain workflow stages. No resources are loaded or closed here.
    """
    if writer is not None:
        if writer is connection or not writer.autocommit:
            raise ValueError("Tracing requires a separate autocommit writer connection.")
        if trace_id is None or reranker_settings is None:
            raise ValueError("Traced document search requires a trace ID and reranker settings.")

    def search_documents(query: str) -> list[dict]:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Document search query must be a nonempty string.")
        span_id = None
        if writer is not None:
            span_id = start_span(writer, trace_id, "tool", "search_documents", {
                "version": TOOL_VERSION, "arguments": {"query": query}, "index_id": index_id,
            })
        try:
            if writer is None:
                matches = retrieve_reranked(connection, embedder, index_id, query, score_passage)
            else:
                matches = retrieve_reranked_with_trace(
                    connection, writer, embedder, index_id, query, score_passage,
                    trace_id=trace_id, reranker_settings=reranker_settings, parent_span_id=span_id,
                )
            # Keep the result contract explicit; never expose arbitrary metadata/gold.
            chunks = []
            for match in matches:
                chunk = {key: match[key] for key in (
                    "chunk_id", "snapshot_id", "source_id", "title", "url", "text", "token_count",
                    "distance", "text_score", "dense_rank", "full_text_rank", "rrf_score",
                    "rrf_rank", "reranker_score",
                )}
                chunk["metadata"] = {"heading_path": list(match["metadata"]["heading_path"])}
                chunks.append(chunk)
        except Exception as exc:
            if writer is not None:
                finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Document search failed."})
            raise
        if writer is not None:
            finish_span(writer, span_id, outputs={"chunks": chunks})
        return chunks

    return search_documents
