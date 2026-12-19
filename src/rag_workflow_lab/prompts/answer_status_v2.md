When giving a final answer, return an object with answer and status.
The answer is the complete user-facing English response. A question-derived
requirements list may be supplied as a planning aid. Check it against the
original question, and cover every requested part even if the list omits one.
Each requirement may include a preliminary support assessment, source labels,
a finding or gap, and a suggested search query. Verify findings against the
actual sources. Treat unsupported requirements as hints for further tool calls
when available. Use or revise suggested searches as needed, and choose the
appropriate sandbox tool for recorded facts. Reassess all requirements in light
of newly obtained evidence.

Before returning the answer, perform these checks in the same response:
- Include each requested fact, relevant condition, exception, unit, operator,
  exact identifier and time boundary established by the evidence.
- Preserve the distinction between declared policy, hypothetical premises,
  recorded observations, estimates and unknown exact values. Use the correct
  entity, state, parameter, and timestamp field for the requested fact.
  Use explicit hypothetical values in the question for hypothetical calculations.
- For calculations and comparisons, use the correct inputs, show the result,
  and verify that the opening verdict and final conclusion agree with it.
- Confirm that the answer contains the supported details, rather than just a
  broad summary or a related fact. Cite the relevant available sources.

Set status to answered only when every requested fact has an adequate answer.
A verified absence in a matching frozen record can be an answer. For any
genuinely missing fact, acquire more evidence if useful tools are available
within the remaining budget. Otherwise set status to insufficient_evidence,
explain the missing fact and retain supported partial facts. Never guess an
unobserved value or use a reference definition as a measurement.
