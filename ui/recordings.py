"""Prepare and read local demo recordings from saved evaluation traces."""

import gzip
import json
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/evaluation/workflow_comparison_200_v1.json"
RECORDINGS = ROOT / "outputs/ui/recorded"
RECORDED_RUN = "evaluation-20261220T125134562341Z"
POLICIES = {"router": "router_v11_joint", "simple": "simple", "enhanced": "enhanced", "agentic": "agentic"}
SPAN_SQL = """
    SELECT s.trace_id, s.span_id, s.parent_span_id, s.kind, s.name, s.status, s.inputs, s.outputs, s.usage, s.error,
           EXTRACT(EPOCH FROM s.finished_at - s.started_at)::double precision,
           EXTRACT(EPOCH FROM s.started_at - t.started_at)::double precision,
           EXTRACT(EPOCH FROM s.finished_at - t.started_at)::double precision
    FROM spans s JOIN traces t USING (trace_id)
    WHERE s.trace_id = ANY(%s::uuid[]) ORDER BY s.started_at, s.span_id
"""


def questions():
    cases = json.loads(MANIFEST.read_text(encoding="utf-8"))["cases"]
    return [{"id": qid, "number": number, "text": case["question"], "group": case["group"]}
            for number, (qid, case) in enumerate(cases.items(), 1)]


def connect_reader():
    import psycopg
    from rag_workflow_lab.config import load_database_settings

    reader = psycopg.connect(**load_database_settings().connect_kwargs(), autocommit=True,
                             options="-c default_transaction_read_only=on -c statement_timeout=10000")
    reader.read_only = True
    return reader


def read_recording(question_id, workflow):
    with gzip.open(RECORDINGS / f"{question_id}.json.gz", "rt", encoding="utf-8") as file:
        return json.load(file)[workflow]


def json_object(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, str) and value.lstrip().startswith("{"):
        try:
            parsed = json.loads(value)
        except ValueError:
            return {}
        if isinstance(parsed, dict):
            return parsed
    return {}


def stage_inputs(inputs):
    """Expose trace parameters while leaving full prompt and response payloads in PostgreSQL."""
    visible = {key: value for key, value in inputs.items() if key not in {
        "prompt", "instructions", "instructions_sha256", "text_format", "tools", "sources", "candidates",
    }}
    prompt = inputs.get("prompt")
    payload = json_object(prompt)
    if payload.get("question"):
        visible.setdefault("question", payload["question"])
    if inputs.get("tools"):
        visible["available_tools"] = [tool.get("name") for tool in inputs["tools"] if "name" in tool]
    if inputs.get("candidates"):
        visible["candidate_count"] = len(inputs["candidates"])
    return visible


def trace_view(row, spans, prices, *, workflow, seconds=None, outcome=None):
    """Format actual trace events and label mappings for the browser."""
    from rag_workflow_lab.evaluation.metrics import priced_tokens, summarize_calls

    trace_id, _, question, status, answer, configuration, error, trace_seconds = row
    route = configuration.get("router", {})
    steps, calls, source_map, chunks = [], [], {}, {}
    for _, span_id, parent_id, kind, name, state, inputs, outputs, usage, failure, duration, start, end in spans:
        inputs = inputs or {}
        if isinstance(outputs, list):
            key = "chunks" if outputs and all(isinstance(item, dict) and "chunk_id" in item for item in outputs) else "result"
            outputs = {key: outputs}
        outputs = outputs or {}
        prompt = inputs.get("prompt")
        history = prompt if isinstance(prompt, list) else []
        payload = json_object(history[0].get("content") if history else prompt)
        for source in inputs.get("sources") or payload.get("sources") or payload.get("document_candidates") or []:
            if "label" in source:
                source_map[source["label"]] = source
        for item in history:
            if item.get("type") == "function_call_output":
                source = json_object(item.get("output"))
                if source.get("label"):
                    source_map[source["label"]] = {**source, "kind": "tool"}

        for chunk in outputs.get("chunks") or []:
            if "chunk_id" in chunk:
                key = chunk["chunk_id"]
                chunks[key] = {**chunks.get(key, {}), **chunk}
        for rank in outputs.get("ranking") or []:
            key = rank.get("chunk_id")
            if key in chunks:
                chunks[key].update(rank)

        detail = {key: value for key, value in outputs.items() if key != "output"}
        request_metrics = {}
        if kind == "llm":
            call = {"usage": usage, "priced_tokens": priced_tokens(usage) if usage is not None else None}
            calls.append(call)
            request_metrics = {
                "tokens": usage["total_tokens"] if usage is not None else None,
                "cost": summarize_calls([call], prices)["estimate_usd"],
            }
            if name == "router_decision":
                detail.update(route or json_object(outputs.get("answer")))
        steps.append({
            "id": str(span_id), "parent_id": str(parent_id) if parent_id else None,
            "kind": kind, "name": name, "status": state, "seconds": duration,
            "start_seconds": start, "end_seconds": end, **request_metrics,
            "input": stage_inputs(inputs), "output": detail, "error": failure,
        })

    for source in source_map.values():
        if source.get("chunk_id") in chunks:
            chunks[source["chunk_id"]].update(source)
        elif source.get("text") and not source.get("kind"):
            match = next((chunk for chunk in chunks.values() if chunk.get("text") == source["text"]), None)
            if match is not None:
                source.update(match)
    # The viewer recognizes the literal labels in the answer. Validation itself is a separate recorded step.
    labels = re.findall(r"[Ss]\d+", " ".join(re.findall(r"[\[(][Ss]\d+(?:\s*[,;]\s*[Ss]\d+)*[\])]", answer or "")))
    cited = [source_map[label.upper()] for label in dict.fromkeys(labels) if label.upper() in source_map]
    usage = summarize_calls(calls, prices)
    return {
        "id": str(trace_id), "question": question, "workflow": workflow, "status": status, "outcome": outcome,
        "answer": answer, "error": error, "route": route, "steps": steps,
        "chunks": list(chunks.values()), "cited": cited,
        "metrics": {"seconds": trace_seconds if seconds is None else seconds,
                    "model_calls": usage["model_requests"], "tokens": usage["total_tokens"] if usage["usage_complete"] else None,
                    "tool_calls": sum(step["kind"] == "tool" for step in steps), "cost": usage["estimate_usd"]},
    }


def fill_chunk_text(reader, views):
    missing = [chunk for view in views for chunk in view["chunks"] if not chunk.get("text")]
    if missing:
        ids = list({chunk["chunk_id"] for chunk in missing})
        texts = dict(reader.execute("SELECT chunk_id, text FROM chunks WHERE chunk_id = ANY(%s)", (ids,)))
        for chunk in missing:
            if chunk["chunk_id"] in texts:
                chunk["text"] = texts[chunk["chunk_id"]]


def export_recordings():
    """Match each benchmark result to its PostgreSQL trace ID and save one file per question."""
    source = ROOT / "outputs/evaluation" / RECORDED_RUN / "comparison.json"
    comparison = json.loads(source.read_text(encoding="utf-8"))
    prices = {key: Decimal(str(value)) for key, value in comparison["prices"].items()}
    catalog = questions()
    RECORDINGS.mkdir(parents=True, exist_ok=True)
    with connect_reader() as reader:
        for item in catalog:
            qid = item["id"]
            attempts = {name: comparison["policies"][policy][qid] for name, policy in POLICIES.items()}
            ids = [attempt["trace_id"] for attempt in attempts.values()]
            traces = {str(row[0]): row for row in reader.execute("""
                SELECT trace_id, workflow, question, status, final_answer, configuration, error,
                       EXTRACT(EPOCH FROM finished_at - started_at)::double precision
                FROM traces WHERE trace_id = ANY(%s::uuid[])
            """, (ids,))}
            spans = defaultdict(list)
            for span in reader.execute(SPAN_SQL, (ids,)):
                spans[str(span[0])].append(span)
            views = {}
            for workflow, attempt in attempts.items():
                tid = attempt["trace_id"]
                row = traces.get(tid)
                if row is None or not spans[tid] or (row[2], row[3], row[4]) != (item["text"], "ok", attempt["answer"]):
                    raise ValueError(f"Saved trace mismatch for {qid} / {workflow}.")
                views[workflow] = trace_view(row, spans[tid], prices, workflow=workflow,
                                             seconds=attempt["elapsed_seconds"], outcome=attempt.get("outcome"))
            fill_chunk_text(reader, views.values())
            temporary = RECORDINGS / f"{qid}.tmp"
            with gzip.open(temporary, "wt", encoding="utf-8") as file:
                json.dump(views, file, ensure_ascii=False, allow_nan=False)
            temporary.replace(RECORDINGS / f"{qid}.json.gz")
    print(f"Exported {len(catalog)} questions and {len(catalog) * len(POLICIES)} trace recordings.")
