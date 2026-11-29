"""Replica-lag fixture validation and tool boundaries without DB/model access."""

from copy import deepcopy
from hashlib import sha256
import inspect
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from scripts.import_replica_lag import load_fixture
from rag_workflow_lab.tools.database import TOOL_DEFINITION, make_get_replica_lag


ROOT = Path(__file__).resolve().parents[2]


class ReplicaLagFixtureTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "data/sandbox/replica_lag_v1.json"
        self.fixture = json.loads(self.path.read_text())
        directory = self.enterContext(TemporaryDirectory())
        self.changed = Path(directory) / "fixture.json"
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("Network forbidden")))

    def load_changed(self):
        self.changed.write_text(json.dumps(self.fixture))
        return load_fixture(self.changed)

    def test_preserves_exact_fixture_hash_and_explicit_empty_state(self):
        fixture, digest = load_fixture(self.path)
        self.assertEqual(digest, sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual(fixture, self.fixture)
        self.assertEqual(len(fixture["states"]), 5)
        self.assertEqual(fixture["states"][-1]["observations"], [])
        self.assertIsNone(fixture["states"][3]["observations"][0]["replay_lag_seconds"])

    def test_rejects_wrong_units_metric_classification_and_gold_fields(self):
        original = deepcopy(self.fixture)
        for key, value in (("unit", "milliseconds"), ("metric", "query_duration"),
                           ("data_classification", "production"), ("expected_answer", "GOLD")):
            with self.subTest(field=key):
                self.fixture = {**original, key: value}
                with self.assertRaises(ValueError):
                    self.load_changed()

    def test_rejects_duplicate_states_observation_ids_and_resource_pairs(self):
        original = deepcopy(self.fixture)
        for defect in ("state", "observation", "resource"):
            with self.subTest(defect=defect):
                self.fixture = deepcopy(original)
                if defect == "state":
                    self.fixture["states"].append(deepcopy(self.fixture["states"][0]))
                elif defect == "observation":
                    self.fixture["states"][1]["observations"][0]["observation_id"] = "atlas-lag-v1-a-01"
                else:
                    row = {**self.fixture["states"][0]["observations"][0], "observation_id": "another"}
                    self.fixture["states"][0]["observations"].append(row)
                with self.assertRaises(ValueError):
                    self.load_changed()

    def test_rejects_invalid_measurements_but_accepts_zero(self):
        row = self.fixture["states"][0]["observations"][0]
        for value in (-1, float("inf"), float("-inf"), float("nan"), "3", True):
            with self.subTest(value=value):
                row["replay_lag_seconds"] = value
                with self.assertRaises(ValueError):
                    self.load_changed()
        row["replay_lag_seconds"] = 0
        self.assertEqual(self.load_changed()[0], self.fixture)

    def test_requires_valid_utc_timestamps(self):
        for value in ("yesterday", "2026-11-29T09:00:00", "2026-11-29T09:00:00+03:00"):
            with self.subTest(value=value):
                self.fixture["states"][0]["observations"][0]["observed_at"] = value
                with self.assertRaises(ValueError):
                    self.load_changed()

    def test_rejects_gold_inside_observation_records(self):
        self.fixture["states"][0]["observations"][0]["expected_outcome"] = "satisfied"
        with self.assertRaises(ValueError):
            self.load_changed()


class ReplicaLagToolTests(unittest.TestCase):
    def setUp(self):
        self.reader = Mock(read_only=True)
        self.writer = Mock(autocommit=True)
        self.state = {"state_id": "state-a", "fixture_id": "fixture", "fixture_version": "1.0.0",
                      "fixture_sha256": "a" * 64, "document_state": "atlas-expanded-v1"}
        self.state_read = self.enterContext(patch("rag_workflow_lab.tools.database.get_replica_lag_state",
                                                  return_value=self.state))
        self.result = {"state_id": "state-a", "replica_id": "replica", "status": "available",
                       "observation_id": "observation", "replay_lag_seconds": 3.0,
                       "observed_at": "2026-11-29T09:00:00Z"}
        self.lookup = self.enterContext(patch("rag_workflow_lab.tools.database.get_replica_lag_observation",
                                              return_value=self.result))
        self.start = self.enterContext(patch("rag_workflow_lab.tools.database.start_span", return_value="span"))
        self.finish = self.enterContext(patch("rag_workflow_lab.tools.database.finish_span"))

    def make_tool(self, traced=False):
        return make_get_replica_lag(self.reader, "state-a", writer=self.writer if traced else None,
                                    trace_id="trace" if traced else None)

    def test_only_replica_id_is_exposed_and_scope_is_bound(self):
        tool = self.make_tool()
        self.assertEqual(list(inspect.signature(tool).parameters), ["replica_id"])
        self.assertEqual(TOOL_DEFINITION["parameters"]["required"], ["replica_id"])
        self.assertFalse(TOOL_DEFINITION["parameters"]["additionalProperties"])
        self.assertEqual(list(TOOL_DEFINITION["parameters"]["properties"]), ["replica_id"])
        with self.assertRaises(TypeError):
            tool(replica_id="replica", state_id="another-state")
        self.lookup.assert_not_called()

    def test_preserves_result_without_closing_or_committing_resources(self):
        result = self.make_tool()(replica_id="replica")
        self.lookup.assert_called_once_with(self.reader, "state-a", "replica")
        self.assertEqual(result, self.result)
        self.start.assert_not_called()
        self.reader.close.assert_not_called()
        self.reader.commit.assert_not_called()

    def test_invalid_ids_fail_before_lookup_or_logging(self):
        tool = self.make_tool(traced=True)
        for value in (None, 3, {}, "", " \n"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                tool(value)
        self.lookup.assert_not_called()
        self.start.assert_not_called()

    def test_unknown_bound_state_is_a_configuration_error(self):
        self.state_read.side_effect = ValueError("Unknown replica-lag state.")
        with self.assertRaisesRegex(ValueError, "Unknown"):
            self.make_tool()
        self.lookup.assert_not_called()

    def test_read_only_and_trace_setup_are_checked_before_reading_state(self):
        self.reader.read_only = False
        with self.assertRaisesRegex(ValueError, "read-only"):
            self.make_tool()
        self.reader.read_only = True
        for options in ({"writer": self.reader, "trace_id": "trace"},
                        {"writer": Mock(autocommit=False), "trace_id": "trace"}, {"writer": self.writer}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                make_get_replica_lag(self.reader, "state-a", **options)
        self.state_read.assert_not_called()

    def test_trace_records_arguments_fixture_provenance_and_exact_result(self):
        result = self.make_tool(traced=True)("replica")
        self.start.assert_called_once_with(self.writer, "trace", "tool", "get_replica_lag", {
            "version": "get_replica_lag_v1", "arguments": {"replica_id": "replica"}, "state": self.state,
        })
        self.finish.assert_called_once_with(self.writer, "span", outputs=result)

    def test_lookup_errors_are_sanitized_and_propagated_without_retry(self):
        self.lookup.side_effect = RuntimeError("SECRET_DRIVER_DETAIL")
        with self.assertRaises(RuntimeError):
            self.make_tool(traced=True)("replica")
        self.lookup.assert_called_once()
        self.assertEqual(self.finish.call_args.kwargs["error"]["type"], "RuntimeError")
        self.assertNotIn("SECRET", str(self.finish.call_args_list))

    def test_logging_failure_aborts_before_lookup_or_before_returning_success(self):
        self.start.side_effect = RuntimeError("writer unavailable")
        tool = self.make_tool(traced=True)
        with self.assertRaises(RuntimeError):
            tool("replica")
        self.lookup.assert_not_called()
        self.start.side_effect = None
        self.finish.side_effect = RuntimeError("writer unavailable")
        with self.assertRaises(RuntimeError):
            tool("replica")
        self.lookup.assert_called_once()


if __name__ == "__main__":
    unittest.main()
