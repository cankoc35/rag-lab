# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "sentence-transformers==5.3.0",
#   "transformers==5.5.0",
#   "torch==2.10.0",
#   "tokenizers==0.22.2",
#   "psycopg[binary]==3.3.8",
#   "openai==3.51.0",
# ]
# ///
"""Run one Atlas question with Agentic RAG and report model and tool timings."""

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
from time import perf_counter
import tomllib

from rag_workflow_lab.config import EmbeddingSettings, load_database_settings, load_settings
from rag_workflow_lab.embeddings import NomicEmbedder
from rag_workflow_lab.qwen_reranker import load_reranker, score
from rag_workflow_lab.store import get_embedding_index
from rag_workflow_lab.tools import backup_run, database, query_plan, retrieval, table_indexes, table_schema, table_statistics
from rag_workflow_lab.tracing import finish_trace, start_trace
from rag_workflow_lab.workflows import agentic


ROOT = Path(__file__).resolve().parents[1]
STATE_ID = "atlas-schema-v1-a"
DOCUMENT_INDEX_ID = "nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1"


def atlas_tools(connection, embedding: EmbeddingSettings) -> dict:
    """Bind the full Atlas tool set before any model chooses a tool."""
    database_tools = (
        (database, database.make_get_replica_lag, "atlas-lag-v1-b"),
        (table_schema, table_schema.make_inspect_table_schema, STATE_ID),
        (table_indexes, table_indexes.make_list_table_indexes, STATE_ID),
        (query_plan, query_plan.make_explain_query, STATE_ID),
        (backup_run, backup_run.make_get_backup_run, "atlas-backups-v1-a"),
        (table_statistics, table_statistics.make_get_table_statistics, STATE_ID),
    )
    registry = {module.TOOL_DEFINITION["name"]: {
        "definition": module.TOOL_DEFINITION, "version": module.TOOL_VERSION,
        "function": bind(connection, state_id), "provenance": {"state_id": state_id},
    } for module, bind, state_id in database_tools}

    get_embedding_index(connection, DOCUMENT_INDEX_ID)
    reranker_path = ROOT / "configs/reranker.toml"
    reranker = tomllib.loads(reranker_path.read_text(encoding="utf-8"))["reranker"]
    model_dir = (reranker_path.parent / reranker["models_dir"] /
                 reranker["model_id"].replace("/", "--") / reranker["revision"]).resolve()
    document_search = None

    def search_documents(query: str) -> list[dict]:
        nonlocal document_search
        if document_search is None:
            embedder = NomicEmbedder.from_local(embedding)
            model, tokenizer = load_reranker(reranker, model_dir)

            def score_passage(question, passage):
                return score(model, tokenizer, question, passage, reranker)

            document_search = retrieval.make_search_documents(connection, embedder, DOCUMENT_INDEX_ID, score_passage)
        return document_search(query)

    registry["search_documents"] = {
        "definition": retrieval.TOOL_DEFINITION, "version": retrieval.TOOL_VERSION,
        "function": search_documents, "provenance": {
            "index_id": DOCUMENT_INDEX_ID, "embedding_model_id": embedding.model_id,
            "embedding_revision": embedding.revision, "reranker_model_id": reranker["model_id"],
            "reranker_revision": reranker["revision"],
        },
    }
    return registry


def run_question(writer, client, generator, question, registry) -> dict:
    """Persist one trace and report operation duration and provider token usage."""
    from psycopg.rows import dict_row

    started = perf_counter()
    trace_id = start_trace(writer, question, "agentic", configuration={
        "generator": asdict(generator),
        "controller_prompt_version": agentic.CONTROLLER_PROMPT_VERSION,
        "answer_prompt_version": agentic.ANSWER_PROMPT_VERSION,
        "max_model_calls": agentic.MAX_MODEL_CALLS,
        "max_tools_per_turn": agentic.MAX_TOOLS_PER_TURN,
        "tools": {name: {"version": entry["version"], "provenance": entry["provenance"]}
                  for name, entry in registry.items()},
    })
    error = None
    try:
        result = agentic.answer_question(client, generator, question, registry, writer=writer, trace_id=trace_id)
        if not result["ok"]:
            error = {"type": "AgenticOutputError", "message": "The model returned an incomplete or invalid answer."}
    except Exception as exc:
        result = {"outcome": "error", "answer": None}
        error = {"type": type(exc).__name__, "message": "Agentic workflow failed. Inspect the trace and spans."}
    finish_trace(writer, trace_id, answer=result["answer"], error=error)
    elapsed = perf_counter() - started

    with writer.cursor(row_factory=dict_row) as cursor:
        cursor.execute("""
            SELECT kind, name, status, inputs ->> 'call_id' AS call_id, usage,
                   EXTRACT(EPOCH FROM finished_at - started_at)::double precision AS elapsed_seconds
            FROM spans WHERE trace_id = %s ORDER BY started_at, span_id
        """, (trace_id,))
        spans = cursor.fetchall()
    return {"trace_id": trace_id, "outcome": result["outcome"], "answer": result["answer"], "error": error,
            "elapsed_seconds": elapsed, "model_requests": sum(span["kind"] == "llm" for span in spans), "spans": spans}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", required=True, help="One English question about the frozen Atlas sandbox.")
    parser.add_argument("--call-api", action="store_true", help="Allow up to three paid requests and local trace writes.")
    args = parser.parse_args(argv)
    if not args.call_api:
        parser.error("Pass --call-api to allow hosted requests and trace writes.")
    if not args.question.strip():
        parser.error("--question must be nonempty.")
    if not os.environ.get("OPENAI_API_KEY", "").strip():
        parser.error("Set OPENAI_API_KEY or load .env with uv --env-file.")

    import psycopg
    from openai import OpenAI

    try:
        settings = load_settings(ROOT / "configs/pilot.toml")
        if settings.embedding is None or settings.generator is None:
            raise ValueError("Pilot config requires embedding and generator settings.")
        database_settings = load_database_settings()
        with psycopg.connect(**database_settings.connect_kwargs(), options="-c statement_timeout=5000") as reader, \
                psycopg.connect(**database_settings.connect_kwargs(), options="-c statement_timeout=5000",
                                autocommit=True) as writer, \
                OpenAI(base_url="https://api.openai.com/v1", timeout=30, max_retries=0) as client:
            reader.read_only = True
            report = run_question(writer, client, settings.generator, args.question, atlas_tools(reader, settings.embedding))
    except psycopg.Error:
        parser.exit(2, "Agentic setup or trace write failed. Check the local database and migrations.\n")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Agentic setup failed: {exc}\n")

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 2 if report["outcome"] == "error" else 0


if __name__ == "__main__":
    raise SystemExit(main())
