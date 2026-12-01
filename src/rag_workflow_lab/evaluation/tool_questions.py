"""Check tool-retrieval references against a catalog; expected tools stay evaluation data."""


DOCUMENT_TOOL = "search_documents"
MAX_CANDIDATES = 3
QUESTION_FIELDS = {"question_id", "question", "case_type", "required_tools", "optional_tools",
                   "missing_arguments", "rationale"}


def validate_tool_questions(dataset: dict, catalog: dict) -> None:
    """Check IDs, tool names, the three-candidate cap, case types and card-example copies."""
    if dataset["catalog"]["catalog_version"] != catalog["catalog_version"]:
        raise ValueError("Questions reference a different catalog version.")
    tools = {tool["name"]: tool for tool in catalog["tools"]}
    examples = {_normalize(example) for tool in tools.values() for example in tool["card"]["examples"]}
    ids = [question["question_id"] for question in dataset["questions"]]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Question IDs must be present and unique.")
    for question in dataset["questions"]:
        qid, required, optional = question["question_id"], question["required_tools"], question["optional_tools"]
        missing = question["missing_arguments"]
        if set(question) != QUESTION_FIELDS:
            raise ValueError(f"{qid}: unexpected or missing fields.")
        if not question["question"].strip() or not question["rationale"].strip():
            raise ValueError(f"{qid}: question and rationale must be nonempty.")
        if _normalize(question["question"]) in examples:
            raise ValueError(f"{qid}: question copies a tool-card example.")
        names = required + optional
        if len(set(names)) != len(names) or not set(names) <= set(tools):
            raise ValueError(f"{qid}: tools must be known and listed once.")
        if len(required) > MAX_CANDIDATES:
            raise ValueError(f"{qid}: more required tools than retrieved candidates.")
        db_tools = [name for name in required if name != DOCUMENT_TOOL]
        rules = {
            "document_only": required == [DOCUMENT_TOOL],
            "single_tool": len(db_tools) == 1 and DOCUMENT_TOOL not in required,
            "document_plus_tool": len(db_tools) == 1 and DOCUMENT_TOOL in required,
            "multi_tool": len(db_tools) >= 2,
            "missing_input": bool(db_tools),
            "out_of_scope": not names,
        }
        if not rules.get(question["case_type"]):
            raise ValueError(f"{qid}: required tools do not match the case type.")
        arguments = {argument for name in required for argument in tools[name]["input_schema"]["properties"]}
        if (question["case_type"] == "missing_input") != bool(missing) or not set(missing) <= arguments:
            raise ValueError(f"{qid}: only missing_input cases name missing arguments of required tools.")


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())
