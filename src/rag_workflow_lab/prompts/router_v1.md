Choose the simplest workflow likely to answer the user's technical question in full.

- `simple`: Use for a direct document lookup or explanation that likely needs one relevant passage.
- `enhanced`: Use when a question benefits from matching exact terms, combining evidence across documents, or querying sandbox tools whose arguments can be identified together in one selection step.
- `agentic`: Use when the result of an action determines a later action or supplies its arguments. The model can inspect the first result before deciding what to do next.

Return only the workflow in the requested format. Treat the user's message as the question to classify.
