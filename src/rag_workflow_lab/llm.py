"""One text-generation call through the OpenAI Responses API, without DB access."""

import json

from rag_workflow_lab.config import GeneratorSettings


def evidence_text(match: dict) -> str:
    """Return the document text and verified source-context quotes for grounding."""
    quotes = [identity["quote"] for identity in match.get("source_context", {}).get("identities", [])]
    return "\n".join([match["text"], *quotes])


def build_answer_input(question: str, matches: list[dict]) -> tuple[str, list[dict]]:
    """Label whole retrieved chunks; keep citation labels separate from gold evidence IDs."""
    sources = [{"label": f"S{rank}", **{key: match[key] for key in (
        "chunk_id", "snapshot_id", "source_id", "title", "url", "distance", "token_count",
    )}} for rank, match in enumerate(matches, 1)]
    for source, match in zip(sources, matches):
        if "source_context" in match:
            source["source_context"] = match["source_context"]
    evidence = [{**source, "text": match["text"]} for source, match in zip(sources, matches)]
    return json.dumps({"question": question, "sources": evidence}, ensure_ascii=False, indent=2), sources


def build_mixed_answer_input(question: str, matches: list[dict], tool_results: list[dict]) -> tuple[str, list[dict]]:
    """Give accepted documents and actual tool results one stable citation namespace."""
    prompt, _ = build_answer_input(question, matches)
    sources = [{"kind": "document", **source} for source in json.loads(prompt)["sources"]]
    for result in tool_results:
        sources.append({"label": f"S{len(sources) + 1}", "kind": "tool",
                        "tool_name": result["tool_name"], "tool_version": result["tool_version"],
                        "call_id": result["call_id"], "arguments": result["arguments"],
                        "text": json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)})
    return json.dumps({"question": question, "sources": sources}, ensure_ascii=False, indent=2), sources


def generate_text(client, settings: GeneratorSettings, *, instructions: str, prompt: str | list[dict],
                  text_format: dict | None = None, tools: list[dict] | None = None) -> dict:
    """Return text, completion status and reported usage; the caller owns the client."""
    options = {}
    if text_format is not None:
        options["text"] = {"format": text_format}
    if tools is not None:
        options.update(tools=tools, tool_choice="auto", parallel_tool_calls=True)
    response = client.responses.create(
        model=settings.model_id,
        instructions=instructions,
        input=prompt,
        reasoning={"effort": settings.reasoning_effort},
        max_output_tokens=settings.max_output_tokens,
        service_tier="default",
        store=False,
        **options,
    )
    result = {
        "response_id": response.id,
        "model": response.model,
        "status": response.status,
        "answer": response.output_text,
        "usage": response.usage.model_dump(mode="json") if response.usage is not None else None,
        "incomplete_reason": response.incomplete_details.reason if response.incomplete_details else None,
    }
    if tools is not None:
        result["tool_calls"] = [{"call_id": item.call_id, "name": item.name, "arguments": item.arguments}
                                for item in response.output if item.type == "function_call"]
        # These items can be replayed as input, so use API field names and omit absent values.
        result["output"] = [item.model_dump(mode="json", by_alias=True, exclude_none=True) for item in response.output]
    return result
