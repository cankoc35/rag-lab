"""Structured evidence status for the existing answer request."""

from importlib.resources import files
import json

from rag_workflow_lab.evidence import source_quote
from rag_workflow_lab.llm import evidence_text
from rag_workflow_lab.tracing import finish_span, start_span


PROMPT_VERSION = "answer_evidence_v1"
CHECKLIST_VERSION = "answer_evidence_v2"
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
CHECKLIST_FORMAT = {
    **TEXT_FORMAT,
    "name": "answer_with_evidence_checklist",
    "schema": {
        "type": "object",
        "properties": {
            "requirements": {"type": "array", "items": {
                "type": "object",
                "properties": {
                    "fact": {"type": "string"},
                    "source_label": {"type": ["string", "null"]},
                    "quote": {"type": ["string", "null"]},
                },
                "required": ["fact", "source_label", "quote"],
                "additionalProperties": False,
            }},
            "missing_evidence_type": TEXT_FORMAT["schema"]["properties"]["missing_evidence_type"],
            "answer": {"type": "string"},
        },
        "required": ["requirements", "missing_evidence_type", "answer"],
        "additionalProperties": False,
    },
}
FORMATS = {PROMPT_VERSION: TEXT_FORMAT, CHECKLIST_VERSION: CHECKLIST_FORMAT}


def add_instructions(instructions: str, version: str) -> str:
    evidence = files("rag_workflow_lab").joinpath(f"prompts/{version}.md").read_text(encoding="utf-8")
    return f"{instructions.rstrip()}\n\n{evidence}"


def unpack(response: dict, *, version: str, prompt: str, writer=None, trace_id=None) -> dict:
    if response["status"] != "completed" or not response["answer"].strip():
        return response
    try:
        answer = json.loads(response["answer"])
    except json.JSONDecodeError as exc:
        raise ValueError("The structured answer is not valid JSON.") from exc
    properties = FORMATS[version]["schema"]["properties"]
    if (not isinstance(answer, dict) or answer.keys() != properties.keys()
            or not isinstance(answer["answer"], str) or not answer["answer"].strip()
            or answer["missing_evidence_type"] not in properties["missing_evidence_type"]["enum"]):
        raise ValueError("The structured answer has invalid evidence fields.")
    if version == CHECKLIST_VERSION:
        coverage = check_requirements(answer, json.loads(prompt)["sources"])
        if writer is not None:
            span = start_span(writer, trace_id, "validation", "answer_evidence_checklist", {"version": version})
            finish_span(writer, span, outputs=coverage)
        return {**response, "answer": answer["answer"], **coverage}
    if (answer["evidence_status"] not in properties["evidence_status"]["enum"]
            or (answer["evidence_status"] == INSUFFICIENT) != (answer["missing_evidence_type"] is not None)):
        raise ValueError("The structured answer has invalid evidence fields.")
    return {**response, **answer}


def check_requirements(answer: dict, sources: list[dict]) -> dict:
    """Check quote attribution for the listed facts. Coverage and entailment are model judgments."""
    items = answer["requirements"]
    texts = {source["label"]: evidence_text(source) for source in sources}
    if not isinstance(items, list):
        raise ValueError("The structured answer requires a list of requested facts.")
    checked = []
    for item in items:
        if (not isinstance(item, dict) or item.keys() != {"fact", "source_label", "quote"}
                or not isinstance(item["fact"], str) or not item["fact"].strip()):
            raise ValueError("Each evidence entry requires a requested fact, source label and quote.")
        label, quote = item["source_label"], item["quote"]
        verified = (isinstance(label, str) and label in texts and isinstance(quote, str)
                    and bool(quote.strip()) and source_quote(quote, texts[label]) is not None)
        checked.append({**item, "verified": verified})
    missing_type = answer["missing_evidence_type"]
    sufficient = bool(checked) and all(item["verified"] for item in checked) and missing_type is None
    return {"evidence_status": "sufficient" if sufficient else INSUFFICIENT,
            "missing_evidence_type": None if sufficient else (missing_type or "unknown"),
            "requirements": checked}
