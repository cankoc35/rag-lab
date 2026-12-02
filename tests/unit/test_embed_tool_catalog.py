"""Tool-card embedding artifacts using the real adapter and a tiny fake backend."""

from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts.embed_tool_catalog import embed_catalog, run
from rag_workflow_lab.config import EmbeddingSettings
from rag_workflow_lab.embeddings import DOCUMENT_PREFIX, EmbeddingError, MODEL_ID, MODEL_REVISION, NomicEmbedder
from rag_workflow_lab.tools.catalog import card_text, load_catalog


ROOT = Path(__file__).resolve().parents[2]


class FakeBackend:
    max_tokens = 1024

    def __init__(self):
        self.encoded = []

    def complete_token_ids(self, text):
        return tuple(range(len(text.split()) + 2))

    def forward_token_ids(self, text):
        return self.complete_token_ids(text)

    def encode_normalized(self, text):
        self.encoded.append(text)
        return (1.0,) + (0.0,) * 767


class ToolEmbeddingTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(redirect_stderr(StringIO()))
        self.catalog = load_catalog(ROOT / "data/tools/catalog_v1.json")
        self.backend = FakeBackend()
        settings = EmbeddingSettings(MODEL_ID, MODEL_REVISION, self.root / "models")
        settings.model_dir.mkdir(parents=True)
        (settings.model_dir / "model_manifest.json").write_text("{}")
        self.embedder = NomicEmbedder(settings, self.backend)
        self.loader = self.enterContext(patch("scripts.embed_tool_catalog.NomicEmbedder.from_local", return_value=self.embedder))
        self.enterContext(patch("scripts.embed_tool_catalog.load_settings", return_value=SimpleNamespace(embedding=settings)))
        self.enterContext(patch("scripts.embed_tool_catalog.version", return_value="fixture"))
        self.args = SimpleNamespace(catalog=ROOT / "data/tools/catalog_v1.json", config=ROOT / "configs/pilot.toml",
                                    output_dir=self.root / "run")

    def test_all_cards_have_exact_prefixed_input_hashes_without_tool_execution(self):
        original = deepcopy(self.catalog)
        with patch("rag_workflow_lab.tools.database.make_get_replica_lag") as lag, \
                patch("rag_workflow_lab.tools.retrieval.make_search_documents") as search:
            records = embed_catalog(self.catalog, self.embedder)
        self.assertEqual(len(records), 10)
        self.assertEqual(sum(record["status"] == "planned" for record in records), 8)
        for record, tool, encoded in zip(records, self.catalog["tools"], self.backend.encoded):
            expected = DOCUMENT_PREFIX + card_text(tool)
            self.assertEqual(encoded, expected)
            self.assertEqual(record["embedding_text"], expected)
            self.assertEqual(record["embedding"]["input_sha256"], sha256(expected.encode()).hexdigest())
            self.assertEqual(record["version"], tool["version"])
            self.assertEqual(len(record["embedding"]["vector"]), 768)
            self.assertEqual(record["embedding"]["task"], "document")
            self.assertNotIn(tool["version"], encoded)
        self.assertEqual(self.catalog, original)
        lag.assert_not_called()
        search.assert_not_called()

    def test_oversized_last_card_stops_before_any_inference_without_truncating(self):
        self.catalog["tools"][-1]["card"]["purpose"] = "word " * 1100
        with self.assertRaisesRegex(EmbeddingError, "no cards were embedded"):
            embed_catalog(self.catalog, self.embedder)
        self.assertEqual(self.backend.encoded, [])

    def test_run_saves_vectors_and_reproducibility_metadata_in_a_fresh_directory(self):
        summary = run(self.args)
        report = json.loads(Path(summary["report"]).read_text())
        self.loader.assert_called_once_with(self.embedder.settings)
        self.assertEqual(summary["tools"], 10)
        self.assertEqual(report["catalog"]["sha256"], sha256(self.args.catalog.read_bytes()).hexdigest())
        self.assertEqual(report["catalog"]["card_format"], self.catalog["card_format"])
        self.assertEqual(report["model"]["revision"], MODEL_REVISION)
        self.assertEqual(report["model"]["document_prefix"], DOCUMENT_PREFIX)
        self.assertEqual(report["model"]["normalization"], "mean-pooling -> layer-norm-768 (eps=1e-5) -> L2")
        self.assertEqual(report["runtime"]["cpu_threads"], 2)
        self.assertTrue(report["inference_network_blocked"])
        for name, digest in report["code_sha256"].items():
            self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), digest)
        self.assertEqual(len(report["tools"][0]["embedding"]["vector"]), 768)
        self.assertFalse((self.args.output_dir / "index.json").exists())

    def test_existing_output_is_preserved_before_loading_the_model(self):
        self.args.output_dir.mkdir()
        sentinel = self.args.output_dir / "tool_embeddings.json"
        sentinel.write_text("existing result")
        with self.assertRaisesRegex(ValueError, "already exists"):
            run(self.args)
        self.assertEqual(sentinel.read_text(), "existing result")
        self.loader.assert_not_called()

    def test_invalid_catalog_fails_before_loading_the_model(self):
        self.args.catalog = self.root / "invalid.json"
        self.args.catalog.write_text("{}")
        with self.assertRaises(KeyError):
            run(self.args)
        self.loader.assert_not_called()
        self.assertFalse(self.args.output_dir.exists())

    def test_inference_failure_leaves_no_partial_artifact(self):
        with patch.object(self.backend, "encode_normalized", side_effect=EmbeddingError("inference failed")):
            with self.assertRaisesRegex(EmbeddingError, "inference failed"):
                run(self.args)
        self.assertFalse(self.args.output_dir.exists())


if __name__ == "__main__":
    unittest.main()
