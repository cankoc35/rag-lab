# Method-level design — first draft

**Status:** Working draft, updated 2026-12-06. The owner approved the initial
Simple/Enhanced design below, PostgreSQL docs/synthetic-runbook pilot and
prior-knowledge controls. Agentic details, the router and final thesis protocol
remain open. The supervisor liked the
Agentic RAG direction and requested a method-level design; this diagram has
not been reviewed by the supervisor. See [project context](PROJECT_CONTEXT.md)
for confirmed decisions and [status](STATUS.md) for completed work.

**Language decision (owner, 2026-11-05):** All RAG corpus documents,
questions/datasets, prompts, answers, model-visible tool descriptions and
evaluation text will be in English. Multilingual/cross-lingual support is
not a requirement; the remaining model and experiment choices stay open.

## Working research question

For which question types does dynamic Agentic RAG control justify its extra
cost and latency, and can a router choose among simple, enhanced, and agentic
workflows while maintaining acceptable answer quality?

The wording, quality margin, dataset, and primary comparison remain TBD.

## Proposed system method

```mermaid
flowchart LR
    Q["User question"] --> R["Router: choose workflow"]
    R -->|simple| S["Simple RAG: dense retrieval, answer"]
    R -->|enhanced| E["Enhanced RAG: hybrid + reranking, fixed tool steps"]
    R -->|agentic| A["Agentic RAG: choose tools and iterate"]

    D["Versioned PostgreSQL docs + synthetic runbooks"] --> RET["Shared retrieval components"]
    RET --> S
    RET --> E
    RET --> A

    L["Frozen sandbox DB state"] --> T["Shared validated tool interface"]
    T --> E
    T --> A

    S --> O["Answer + cited evidence + usage"]
    E --> O
    A --> O
```

| Workflow | Initial behavior | Decision status |
| --- | --- | --- |
| Simple | One dense retrieval pass, then answer or abstain. No hybrid search, reranking or sandbox tools in the initial baseline. | Implemented; live P01–P06 completed on 2026-11-17. Editorial review found four answers meeting recorded requirements and P03/P05 partial; broader controls remain. |
| Enhanced | Hybrid/reranked documents, a 0.95 document gate, hybrid tool retrieval (up to three candidates), one selection/argument pass, validated execution and direct generation. | Seven capabilities integrated; model-stub/real-SQL and selected live checks pass. Broader evaluation remains. Three extra proposals are optional. |
| Agentic | Shared relevant tool access; the model chooses actions from observations within limits. | General direction retained; detailed design deferred until that stage. |
| Router | Chooses a workflow using permitted input signals. | Proposed; designed after fixed workflows and Agentic. |

## Approved initial Simple and Enhanced design

**Owner decision, 2026-11-13:** These are the project's initial operational
definitions, not universal meanings of the labels or a frozen thesis protocol.
Further additions can be considered explicitly later.

- **Simple document path:** question → Nomic dense retrieval using cosine
  distance → context → one final-answer LLM call.
- **Enhanced document path:** question → dense retrieval and PostgreSQL
  full-text search → merge ranks with Reciprocal Rank Fusion (RRF),
  deduplicating by chunk ID → rerank candidates → context → one final-answer
  LLM call. The sequence is predefined rather than selected by an LLM.
- **Shared controls:** same corpus/snapshots, chunks, dense embedding
  model/revision/settings, selected generator/settings, answer prompt and
  maximum context token budget. Both return source citations and may report
  insufficient evidence. Retrieved passages can differ; the shared budget
  does not imply identical actual context lengths.
- **Initial Enhanced tools (updated by the 2026-11-29 decision below):** relevant sandbox operations are planned in addition to
  document retrieval. Python workflow code determines their conditions and
  order. Native LLM function calling is not required for this initial design;
  there is no model-directed tool loop. Tool contracts, arguments and branch
  conditions still need definition and must use permitted runtime inputs,
  never evaluation gold labels. Existing synthetic-runbook/DB-state plans remain.
- **Agentic later:** retain comparable relevant tool interfaces for the future
  fixed-versus-dynamic comparison, but defer graph, planning and loop details.
  No tool/workflow is implemented by recording this design.

**Owner direction, 2026-11-29:** at least six shared tools, with a ten-tool
catalog considered. The [catalog proposal](TOOL_CATALOG.md) stages six initial
capabilities and four diagnostic extensions. Tool count alone does not define
agentic behavior or prove an efficiency/quality difference: distinguish exposed
tools, actual calls and sequential decision rounds. Use the same capabilities
and frozen state for both workflows, with concrete multi-tool/conditional tasks.
Exact interfaces, final count and budgets remain open.

**Owner follow-up, 2026-11-29:** use separate hybrid tool retrieval with **at
most three distinct enabled candidates**, alongside five document chunks, then
one Luna selection/argument-generation pass. Luna may select no tools. Python
validates and invokes registered calls. Evaluate tool retrieval separately.
The planned catalog is capped at ten tools; its exact initial count remains open.
This extends the earlier rules-only selection direction while keeping a bounded
Enhanced workflow with no observation-driven replanning. Tool storage and
[hybrid discovery](TOOL_RETRIEVAL.md) are now implemented and development-tested;
the selector/execution integration is now implemented as described below.
Parallel independent calls remain a proposal; dependent planning is not implemented.

**Router V11 candidate, 2026-12-19:** Retrieve ten hybrid RRF candidates and rerank
them with `Qwen/Qwen3-Reranker-0.6B`. A routing request identifies requirements
from the question and reports whether the five highest-scoring full chunks support
each with a source-label mapping, evidence type and a finding or gap.
There is no reranker score threshold. An unsupported requirement leads to Agentic, which receives the
retrieved chunks as initial evidence. Both routes receive the question-derived
requirements and use `answer_status_v2` to check completeness and consistency
in the existing answer request. Additional tool decisions remain with Agentic.
The joint-answer V11 candidate uses the same routing assessment and returns
the final Simple answer and evidence status in the routing response. Simple
validates the candidate and repairs only invalid outputs. Agentic receives
the initial evidence when selected or when Simple reports insufficient
evidence. A separate two-call V11 policy remains available for comparison.

**Router V10 candidate, 2026-12-18:** Use the V9 initial routes and retained
fallback evidence. The answer model reports `answered` or
`insufficient_evidence`. Python checks the output contract and source labels;
a technical failure permits one repair request. A valid insufficient Simple
answer triggers Agentic directly. The model judges evidence sufficiency.

**Tool argument repair, 2026-12-18:** Enhanced's one-pass selector permits up
to three independent calls, including the same function for different known
arguments. Agentic can use ISO dates from a successful recorded plan's
parameters for a later backup lookup. The observation-driven tool loop still
belongs to Agentic. [Verification](STATUS.md#standalone-tool-validation-repairs--2026-12-18).

**Current runtime, 2026-12-03:** the owner removed the separate sufficiency
call. Enhanced runs the 0.95 document gate and sends assembled sources directly
to the answer model in `enhanced_tools_v2`. An empty source list returns a fixed
abstention. Final citation-label validation remains. The saved-ranking checker
conditions below are available for comparison.

**Recorded plans, 2026-12-05:** Enhanced v5 adds `explain_query` with authored
synthetic EXPLAIN JSON, fixed parameters and a bound state. Catalog v1.3.0
enables five capabilities. The same one-pass selector and execution budget
apply. Live development checks verified index listing plus plan inspection
and interpretation of cost units. See the [contract and limits](EXPLAIN_QUERY_TOOL.md).

**Backup records, 2026-12-05:** Enhanced v6 adds `get_backup_run` with an
application-bound state and exact job/date lookup. Catalog v1.4.0 enables six
capabilities. Job outcome, completion target, integrity checks and restore
evidence retain their separate meanings. See the [contract and limits](BACKUP_RUN_TOOL.md).

**Source context, 2026-12-06:** backup-enabled Enhanced v7 attaches versioned,
verified source identity facts to accepted document chunks. The supporting
quote remains available to the selector and answer model. The original
document ranking and five-chunk selection are retained. See [verification](SOURCE_CONTEXT.md).

**Enhanced selection recovery, 2026-12-11:** the selector uses the retrieved
candidates and need not copy argument values verbatim. Python enforces the
candidate set and argument contracts. Accepted chunks and successful tool
results enter answer generation even when part of the tool path fails.

**Table statistics, 2026-12-06:** the [contract and separate dev
cases](TABLE_STATISTICS_TOOL.md) distinguish whole-table estimates, filtered
plan estimates, reference allocations and recorded total bytes. Three synthetic
states/six records are deployed. Enhanced v8 uses catalog v1.5.0 and
`answer_tools_v6`. The current scope may stop at seven shared capabilities;
the other three proposals are optional. Future Agentic comparisons should use
the same capabilities, permissions and frozen states.

**Earlier implementation, 2026-12-02:** `enhanced_tools_v1` runs
document search once and excludes `search_documents` from additional-tool SQL
rankings before limits. Maximum Qwen score >= 0.95 retains all up-to-five document
chunks; a rejection supplies zero documents but never blocks tools. One Luna
selection pass may choose up to three distinct enabled calls; Python validates
the complete batch and executes in selection order, once per tool. Currently
only `get_replica_lag` is available additionally. Joint sufficiency runs after
actual tool results and permits tool-only answers. No observation-driven loop,
concurrency or dependent-call planning is implemented. The historical document-only
controls/reports remain separate. See [implementation and verification](ENHANCED_TOOLS.md).

**Implemented boundary, 2026-11-29:** Enhanced calls `search_documents_v1`
once through fixed Python control. The tool exposes only `query`; the application
binds the index/models/resources. Its existing top-five retrieval is unchanged,
and evidence/answer validation remain separate stages. A tool trace span owns
the retrieval/reranking children. Agentic registration/model selection and
sandbox tools remain pending; this adapter adds no model decision or quality claim.

The subsequent [replica-lag contract](REPLICA_LAG_TOOL.md) prepares five frozen
observation states and separate dev cases. The tool returns measurement evidence;
policy interpretation stays in the workflow. Its callable, raw SQL, importer and
optional tracing are implemented/tested. Migration/import are deployed and all
five permanent-table tool checks match references. Mixed-evidence integration
now passes model-stub/real-SQL tests and one live Luna check with independent
DB read-back. Broader evaluation remains pending.

During development, measure dense-only, hybrid-only and hybrid-plus-reranking
conditions in sequence to distinguish component contributions. These are
development ablations, not additional primary RAG workflows. On 2026-12-17,
the owner selected `Qwen/Qwen3-Reranker-0.6B` for Enhanced after end-to-end
comparisons, retaining `Qwen/Qwen3-Reranker-4B` for Agentic document search.
The [development results](QWEN_RERANKER_COMPARISON.md) include both model sizes
for publication and presentation. The pinned profiles and batch-one default
remain. Candidate counts, fusion
parameters, final context limits and final generator
settings remain open. Luna is the initial client; choose/version final settings
on development data before final testing.

The evidence-aware Router v7 candidate adds a dense top-five search before
the workflow decision. The routing prompt receives the question and five
bounded chunk previews (700 characters per chunk). It selects the workflow
using both required evidence and evidence available from the initial search.
If it selects Simple, the complete pre-retrieved chunks are used for answer
generation. Compare v7 with the question-only v6 policy using identical
reranker profiles and fallback rules, and include routing retrieval and
preview-token usage in latency and estimated cost.

V8 uses the same evidence previews and fallback as v7, with only Simple
and Agentic as admissible choices. This tests whether avoiding Enhanced
routes reduces cost and latency while retaining answer quality.

V9 keeps the v8 routing choice and replaces the evidence/answer policy.
Verified claims cite document, tool or question evidence and can derive
conclusions from multiple premises. Python computes grounded calculations
and renders the resulting claims. A bounded review checks the candidate
answer against the available evidence. If additional evidence is needed,
Agentic receives the earlier documents, tool results and candidate rather
than starting from an empty evidence set. Compare this development candidate
on the diagnosed failures, accounting for the additional review request.

### Evidence-policy development comparison — 2026-11-26

The owner approved separate unfiltered, maximum-score 0.95 gate and
whole-context sufficiency conditions after Qwen4B's initial top-five selection.
The first two make no extra model call; the sufficiency condition uses one Luna
check with `sufficiency_v1`, exact source quotes and missing-information fields.
Only `sufficient` permits final generation; `partial`/`insufficient` block it.
Invalid output or a provider failure is an operational error, not a successful
abstention. Python verifies source labels and literal quotes, not entailment.

Hold questions, source state and selected passages constant; keep the threshold
and checker separate in this original comparison and do not expand context to
ten. These are development ablations, not new router targets. Checker overhead must be
reported separately from the final answer call. Whether to share this policy
across final study arms remains open. The context hook and saved-ranking runner
are implemented. A [three-question live sample](EVIDENCE_CHECK_SAMPLE.md) is
reviewed, with whitespace-tolerant quote validation replayed offline. A subsequent
selected-negative sample blocks all eight unanswerable score-gate passes with
valid live outputs. A twelve-positive sufficient-context sample returns twelve
sufficient model decisions but ten runtime passes/two quote-format errors.
The subsequent `source_span_v2` repair revalidates all 23 saved responses offline:
those two errors resolve and all nine negatives remain blocked. The original
live outcomes remain preserved. Enhanced accepted-context answer generation is
now implemented and offline-tested; broader checker/answer quality remains unmeasured.
See [evaluation](EVALUATION_PLAN.md#evidence-policy-development-comparison--2026-11-26).

**Owner follow-up, 2026-11-26:** Keep 0.95 for an additional combined question
gate → Luna condition, accepting rejection below the cutoff (including 0.94).
Gate failure skips the checker; a pass retains all five chunks and still needs
a sufficient assessment with valid quotes. `threshold_sufficiency` is now
implemented and offline-tested, preserving the original independent conditions
and reports. This is a development choice. Enhanced's answer function now reuses
Simple's `answer_v1`, context builder and generation client/settings. Rejection
returns a fixed abstention; invalid checker output is an operational error.
Optional DB tracing now separates retrieval, reranking, evidence decisions and
checker/answer calls; offline and temporary-table DB tests pass. A live runner
now completes P07/P30/P19 with two checker calls and one final answer, verified
against DB records. This is a selected execution diagnostic; broader answer
evaluation, semantic grounding and remaining tool capabilities remain pending. Simple and
Enhanced now share `citation_labels_v1`: completed answers are checked for
unknown source labels, with raw responses preserved and a separate validation
span. This verifies membership only; it requires no citations and establishes
no semantic support or correctness. Prompts/models/retrieval are unchanged.

Technical basis: pgvector documents combining dense retrieval with PostgreSQL
full-text search and [rank fusion](https://github.com/pgvector/pgvector#hybrid-search).
Sentence Transformers describes the subsequent
[retrieve-and-rerank stage](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html).
These capabilities support implementation; they establish no quality result
for this corpus and no novelty claim.

## Proposed experiment method

1. Prepare the approved PostgreSQL docs/synthetic-runbook pilot and at least
   one meaningful non-retrieval DB tool. Exact version, coverage, and tool
   contracts remain open. Freeze document and DB-state versions for each
   test question so all workflows face the same facts.
2. Build manually verified questions with answer and required evidence. Cover
   direct document lookup, multi-document reasoning, live-tool lookup,
   document-plus-tool reasoning, and unanswerable cases. Keep development and
   frozen final-test questions separate. The [pilot scope](PILOT_SCOPE.md)
   contains 20 development records: P01–P06 now have a
   [source-verified subset](../data/evaluation/dev/README.md). P07–P09/P19 now
   have a separate verified Atlas subset, including an unanswerable case;
   P10–P18/P20 remain drafts. This does not finalize the protocol or held-out set.
3. Use shared ingestion, retriever, tool implementation, and primary generator
   settings where comparable. Record workflow-specific differences explicitly.
4. For offline comparison, run **all three workflows on every test question**.
   Separately record the router's choice based on permitted input signals.
   Report always-simple, always-enhanced, always-agentic, and routed outcomes.
   The router must not see held-out expected answers or the other workflows'
   outputs when making its choice.
5. Score answer quality against a verified answer or rubric, evidence use,
   appropriate tool use, latency, token usage, monetary cost, and failures.
   Include router overhead. Report results overall and by question type.
6. Include the owner-approved LLM-only control, source-specific scenarios,
   changed-evidence pairs, and insufficient-evidence checks described in the
   evaluation plan. These controls do not add a fourth router target. Keep
   LLM-only-correct questions; report tool-access limitations separately.

The first six-question Simple/LLM-only development comparison is recorded in
[LLM_ONLY_COMPARISON](LLM_ONLY_COMPARISON.md). Its descriptive findings do not
settle the final judging protocol or establish retrieval's causal contribution.

```mermaid
flowchart LR
    V["Versioned questions + source state"] --> X["Offline experiment runner"]
    X --> S["Simple run"]
    X --> E["Enhanced run"]
    X --> A["Agentic run"]
    V --> R["Router decision, no answer labels"]
    V --> C["LLM-only control, no sources/tools"]
    S --> RAW["Immutable per-run outputs"]
    E --> RAW
    A --> RAW
    C --> RAW
    R --> RAW
    RAW --> SCORE["Predefined scoring"]
    SCORE --> CMP["Paired comparison by question type"]
    CMP --> REPORT["Quality / cost / latency + uncertainty"]
```

This is an **offline study design**, so running all three arms is part of the
experiment, outside live user traffic; it may call hosted APIs. A deployed
router would execute only the selected arm. The
routed-policy calculation must include its real decision overhead.

## Evaluation rules to specify before the frozen test

See the [evaluation protocol draft](EVALUATION_PLAN.md) for candidate metric
definitions and per-run fields.

- Primary answer-quality measure, judging protocol, and acceptable difference
  from the always-agentic policy.
- Exact cost accounting: LLM input/output, router, paid tool calls, and any
  other billed components; local compute should be reported separately if used.
- Latency measurement boundaries and handling of retries, timeouts, and failed
  calls.
- Per-question/run IDs, corpus and live-state versions, model IDs/settings,
  prompts, tool configuration, timestamp, and raw outputs needed to reproduce
  each aggregate table.
- Paired comparisons and uncertainty estimates suitable for the final sample
  size. Negative and mixed outcomes are valid results.

## Open decisions

The initial pilot embedding choice is now [pinned local Nomic](EMBEDDING_SETUP.md)
with a document/query smoke check. This does not finalize the study's generator,
judges or model-quality comparisons.

PostgreSQL documentation version/coverage, sandbox fixtures and tool contracts,
Enhanced tool conditions/budgets and reranker integration, detailed Agentic design,
router implementation, generator/judge models, final question counts,
quality margin, metric definitions, and the supervisor's preferred diagram
format. The 20-question pilot draft does not fix the final sample size.
