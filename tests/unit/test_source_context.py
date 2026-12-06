"""Source metadata must carry exact, index-scoped evidence into both model inputs."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab import source_context
from rag_workflow_lab.llm import build_answer_input, build_mixed_answer_input
from rag_workflow_lab.tool_selection import validate_calls
from rag_workflow_lab.tools.backup_run import TOOL_DEFINITION


class SourceContextTests(unittest.TestCase):
    def setUp(self):
        self.directory = self.enterContext(TemporaryDirectory())
        self.path = Path(self.directory) / "metadata.json"
        self.quote = "Job ATLAS-BACKUP-DAILY covers atlas_telemetry."
        self.identity = {"kind": "backup_job", "value": "ATLAS-BACKUP-DAILY", "evidence_chunk_id": "identity-chunk",
                         "evidence_text_sha256": sha256(self.quote.encode()).hexdigest(), "quote": self.quote}
        self.manifest = {"schema_version": 1, "version": source_context.VERSION, "sources": [{
            "source_id": "policy", "snapshot_id": "snapshot", "source_sha256": "a" * 64,
            "identities": [self.identity],
        }]}
        self.path.write_text(json.dumps(self.manifest))
        self.enterContext(patch.object(source_context, "METADATA_PATH", self.path))
        self.lookup = self.enterContext(patch.object(source_context, "get_source_context_evidence", return_value={
            "source_id": "policy", "source_sha256": "a" * 64, "text": self.quote,
        }))
        self.connection = Mock()
        self.matches = [{"chunk_id": f"chunk-{i}", "snapshot_id": "snapshot", "source_id": "policy",
                         "title": "Backup policy", "url": "local://policy", "distance": .1, "token_count": 8,
                         "text": "Completion target is 02:00 UTC.", "reranker_score": .99} for i in range(5)]

    def test_same_snapshot_context_keeps_original_chunks_and_reads_evidence_once(self):
        before = deepcopy(self.matches)
        enriched = source_context.attach_source_context(self.connection, "index", self.matches)
        self.lookup.assert_called_once_with(self.connection, "index", "snapshot", "identity-chunk")
        self.assertEqual(self.matches, before)
        self.assertEqual([{key: value for key, value in row.items() if key != "source_context"} for row in enriched], before)
        self.assertEqual(enriched[0]["source_context"]["identities"], [self.identity])

    def test_different_snapshot_and_rejected_context_receive_no_identity(self):
        self.matches[0]["snapshot_id"] = "another-version"
        self.assertEqual(source_context.attach_source_context(self.connection, "index", self.matches[:1]), self.matches[:1])
        self.assertEqual(source_context.attach_source_context(self.connection, "index", []), [])
        self.lookup.assert_not_called()

    def test_identity_reaches_selection_and_answer_and_is_accepted_for_grounding(self):
        question = "Did the daily backup finish on 2026-11-29?"
        candidate = {"tool_name": "get_backup_run", "input_schema": TOOL_DEFINITION["parameters"]}
        call = {"name": "get_backup_run", "call_id": "backup",
                "arguments": '{"job_id":"ATLAS-BACKUP-DAILY","run_date":"2026-11-29"}'}
        with self.assertRaisesRegex(ValueError, "unsupported"):
            validate_calls([call], [candidate], question, self.matches)
        enriched = source_context.attach_source_context(self.connection, "index", self.matches)
        validated, = validate_calls([call], [candidate], question, enriched)
        self.assertEqual(validated["arguments"]["job_id"], "ATLAS-BACKUP-DAILY")
        with self.assertRaisesRegex(ValueError, "unsupported"):
            validate_calls([call], [candidate], "Did the daily backup finish?", enriched)
        selector, _ = build_answer_input(question, enriched)
        answer, sources = build_mixed_answer_input(question, enriched, [])
        self.assertEqual(json.loads(selector)["sources"][0]["source_context"], sources[0]["source_context"])
        self.assertEqual(json.loads(answer)["sources"], sources)
        self.assertEqual(sources[0]["text"], self.matches[0]["text"])

    def test_missing_or_changed_support_is_rejected(self):
        for evidence in (None, {"source_id": "policy", "source_sha256": "b" * 64, "text": self.quote},
                         {"source_id": "other", "source_sha256": "a" * 64, "text": self.quote},
                         {"source_id": "policy", "source_sha256": "a" * 64, "text": "Changed text"}):
            with self.subTest(evidence=evidence):
                self.lookup.return_value = evidence
                with self.assertRaisesRegex(ValueError, "pinned snapshot"):
                    source_context.attach_source_context(self.connection, "index", self.matches)

    def test_value_must_occur_in_its_verified_quote(self):
        self.manifest["sources"][0]["identities"][0]["value"] = "BOREAL-BACKUP-DAILY"
        self.path.write_text(json.dumps(self.manifest))
        with self.assertRaisesRegex(ValueError, "pinned snapshot"):
            source_context.attach_source_context(self.connection, "index", self.matches)
