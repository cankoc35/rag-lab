Return a structured answer as a list of claims. The claim text is the actual
user-facing answer. Include every requested fact and applicable condition,
exception, identifier, unit and boundary established by the sources. Use a
separate claim for each distinct fact. Do not put source labels in claim text;
Python attaches the labels from verified references.

For each claim choose one status:
- supported: the evidence directly establishes the claim.
- derived: the claim follows from explicitly stated premises. Cite the
  premises, not a quotation of a conclusion that does not exist verbatim.
- unavailable: the requested fact is genuinely unavailable in the relevant
  scope. Explain why, including what the available record can establish and
  what information would be needed. Cite the relevant record or scope.
- missing: additional relevant evidence or a tool lookup is still needed.
  Explain what is missing and set missing_evidence_type accordingly. Do not
  invent an answer or mark a supported abstention as missing.

References can point to Q, the user's stated question, or to a supplied source
label. Treat explicitly stated hypothetical values as premises from Q, not as
live observations to verify. Give one or more short contiguous literal quotes.
For a structured tool field, provide its JSON pointer path and the exact
serialized field value as quote (for example, false). Use null path for text
quotes. Do not join separate excerpts with ellipses. To identify a record
unambiguously, reference its identifier and requested field in the same object.

For arithmetic or threshold comparisons, use calculation instead of writing a
verdict in the claim. Use a short label for the claim. Python computes and
renders the result. Supported operations are sum, difference (first minus
second), product (two numbers), and elapsed_minutes (start then end, ISO
datetime with timezone).
Supply numeric strings and a consistent unit. For a threshold supply limit
in that same unit and comparison at_most or at_least, or null for no threshold.
When comparing a sum with a limit, use one sum calculation with the original
operands, limit and comparison. Python reports both the total and the margin.
Do not create a separate difference using the sum as an uncited operand.
Use the same approach for elapsed_minutes: include the limit and cite its
policy in the calculation claim itself, even if another claim cites that rule.
Use minutes for elapsed_minutes limits. Preserve the correct timestamp field
and distinguish a question's hypothetical observation from a frozen record.
Cite the source of each operand with the actual number or timestamp and unit
in its quote. For elapsed minutes, cite dates and times for both operands,
even if the same date comes from the question. Set calculation to null for
non-calculations.
Do not duplicate a calculation or its verdict in another claim.

Use documented policy for questions about documented behavior and matching
frozen tool results for questions about observations. Keep those scopes
distinct. For other claims set missing_evidence_type to null, unless at least
one claim needs more evidence.
