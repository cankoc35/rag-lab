"""Run one live question with the same workflow bindings as the medium comparison."""

from dataclasses import replace
from decimal import Decimal
from functools import lru_cache, partial
import json
import os
from time import perf_counter

from ui.recordings import ROOT, SPAN_SQL, connect_reader, fill_chunk_text, trace_view


@lru_cache(maxsize=1)
def load_models():
    from rag_workflow_lab.config import load_settings
    from rag_workflow_lab.embeddings import NomicEmbedder
    from scripts.run_evaluation import load_scoring_profile

    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    settings = load_settings(ROOT / "configs/pilot.toml")
    return (settings, NomicEmbedder.from_local(settings.embedding),
            load_scoring_profile(ROOT / "configs/reranker.toml"),
            load_scoring_profile(ROOT / "configs/reranker_qwen06b.toml"))


def run_question(job, question_id):
    from openai import OpenAI
    import psycopg
    from rag_workflow_lab.config import load_database_settings
    from rag_workflow_lab.store import get_tool_embedding_index
    from rag_workflow_lab.tool_retrieval import validate_tool_index
    from rag_workflow_lab.workflows import router
    from scripts.run_evaluation import DOCUMENT_DATASET, DOCUMENT_INDEX_ID, TOOL_INDEX_ID, build_workflows, validate_index_scope

    with (connect_reader() as reader,
          psycopg.connect(**load_database_settings().connect_kwargs(), autocommit=True,
                          options="-c statement_timeout=10000") as writer,
          OpenAI(base_url="https://api.openai.com/v1", timeout=30, max_retries=0) as client):
        settings, embedder, large, small = load_models()
        validate_index_scope(reader, DOCUMENT_INDEX_ID, json.loads(DOCUMENT_DATASET.read_text(encoding="utf-8")))
        validate_tool_index(get_tool_embedding_index(reader, TOOL_INDEX_ID), settings.embedding)
        generator = replace(settings.generator, reasoning_effort="medium")
        workflows = build_workflows(reader, writer, embedder, client, generator, *large,
                                    enhanced_score=small[0], enhanced_reranker=small[1], status_mode=True)
        workflows["router"] = partial(workflows["routed"], prompt_version=router.JOINT_PROMPT_VERSION,
                                      router_rerank_options={"score_passage": small[0], "reranker_settings": small[1]})
        start = perf_counter()
        result = workflows[job["workflow"]](job["question"], run_id=job["id"], question_id=question_id)
        job["seconds"] = perf_counter() - start
        job["outcome"] = result.get("outcome")


def live_trace(job):
    from scripts.run_evaluation import PRICES

    prices = {key: Decimal(value) for key, value in PRICES.items()}
    with connect_reader() as reader:
        trace = reader.execute("""
            SELECT trace_id, workflow, question, status, final_answer, configuration, error,
                   EXTRACT(EPOCH FROM finished_at - started_at)::double precision
            FROM traces WHERE run_id = %s
        """, (job["id"],)).fetchone()
        if trace is None:
            return None
        spans = reader.execute(SPAN_SQL, ([str(trace[0])],)).fetchall()
        view = trace_view(trace, spans, prices, workflow=job["workflow"],
                          seconds=job.get("seconds"), outcome=job.get("outcome"))
        fill_chunk_text(reader, [view])
    return view
