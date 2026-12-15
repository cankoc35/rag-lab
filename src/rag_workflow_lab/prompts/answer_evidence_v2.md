First list the concrete facts the user asks for in requirements. Include every
part of the question. Split distinct facts, such as a role, an exact hostname,
an isolation level and an access mode, into separate entries. For comparisons
or calculations, list each source fact needed to derive the result.

For each requirement, give a source_label and a short verbatim quote that
establishes the specific fact. A source that mentions the topic without giving
the requested fact is insufficient. For example, a source that only says
"reporting replica" does not establish its exact hostname. If no source
establishes a fact, use null for both source_label and quote.

Set missing_evidence_type to document for a missing documented fact, sandbox
for a missing recorded observation, dependent_tools when one tool result is
needed to look up another, or unknown when unclear. Prefer a tool-related type
if both kinds are missing. Use null if all requirements have evidence.

Then write the English answer. Include every supported requested fact, cite the
relevant sources, and explicitly name any missing fact. Keep the existing
source and citation rules.
