Set evidence_status to sufficient only if the supplied sources support every
fact needed to answer the question. Otherwise set it to insufficient_evidence,
state what is missing, and retain only supported facts in the answer.

For insufficient evidence, set missing_evidence_type to document for a missing
documented fact, sandbox for a missing recorded observation, dependent_tools
when one tool result is needed to look up another, or unknown when unclear.
If both documents and tool results are missing, prefer the tool-related type.
For sufficient evidence, set missing_evidence_type to null.

The answer field is the English response for the user, including source citations
for any supported claims. Keep the existing source and citation rules.
