"""Separate hybrid tool discovery; candidates are descriptions, never executed calls."""

from rag_workflow_lab.embeddings import ADAPTER_VERSION, DOCUMENT_PREFIX, NORMALIZATION, QUERY_PREFIX
from rag_workflow_lab.retrieval import reciprocal_rank_fusion
from rag_workflow_lab.store import get_tool_embedding_index, search_tools_dense, search_tools_full_text


TOOL_POOL_SIZE = 10
TOOL_LIMIT = 3


def validate_tool_index(index: dict, settings) -> None:
    """Check the complete query/document embedding profile before model inference."""
    expected = {
        "model_id": settings.model_id, "revision": settings.revision, "dimensions": settings.dimensions,
        "device": settings.device, "dtype": "float32", "max_tokens": settings.max_tokens,
        "adapter_version": ADAPTER_VERSION, "normalization": NORMALIZATION,
        "document_prefix": DOCUMENT_PREFIX, "query_prefix": QUERY_PREFIX,
    }
    if ((index["model_id"], index["model_revision"], index["adapter_version"])
            != (settings.model_id, settings.revision, ADAPTER_VERSION)
            or any(index["settings"].get("model", {}).get(key) != value for key, value in expected.items())):
        raise ValueError("Tool index model or embedding settings differ from the query profile.")


def rank_tools(connection, embedder, index_id: str, question: str, *, include_planned: bool = False,
               exclude_tools: tuple[str, ...] = ()) -> dict:
    """Embed raw text once and keep component rankings for the retrieval diagnostic."""
    validate_tool_index(get_tool_embedding_index(connection, index_id), embedder.settings)
    query = embedder.embed_query(question)
    options = {"include_planned": include_planned}
    if exclude_tools:
        options["exclude_tools"] = exclude_tools
    dense = search_tools_dense(connection, index_id, query.vector, TOOL_POOL_SIZE, **options)
    full_text = search_tools_full_text(connection, index_id, question, TOOL_POOL_SIZE, **options)
    return {"query": query, "dense": dense, "full_text": full_text,
            "hybrid": reciprocal_rank_fusion(dense, full_text, id_field="tool_name")}


def retrieve_tools(connection, embedder, index_id: str, question: str,
                   *, include_planned: bool = False, exclude_tools: tuple[str, ...] = ()) -> list[dict]:
    """Return at most three distinct candidates; planned cards are diagnostic-only."""
    return rank_tools(connection, embedder, index_id, question,
                      include_planned=include_planned, exclude_tools=exclude_tools)["hybrid"][:TOOL_LIMIT]
