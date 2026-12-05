"""Read a synthetic backup run from the application-selected state."""

from datetime import date
import re

from rag_workflow_lab.store import get_backup_run, get_backup_run_state


TOOL_VERSION = "get_backup_run_v1"
TOOL_DEFINITION = {
    "type": "function",
    "name": "get_backup_run",
    "description": "Read the recorded outcome and archive checks for a backup job on one UTC date.",
    "parameters": {
        "type": "object",
        "properties": {
            "job_id": {"type": "string", "description": "Backup job ID from the backup policy, for example ATLAS-BACKUP-DAILY."},
            "run_date": {"type": "string", "description": "UTC date of the scheduled run, formatted YYYY-MM-DD."},
        },
        "required": ["job_id", "run_date"],
        "additionalProperties": False,
    },
    "strict": True,
}


def is_job_id(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[A-Z][A-Z0-9_-]*", value) is not None


def is_run_date(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def make_get_backup_run(connection, state_id: str):
    """Bind a known fixture state and read-only connection."""
    if not connection.read_only:
        raise ValueError("Backup inspection requires a read-only connection.")
    get_backup_run_state(connection, state_id)

    def read_backup_run(job_id: str, run_date: str) -> dict:
        if not is_job_id(job_id) or not is_run_date(run_date):
            raise ValueError("Expected a backup job ID and a UTC date formatted YYYY-MM-DD.")
        return get_backup_run(connection, state_id, job_id, run_date)

    return read_backup_run
