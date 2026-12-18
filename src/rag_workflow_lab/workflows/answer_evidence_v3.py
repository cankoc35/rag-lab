"""Review structured claims against their actual sources and compute comparisons."""

from dataclasses import replace
from datetime import datetime
from decimal import Decimal, InvalidOperation
from importlib.resources import files
import json
import re

from rag_workflow_lab.evidence import source_quote
from rag_workflow_lab.llm import evidence_text
from rag_workflow_lab.tracing import MAX_MODEL_REQUEST_ATTEMPTS, finish_span, generate_with_trace, start_span


VERSION = "answer_evidence_v3"
REVIEW_VERSION = "answer_review_v1"
VALIDATION_VERSION = "answer_reference_v2"
MAX_OUTPUT_TOKENS = 2000
REPAIR_REQUIRED = "repair_required"
INSUFFICIENT = "insufficient_evidence"

REFERENCE = {
    "type": "object", "additionalProperties": False,
    "properties": {"source_label": {"type": "string"}, "quote": {"type": "string"},
                   "path": {"type": ["string", "null"]}},
    "required": ["source_label", "quote", "path"],
}
CALCULATION = {
    "type": ["object", "null"], "additionalProperties": False,
    "properties": {
        "operation": {"type": "string", "enum": ["sum", "difference", "product", "elapsed_minutes"]},
        "values": {"type": "array", "items": {"type": "string"}},
        "unit": {"type": "string"}, "limit": {"type": ["string", "null"]},
        "comparison": {"type": ["string", "null"], "enum": ["at_most", "at_least", None]},
    },
    "required": ["operation", "values", "unit", "limit", "comparison"],
}
FORMAT = {
    "type": "json_schema", "name": "reviewable_answer", "strict": True,
    "schema": {
        "type": "object", "additionalProperties": False,
        "properties": {
            "requirements": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "properties": {
                    "claim": {"type": "string"},
                    "status": {"type": "string", "enum": ["supported", "derived", "unavailable", "missing"]},
                    "references": {"type": "array", "items": REFERENCE},
                    "calculation": CALCULATION,
                },
                "required": ["claim", "status", "references", "calculation"],
            }},
            "missing_evidence_type": {"type": ["string", "null"],
                                      "enum": ["document", "sandbox", "dependent_tools", "unknown", None]},
        },
        "required": ["requirements", "missing_evidence_type"],
    },
}


def matches_quote(quote, text):
    """Allow an initial case difference as well as the existing quote recovery."""
    return source_quote(quote, text) is not None or source_quote(quote[:1].upper() + quote[1:], text) is not None


def matches_field_value(quote, value):
    if type(value) in (int, float):
        try:
            return number(quote) == number(str(value))
        except (ValueError, InvalidOperation):
            return False
    return quote == json.dumps(value, ensure_ascii=False) or (isinstance(value, str) and quote == value)


def verify_reference(reference, question, sources):
    """Check literal user/source quotes or an exact JSON field in a tool result."""
    label, quote, path = (reference[key] for key in ("source_label", "quote", "path"))
    if not isinstance(quote, str) or not quote.strip():
        return False
    if label == "Q":
        return path is None and matches_quote(quote, question)
    if label not in sources:
        return False
    source = sources[label]
    if path is None:
        if matches_quote(quote, evidence_text(source)):
            return True
        if source.get("tool_name") == "search_documents":
            chunks = json.loads(source["text"])["result"]
            return any(matches_quote(quote, chunk["text"]) for chunk in chunks)
        return False
    if source.get("kind") != "tool" or not path.startswith("/"):
        return False
    try:
        value = json.loads(source["text"])
        for segment in path[1:].split("/"):
            key = segment.replace("~1", "/").replace("~0", "~")
            value = value[int(key)] if isinstance(value, list) and key.isdecimal() else value[key]
    except (ValueError, TypeError, KeyError, IndexError):
        return False
    if matches_field_value(quote, value):
        return True
    # The model may quote the whole JSON property instead of its value.
    try:
        field = json.loads("{" + quote + "}")
    except ValueError:
        return False
    return field.keys() == {key} and matches_field_value(json.dumps(field[key], ensure_ascii=False), value)


def resolve_reference(reference, question, sources):
    """Correct a text citation only when exactly one supplied source matches."""
    if (reference["path"] is not None or reference["source_label"] not in sources
            or verify_reference(reference, question, sources)):
        return reference
    matches = [{**reference, "source_label": label} for label in sources
               if verify_reference({**reference, "source_label": label}, question, sources)]
    return matches[0] if len(matches) == 1 else reference


def number(value):
    result = Decimal(value)
    if not result.is_finite():
        raise ValueError("Calculation values must be finite.")
    return result


def format_number(value):
    return format(value.normalize(), "f")


def format_duration(value):
    if value < 0 or value != value.to_integral_value():
        return f"{format_number(value)} minutes"
    hours, minutes = divmod(int(value), 60)
    days, hours = divmod(hours, 24)
    parts = [f"{amount} {name}{'' if amount == 1 else 's'}"
             for amount, name in ((days, "day"), (hours, "hour"), (minutes, "minute")) if amount]
    return ", ".join(parts) or "0 minutes"


def check_operands(calculation, references):
    """Require each operand to appear in verified quotes or follow a time-unit conversion."""
    text = "\n".join(reference["quote"] for reference in references)
    values = calculation["values"]
    if calculation["operation"] == "elapsed_minutes":
        for value in values:
            timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if timestamp.date().isoformat() not in text or timestamp.strftime("%H:%M") not in text:
                raise ValueError("Elapsed-time operands must match cited timestamps.")
        values = []
    if calculation["limit"] is not None:
        values = [*values, calculation["limit"]]
    pattern = r"[-+]?\d+(?:,\d{3})*(?:\.\d+)?"
    cited = {number(match.replace(",", "")) for match in re.findall(pattern, text)}
    units = {"second": 1, "minute": 60, "hour": 3600, "day": 86400}
    unit = "minute" if calculation["operation"] == "elapsed_minutes" else calculation["unit"].rstrip("s").lower()
    if unit in units:
        for amount, source_unit in re.findall(f"({pattern})\\s*(seconds?|minutes?|hours?|days?)\\b", text, re.I):
            cited.add(number(amount.replace(",", "")) * units[source_unit.rstrip("s").lower()] / units[unit])
    if any(number(value) not in cited for value in values):
        raise ValueError("Calculation operands must be grounded in the cited evidence.")


def render_calculation(claim, calculation):
    """Compute the reported value and verdict instead of trusting model arithmetic."""
    operation, values = calculation["operation"], calculation["values"]
    if operation == "elapsed_minutes":
        start, end = [datetime.fromisoformat(value.replace("Z", "+00:00")) for value in values]
        elapsed = end - start
        value = (Decimal(elapsed.days * 86400 + elapsed.seconds)
                 + Decimal(elapsed.microseconds) / 1_000_000) / 60
        if value < 0:
            raise ValueError("Elapsed time cannot end before it starts.")
        display = format_duration
        expression = f"from {values[0]} to {values[1]}: {display(value)}"
    else:
        amounts = [number(value) for value in values]
        if operation == "sum" and amounts:
            value = sum(amounts)
            operator = " + "
        elif operation == "product":
            left, right = amounts
            value = left * right
            operator = " × "
        elif operation == "difference":
            left, right = amounts
            value = left - right
            operator = " − "
        else:
            raise ValueError("Unsupported calculation.")
        display = lambda amount: f"{format_number(amount)} {calculation['unit']}".strip()
        expression = (operator.join(format_number(amount) for amount in amounts) + f" = {display(value)}"
                      if len(amounts) > 1 else display(value))
    text = f"{claim.rstrip('.')}: {expression}."
    if calculation["limit"] is None:
        if calculation["comparison"] is not None:
            raise ValueError("A comparison requires a limit.")
        return text
    limit = number(calculation["limit"])
    comparison = calculation["comparison"]
    if comparison == "at_most":
        passed = value <= limit
        difference = value - limit
    elif comparison == "at_least":
        passed = value >= limit
        difference = limit - value
    else:
        raise ValueError("Unsupported limit comparison.")
    relation = "maximum" if comparison == "at_most" else "minimum"
    text += f" {'Passes' if passed else 'Fails'} the {relation} of {display(limit)}"
    return text + ("." if passed else f" by {display(difference)}.")


def check_answer(response, prompt, *, writer=None, trace_id=None):
    """Render verified claims. Formatting failures and missing facts stay distinct."""
    try:
        if response["status"] != "completed":
            raise ValueError("Incomplete structured response.")
        payload = json.loads(response["answer"])
        requirements = payload["requirements"]
        if not isinstance(requirements, list) or not requirements:
            raise ValueError("The answer needs at least one requirement.")
        data = json.loads(prompt)
        sources = {source["label"]: source for source in data["sources"]}
        checked, lines = [], []
        for item in requirements:
            claim, status, references = item["claim"], item["status"], item["references"]
            if not isinstance(claim, str) or not claim.strip() or status not in (
                    "supported", "derived", "unavailable", "missing"):
                raise ValueError("Invalid requirement.")
            references = [resolve_reference(ref, data["question"], sources) for ref in references]
            verified = bool(references) and all(verify_reference(ref, data["question"], sources) for ref in references)
            if item["calculation"] is not None and verified:
                try:
                    if status != "derived" or re.search(r"\b(passes|fails|meets|misses|exceeds)\b", claim, re.I):
                        raise ValueError("A calculation requires a derived claim label without a verdict.")
                    check_operands(item["calculation"], references)
                    claim = render_calculation(claim, item["calculation"])
                except (ValueError, TypeError, InvalidOperation, OverflowError):
                    verified = False
            labels = dict.fromkeys(ref["source_label"] for ref in references if ref["source_label"] in sources)
            if status == "missing":
                lines.append(claim)
            elif verified:
                citations = "".join(f"[{label}]" for label in labels)
                lines.append(f"{claim} {citations}".strip())
            checked.append({**item, "references": references, "verified": verified})
        invalid = any(not item["verified"] and item["status"] != "missing" for item in checked)
        missing = any(item["status"] == "missing" for item in checked)
        state = REPAIR_REQUIRED if invalid else INSUFFICIENT if missing else "sufficient"
        result = {**response, "answer": "\n\n".join(lines) or "The supplied evidence is insufficient to answer this question.",
                  "evidence_status": state, "missing_evidence_type": (payload["missing_evidence_type"] or "unknown")
                  if missing else None, "requirements": checked,
                  "supported_abstention": any(item["status"] == "unavailable" and item["verified"] for item in checked)}
    except (ValueError, TypeError, KeyError, InvalidOperation, OverflowError):
        result = {**response, "answer": "The answer could not be verified.", "evidence_status": REPAIR_REQUIRED,
                  "missing_evidence_type": None, "requirements": [], "supported_abstention": False}
    if writer is not None:
        span_id = start_span(writer, trace_id, "validation", "answer_evidence_checklist",
                             {"version": VERSION, "reference_validation_version": VALIDATION_VERSION})
        finish_span(writer, span_id, outputs={key: result[key] for key in (
            "evidence_status", "missing_evidence_type", "requirements", "supported_abstention",
        )})
    return result


def generate_reviewed_answer(client, generator, *, prompt, instructions, writer=None, trace_id=None,
                             candidate=None, max_attempts=MAX_MODEL_REQUEST_ATTEMPTS):
    """Make one bounded independent review, preserving a verified first answer on review failure."""
    settings = replace(generator, max_output_tokens=max(generator.max_output_tokens, MAX_OUTPUT_TOKENS))
    evidence_instructions = files("rag_workflow_lab").joinpath(f"prompts/{VERSION}.md").read_text(encoding="utf-8")
    base = f"{instructions.rstrip()}\n\n{evidence_instructions}"
    first = None
    if candidate is None:
        raw = generate_with_trace(writer, trace_id, "answer", client, settings, instructions=base,
                                  prompt=prompt, text_format=FORMAT, max_attempts=max_attempts)
        first = check_answer(raw, prompt, writer=writer, trace_id=trace_id)
        candidate = raw["answer"]
    review = files("rag_workflow_lab").joinpath(f"prompts/{REVIEW_VERSION}.md").read_text(encoding="utf-8")
    review_prompt = json.dumps({**json.loads(prompt), "candidate_answer": candidate,
                                "candidate_rendered": first["answer"] if first is not None else None,
                                "candidate_validation": None if first is None else {
                                    "evidence_status": first["evidence_status"], "requirements": first["requirements"],
                                }}, ensure_ascii=False)
    response = generate_with_trace(writer, trace_id, "answer_review", client, settings,
                                   instructions=f"{base}\n\n{review}", prompt=review_prompt,
                                   text_format=FORMAT, max_attempts=1, return_on_request_error=True)
    if response is not None:
        checked = check_answer(response, prompt, writer=writer, trace_id=trace_id)
        if checked["evidence_status"] != REPAIR_REQUIRED or first is None:
            if first is not None:
                checked["initial_candidate"] = first["answer"]
            return checked
    if first is not None:
        return first
    return {"status": "incomplete", "answer": "The answer could not be verified.",
            "evidence_status": REPAIR_REQUIRED, "missing_evidence_type": None, "requirements": []}
