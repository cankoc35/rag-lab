"""Validate and atomically import authored synthetic backup run records."""

import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re

from rag_workflow_lab.config import load_database_settings
from rag_workflow_lab.store import save_backup_runs_fixture
from rag_workflow_lab.table_fixtures import nonempty_text
from rag_workflow_lab.tools.backup_run import is_job_id, is_run_date


ROOT = Path(__file__).resolve().parents[1]
RUN_FIELDS = {"job_id", "run_date", "status", "run_id", "started_at", "completed_at",
              "snapshot_reference_time", "exit_status", "archive_bytes", "archive_sha256", "integrity_check"}


def utc_time(value):
    if value is None:
        return None
    if not nonempty_text(value):
        raise ValueError("Backup timestamps must be UTC strings or null.")
    timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if timestamp.utcoffset() != timedelta(0):
        raise ValueError("Backup timestamps must use UTC.")
    return timestamp


def validate_run(row: dict) -> None:
    if (not isinstance(row, dict) or set(row) != RUN_FIELDS
            or not is_job_id(row["job_id"]) or not is_run_date(row["run_date"])
            or not nonempty_text(row["run_id"]) or row["status"] not in ("succeeded", "failed", "running")
            or row["integrity_check"] not in ("passed", "failed", "not_checked")):
        raise ValueError("Invalid backup run fields.")
    for key in ("exit_status", "archive_bytes"):
        value = row[key]
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError("Backup exit status and archive bytes must be nonnegative integers or null.")
    checksum = row["archive_sha256"]
    if checksum is not None and (not isinstance(checksum, str) or re.fullmatch(r"[0-9a-f]{64}", checksum) is None):
        raise ValueError("Invalid archive SHA-256.")
    start, end, snapshot = [utc_time(row[key]) for key in ("started_at", "completed_at", "snapshot_reference_time")]
    if start is None or (end is not None and end < start) or (snapshot is not None and snapshot < start):
        raise ValueError("Invalid backup timestamp order.")
    if end is not None and snapshot is not None and snapshot > end:
        raise ValueError("Snapshot reference time must precede completion.")
    if row["status"] == "running":
        if end is not None or row["exit_status"] is not None or row["integrity_check"] != "not_checked":
            raise ValueError("A running backup cannot have completion, exit or integrity results.")
    elif end is None or row["exit_status"] is None or (row["exit_status"] == 0) != (row["status"] == "succeeded"):
        raise ValueError("Backup outcome and completion fields disagree.")
    if row["status"] == "succeeded" and (snapshot is None or not row["archive_bytes"] or checksum is None):
        raise ValueError("A succeeded run needs its snapshot, archive size and checksum.")
    if row["integrity_check"] != "not_checked" and (checksum is None or not row["archive_bytes"]):
        raise ValueError("An integrity result requires archive metadata.")


def load_fixture(path: Path) -> tuple[dict, str]:
    raw = path.read_bytes()
    fixture = json.loads(raw)
    fields = {"schema_version", "fixture_id", "fixture_version", "data_classification", "document_state", "record_origin", "states"}
    if (not isinstance(fixture, dict) or set(fixture) != fields
            or type(fixture["schema_version"]) is not int or fixture["schema_version"] != 1
            or fixture["data_classification"] != "synthetic" or fixture["record_origin"] != "authored"
            or not all(nonempty_text(fixture[key]) for key in ("fixture_id", "fixture_version", "document_state"))
            or not isinstance(fixture["states"], list) or not fixture["states"]):
        raise ValueError("Invalid backup fixture header.")
    states = set()
    for state in fixture["states"]:
        if (not isinstance(state, dict) or set(state) != {"state_id", "runs"}
                or not nonempty_text(state["state_id"]) or state["state_id"] in states
                or not isinstance(state["runs"], list)):
            raise ValueError("Invalid or duplicate backup state.")
        states.add(state["state_id"])
        keys, run_ids = set(), set()
        for row in state["runs"]:
            validate_run(row)
            key = (row["job_id"], row["run_date"])
            if key in keys or row["run_id"] in run_ids:
                raise ValueError("Duplicate backup job/date or run ID in state.")
            keys.add(key)
            run_ids.add(row["run_id"])
    return fixture, sha256(raw).hexdigest()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, default=ROOT / "data/sandbox/backup_runs_v1.json")
    args = parser.parse_args(argv)
    try:
        fixture, digest = load_fixture(args.fixture)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Backup fixture is invalid: {exc}\n")
    import psycopg

    try:
        with psycopg.connect(**load_database_settings().connect_kwargs(), options="-c statement_timeout=5000") as connection:
            save_backup_runs_fixture(connection, fixture, digest)
    except (psycopg.Error, ValueError):
        parser.exit(2, "Backup import failed; no changes committed. Check schema, settings and fixture conflicts.\n")
    print(json.dumps({"status": "imported", "fixture_sha256": digest, "states": len(fixture["states"]),
                      "runs": sum(len(state["runs"]) for state in fixture["states"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
