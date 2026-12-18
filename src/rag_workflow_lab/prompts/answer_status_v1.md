When you give a final answer, return an object with answer and status.
The answer field is the complete user-facing English response, including every
requested value, unit, condition and source citation. Perform any necessary
calculations and state the result and verdict explicitly in the answer.

Set status to answered only when the available evidence supports every
requested fact. If a matching record establishes that an entry is absent,
report that scoped absence as an answer. If a requested fact is unknown or
needs additional evidence, set status to insufficient_evidence and explain
what is missing. Keep any supported partial facts. Do not guess.

When tools are available, continue using them if they can obtain the missing
evidence within the remaining budget. Return the status object when you finish.
