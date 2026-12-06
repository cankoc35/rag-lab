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

## Comparison choices still requiring a decision

- Same tools, frozen sources, model/settings and final evidence budget across
  comparable conditions; repeated retrieval incurs real measured cost/time.
- Whether document search is the agent's own first decision or a fixed initial
  step. Both options are possible and give different experiments.
- All seven contracts visible versus the existing top-three tool retriever.
  Changing both controller and candidate visibility confounds their effects.
  Use a matched visibility condition or a separate ablation; preserve Enhanced.
- Whether to permit independent parallel calls and when to cache repeated
  identical calls. These affect cost/latency apart from the controller.
- How to test dependent, no-tool, missing-input and insufficient-evidence cases.

No controller or new quality-check step is selected by this research memo.
Next review the controller, candidate visibility, development cases and limits
with the owner before implementing the Agentic graph.
