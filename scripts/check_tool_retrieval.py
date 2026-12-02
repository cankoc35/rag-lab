# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "sentence-transformers==5.3.0",
#   "transformers==5.5.0",
#   "torch==2.10.0",
#   "tokenizers==0.22.2",
#   "psycopg[binary]==3.3.8",
# ]
# ///
"""Compare dense/full-text/RRF tool discovery at three candidates; no tool or hosted calls."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from rag_workflow_lab.config import load_database_settings, load_settings
from rag_workflow_lab.embeddings import NomicEmbedder, file_sha256
from rag_workflow_lab.evaluation.tool_questions import (
    measure_tool_retrieval, summarize_tool_retrieval, validate_tool_questions,
)
from rag_workflow_lab.retrieval import RRF_K
from rag_workflow_lab.store import get_tool_embedding_index
from rag_workflow_lab.tool_retrieval import TOOL_LIMIT, TOOL_POOL_SIZE, rank_tools, validate_tool_index
from rag_workflow_lab.tools.catalog import load_catalog
from scripts.import_tool_embeddings import load_tool_embeddings


ROOT = Path(__file__).resolve().parents[1]


def validate_tool_scope(connection, rows: list[dict]) -> str:
    """Require every stored field/vector to match the pinned artifact before inference."""
    with connection.cursor() as cursor:
        cursor.execute("""SELECT to_jsonb(t) - 'embedding', t.embedding::text
            FROM tool_embeddings t WHERE index_id = %s ORDER BY tool_name""", (rows[0]["index_id"],))
        stored = cursor.fetchall()
    expected = {row["tool_name"]: row for row in rows}
    if len(stored) != len(rows) or {metadata["tool_name"] for metadata, _ in stored} != set(expected):
        raise ValueError("Tool index membership differs from the pinned artifact.")
    for metadata, vector_text in stored:
        row = expected[metadata["tool_name"]]
        vector = json.loads(vector_text)
        if (metadata != {key: value for key, value in row.items() if key != "embedding"}
                or len(vector) != len(row["embedding"])
                or any(struct.pack("!f", actual) != struct.pack("!f", source)
                       for actual, source in zip(vector, row["embedding"]))):
            raise ValueError("Stored tool metadata or vector differs from the pinned artifact.")
    return sha256(json.dumps(stored, sort_keys=True, allow_nan=False).encode()).hexdigest()


def check_questions(connection, embedder, rows: list[dict], dataset: dict, *, include_planned: bool = False) -> dict:
    """Only raw question text reaches retrieval; reference tools are scored afterward."""
    available = {row["tool_name"] for row in rows if include_planned or row["status"] == "enabled"}
    records = []
    for question in dataset["questions"]:
        print(f"{question['question_id']}: tool dense/full-text/RRF...", file=sys.stderr, flush=True)
        started = perf_counter()
        ranked = rank_tools(connection, embedder, rows[0]["index_id"], question["question"],
                            include_planned=include_planned)
        elapsed = perf_counter() - started
        query = asdict(ranked.pop("query"))
        records.append({**question, "query_embedding": query, "elapsed_seconds": elapsed,
                        "rankings": ranked, "candidates": ranked["hybrid"][:TOOL_LIMIT],
                        "metrics": {method: measure_tool_retrieval(
                            question, [match["tool_name"] for match in matches], available)
                            for method, matches in ranked.items()}})
    return {"questions": records, "summary": summarize_tool_retrieval(records)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True, help="Imported tool_embeddings.json to verify.")
    parser.add_argument("--catalog", type=Path, default=ROOT / "data/tools/catalog_v1.json")
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/evaluation/dev/tool_retrieval_questions_v1.json")
    parser.add_argument("--include-planned", action="store_true", help="Search all ten descriptions for diagnostics only.")
    args = parser.parse_args(argv)
    for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[name] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    import psycopg

    try:
        rows = load_tool_embeddings(args.artifact, args.catalog)
        catalog = load_catalog(args.catalog)
        dataset = json.loads(args.dataset.read_text())
        validate_tool_questions(dataset, catalog)
        if dataset["catalog"]["sha256"] != file_sha256(args.catalog):
            raise ValueError("Dataset catalog hash differs from the supplied catalog.")
        settings = load_settings(ROOT / "configs/pilot.toml").embedding
        created = datetime.now(timezone.utc)
        with psycopg.connect(**load_database_settings().connect_kwargs(), options="-c statement_timeout=5000") as connection:
            connection.read_only = True
            connection.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            fingerprint = validate_tool_scope(connection, rows)
            index = get_tool_embedding_index(connection, rows[0]["index_id"])
            validate_tool_index(index, settings)
            print("Loading cached Nomic once; model network access is blocked...", file=sys.stderr, flush=True)
            with patch("socket.socket.connect", side_effect=OSError("Network disabled during local inference")):
                started = perf_counter()
                embedder = NomicEmbedder.from_local(settings)
                load_seconds = perf_counter() - started
                result = check_questions(connection, embedder, rows, dataset, include_planned=args.include_planned)
        paths = ("scripts/check_tool_retrieval.py", "scripts/check_tool_retrieval.py.lock",
                 "scripts/import_tool_embeddings.py", "src/rag_workflow_lab/tool_retrieval.py",
                 "src/rag_workflow_lab/store.py", "src/rag_workflow_lab/retrieval.py",
                 "src/rag_workflow_lab/embeddings.py", "src/rag_workflow_lab/evaluation/tool_questions.py",
                 "src/rag_workflow_lab/tools/catalog.py", "configs/pilot.toml")
        report = {
            "schema_version": 1, "measurement_version": "required-tools-at-three-v1",
            "created_at": created.isoformat(), "scope": "Development candidate discovery only; no selection, arguments, tool execution or answer-quality score.",
            "include_planned": args.include_planned, "index": index, "tool_table_fingerprint": fingerprint,
            "dataset": {"path": str(args.dataset), "id": dataset["dataset_id"], "version": dataset["dataset_version"],
                        "sha256": file_sha256(args.dataset)},
            "catalog_sha256": file_sha256(args.catalog), "artifact_sha256": file_sha256(args.artifact),
            "settings": {"candidates": TOOL_LIMIT, "pool_per_method": TOOL_POOL_SIZE, "rrf_k": RRF_K,
                         "weights": {"dense": 1, "full_text": 1}, "full_text": "English normalized-lexemes OR; ts_rank_cd(card_text)",
                         "transaction": "repeatable read, read only", "model_network_blocked": True},
            "model_manifest_sha256": file_sha256(settings.model_dir / "model_manifest.json"),
            "runtime_versions": {name: version(name) for name in ("sentence-transformers", "transformers", "torch", "tokenizers", "psycopg")},
            "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "git_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)),
            "code_sha256": {path: file_sha256(ROOT / path) for path in paths},
            "model_load_seconds": load_seconds, **result,
        }
        output = ROOT / "outputs/tool_retrieval" / f"tools-{created.strftime('%Y%m%dT%H%M%S%fZ')}.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2, ensure_ascii=False, allow_nan=False)
            handle.write("\n")
    except psycopg.Error:
        parser.exit(2, "Tool retrieval DB check failed; no report was written. Check DB settings and schema.\n")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Tool retrieval check failed: {exc}\n")
    print(json.dumps({"report": str(output), "summary": result["summary"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
