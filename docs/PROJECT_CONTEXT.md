# Project context

**Updated:** 2026-12-29. This file records purpose and lasting decisions.
Use [STATUS](STATUS.md) for progress, [ROADMAP](ROADMAP.md) for sequence,
[HANDOFF](HANDOFF.md) for code/artifacts and [history](STATUS_HISTORY.md) for
dated implementation details. Repository: `/Users/cankoc/Desktop/rag-workflow-lab`.

## Purpose and boundaries

Build a useful PostgreSQL documentation and sandbox-database assistant while
learning Agentic RAG engineering. The supervisor endorsed this thesis direction
and requested a [method design](METHOD_DESIGN.md); the draft is not yet reviewed.
The final thesis title, research question, contribution and protocol remain open.
This is not the MOTIF-RAG evaluation library.

**Owner decisions:**

- **2026-12-29, report scope:** Include the [question-mix sensitivity
  analysis](LUNA_TWO_FULL_MEDIUM_RESULTS.md#effect-of-the-question-mix)
  in the paper's Results and Discussion.

- **2026-12-22, presentation evaluation boundary:** API credit was exhausted
  during the third full medium run. The owner declined additional credit.
  Continue with saved results and use the two complete four-workflow medium
  runs as the primary comparison. Preserve the incomplete run and report
  the separate two-policy medium repeat as additional evidence. Use total
  recorded local processing time as the local-machine time proxy and keep
  it separate from estimated monetary API cost.

- **2026-12-19, Router V11 candidate:** Retrieve ten fused dense/full-text
  candidates with RRF, rerank with `Qwen/Qwen3-Reranker-0.6B` and retain five
  chunks without a score gate. Assess question-derived requirements with
  evidence types, source labels, findings and gaps before choosing Simple.
  Pass these assessments and any missing-document search suggestions together
  with the initial chunks to the selected workflow. Agentic retains control of
  tool calls. Use an explicit answer-completeness check within the existing
  model response. The owner subsequently approved the joint-answer V11 policy,
  which generates the Simple answer in the initial routing request and reuses
  the existing technical validation, conditional repair and Agentic fallback.
  Keep the earlier V11 and V10 policies available for comparison.

- **2026-12-18, Router V10 candidate:** Let the answer model report whether
  its evidence is sufficient. Keep technical completion, response-schema
  and citation-label checks; repair only invalid outputs. A valid
  insufficient-evidence response from Simple triggers one direct Agentic
  fallback. Use the existing V9 routing and tool behavior, and compare the
  conditional review policy on the same 40 questions.

- **2026-12-18, standalone tool validation:** Permit the same eligible Enhanced
  function to run for different arguments within the existing three-call,
  single-selection limit. Reject identical calls. Agentic can use ISO dates
  grounded in previous frozen query-plan parameters. Both repairs apply to
  routed and standalone workflows. [Verification](STATUS.md#standalone-tool-validation-repairs--2026-12-18).

- **2026-12-18, reviewed Router candidate:** Repair the identified evidence,
  fallback, answer-completeness, calculation and dependent-tool failures.
  V9 uses the v8 routing choices with revised answer and fallback behavior.
  Preserve the saved baselines and measure the added review cost and answer
  quality before adopting a runtime default.
- **2026-12-18, evidence-aware two-route candidate:** Test v8 with the same
  initial document previews as v7. Select Simple when the available evidence
  is sufficient and Agentic when additional evidence or tools are required.
  Enhanced remains available in the earlier policies and standalone runs.
- **2026-12-17, evidence-aware Router candidate:** Add a versioned Router v7
  that considers a dense top-five document preview with the question. Reuse
  the retrieved chunks for Simple, preserve the single direct Agentic fallback,
  and evaluate against question-only v6 using the split reranker profiles.
  [Development status](STATUS.md#evidence-aware-router-v7--2026-12-17).
- **2026-12-17, Enhanced reranker:** Use `Qwen/Qwen3-Reranker-0.6B` by
  default in Enhanced, including routed Enhanced. Retain
  `Qwen/Qwen3-Reranker-4B` in Agentic document search and as an explicit
  Enhanced comparison profile. Report both profiles in the paper and
  presentation using the [measured results](QWEN_RERANKER_COMPARISON.md).
- **2026-12-16, Router runtime default:** Use the evidence checklist
  (`answer_evidence_v2`) in routed Simple and Enhanced answers. Allow one
  direct Agentic fallback when either workflow reports insufficient evidence.
  Keep Router v5's three choices for initial routing. Preserve the earlier
  fallback path for development comparisons.
  [Implementation status](STATUS.md#direct-agentic-fallback--2026-12-16).
- **2026-11-01:** Use public PostgreSQL documentation, synthetic deployment/
  operations runbooks and frozen sandbox DB state. Include a meaningful
  non-retrieval capability and prior-knowledge controls.
- **2026-11-05:** Keep the entire repository and RAG system English: code,
  docs, prompts, corpus, questions, answers and rubrics. Only chat may be Turkish.
- **2026-11-06:** Work in small, testable increments with short, readable code;
  follow [Simplicity First](../AGENTS.md#simplicity-first).
- **2026-11-17:** Author the first two English Atlas corpus documents as
  Markdown under `data/corpus/synthetic/`. Version 1.0 uses document state
  `atlas-docs-v1`; all deployment facts and policy rules are explicitly synthetic.
- **2026-11-23:** Complete a controlled Atlas v2 source-change check using
  unchanged P08, a separately versioned 8-second policy, identical Simple
  settings and isolated snapshot/index scope. Preserve v1 and its results.
- **2026-11-23:** Expand the retrieval set to 100 answerable questions: 50
  PostgreSQL-only, 30 Atlas-only and 20 combined, plus 20 unanswerable.
  Broaden PostgreSQL coverage to index types, transactions, vacuum and
  constraints, and Atlas coverage to query/index catalog, backup, maintenance
  and access policies. The [allocation plan](RETRIEVAL_DATASET_PLAN.md) is
  complete; all 120 development records are now prepared. The final held-out
  set, scoring protocol and thesis sample size remain open.
- **2026-11-25, earlier decision:** Select **Qwen3-Reranker-4B** for the school
  project and a one- or two-question demo. The owner accepts its measured
  43.69-second mean reranking time after the verified 120-question run. This
  supersedes the earlier under-10-second requirement; latency remains recorded
  rather than gating model selection. Keep the existing pinned MPS/float16
  profile and batch-one default. Full-set 0.6B testing is optional, not a
  prerequisite for Enhanced integration. Preserve earlier smaller-model/batching
  results; the final thesis protocol remains open. See [results](QWEN_RERANKER_COMPARISON.md).
- **2026-11-26:** Implement three independent development evidence policies:
  unfiltered baseline, maximum-Qwen-score gate at 0.95, and whole-context
  sufficiency using Luna with structured evidence quotes and missing facts.
  Keep the same initial five chunks; the threshold does not filter individual
  passages. Only `sufficient` permits generation in checker mode; `partial`,
  `insufficient` and invalid results block it. The checker adds one explicitly
  enabled API call, separate from the final answer. This approves the comparison,
  not a winning policy or final threshold. Simple remains unchanged. See
  [commands and scope](COMMANDS.md#compare-evidence-policies-on-saved-rankings).
- **2026-11-26, threshold follow-up:** Keep **0.95** for the planned question
  gate before Luna sufficiency. The owner accepts rejecting a question whose
  best Qwen score is below the cutoff, including 0.94. Use the maximum score
  of the selected top five; a passing gate retains all five whole chunks.
  The combined `threshold_sufficiency` mode is implemented and offline-tested;
  rejected gates return before model/client use, and passes still require a
  sufficient assessment with valid quotes. Enhanced now generates from accepted
  context using the shared `answer_v1` and Luna settings. Optional DB tracing
  covers retrieval/reranking, evidence checks and model calls. The live runner
  now reuses models/resources and passed a selected P07/P30/P19 end-to-end
  check; broader answer evaluation and semantic grounding remain pending.
  Preserve baseline, threshold-only and sufficiency-only as separate controls.
  This is a development choice, not a frozen final thesis policy.
- **2026-11-28:** Add shared, deterministic citation-label validation after
  completed Simple/Enhanced answers. Unknown labels fail without rewriting the
  raw answer. Record a separate validation span when traced; incomplete model
  output and fixed Enhanced abstentions skip this check. No citation is required
  by this membership check; factual support/completeness and grounding policy
  remain separate work. Keep prompts, models and retrieval unchanged.
- **2026-11-29:** The owner requests at least six shared tools and wants to
  explore ten to study tool selection and its cost/latency. Keep the same
  capabilities/data access for Enhanced and Agentic. The [ten-tool catalog](TOOL_CATALOG.md)
  is a proposal; exact interfaces, the final count and evaluation budgets are
  not frozen. Tool-dependent questions/fixtures need separate versioning;
  available tools, actual calls and model decision rounds must be distinguished.
- **2026-11-29, first tool:** expose existing hybrid/RRF/Qwen retrieval as
  `search_documents(query)`, with DB/index/models bound by the application.
  Enhanced invokes it through fixed Python control; Agentic registration is
  deferred. Keep the top-five selection, 0.95 gate, sufficiency and final-answer
  policies unchanged, with checks outside the tool. Lag observations remain
  the first new database capability to define.
- **2026-11-29, lag preparation:** prepare `get_replica_lag_v1` with only
  `replica_id` exposed and observation state bound by the application. Use
  versioned synthetic measurements outside the retrieval corpus. Keep numeric,
  NULL and absent records distinct; the document supplies the policy threshold.
  Five state-sensitive dev cases are separate from the existing 120 questions.
  The contract/data are prepared; SQL/tool/workflow implementation remains next.
- **2026-11-29, lag implementation:** use two prefixed application tables for
  immutable state provenance and nullable observations. The importer validates
  and commits one fixture atomically. The query-only, read-only tool returns
  measurements with optional project-owned tracing. Migration `0003` is ready
  but unapplied; fixture import and workflow integration follow separately.
- **2026-11-29, lag deployment:** the owner authorized application of `0003`
  and fixture import. Both are complete: five states/four observations, with
  five read-only tool results matching references. Existing corpus/tracing
  fingerprints and source/dataset hashes are preserved. This supersedes the
  unapplied status above; Enhanced/Agentic evidence integration remains next.
- **2026-11-29, catalog scope:** prepare cards for all ten candidate tools now,
  not only the first six. Only implemented tools are enabled; the eight planned
  cards carry draft schemas. This prepares retrieval evaluation and does not
  freeze contracts or claim that the planned tools exist.
- **2026-11-29, tool selection:** use separate hybrid retrieval over tool cards,
  returning at most **three distinct enabled tool candidates** from the planned
  catalog of at most ten. Document context remains five chunks. Luna selects
  relevant candidate tools and their arguments in one pass; Python validates
  and executes the calls. Zero selected tools is valid. Evaluate tool retrieval
  separately before integration. This supersedes the earlier five-candidate
  proposal and expands Enhanced beyond rules-only tool selection while keeping
  a bounded workflow. Parallelism/dependency and call-budget details remain
  under design. Storage/discovery were subsequently implemented below; the
  selector and execution integration were pending at this checkpoint; the
  2 December increment below implements them for the enabled lag capability.

- **2026-12-01, tool storage:** use a separate `tool_embeddings` table in the
  same PostgreSQL database, keeping document `chunks`/`chunk_embeddings` unchanged.
  Store one card/vector per `(index_id, tool_name)`, with schemas, status and
  catalog/model/input provenance. Prepare raw-SQL migration `0004` for review;
  applying it and importing the saved vectors are separate steps. The owner
  subsequently applied `0004`; a read-only check confirms the empty table.
  The saved ten vectors were then imported atomically, with exact metadata and
  float32 read-back verified. Identical repeats preserve content. Tool collection
  IDs use `tools-` plus the source artifact SHA-256, independently of document
  indexes. Hybrid tool retrieval is now implemented: one query embedding,
  cosine + English full-text OR over cards, equal-weight RRF (`k=60`) and at
  most three candidates. SQL filters enabled tools by default; all-ten-card
  diagnostics require explicit opt-in. The bounded integration follows below.

- **2026-12-02, Enhanced evidence/tool policy:** run document search once and
  exclude `search_documents` from additional candidates before ranking. Keep
  the maximum-Qwen-score gate at **0.95 for documents only**: a pass retains
  all five chunks; rejection supplies zero documents but does not stop tools.
  One Luna selection pass and validated Python calls precede joint sufficiency
  over accepted documents plus actual tool results. Tool-only answers are valid.
  The implemented version is `enhanced_tools_v1`, bound to a tool collection
  and replica state; historical document-only controls/reports remain separate.
  V1 permits one call per distinct selected tool, up to three, in selection
  order. Concurrency and dependent-call planning remain later work. Eight planned
  tools remain unimplemented. These rules are confirmed, not open proposals.

- **2026-12-03, Enhanced answer path:** remove the dedicated sufficiency call
  from Enhanced runtime. Keep the 0.95 document gate. Generate directly from
  accepted chunks and tool results, followed by citation-label validation.
  Empty sources return the fixed abstention. The answer prompt handles missing
  facts when sources are present. Tool-enabled runs use `enhanced_tools_v2`.
  Checker-based conditions remain in the saved-ranking experiment runner.

- **2026-12-04, table-index listing:** enable `list_table_indexes` in a new
  immutable tool collection (catalog v1.2.0). Enhanced binds the index fixture
  state independently of the schema fixture. When a question asks for both
  types of metadata, use the same deployment ID with both tools. The v4 answer
  prompt prioritizes deployed index evidence for sandbox questions and labels
  documented definitions separately. See [tool contract](TABLE_INDEXES_TOOL.md).

- **2026-12-05, recorded query plans:** the owner requested end-to-end
  completion of `explain_query`. Keep the catalog's allowlisted query IDs and
  fixed-parameter recorded-plan interface. Version 1 uses authored synthetic
  EXPLAIN JSON fixtures with explicit origin, independent state binding,
  immutable raw-SQL storage and Enhanced integration. Estimated costs and
  rows keep their planner meaning. See [contract and verification](EXPLAIN_QUERY_TOOL.md).

- **2026-12-05, backup runs:** complete `get_backup_run` with exact job/date
  lookup in authored synthetic states. Preserve job exit, archive integrity
  and restore verification as separate evidence. Bind the state in Python and
  validate real calendar dates and argument grounding before execution.
  Enhanced v6 uses catalog v1.4.0 and `answer_tools_v5`. See
  [tool contract and verification](BACKUP_RUN_TOOL.md).

- **2026-12-06, source identity context:** the owner approved source metadata
  to carry declared resource identities alongside accepted chunks. Version 1
  annotates the expanded backup policy with its job ID and an exact supporting
  quote. Backup-enabled Enhanced v7 verifies snapshot, source/text hashes and
  selected-index membership before adding metadata to model inputs and
  grounding evidence. See [design and verification](SOURCE_CONTEXT.md).

- **2026-12-06, table-statistics preparation:** prepare snapshot-bound row/page
  estimates and total bytes with explicit measurement meanings. Preserve unknown,
  zero and absent records separately. Three synthetic states and ten separate
  dev cases are prepared; the tool remains planned. See [contract](TABLE_STATISTICS_TOOL.md).

- **2026-12-06, seventh tool and current scope:** complete `get_table_statistics`
  with immutable SQL storage, application-bound state and Enhanced v8 integration.
  Catalog v1.5.0 enables seven capabilities. The owner may stop at seven;
  query metrics, locks and maintenance history are optional proposals and are
  not required next steps. Keep comparable access for future Agentic work.

- **2026-12-09, Agentic document search:** the owner approved exposing
  `search_documents` as a selectable tool in the planned Agentic workflow.
  Document search can be skipped when the selected action does not need it.
  See [architecture options](AGENTIC_ARCHITECTURE_OPTIONS.md).

- **2026-12-09, thesis scope:** the project is a research prototype for
  PostgreSQL and Atlas technical QA. Casual conversation is outside the runtime
  requirements and evaluation datasets. Keep technical cases with insufficient
  evidence to test abstention.

- **2026-12-09, Agentic implementation:** use Python and the existing OpenAI
  SDK for orchestration. Build and review one decision at a time, starting with
  the first tool proposal for a single Atlas development question. See
  [first decision exercise](AGENTIC_ARCHITECTURE_OPTIONS.md#first-decision-exercise).

- **2026-12-10, Agentic development controller:** allow at most three model
  requests per question. Allow up to three independent tool calls per selection
  turn and execute them in order. Reserve the last request for answer generation
  when the model has continued selecting tools. Final study limits remain open.

- **2026-12-10, Agentic tool decisions:** expose all tools registered for the
  run through native function definitions. Luna decides which tools to call,
  whether to repeat a call and when to stop. Controller instructions should
  remain independent of specific tool names. Python validates requests and
  enforces the run budget. Use expected tool and evidence annotations in
  post-run evaluation. Record incorrect choices, repeated calls, early stops
  and budget exhaustion as observed behavior. Enhanced retains hybrid tool
  retrieval as part of its comparison workflow. The Atlas Agentic runner
  registers all seven current capabilities for each development question.

- **2026-12-10, development prompt defaults:** Enhanced uses `tool_selection_v3`
  for its single selection request. Agentic uses `agentic_controller_v3` to check
  evidence coverage before stopping within the existing request budget.
  These defaults apply to development runs. The final thesis protocol remains open.

- **2026-12-10, Router development default:** `router_v2` became the
  question-only routing prompt after the owner reviewed its six-question live
  check.

- **2026-12-12, Router prompt rules:** the example-free `router_v4` used
  ordered rules for dependent, independent, and single document lookups.
  The three-version development comparison found missed recorded facts
  when v4 chose Simple.

- **2026-12-12, Router development default:** the owner selected `router_v5`
  after the matched v3/v5 development check. V5 keeps v3's rules for
  recorded sandbox facts and dependent lookups while allowing Simple for
  questions a single document lookup can answer completely. The final
  evaluation protocol remains open.

- **2026-12-12, reuse the 120 development questions:** include the existing
  v1.8 question set in the broader workflow evaluation. Keep its document
  references and retrieval results available, and audit answerability with
  the frozen tools before scoring the end-to-end runs. Supplemental tool
  scenarios and future held-out questions have their own results.

- **2026-12-11, Enhanced tool failures:** preserve accepted chunks throughout
  tool selection and execution. Keep retrieved-candidate and argument-contract
  checks without requiring a literal match in the question or chunks. Run
  valid members of a mixed selection and include successful results. Empty
  evidence yields the existing abstention. `tool_selection_v4` is the Enhanced
  development default.

- **2026-12-11, Agentic tool error feedback:** retain argument validation and
  return each recoverable validation or execution error under its original
  call ID. Use successful peer calls as evidence. Allow a follow-up within the
  existing three-request budget. `agentic_controller_v4` is the development
  default.

- **2026-12-12, Agentic development budget:** allow five model requests per
  question, including up to four tool decision turns and one final answer
  request. The model can finish earlier. Routed Agentic uses this budget after
  the Router's separate request. Final study limits remain open.

- **2026-12-14, Agentic tool limit and API recovery:** execute the first three
  valid tool calls per turn and return structured feedback for excess calls.
  Apply one retry for a connection error or timeout across the four evaluated
  workflows. Charge retries against Agentic's existing five-request budget,
  and record each request separately.

The PostgreSQL expansion now has a separate
[eight-source allowlist](../data/corpus/postgres_expanded_v1.json) and
[acquisition config](../configs/corpus_expansion.toml). Four new HTML pages
are saved and hash-verified; the four original definitions/snapshots are reused
unchanged. All eight HTML parser outputs/113 chunks are saved and imported;
the shared embedding index now includes all eight. See [STATUS](STATUS.md#saved-official-documentation-snapshots) for pins.

The [expanded Atlas manifest](../data/corpus/synthetic/atlas-expanded-v1/sources.json)
now pins six authored documents under state `atlas-expanded-v1`: inventory,
operations policy, query/index catalog, backup, maintenance and access. This
state extends Atlas v1 while retaining its inventory, lookup SQL and 5-second
inclusive lag rule. New policies/definitions are explicitly synthetic and
contain no live observations. Original v1/v2 sources and controls are preserved;
expanded raw snapshots/parsed outputs are saved in
`data/local/markdown/atlas-expanded-v1-hyrbftbg/`. The selected eight HTML plus
six Atlas sources contain 638 parser blocks and 151 local chunks (113 HTML,
38 Atlas). Persistent chunks match the fit check and preserve the original
49 PostgreSQL chunks/IDs. The fourteen selected snapshots/151 chunks are now
imported and embedded in one shared Nomic index, with exact snapshot selection.
Old Atlas controls stay separate. See [STATUS](STATUS.md) for the shared index ID.
The separate [expanded references](../data/evaluation/dev/expanded_questions.json)
retain the same ten development questions and expected answers, revalidated
against all fourteen sources/151 chunks. Atlas evidence uses the expanded state;
P19's absence review covers the entire shared scope. Original datasets remain unchanged.
Cumulative [version 1.7.0](../data/evaluation/dev/expanded_questions_v1_7.json)
completes the approved 120-question development set: 100 answerable
(50 PostgreSQL-only, 30 Atlas-only, 20 combined) and 20 unanswerable, five per
negative bucket. P81–P130 complete the remaining budgets; all seventy inherited
records, source pins and prior files are unchanged. Reference preparation is
complete. The expanded retrieval comparison completed on 2026-11-25. The
subsequent [reference review](REFERENCE_REVIEW.md) creates version 1.8.0 with
twelve annotation corrections and offline rescoring of the same rankings.
Further relevance review and the final scoring/held-out protocol remain open.
Using this set for tuning requires a separate held-out thesis set.

The owner authorized the expanded retrieval measurement step on 2026-11-24.
`annotated-evidence-v1` now defines distinct-chunk recall and required-claim
support at 5/10/20, answerable-only question means and separate negative records.
Unannotated results remain unjudged candidates for manual review. This versions
the development diagnostic; final semantic/answer scoring is still open.
The dataset, index scope and retrieval settings are unchanged.

On 2026-11-24, the owner agreed to the
[six-metric development plan](EVALUATION_PLAN.md#agreed-metric-extension--2026-11-24):
recall, requirement coverage, all-requirements-supported rate, Precision, MRR
and nDCG at 5/10/20, with retrieval time separately. All six are implemented
as of 2026-11-25 under `annotated-evidence-v2` / schema 4. Precision uses fixed
`k` for short result sets; nDCG uses binary unique-reference relevance and an
ideal prefix limited by both `k` and the total reference count. Only answerable
questions enter quality means. The
[expanded comparison](EXPANDED_RETRIEVAL_COMPARISON.md) now records all three
methods on the same 120 questions/index. Keep reference-based scores distinct
from exhaustive semantic relevance judgments. Targeted review found equivalent
passages and overstrict requirements. Accepted changes are recorded in
[version 1.8.0](../data/evaluation/dev/expanded_questions_v1_8.json) and its
[editorial change record](../data/evaluation/dev/reference_review_v1_8.json);
version 1.7.0 and raw reports remain immutable. All three methods were rescored
offline using the same new labels. This single-editor development review is
not exhaustive pooled judging. No final retrieval strategy or context budget
was selected from these results.

The first source allowlist selects PostgreSQL 18: Using EXPLAIN, Multicolumn
Indexes, Partial Indexes and the `pg_stat_replication` statistics section.
Four saved HTML snapshots, two Atlas v1 documents and separate v2 copies exist.
The [inventory](../data/corpus/synthetic/atlas_inventory.md) defines
`atlas_telemetry`, schema `atlas_app`, 120 application tables and 10.0 GB;
the [policy](../data/corpus/synthetic/atlas_operations_policy.md) defines a
5-second inclusive reporting-replica lag limit. A separate pinned local manifest
and offline Markdown reader now preserve both sources as snapshots/blocks.
Atlas now has 12 local chunks using the existing 512/1024-token rules and
cached tokenizer. P07–P09/P19 have a separate verified reference subset;
P19 records insufficient evidence across the complete pinned Atlas scope.
Both v1 Atlas snapshots and all 12 chunks are committed. Their 12 normalized
Nomic vectors are committed in
a separate source-filtered index; the original PostgreSQL index/49 vectors is
preserved. The retrieval diagnostic now selects either dataset and verifies
the complete pinned index scope. Its first Atlas run found all positive
annotations in the top three. Both answer runners now select either dataset;
the first Atlas pair found two complete Simple answers, one partial P09 and
three honest LLM-only abstentions on answerable questions. Both abstained on
P19 without inventing a Boreal limit. Broader controls and DB fixtures remain;
the deployment facts
are not live measurements. Local acquisition time is stored in the legacy
`source_snapshots.downloaded_at` column using the manifest's `captured_at`.
P01–P06 and P07–P09/P19 have verified references in separate datasets; the
original six-question file/defaults are preserved. P10–P18/P20 are drafts. The 20-question
pilot is development material, not the final sample size or a held-out set.

The first [changed-evidence pair](CHANGED_EVIDENCE_CHECK.md) is complete.
`atlas-docs-v2` uses separate files under `data/corpus/synthetic/atlas-docs-v2/`;
only the lag threshold changes as a domain fact, to 8 seconds inclusive.
Version metadata/state references also change. Its two snapshots/12 chunks
and separate index preserve v1. Two fresh P08 calls follow the 5 → 8 second
change, with corresponding citations; question, prompt and generator settings
match. This is one development check, not general accuracy or a full grounding
evaluation. Current verified totals: 18 snapshots/175 chunks, four indexes/
224 vectors and 24 traces/37 spans. Use snapshot IDs to select one source version
when indexing; source IDs include all stored versions.

## Selected direction and earlier alternatives

The working study compares Simple, Enhanced and Agentic RAG, then asks whether
a router can retain acceptable answer quality at lower cost/latency than
always using Agentic RAG. Neither routing nor adding a DB tool is claimed as
novel; the contribution needs a controlled experiment and deeper literature review.

Earlier alternatives were observability for failure localization and
privacy-preserving RAG over Enron. They remain background literature, not
active thesis directions. MLflow was considered earlier and rejected by the
owner on 2026-11-16 in favor of small project-owned PostgreSQL tracing.

## Implementation and comparison approach

**Approved initial definitions, 2026-11-13:**

| Workflow | Initial design |
| --- | --- |
| Simple | One dense retrieval pass and one answer call; no hybrid/reranking or sandbox tools. |
| Enhanced | Dense + PostgreSQL full-text retrieval, RRF merge/deduplication, reranking and one answer call. Relevant tools follow fixed Python conditions/order. |
| Agentic | Comparable relevant tool access and dynamic model decisions; detailed design deferred. |

Share corpus/chunks, dense embedding settings and generator/settings in matched
comparisons; record prompt versions and actual context budgets explicitly.
Both fixed document paths cite evidence and may abstain. The initial definitions
above were extended on 29 November and 2 December: tool-enabled Enhanced now uses
one native function-selection pass and source-aware prompts. It is implemented
for replica lag and table schema inspection, with application-bound states.
The remaining capabilities and Agentic graph remain open.

Use dense-only → hybrid-only → hybrid + reranking as development ablations,
not extra main workflows. Build the Simple baseline before orchestration or UI.
Ingestion, retrieval, model calls, tools and evaluation remain separate modules.
Hybrid tool retrieval is implemented; tool-card reranking remains unimplemented.

The first Enhanced component, [index-scoped full-text search](FULL_TEXT_RETRIEVAL.md),
is now implemented. Its initial development policy OR-combines English lexemes
from the raw question and ranks chunk bodies with `ts_rank_cd`. Plain AND was
first measured and returned no candidates on the current question/state checks;
both stages are recorded. This policy is not a frozen final-test setting.
Full-text runs without an embedding model; Simple remains dense-only.

The owner subsequently approved equal-weight RRF. The implemented
[hybrid component](HYBRID_RETRIEVAL.md) uses `k=60` and at most 20 candidates
per method as initial development settings, chosen before its live check.
It retains both component ranks and deduplicates by chunk ID. P05 has 1/3
annotated evidence records at five versus dense 0/3 and full-text 2/3; the
mixed result is preserved. Parameters were not retuned to that question.
Qwen4B reranked retrieval is now implemented and live-verified. Final study
budgets and the complete Enhanced workflow remain open.

**Evaluation controls approved, 2026-11-01:**

- Include LLM-only without retrieval/tools, retaining questions it answers correctly.
- Add source-specific synthetic facts, changed-evidence pairs and insufficient-
  evidence cases. Do not alter PostgreSQL semantics to manufacture facts.
- Freeze document/DB state per question. Keep related scenario variants in one
  split and development questions separate from final tests.
- Give Enhanced and Agentic comparable relevant tool access. Simple's inability
  to inspect hidden DB state is a capability limit, not proof of better control.

Define metric calculations, per-run records, primary comparisons and an
acceptable quality margin before final testing. Report answer/evidence/tool
quality, tokens, cost, latency and failures by question type; include router
overhead and mistakes. A negative result is valid. See [method](METHOD_DESIGN.md)
and [evaluation](EVALUATION_PLAN.md); neither is a finalized protocol.

## Technical choices and open selections

| Component | Confirmed choice |
| --- | --- |
| Runtime | Python 3.11+, initially a CLI |
| Storage | Local Docker PostgreSQL + pgvector; parameterized Psycopg SQL, no application ORM |
| Migrations | Alembic raw-SQL revisions; SQLAlchemy only for connections; repository head and application DB both `0009` (verified 2026-12-06) |
| Embeddings | Local `nomic-ai/nomic-embed-text-v1.5`, pinned revision, CPU float32, 768 dimensions |
| Chunking | Whole blocks within sections; target 512 / ceiling 1024 tokens including context; no overlap or silent truncation |
| Generator | Initial `gpt-6-luna` via OpenAI Responses API; reasoning `none`, maximum 1000 output tokens; SDK `3.51.0` |
| Reranker | Enhanced: `Qwen/Qwen3-Reranker-0.6B`; Agentic: `Qwen/Qwen3-Reranker-4B`; pinned local MPS/float16, batch one; both evaluated |
| Tracing | Project-owned `traces` / `spans` through raw SQL; separate writer for retrieval and LLM records |
| Agent orchestration | Python with the existing OpenAI SDK; implementation pending |

Nomic revision: `e9b6763023c676ca8431644204f50c2b100d9aab`. Preserve exact
`search_document: ` / `search_query: ` inputs, mean pooling, full-vector
layer normalization and L2 normalization. Checksummed safetensors load through
native installed code, without downloads during inference. Index identity
records input/model/runtime/code provenance. Identical writes are accepted;
conflicting payloads under existing IDs fail rather than overwrite evidence.
See [chunking](CHUNKING.md), [embedding setup](EMBEDDING_SETUP.md) and
[database setup](POSTGRES_SETUP.md) for contracts and dependency pins.

**Owner, 2026-11-17:** Start with an inexpensive paid hosted generator. The
owner retained Luna pending measured spending. The client passed its first
explicit live smoke: 27 input / 11 output tokens on 2026-11-17. A later Simple
P04 run used five whole chunks, `answer_v1` and one answer call; retrieval and
LLM records share a workflow-owned trace. Both mandatory requirements and
optional monitoring guidance passed post-run editorial review. This is one
development check, not a quality benchmark. Current context is five whole
chunks without truncation; a final numeric token budget remains open. A later
P01–P06 Simple batch completed; editorial review found four answers meeting
recorded requirements and P03/P05 partial. The later live LLM-only batch used
the same raw questions and generator/settings, with a PostgreSQL 18
own-knowledge prompt, no source excerpts/tools/history, and DB tracing only.
The [paired editorial comparison](LLM_ONLY_COMPARISON.md) found Simple more
complete on P02/P04, LLM-only on P05, and both partial on P03. Completeness
counts are four versus three under the recorded requirements, not general
accuracy rates. Prompt differences and one generation per condition prevent
isolating retrieval's causal contribution.
Use the same generator/settings across workflow
comparisons; final experimental models/settings remain open. Do not send
private corpus content to a hosted provider without an explicit decision.

**Hardware:** The owner reported a MacBook Air M3 with at least 24 GB RAM;
the exact capacity above that threshold is unspecified. Local generator
comparison may follow later without confounding workflow comparisons.

**Still open:** Full corpus coverage, broader answer/control checks, additional changed source states, DB fixtures and tool
contracts, candidate/context/fusion budgets, Enhanced tool conditions,
Agentic/router design, final model count, rubric/judges, metrics, quality margin,
held-out set and sample size. No comparative or held-out thesis result exists.

## Where to find the literature

The [main RAG list](papers/rag-papers/README.md),
[adaptive RAG branch](papers/adaptive-rag-papers/README.md),
[Enron branch](papers/enron-papers/README.md) and
[brief Enron notes](papers/enron-papers/enron-notes.md) are research material,
not corpus inputs. The [literature comparison](LITERATURE_GAPS.md) records
paper-specific methods and limits; do not assume all papers are read.
