# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "sentence-transformers==5.3.0",
#   "transformers==5.5.0",
#   "torch==2.10.0",
#   "tokenizers==0.22.2",
# ]
# ///
"""Embed all tool cards locally for diagnostics; save a fresh artifact without DB writes."""

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

from rag_workflow_lab.config import load_settings
from rag_workflow_lab.embeddings import (
    ADAPTER_VERSION, DOCUMENT_PREFIX, NORMALIZATION, QUERY_PREFIX, EmbeddingError,
    NomicEmbedder, file_sha256,
)
from rag_workflow_lab.tools.catalog import card_text, load_catalog


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_VERSION = "tool-card-embeddings-v1"


def embed_catalog(catalog: dict, embedder: NomicEmbedder) -> list[dict]:
    """Preflight every complete input before inference; planned cards are metadata only."""
    inputs = [(tool, card_text(tool)) for tool in catalog["tools"]]
    for tool, text in inputs:
        tokens = embedder.count_tokens(DOCUMENT_PREFIX + text)
        if tokens > embedder.settings.max_tokens:
            raise EmbeddingError(f"{tool['name']}: {tokens} tokens exceed the limit; no cards were embedded.")
    results = []
    for position, (tool, text) in enumerate(inputs, 1):
        print(f"Embedding tool {position}/{len(inputs)}: {tool['name']}...", file=sys.stderr, flush=True)
        embedding_text = DOCUMENT_PREFIX + text
        result = embedder.embed_document(embedding_text)
        results.append({"name": tool["name"], "version": tool["version"], "status": tool["status"],
                        "card_text": text, "embedding_text": embedding_text, "embedding": asdict(result)})
    return results


def run(args) -> dict:
    if args.output_dir.exists():
        raise ValueError("Output directory already exists; choose a fresh directory.")
    catalog_sha256 = file_sha256(args.catalog)
    catalog = load_catalog(args.catalog)
    settings = load_settings(args.config).embedding
    if settings is None:
        raise ValueError("Config has no embedding section.")
    print(f"Loading local model {settings.model_id}...", file=sys.stderr, flush=True)
    started = perf_counter()
    with patch("socket.socket.connect", side_effect=OSError("Network disabled during local inference")):
        embedder = NomicEmbedder.from_local(settings)
        load_seconds = perf_counter() - started
        print("Model loaded. Checking tool-card token counts...", file=sys.stderr, flush=True)
        started = perf_counter()
        tools = embed_catalog(catalog, embedder)
        encode_seconds = perf_counter() - started
    if file_sha256(args.catalog) != catalog_sha256:
        raise ValueError("Catalog changed during embedding; no artifact was saved.")
    code_paths = ("scripts/embed_tool_catalog.py", "scripts/embed_tool_catalog.py.lock",
                  "src/rag_workflow_lab/embeddings.py", "src/rag_workflow_lab/tools/catalog.py",
                  "src/rag_workflow_lab/config.py")
    report = {
        "schema_version": 1, "artifact_version": ARTIFACT_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": "All catalog cards, including planned tools; no tool execution, retrieval evaluation or DB writes.",
        "catalog": {"path": str(args.catalog), "catalog_id": catalog["catalog_id"],
                    "catalog_version": catalog["catalog_version"], "card_format": catalog["card_format"],
                    "sha256": catalog_sha256},
        "config": {"path": str(args.config), "sha256": file_sha256(args.config)},
        "model": {"model_id": settings.model_id, "revision": settings.revision, "dimensions": settings.dimensions,
                  "device": settings.device, "dtype": "float32", "max_tokens": settings.max_tokens,
                  "adapter_version": ADAPTER_VERSION, "normalization": NORMALIZATION,
                  "document_prefix": DOCUMENT_PREFIX, "query_prefix": QUERY_PREFIX,
                  "manifest_sha256": file_sha256(settings.model_dir / "model_manifest.json")},
        "runtime": {"python": platform.python_version(), "cpu_threads": 2,
                    "libraries": {name: version(name) for name in ("sentence-transformers", "transformers", "torch", "tokenizers")}},
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "git_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True)),
        "code_sha256": {name: file_sha256(ROOT / name) for name in code_paths},
        "timing_seconds": {"model_load": load_seconds, "embedding": encode_seconds},
        "inference_network_blocked": True, "tools": tools,
    }
    args.output_dir.mkdir(parents=True)
    path = args.output_dir / "tool_embeddings.json"
    with path.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    return {"report": str(path), "tools": len(tools), "dimensions": settings.dimensions,
            "tokens": {tool["name"]: tool["embedding"]["token_count"] for tool in tools}}


def main(argv=None) -> int:
    for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
        os.environ[name] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=ROOT / "data/tools/catalog_v1.json")
    parser.add_argument("--config", type=Path, default=ROOT / "configs/pilot.toml")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs/tool_embeddings" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    args = parser.parse_args(argv)
    try:
        result = run(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
