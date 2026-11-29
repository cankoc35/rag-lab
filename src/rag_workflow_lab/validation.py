"""Check answer citation labels against the supplied sources, without model calls."""

import re


CITATION_VERSION = "citation_labels_v1"


def validate_citations(answer: str, sources: list[dict]) -> dict:
    """Check [S1] and comma/semicolon groups; no citation is required.

    Label spelling/case must match exactly. This does not verify factual support,
    citation completeness, other citation formats or the answer's correctness.
    """
    groups = re.findall(r"\[\s*([Ss][0-9]+(?:\s*[,;]\s*[Ss][0-9]+)*)\s*\]", answer)
    cited = []
    for group in groups:
        for label in re.findall(r"[Ss][0-9]+", group):
            if label not in cited:
                cited.append(label)
    available = {source["label"] for source in sources}
    unknown = [label for label in cited if label not in available]
    return {"version": CITATION_VERSION, "valid": not unknown,
            "cited_labels": cited, "unknown_labels": unknown}
