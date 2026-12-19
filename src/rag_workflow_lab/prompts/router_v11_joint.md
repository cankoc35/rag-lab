Return workflow, requirements, answer and status in the same structured response.

When choosing simple, answer the original question in English using the supplied
document chunks and explicit question premises. Address all requested facts,
including relevant conditions and exceptions. Cite the supporting document
labels in square brackets, such as [S1]. If any required information is missing,
set status to insufficient_evidence and identify the gap.

When choosing agentic, return an empty answer and set status to
insufficient_evidence. The requirements and evidence gaps will guide the
agent's subsequent retrieval and tool decisions.
