"""Validate tool embedding imports without a DB, local model or saved run artifact."""

from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from scripts.import_tool_embeddings import load_tool_embeddings, main
from rag_workflow_lab.config import load_settings
from rag_workflow_lab.embeddings import ADAPTER_VERSION, DOCUMENT_PREFIX, NORMALIZATION, QUERY_PREFIX
from rag_workflow_lab.tools.catalog import card_text


ROOT = Path(__file__).resolve().parents[2]


class ToolEmbeddingImportTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "tool_embeddings.json"
        self.catalog_path = Path(self.directory.name) / "catalog.json"
        catalog_raw = (ROOT / "data/tools/catalog_v1.json").read_bytes()
        self.catalog_path.write_bytes(catalog_raw)
        self.catalog = json.loads(catalog_raw)
        settings = load_settings(ROOT / "configs/pilot.toml").embedding
        self.artifact = {
            "schema_version": 1, "artifact_version": "tool-card-embeddings-v1",
            "generated_at": "2026-12-01T15:00:00Z", "runtime": {"python": "fixture"},
            "catalog": {**{key:self.catalog[key] for key in ("catalog_id", "catalog_version", "card_format")},
                        "sha256": sha256(catalog_raw).hexdigest()},
            "model": {"model_id":settings.model_id, "revision":settings.revision, "dimensions":768,
                      "device":settings.device, "dtype":"float32", "max_tokens":settings.max_tokens,
                      "adapter_version":ADAPTER_VERSION, "normalization":NORMALIZATION,
                      "document_prefix":DOCUMENT_PREFIX, "query_prefix":QUERY_PREFIX},
            "tools": [],
        }
        for tool in self.catalog["tools"]:
            text = card_text(tool)
            embedding_text = DOCUMENT_PREFIX + text
            self.artifact["tools"].append({
                "name":tool["name"], "version":tool["version"], "status":tool["status"],
                "card_text":text, "embedding_text":embedding_text,
                "embedding":{"task":"document", "model_id":settings.model_id, "model_revision":settings.revision,
                             "adapter_version":ADAPTER_VERSION, "input_sha256":sha256(embedding_text.encode()).hexdigest(),
                             "token_count":100, "vector":[0.6, 0.8] + [0.0] * 766},
            })

    def load(self, artifact=None):
        self.path.write_text(json.dumps(self.artifact if artifact is None else artifact))
        with patch("rag_workflow_lab.embeddings.NomicEmbedder.from_local", side_effect=AssertionError("No model loading.")):
            return load_tool_embeddings(self.path, self.catalog_path)

    def test_complete_rows_preserve_definitions_metadata_and_stable_artifact_identity(self):
        rows = self.load()
        digest = sha256(self.path.read_bytes()).hexdigest()
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(row["status"] == "enabled" for row in rows), 2)
        self.assertEqual(rows, self.load())
        for row, tool in zip(rows, self.catalog["tools"]):
            self.assertEqual(row["index_id"], "tools-" + digest)
            self.assertEqual(row["artifact_sha256"], digest)
            self.assertEqual(row["input_schema"], tool["input_schema"])
            self.assertEqual(row["output_fields"], tool["output_fields"])
            self.assertEqual(row["settings"]["runtime"], {"python":"fixture"})
            self.assertNotIn("tools", row["settings"])
            self.assertEqual(len(row["embedding"]), 768)

    def test_rejects_artifact_version_and_catalog_identity_or_hash_drift(self):
        edits = (
            lambda data:data.update(schema_version=2),
            lambda data:data.update(artifact_version="unknown"),
            lambda data:data["catalog"].update(sha256="a" * 64),
            lambda data:data["catalog"].update(catalog_version="2.0.0"),
            lambda data:data["catalog"].update(catalog_id="other"),
            lambda data:data["catalog"].update(card_format="other"),
        )
        for number, edit in enumerate(edits):
            data = deepcopy(self.artifact)
            edit(data)
            with self.subTest(number=number), self.assertRaises(ValueError):
                self.load(data)

    def test_rejects_missing_duplicate_or_reordered_cards(self):
        for tools in (self.artifact["tools"][:-1], self.artifact["tools"] + [self.artifact["tools"][0]],
                      list(reversed(self.artifact["tools"]))):
            with self.subTest(names=[tool["name"] for tool in tools]), self.assertRaisesRegex(ValueError, "every catalog tool"):
                self.load({**self.artifact, "tools":tools})

    def test_rejects_changed_text_prefix_hash_status_or_tool_version(self):
        edits = (
            {"card_text":"changed"}, {"embedding_text":QUERY_PREFIX + "changed"},
            {"embedding_text":DOCUMENT_PREFIX + self.artifact["tools"][0]["embedding_text"]},
            {"status":"planned"}, {"version":"search_documents_v2"},
            {"embedding":{**self.artifact["tools"][0]["embedding"], "input_sha256":"f" * 64}},
        )
        for edit in edits:
            data = deepcopy(self.artifact)
            data["tools"][0].update(edit)
            with self.subTest(fields=list(edit)), self.assertRaisesRegex(ValueError, "mismatch"):
                self.load(data)

    def test_rejects_model_profile_and_per_vector_model_or_task_mismatch(self):
        for target, edits in (
            ("model", ({"revision":"other"}, {"dimensions":1024}, {"normalization":"none"}, {"device":"mps"})),
            ("embedding", ({"model_id":"other"}, {"model_revision":"other"}, {"adapter_version":"other"}, {"task":"query"})),
        ):
            for edit in edits:
                data = deepcopy(self.artifact)
                (data["model"] if target == "model" else data["tools"][0]["embedding"]).update(edit)
                with self.subTest(target=target, fields=list(edit)), self.assertRaises(ValueError):
                    self.load(data)

    def test_rejects_bad_counts_dimensions_nonfinite_or_unnormalized_vectors(self):
        edits = [{"token_count":value} for value in (0, True, 1025)]
        edits += [{"vector":vector} for vector in ([1.0] * 767, [0.0] * 768, [True] + [0.0] * 767,
                   [2.0] + [0.0] * 767, [float("nan")] + [0.0] * 767, [float("inf")] + [0.0] * 767)]
        for number, edit in enumerate(edits):
            data = deepcopy(self.artifact)
            data["tools"][-1]["embedding"].update(edit)
            with self.subTest(number=number), self.assertRaises(ValueError):
                self.load(data)

    def test_invalid_artifact_fails_before_any_database_connection(self):
        self.load()
        data = deepcopy(self.artifact)
        data["tools"].pop()
        self.path.write_text(json.dumps(data))
        driver = SimpleNamespace(connect=Mock())
        with patch.dict("sys.modules", {"psycopg":driver}), redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as result:
                main(["--artifact", str(self.path), "--catalog", str(self.catalog_path)])
        self.assertEqual(result.exception.code, 2)
        driver.connect.assert_not_called()


if __name__ == "__main__":
    unittest.main()
