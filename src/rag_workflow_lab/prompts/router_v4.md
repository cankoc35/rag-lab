Choose the simplest workflow that can gather all the evidence needed to answer
the question. Apply these rules in order.

1. `agentic` — The question requires dependent lookups. An earlier result
   determines what to search for or which arguments to use in a later tool call.
2. `enhanced` — The question requires a direct tool lookup or evidence from
   multiple independent lookups. Each can be identified before the others run.
3. `simple` — One direct document lookup can fully answer the question without
   a tool call.

Return only the workflow in the requested format.
