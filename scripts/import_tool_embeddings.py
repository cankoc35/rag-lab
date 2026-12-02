"""Validate saved tool-card vectors and import them atomically without model inference."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

from rag_workflow_lab.config import load_database_settings, load_settings
from rag_workflow_lab.embeddings import ADAPTER_VERSION, DOCUMENT_PREFIX, NORMALIZATION, QUERY_PREFIX
from rag_workflow_lab.store import save_tool_embeddings
from rag_workflow_lab.tools.catalog import card_text, validate_catalog


ROOT = Path(__file__).resolve().parents[1]


def load_tool_embeddings(artifact_path: Path, catalog_path: Path) -> list[dict]:
    """Check the complete artifact before opening a DB connection; preserve source metadata."""
    raw, catalog_raw = artifact_path.read_bytes(), catalog_path.read_bytes()
    artifact, catalog = json.loads(raw), json.loads(catalog_raw)
    validate_catalog(catalog)
    if artifact["schema_version"] != 1 or artifact["artifact_version"] != "tool-card-embeddings-v1":
        raise ValueError("Unsupported tool embedding artifact version.")
    expected_catalog = {key: catalog[key] for key in ("catalog_id", "catalog_version", "card_format")}
    expected_catalog["sha256"] = sha256(catalog_raw).hexdigest()
    if any(artifact["catalog"][key] != value for key, value in expected_catalog.items()):
        raise ValueError("Artifact catalog identity or hash does not match the supplied catalog.")
    settings = load_settings(ROOT / "configs/pilot.toml").embedding
    model = artifact["model"]
    expected_model = {
        "model_id": settings.model_id, "revision": settings.revision, "dimensions": settings.dimensions,
        "device": settings.device, "dtype": "float32", "max_tokens": settings.max_tokens,
        "adapter_version": ADAPTER_VERSION, "normalization": NORMALIZATION,
        "document_prefix": DOCUMENT_PREFIX, "query_prefix": QUERY_PREFIX,
    }
    if any(model[key] != value for key, value in expected_model.items()):
        raise ValueError("Artifact model or settings do not match the pinned embedding profile.")
    if [tool["name"] for tool in artifact["tools"]] != [tool["name"] for tool in catalog["tools"]]:
        raise ValueError("Artifact must contain every catalog tool exactly once, in catalog order.")
    digest = sha256(raw).hexdigest()
    metadata = {key: value for key, value in artifact.items() if key != "tools"}
    json.dumps(metadata, allow_nan=False)
    rows = []
    for saved, tool in zip(artifact["tools"], catalog["tools"]):
        name, text, result = tool["name"], card_text(tool), saved["embedding"]
        embedding_text = DOCUMENT_PREFIX + text
        if (saved["version"] != tool["version"] or saved["status"] != tool["status"]
                or saved["card_text"] != text or saved["embedding_text"] != embedding_text
                or result["input_sha256"] != sha256(embedding_text.encode("utf-8")).hexdigest()):
            raise ValueError(f"{name}: card, status, version or input hash mismatch.")
        if (result["task"] != "document" or result["model_id"] != model["model_id"]
                or result["model_revision"] != model["revision"] or result["adapter_version"] != ADAPTER_VERSION):
            raise ValueError(f"{name}: embedding model, revision, adapter or task mismatch.")
        vector, tokens = result["vector"], result["token_count"]
        if (type(tokens) is not int or not 1 <= tokens <= settings.max_tokens
                or len(vector) != settings.dimensions
                or not all(type(value) in (int, float) and math.isfinite(value) for value in vector)
                or not math.isclose(math.sqrt(sum(value * value for value in vector)), 1.0, abs_tol=1e-5)):
            raise ValueError(f"{name}: invalid token count or non-normalized/nonfinite vector.")
        rows.append({
            "index_id": "tools-" + digest, "tool_name": name, "tool_version": tool["version"],
            "status": tool["status"], "card_text": text, "embedding_text": embedding_text,
            "input_schema": tool["input_schema"], "output_fields": tool["output_fields"],
            "catalog_id": catalog["catalog_id"], "catalog_version": catalog["catalog_version"],
            "catalog_sha256": expected_catalog["sha256"], "model_id": model["model_id"],
            "model_revision": model["revision"], "adapter_version": ADAPTER_VERSION,
            "settings": metadata, "artifact_sha256": digest, "input_sha256": result["input_sha256"],
            "token_count": tokens, "embedding": vector,
        })
    return rows


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True, help="Saved tool_embeddings.json to import.")
    parser.add_argument("--catalog", type=Path, default=ROOT / "data/tools/catalog_v1.json")
    args = parser.parse_args(argv)
    try:
        rows = load_tool_embeddings(args.artifact, args.catalog)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Tool embedding artifact is invalid: {exc}\n")
    import psycopg

    try:
        with psycopg.connect(**load_database_settings().connect_kwargs(), options="-c statement_timeout=5000") as connection:
            save_tool_embeddings(connection, rows)
    except (psycopg.Error, ValueError):
        parser.exit(2, "Tool embedding import failed; no changes committed. Check schema, settings and row conflicts.\n")
    print(json.dumps({"status": "imported", "index_id": rows[0]["index_id"], "tools": len(rows),
                      "enabled": sum(row["status"] == "enabled" for row in rows),
                      "artifact_sha256": rows[0]["artifact_sha256"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
