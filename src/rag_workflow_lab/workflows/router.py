"""Choose one RAG workflow from the question text."""

from importlib.resources import files
import json
from time import perf_counter

from rag_workflow_lab.config import GeneratorSettings
from rag_workflow_lab.llm import generate_text


PROMPT_VERSION = "router_v1"
WORKFLOWS = ("simple", "enhanced", "agentic")


def choose_workflow(client, generator: GeneratorSettings, question: str) -> dict:
    """Return the chosen workflow and the overhead of the routing decision."""
    if not question.strip():
        raise ValueError("The router requires a nonempty question.")

    started = perf_counter()
    instructions = files("rag_workflow_lab").joinpath(f"prompts/{PROMPT_VERSION}.md").read_text(encoding="utf-8")
    response = generate_text(client, generator, instructions=instructions, prompt=question, text_format={
        "type": "json_schema",
        "name": "workflow_choice",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"workflow": {"type": "string", "enum": list(WORKFLOWS)}},
            "required": ["workflow"],
            "additionalProperties": False,
        },
    })
    if response["status"] != "completed":
        raise ValueError("The router response did not complete.")
    choice = json.loads(response["answer"])
    if not isinstance(choice, dict) or choice.get("workflow") not in WORKFLOWS:
        raise ValueError("The router did not return a supported workflow.")
    return {
        "workflow": choice["workflow"],
        "prompt_version": PROMPT_VERSION,
        "model": response["model"],
        "usage": response["usage"],
        "elapsed_seconds": perf_counter() - started,
    }
