"""Backup fixture consistency and validation before tool execution."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from rag_workflow_lab.tool_selection import validate_calls
from rag_workflow_lab.tools.backup_run import TOOL_DEFINITION, is_run_date, make_get_backup_run
from scripts.import_backup_runs import load_fixture


ROOT = Path(__file__).resolve().parents[2]


class BackupRunTests(unittest.TestCase):
    def test_fixture_references_and_job_identity_match_policy(self):
        refs = json.loads((ROOT / "data/evaluation/dev/backup_run_questions_v1.json").read_text())
        fixture, digest = load_fixture(ROOT / refs["fixture"]["path"])
        self.assertEqual(digest, refs["fixture"]["sha256"])
        policy = ROOT / refs["document_source"]["path"]
        self.assertEqual(sha256(policy.read_bytes()).hexdigest(), refs["document_source"]["sha256"])
        self.assertEqual(fixture["record_origin"], "authored")
        for state in fixture["states"]:
            for row in state["runs"]:
                self.assertIn(row["job_id"], policy.read_text())

    def test_failed_integrity_check_is_separate_from_zero_exit_status(self):
        fixture, _ = load_fixture(ROOT / "data/sandbox/backup_runs_v1.json")
        row = next(row for row in fixture["states"][0]["runs"] if row["run_date"] == "2026-11-30")
        self.assertEqual((row["status"], row["exit_status"], row["integrity_check"]), ("succeeded", 0, "failed"))

    def test_invalid_dates_are_rejected_before_lookup(self):
        for value in (None, "2026-02-30", "20261128", "2026-1-2", "2026-11-28\n", "2026-11-28T00:00:00Z"):
            with self.subTest(value=value):
                self.assertFalse(is_run_date(value))
        self.assertTrue(is_run_date("2024-02-29"))
        with patch("rag_workflow_lab.tools.backup_run.get_backup_run_state"), \
                patch("rag_workflow_lab.tools.backup_run.get_backup_run") as lookup:
            tool = make_get_backup_run(Mock(read_only=True), "state")
            for job, day in (("ATLAS-BACKUP-DAILY", "2026-02-30"), ("job/other", "2026-11-28")):
                with self.subTest(job=job, day=day), self.assertRaises(ValueError):
                    tool(job, day)
            with self.assertRaises(TypeError):
                tool("ATLAS-BACKUP-DAILY", "2026-11-28", state_id="other")
            with self.assertRaisesRegex(ValueError, "read-only"):
                make_get_backup_run(Mock(read_only=False), "state")
            lookup.assert_not_called()

    def test_selector_rejects_grounded_but_impossible_dates(self):
        candidate = {"tool_name": "get_backup_run", "input_schema": TOOL_DEFINITION["parameters"]}
        call = {"call_id": "backup", "name": "get_backup_run",
                "arguments": '{"job_id":"ATLAS-BACKUP-DAILY","run_date":"2026-02-30"}'}
        with self.assertRaisesRegex(ValueError, "invalid or unsupported"):
            validate_calls([call], [candidate], "Did ATLAS-BACKUP-DAILY succeed on 2026-02-30?", [])
        call["arguments"] = '{"job_id":"ATLAS-BACKUP-DAILY","run_date":"2026-11-28"}'
        with self.assertRaisesRegex(ValueError, "unsupported"):
            validate_calls([call], [candidate], "Did ATLAS-BACKUP-DAILY succeed?", [])
        with self.assertRaisesRegex(ValueError, "unsupported"):
            validate_calls([call], [candidate], "Did the daily backup finish on 2026-11-28?",
                           [{"text": "Completion target is 02:00 UTC."}])

    def test_importer_rejects_duplicates_bad_types_and_inconsistent_outcomes(self):
        original, _ = load_fixture(ROOT / "data/sandbox/backup_runs_v1.json")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            for key, value in (("exit_status", 1), ("completed_at", None), ("archive_bytes", -1),
                               ("archive_bytes", True), ("archive_sha256", "invalid"),
                               ("started_at", "2026-11-28T03:00:00Z"), ("snapshot_reference_time", "2026-11-28T04:00:00Z"),
                               ("completed_at", "2026-11-28T01:42:00"), ("expected_answer", "gold")):
                with self.subTest(key=key, value=value):
                    fixture = deepcopy(original)
                    fixture["states"][0]["runs"][1][key] = value
                    path.write_text(json.dumps(fixture))
                    with self.assertRaises(ValueError):
                        load_fixture(path)
            fixture = deepcopy(original)
            fixture["states"][0]["runs"].append(deepcopy(fixture["states"][0]["runs"][0]))
            path.write_text(json.dumps(fixture))
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_fixture(path)
