"""Use the model's evidence status and repair only invalid answer outputs."""

from dataclasses import replace
from importlib.resources import files
import json

from rag_workflow_lab.tracing import MAX_MODEL_REQUEST_ATTEMPTS, finish_span, generate_with_trace, start_span
from rag_workflow_lab.validation import validate_citations


VERSION = "answer_status_v1"
COMPLETENESS_VERSION = "answer_status_v2"
VERSIONS = (VERSION, COMPLETENESS_VERSION)
REVIEW_VERSION = "answer_status_repair_v1"
MAX_OUTPUT_TOKENS = 2000
FORMAT = {
    "type": "json_schema", "name": "answer_with_status", "strict": True,
    "schema": {
        "type": "object", "additionalProperties": False,
        "properties": {"answer": {"type": "string"},
                       "status": {"type": "string", "enum": ["answered", "insufficient_evidence"]}},
        "required": ["answer", "status"],
    },
}


def validate_answer(response, sources, *, writer=None, trace_id=None, version=VERSION):
    """Check the response contract and citation labels, then use the model status."""
    answer, model_status, citations = "", None, None
    error = None
    try:
        if response is None or response["status"] != "completed":
            raise ValueError("Incomplete answer output.")
        payload = json.loads(response["answer"])
        if (not isinstance(payload, dict) or payload.keys() != {"answer", "status"}
                or not isinstance(payload["answer"], str) or not payload["answer"].strip()
                or payload["status"] not in ("answered", "insufficient_evidence")):
            raise ValueError("Invalid answer or status fields.")
        answer, model_status = payload["answer"], payload["status"]
        citations = validate_citations(answer, sources)
        if not citations["valid"]:
            raise ValueError("Answer cites unavailable source labels.")
    except (ValueError, TypeError, KeyError) as exc:
        error = str(exc)
    result = {**(response or {"status": "incomplete"}), "answer": answer,
              "model_answer_status": model_status, "citation_validation": citations,
              "evidence_status": ("repair_required" if error else
                                  "sufficient" if model_status == "answered" else "insufficient_evidence"),
              "validation_error": error}
    if writer is not None:
        span = start_span(writer, trace_id, "validation", "answer_status_validation", {"version": version})
        finish_span(writer, span, outputs={key: result[key] for key in (
            "model_answer_status", "evidence_status", "citation_validation", "validation_error",
        )}, error={"type": "AnswerStatusError", "message": error} if error else None)
    return result


def generate_answer(client, generator, *, prompt, instructions, sources, writer=None, trace_id=None,
                    candidate=None, max_attempts=MAX_MODEL_REQUEST_ATTEMPTS, version=VERSION):
    """Make at most one repair request after a technical output failure."""
    settings = replace(generator, max_output_tokens=max(generator.max_output_tokens, MAX_OUTPUT_TOKENS))
    status_prompt = files("rag_workflow_lab").joinpath(f"prompts/{version}.md").read_text(encoding="utf-8")
    base = f"{instructions.rstrip()}\n\n{status_prompt}"
    if candidate is None:
        candidate = generate_with_trace(writer, trace_id, "answer", client, settings, instructions=base,
                                        prompt=prompt, text_format=FORMAT, max_attempts=max_attempts,
                                        return_on_request_error=True)
    result = validate_answer(candidate, sources, writer=writer, trace_id=trace_id, version=version)
    if not result["validation_error"] or candidate is None:
        return result
    repair = files("rag_workflow_lab").joinpath(f"prompts/{REVIEW_VERSION}.md").read_text(encoding="utf-8")
    repair_input = json.dumps({**json.loads(prompt), "candidate_answer": candidate["answer"],
                               "technical_error": result["validation_error"]}, ensure_ascii=False)
    response = generate_with_trace(writer, trace_id, "answer_review", client, settings,
                                   instructions=f"{base}\n\n{repair}", prompt=repair_input,
                                   text_format=FORMAT, max_attempts=1, return_on_request_error=True)
    return validate_answer(response, sources, writer=writer, trace_id=trace_id, version=version)
