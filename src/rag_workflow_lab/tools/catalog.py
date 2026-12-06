"""Versioned tool cards: structural checks and the text embedded for tool retrieval."""

import json
from pathlib import Path

from rag_workflow_lab.tools import backup_run, database, query_plan, retrieval, table_indexes, table_schema, table_statistics


IMPLEMENTED = {module.TOOL_DEFINITION["name"]: module
               for module in (retrieval, database, table_schema, table_indexes, query_plan, backup_run, table_statistics)}
TOOL_FIELDS = {"name", "version", "stage", "status", "card", "input_schema", "output_fields"}
CARD_FIELDS = {"purpose", "use_when", "examples"}


def load_catalog(path: Path) -> dict:
    catalog = json.loads(path.read_text(encoding="utf-8"))
    validate_catalog(catalog)
    return catalog


def validate_catalog(catalog: dict) -> None:
    """Enabled cards must match their implementation; planned schemas are drafts."""
    tools = catalog["tools"]
    names = [tool["name"] for tool in tools]
    if not 1 <= len(tools) <= 10 or len(set(names)) != len(names):
        raise ValueError("The catalog needs one to ten uniquely named tools.")
    for tool in tools:
        name = tool["name"]
        if set(tool) != TOOL_FIELDS or set(tool["card"]) != CARD_FIELDS:
            raise ValueError(f"{name}: unexpected or missing fields.")
        if (tool["stage"] not in ("initial", "extension") or tool["status"] not in ("enabled", "planned")
                or not tool["version"].startswith(name + "_v")):
            raise ValueError(f"{name}: invalid stage, status or version.")
        card = tool["card"]
        texts = [card["purpose"], card["use_when"], *card["examples"], *tool["output_fields"]]
        if not card["examples"] or not tool["output_fields"] or not all(
                isinstance(text, str) and text.strip() for text in texts):
            raise ValueError(f"{name}: card text, examples and output fields must be nonempty strings.")
        schema = tool["input_schema"]
        properties = schema.get("properties", {})
        if (schema.get("type") != "object" or schema.get("additionalProperties") is not False
                or sorted(schema.get("required", [])) != sorted(properties)
                or not all(argument.get("description") for argument in properties.values())):
            raise ValueError(f"{name}: input schema must be strict, with every argument described.")
        if tool["status"] == "enabled":
            implemented = IMPLEMENTED.get(name)
            if implemented is None or (tool["version"] != implemented.TOOL_VERSION
                                       or schema != implemented.TOOL_DEFINITION["parameters"]):
                raise ValueError(f"{name}: enabled card differs from its implementation.")


def card_text(tool: dict) -> str:
    """Return the retrieval text; status, version, schemas and outputs are not embedded."""
    arguments = "; ".join(f"{name}: {argument['description']}"
                          for name, argument in tool["input_schema"]["properties"].items())
    examples = "\n".join(f"- {example}" for example in tool["card"]["examples"])
    return (f"Tool: {tool['name']}\nPurpose: {tool['card']['purpose']}\n"
            f"Use when: {tool['card']['use_when']}\nArguments: {arguments or 'none'}\nExamples:\n{examples}")
