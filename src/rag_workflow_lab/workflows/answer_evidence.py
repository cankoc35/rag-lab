"""Structured evidence status for the existing answer request."""

from importlib.resources import files
import json


PROMPT_VERSION = "answer_evidence_v1"
INSUFFICIENT = "insufficient_evidence"
NO_EVIDENCE = {
    "evidence_status": INSUFFICIENT,
    "missing_evidence_type": "unknown",
    "answer": "The supplied evidence is insufficient to answer this question.",
}
TEXT_FORMAT = {
    "type": "json_schema",
    "name": "answer_with_evidence",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "answer": {"type": "string"},
            "evidence_status": {"type": "string", "enum": ["sufficient", INSUFFICIENT]},
            "missing_evidence_type": {
                "type": ["string", "null"],
                "enum": ["document", "sandbox", "dependent_tools", "unknown", None],
            },
        },
        "required": ["answer", "evidence_status", "missing_evidence_type"],
        "additionalProperties": False,
    },
}


def add_instructions(instructions: str) -> str:
    evidence = files("rag_workflow_lab").joinpath(f"prompts/{PROMPT_VERSION}.md").read_text(encoding="utf-8")
    return f"{instructions.rstrip()}\n\n{evidence}"


def unpack(response: dict) -> dict:
    if response["status"] != "completed" or not response["answer"].strip():
        return response
    try:
        answer = json.loads(response["answer"])
    except json.JSONDecodeError as exc:
        raise ValueError("The structured answer is not valid JSON.") from exc
    properties = TEXT_FORMAT["schema"]["properties"]
    if (not isinstance(answer, dict) or answer.keys() != properties.keys()
            or not isinstance(answer["answer"], str) or not answer["answer"].strip()
            or answer["evidence_status"] not in properties["evidence_status"]["enum"]
            or answer["missing_evidence_type"] not in properties["missing_evidence_type"]["enum"]
            or (answer["evidence_status"] == INSUFFICIENT) != (answer["missing_evidence_type"] is not None)):
        raise ValueError("The structured answer has invalid evidence fields.")
    return {**response, **answer}
