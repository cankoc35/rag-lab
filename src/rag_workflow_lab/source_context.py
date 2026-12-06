"""Attach versioned source identities verified against pinned document evidence."""

from hashlib import sha256
import json
from pathlib import Path

from rag_workflow_lab.store import get_source_context_evidence
from rag_workflow_lab.tracing import finish_span, start_span


VERSION = "source-context-v1"
METADATA_PATH = Path(__file__).resolve().parents[2] / "data/corpus/source_metadata_v1.json"


def attach_source_context(connection, index_id: str, matches: list[dict], *, writer=None, trace_id=None) -> list[dict]:
    """Keep selected chunks intact and attach same-snapshot identity evidence."""
    raw = METADATA_PATH.read_bytes()
    manifest = json.loads(raw)
    if (set(manifest) != {"schema_version", "version", "sources"}
            or manifest["schema_version"] != 1 or manifest["version"] != VERSION):
        raise ValueError("Unsupported source metadata manifest.")
    digest = sha256(raw).hexdigest()
    span_id = start_span(writer, trace_id, "context", "source_context", {
        "version": VERSION, "metadata_sha256": digest, "index_id": index_id,
        "chunk_ids": [match["chunk_id"] for match in matches],
    }) if writer is not None else None
    contexts = {}
    try:
        for source in manifest["sources"]:
            selected = [match for match in matches if match["snapshot_id"] == source["snapshot_id"]]
            if not selected:
                continue
            if (source["snapshot_id"] in contexts or not source["identities"]
                    or any(match["source_id"] != source["source_id"] for match in selected)):
                raise ValueError("Source metadata identity or snapshot is inconsistent.")
            for identity in source["identities"]:
                if (set(identity) != {"kind", "value", "evidence_chunk_id", "evidence_text_sha256", "quote"}
                        or not all(isinstance(value, str) and value.strip() for value in identity.values())):
                    raise ValueError("Invalid source identity metadata.")
                evidence = get_source_context_evidence(connection, index_id, source["snapshot_id"], identity["evidence_chunk_id"])
                if (evidence is None or evidence["source_id"] != source["source_id"]
                        or evidence["source_sha256"] != source["source_sha256"]
                        or sha256(evidence["text"].encode()).hexdigest() != identity["evidence_text_sha256"]
                        or identity["quote"] not in evidence["text"] or identity["value"] not in identity["quote"]):
                    raise ValueError("Source identity evidence does not match its pinned snapshot and text.")
            contexts[source["snapshot_id"]] = {
                "version": VERSION, "metadata_sha256": digest, "source_sha256": source["source_sha256"],
                "identities": source["identities"],
            }
    except Exception as exc:
        if writer is not None:
            finish_span(writer, span_id, error={"type": type(exc).__name__, "message": "Source context verification failed."})
        raise
    if writer is not None:
        finish_span(writer, span_id, outputs={"contexts": contexts})
    return [{**match, "source_context": contexts[match["snapshot_id"]]} if match["snapshot_id"] in contexts else match
            for match in matches]
