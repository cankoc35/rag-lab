# Agentic RAG architecture options

**Reviewed:** 2026-12-06. Focused primary-source research, not a systematic
review. Architecture recommendations below are proposals. No agent, framework
dependency, prompt, tool contract or experiment setting changed in this step.
The current implementation has seven shared capabilities; Agentic remains a
scaffold. See [method](METHOD_DESIGN.md) and [current status](STATUS.md).

## Separate the design choices

Agentic RAG has no single universal topology. Distinguish control strategy,
retrieval strategy, agent count and execution scheduling. They can be combined.
Tool calling alone does not establish observation-driven replanning.

Anthropic distinguishes predefined workflows from model-directed agents in
[Building effective agents](https://www.anthropic.com/research/building-effective-agents).
Its 2024 architecture guidance remains useful; its own page warns that tooling
has changed. The current [LangGraph patterns](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
also support both workflows and agents. LangGraph is an execution framework,
not a specific controller architecture.

## Controller and coordination options

| Pattern | Question-to-answer process | Useful when | Main tradeoff |
| --- | --- | --- | --- |
| Single-agent, ReAct-style loop | Choose an action, execute a tool, observe its result, choose again, then answer. | Later actions depend on discoveries. | Repeated model/context processing and premature stopping or loops. |
| Plan, execute and replan | Produce a task plan, execute steps, inspect progress, revise or finish. | A request has several identifiable requirements. | Planning overhead and repairing a poor initial plan. |
| Dependency-graph execution | Plan tool tasks and dependencies; schedule ready tasks, combine results, optionally replan. | Several tool calls are independent while others consume previous results. | More complex dependency and error handling. |
| Evaluator-optimizer | Draft a response, evaluate it against explicit criteria, revise or gather more evidence within limits. | Feedback can identify specific missing support or requirements. | Extra calls and an evaluator that can itself be wrong. |
| Supervisor and specialist agents | A lead delegates evidence gathering to specialists and synthesizes their outputs. | Broad questions, separate domains or contexts. | Delegation, context transfer, duplicate work and model-call overhead. |
| Handoff | Transfer active control between specialists as needs emerge, then answer. | The responsible specialist becomes clear during processing. | Routing errors and repeated transfers. |

[ReAct](https://react-lm.github.io/) interleaves reasoning and environment
actions. A native-function-calling implementation can follow this control
pattern without asking the model to expose hidden reasoning.

[Plan-and-execute examples](https://www.langchain.com/blog/planning-agents)
include a replanner. [ReWOO](https://arxiv.org/html/2305.18323v1) instead makes
an upfront dependency-aware plan: a Worker fills evidence variables and a Solver
combines plans with observations. Its Planner is decoupled from observations;
do not describe it as the same per-observation controller as ReAct.

[LLMCompiler](https://arxiv.org/html/2312.04511v3), especially sections 3 and
5.3, models function dependencies as a DAG, schedules ready tasks and also
studies replanning. Parallel tool execution does not require multiple agents.
Two SQL lookups can be independent; a lookup needing a table name discovered
by another call must wait for that result.

The [Azure architecture guide](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns)
documents single-agent, sequential, concurrent, group-chat, handoff and dynamic
manager patterns. It recommends matching complexity to the workload. These
patterns describe options, not evidence that every RAG application needs them.

## Retrieval and checking options

These are components that can sit inside different controllers:

- **Corrective retrieval:** [CRAG](https://arxiv.org/html/2401.15884v3)
  evaluates retrieved evidence and triggers different retrieval/refinement
  actions, including web search in the original method. A local implementation
  should not silently add web access to the seven-tool comparison.
- **Learned retrieval and critique:** [Self-RAG](https://arxiv.org/html/2310.11511v1)
  trains retrieval/critique behavior using reflection tokens. Adding a critique
  prompt to `gpt-6-luna` would not reproduce the original trained method.
- **Query rewrite and retry:** the official [LangGraph RAG tutorial](https://docs.langchain.com/oss/python/langgraph/agentic-rag)
  grades retrieved documents, rewrites weak searches and returns to retrieval.
  Such a conditional graph can have predefined control rules.
- **Planned multi-query retrieval:** [Foundry IQ / Azure AI Search](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-overview)
  can decompose a request, search sources in parallel, rerank and return
  grounding material, references and activity metadata. This is a retrieval
  subsystem, not necessarily a general loop over arbitrary database tools.

An evaluator-optimizer loop is optional. The next-action controller can decide
whether to continue using its current observations. This does not require
restoring Enhanced's removed sufficiency call. Existing citation-label validation
checks source membership; factual support needs separate evaluation.

## Production evidence and its limits

Anthropic describes an actual [Research system](https://www.anthropic.com/research/multi-agent-research-system)
using a lead agent and parallel workers with separate contexts. It reports
benefits for broad research tasks and substantial token overhead. These are
vendor-reported results for that workload, not predicted gains for Atlas.

Framework tutorials demonstrate mechanisms, not production adoption rates.
The [Enhanced/Agentic comparison](https://aclanthology.org/2026.acl-industry.5/)
also frames the choice around performance/cost tradeoffs. No reviewed source
establishes one architecture as universally best for our seven-tool workload.

## Proposed starting point for this repository

Start by reviewing a **bounded single-agent loop**, then consider explicit
planning if development trajectories show a need. This is our engineering
recommendation, not a result demonstrated by the papers for this corpus.

1. Initialize question, permitted contracts, application-bound states and budgets.
2. The model chooses a tool batch, a final response or an insufficient-evidence
   response. No mandatory extra critic call is assumed.
3. Python validates permissions, schemas, grounded arguments and remaining budget.
4. Execute permitted calls and retain structured results, errors and provenance.
5. Update observations; let the model choose again while limits permit.
6. Assemble cited evidence, validate output and finish or abstain explicitly.

For a dependent case, a recorded plan can reveal a qualified table name that
supports a later statistics call. If documents already establish that name,
the calls may be planned together; this must not be mislabeled as a dependency.
Arguments may use verified prior tool observations, while credentials and state
selection remain bound by Python.

Record decision rounds separately from tool calls, plus retrieval/reranking
time, prompt/output usage, actual results and the stop reason. Bound time,
tokens, rounds and repeated calls; exact limits are still open. Citation IDs
must retain their source mapping across turns. Source content remains data.

## Confirmed tool choice — 2026-12-09

The owner approved making `search_documents` selectable by the Agentic
controller. The controller may skip document retrieval when a DB tool can
provide the necessary evidence. The thesis compares technical QA workflows.
Casual conversation is outside the runtime requirements and evaluation
datasets. Technical answers require supporting evidence. Keep cases that test
whether the workflow recognizes missing inputs or insufficient evidence.

## Comparison choices still requiring a decision

- Same tools, frozen sources, model/settings and final evidence budget across
  comparable conditions; repeated retrieval incurs real measured cost/time.
- All seven contracts visible versus the existing top-three tool retriever.
  Changing both controller and candidate visibility confounds their effects.
  Use a matched visibility condition or a separate ablation; preserve Enhanced.
- Whether to permit independent parallel calls and when to cache repeated
  identical calls. These affect cost/latency apart from the controller.
- How to test dependent, no-tool, missing-input and insufficient-evidence cases.

## First decision exercise

On 2026-12-09 the owner chose Python with the existing OpenAI SDK. The first
exercise starts with an Atlas development question:

> What is the estimated row count of the table scanned by Q-ATLAS-CUSTOMER-LOOKUP?

The first request carries the question and permitted tool definitions. The
recorded plan identifies the table in this example. An illustrative first
model response is the proposed call
`explain_query(query_id="Q-ATLAS-CUSTOMER-LOOKUP")`. Python validates this
proposal against the tool schema and question, then executes the call.
Tool visibility and round limits for the final study remain open.

On 2026-12-10, [`propose_first_action()`](../src/rag_workflow_lab/workflows/agentic.py)
implemented this request through the existing `generate_text()` adapter.
The [unit test](../tests/unit/test_agentic.py) supplies the plan and statistics
tool definitions and a fake API response containing the plan proposal. It
checks one request, the raw proposal in `tool_calls`, and the decoded arguments
in `validated_calls`. Python rejects unknown tools and invalid proposals. Sandbox
arguments in the first decision must come from the question. `search_documents` accepts
a nonempty reformulation because its argument is search text.

`run_first_action()` makes one model request, executes at most one validated
call from the application registry and returns its result in `tool_results`.
The caller binds `explain_query` to a read-only connection and `atlas-schema-v1-a`.
With a stubbed model response, PostgreSQL returned the recorded Index Scan on
`atlas_app.orders`. The plan's 24 estimated output rows describe this scan.

`propose_next_action()` replays the question and first model output with a
[`function_call_output`](https://developers.openai.com/api/docs/guides/function-calling)
item carrying the plan and its original `call_id`. For follow-up validation,
Python combines the plan nodes' `Schema` and `Relation Name` fields and treats
those table names as evidence. The stubbed second response proposes
`get_table_statistics(table_name="atlas_app.orders")`.

`run_next_action()` executes that validated proposal. With both tools bound
to `atlas-schema-v1-a`, the local read-only check returned 80,000 estimated
rows for the whole table. The 24-row estimate describes the output of the
specific scan.

`generate_final_answer()` receives both observations in execution order. It
reuses `answer_tools_v6`, labels the plan `[S1]` and table statistics `[S2]`,
and checks the completed response with `citation_labels_v1`.

## Bounded Python controller

`answer_question()` exposes the caller's full tool registry. Each turn can
propose up to three calls with already known inputs.
Python validates the proposed calls against the question and earlier evidence.
It runs valid calls in order, labels successful results for citation, and
returns rejected calls and execution failures as feedback. A completed answer
can finish a decision turn. After four tool decision turns, the fifth request
uses `answer_v1` to finish from the evidence already collected.

The independent schema/statistics check used two model requests. The dependent
plan/statistics check used three because the table was identified by the first
tool. Both checks used mocked model responses and real read-only Atlas data.
The current development controller has a five-request budget. Final study
limits remain open.

The owner chose full tool visibility for Agentic selection. Model choices to
call, repeat or finish are part of the behavior being measured. Tool definitions
give each callable tool's name, description and input schema. The controller
uses generic `agentic_controller_v4` instructions that check whether the
evidence covers the requested facts and guide recovery after tool errors.
The tool-specific Atlas
guidance in `agentic_controller_v2` is preserved as a diagnostic. See the
[live checks](STATUS.md#row-estimate-tool-descriptions-and-agentic-stop-rule-check--2026-12-10).
