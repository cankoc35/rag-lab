# Agentic RAG Development Roadmap

**Status:** Agentic RAG direction confirmed by the owner after a positive
supervisor discussion. Initial Simple/Enhanced definitions were approved on
2026-11-13; detailed Agentic design and the final experiment protocol remain open.
The owner rejected MLflow on 2026-11-16. Project-owned PostgreSQL tracing is
the new direction. Its [code and migration](TRACING_PLAN.md) were subsequently
applied on the owner's instruction and verified with one real P04 query.

**Reasoning-effort comparison, 2026-12-20:** Test `gpt-6-luna` with
`low` reasoning effort across all four workflows on the same 200
questions, using Router V11 Joint. The launcher is ready and offline
verified. Compare the resulting 800 attempts with the saved `none`
baselines before choosing further prompt or model changes.
The [low comparison](LUNA_LOW_200_RESULTS.md) is complete. Router V11
Joint scores 181/200 versus 175/200 for Agentic low and 177/200 mean
for the three Router none runs. Review the sixteen persistent Router
failures and the cost and latency trade-off before choosing the default.
The matched [medium comparison](LUNA_MEDIUM_200_RESULTS.md) is complete.
Router scores 182/200 against Agentic's 185/200, with 19.0% fewer hosted
calls and 84.1% lower median latency, but 1.75% higher API cost.
The medium Router gains one correct answer over low. The
[medium failure analysis](ROUTER_V11_MEDIUM_FAILURE_ANALYSIS.md) found
14 Simple failures with adequate initial evidence, three with missing
document evidence and one incomplete Agentic abstention. Test
requirement-linked joint answer fragments and atomic evidence coverage
on failures and successful controls before selecting the final policy.
The [presentation repeat](LUNA_MEDIUM_REPEAT_200_RESULTS.md) is complete
and graded: both policies score 181/200. Across two medium runs, Router
scores 90.75% versus Agentic's 91.50%, reduces pooled median latency by
84.32% and API calls by 19.88%, and has 3.15% higher estimated API cost.
The second full four-workflow medium run is now graded. The third full
run ended with 72 provider failures after API credit was exhausted. The
owner declined more credit. Use the [two complete four-workflow medium
runs](LUNA_TWO_FULL_MEDIUM_RESULTS.md) for the primary presentation
comparison. Use the separate two-policy repeat as additional evidence.
Continue offline with the saved results.
Prepare the final presentation incrementally as a landscape PDF. Draft
the technical report after the presentation is complete.

**Router V11 candidate, 2026-12-19:** Rerank ten hybrid RRF candidates with
`Qwen/Qwen3-Reranker-0.6B`, keep five, and reuse those chunks in
Agentic, assess coverage with source-grounded requirements and gaps at routing time,
and strengthen answer completeness in the existing model request. The
implementation and local tests are complete. The 14-question saved failure
and control comparison is complete (11/14 correct). Review the remaining
three omissions and the API-cost trade-off. The joint routing and Simple
answer diagnostic completed with 10/14 correct, 21 versus 33 API requests,
and 30.4% lower estimated API cost. The Router-only 200-question benchmark
is now complete and graded: 178/200 correct versus Always Agentic's
181/200, with 387 versus 484 API calls and lower latency and API cost.
Review the [remaining failures](ROUTER_V11_200_RESULTS.md).
The [repeat run](ROUTER_V11_REPEAT_RESULTS.md) scores 177/200 with 384
calls and 18 persistent failures. Prioritize those persistent failures
using the existing requirement-level and evidence-scope diagnostics.
The [paired failure analysis](ROUTER_V11_REPEAT_FAILURE_ANALYSIS.md)
is complete. Test same-call requirement-linked answers first, then
atomic evidence scope and focused Agentic recovery. Review the
question/rubric alignment as a separate evaluation task.
The [third execution](ROUTER_V11_THREE_RUN_RESULTS.md) scores 176/200;
the three-run mean is 88.5%, with the same 18 persistent failures.
Use these failures to test the proposed changes.

**Router V10 candidate, 2026-12-18:** Use the model's evidence-sufficiency
status with technical output and citation validation, and a single conditional
repair. The 40-question diagnostic is complete. The owner now requests a
fresh matched 200-question comparison using V10 and its Simple and Agentic
answer policy, plus current standalone Enhanced. Run the prepared launcher,
verify the results, and grade the 800 answers before choosing the runtime policy.

**Tool validation repair, 2026-12-18:** Enhanced supports up to three
independent calls, including repeated functions with different arguments.
Agentic can use dates from returned plan parameters in dependent lookups.
The saved failure calls for N047, N068 and N055 pass read-only replay;
measure answer quality and cost in a fresh matched run.

**Router repair candidate, 2026-12-18:** V9 adds reviewed structured answers,
deterministic calculation verdicts, evidence-preserving fallback and grounded
tool-call recovery to the v8 routing policy. Evaluate the 29 diagnosed failure
questions before a full matched benchmark. Report the additional review
requests, token usage, latency and final-answer accuracy.

**Router candidate, 2026-12-18:** V8 restricts evidence-aware routing to
Simple or Agentic and preserves the v7 retrieval and direct fallback.
Compare it with the saved v7 and Always Agentic runs before selecting a
runtime default.

**Router candidate, 2026-12-17:** Evidence-aware v7 is implemented as a
separate experiment. It retrieves five dense chunks before routing and reuses
them for Simple. Evaluate it against v6 with Enhanced 0.6B and Agentic 4B,
including preview-token cost and the initial retrieval time.

**Runtime update, 2026-12-17:** Enhanced now defaults to
`Qwen/Qwen3-Reranker-0.6B`; Agentic document search retains 4B. Compare
the full Router v6 policy with this split on the existing 200 questions,
using the saved v6/4B and standalone Agentic runs as comparison points.
Preserve both reranker profiles and their [development results](QWEN_RERANKER_COMPARISON.md).

**Runtime update, 2026-12-03:** Enhanced generates directly from assembled
sources and keeps the 0.95 document gate. The separate sufficiency call was
removed from runtime. Compare answer quality and abstention on identical
evidence before freezing the thesis protocol.

**Previous checkpoint, 2026-12-02:** the 120-question Qwen4B evaluation is verified
and the owner selected 4B with its latency accepted. The live RRF top-20 →
Qwen4B → initial top-5 path passed a real P05 check with exact saved-order/score
parity. Three explicit evidence policies and an Enhanced context hook are now
offline-tested. The authorized P07/P05/P19 Luna sample is complete; a quote
line-wrapping repair is verified by offline replay. The eight negative score-gate
passes are also checked: all blocked, without errors. Twelve sufficient-context
positives originally had ten runtime passes and two quote-format errors.
`source_span_v2` now resolves those failures in a 23-response offline replay,
preserving all negative blocks. The owner now confirms a 0.95 question gate
before Luna, accepting rejection below it. The combined mode is now implemented
and offline-tested. Enhanced accepted-context generation now also passes offline
tests. Optional Enhanced tracing also passes temporary-table DB checks;
the live runner now also passes a P07/P30/P19 end-to-end check. Shared citation-label
validation is implemented and offline/DB-tested. Semantic grounding remains open.
The owner now requests at least six shared tools and wants to explore ten;
the [catalog](TOOL_CATALOG.md) is proposed, with exact contracts/budgets still open.
Versioned cards for all ten tools and 32 tool-retrieval references are prepared;
local card vectors are verified. Migration `0004` is applied and all ten vectors
are imported. Hybrid tool retrieval and its first 32-question diagnostic are
complete (RRF full required-set @3: 28/30 positives). The separately versioned
[tool-enabled Enhanced path](ENHANCED_TOOLS.md) is now implemented: document
search once, 0.95 for documents only, additional-tool discovery excluding that
completed search, one bounded Luna selector, validated calls and joint sufficiency
after actual results. Tool-only answers are allowed. Model-stub/real-SQL tests
pass. One real Luna/replica-lag run now also passes independent DB read-back:
12 seconds, S6 citation, one trace/twelve successful spans. A second live check
naturally rejects documents at max Qwen 0.665411 and answers solely from tool
source S1. NULL/no-row live checks now also pass: partial/insufficient decisions
skip final generation without inventing a numeric value. All four runs pass
independent read-back. The `inspect_table_schema` contract/fixture/dev cases
were subsequently [prepared on 4 December](TABLE_SCHEMA_TOOL.md). Eight tools,
concurrency and dependent-call planning remain unimplemented.
Read the latest [handoff snapshot](HANDOFF.md#resume-snapshot--2026-11-26)
before the dated records.

The working study compares three RAG workflows and an adaptive router. The
owner approved a PostgreSQL docs + synthetic-runbook pilot with frozen sandbox
DB state and prior-knowledge controls. All corpus documents, questions/datasets,
prompts, answers and evaluation text will be
in English, as confirmed by the owner on 2026-11-05; multilingual support is
not required. The first four PostgreSQL 18 docs
sources/page-section scope are selected; all four HTML snapshots are saved
and hash-verified, with their IDs recorded in STATUS.md. The offline HTML
parser is implemented and all four snapshots have source-linked block outputs.
Section-aware chunking now produces 49 verified chunks with preserved code/tables.
A pinned local Nomic adapter passed a document/query runtime check and offline repeat.
The complete corpus snapshot, final generator settings, tools, and
the final corpus/evaluation protocol remain open.

## 1. Define the minimum testbed

- Prepare one versioned PostgreSQL documentation snapshot and explicitly
  synthetic deployment runbooks for the PostgreSQL assistant pilot.
  Two English Atlas documents are authored as Markdown, version 1.0/state
  `atlas-docs-v1`; offline snapshot/parsing now produces 37 blocks. They are
  now chunked into 12 chunks, imported and embedded in a separate Atlas-only
  index. The original PostgreSQL index/49 vectors is preserved.
  A later separate Atlas v2 state changes the lag limit from 5 to 8 seconds;
  its two snapshots/12 chunks and isolated index are committed. The unchanged
  P08 question follows this change in two fresh Simple calls.
- The initial docs [allowlist](../data/corpus/sources.json), its offline loader,
  and single-source downloader are implemented. All four selected sources are
  downloaded, hash-verified, parsed and chunked with source/section metadata.
  A separate local Markdown manifest/reader is implemented and verified;
  synthetic-source token measurement/chunking and Atlas reference checks
  are verified. The Markdown import is committed and idempotence-checked;
  Atlas's source-filtered index is committed and independently verified.
- Verify the [20 draft development questions](PILOT_SCOPE.md) against the
  saved documents and sandbox fixtures. Record expected answers and evidence.
  P01–P06 now have a [source-verified development subset](../data/evaluation/dev/README.md);
  P07–P09/P19 have a separate verified Atlas reference subset, preserving the
  original six-question file. P10–P18/P20 still need verified sources/tool fixtures.
- Define bounded, read-only DB tools and frozen state fixtures. An observation
  fixture must be labeled synthetic rather than presented as measured telemetry.
- Include LLM-only, changed-evidence, and insufficient-evidence controls;
  retain ordinary public-documentation questions too.
- Review and refine the [method-level design](METHOD_DESIGN.md) requested by
  the supervisor. Its format and detail level still need feedback.
- Expand the [source-backed literature comparison](LITERATURE_GAPS.md): paper,
  evaluated methods, data, metrics, and limitations relevant to this question.
  Do not call something a gap without checking the original paper.

**Done when:** the versioned sources, verified pilot answers/evidence, and tool
contracts are clear enough to build against. A method design and question
draft exist; the source/fixture verification work is not done yet.

## 2. Establish the local foundation

- Python package/CLI and module/data/test directory scaffolds now exist. The
  owner requested all planned file paths together; component behavior is still
  implemented in the stages below. Source/download/parser/chunking code, local
  embedding inference and the DB connection check work. Raw-SQL storage/import
  code is implemented and four snapshots/49 chunks are imported. Indexing is
  committed and dense query retrieval is implemented. The first P01–P06
  diagnostic, P05 wording diagnosis and repeatable 5/10/20 checker exist.
  Custom trace/span code and migration `0002` are applied, with one real query
  trace verified. The owner approved the initial Luna API client on 2026-11-17;
  its connectivity smoke and one full Simple P04 answer have passed.
  Source-linked context, `answer_v1` and retrieval/LLM tracing are implemented;
  the six-question Simple batch later completed. LLM-only was then prepared
  with offline tests; its first live comparison later completed.
- Follow the [code structure and staged implementation plan](CODE_STRUCTURE.md)
  when filling in the scaffold modules.
- Run PostgreSQL with `pgvector` locally in Docker.
  The [Compose service and extension bootstrap](POSTGRES_SETUP.md) are now
  configured and passed temporary live checks. Python `check-db` also passed
  against the project service with PostgreSQL 18.6 and pgvector 0.8.7.
- Use parameterized raw SQL for application database access without an ORM
  (owner decision, 2026-11-06). Psycopg 3.3.8 is now an optional dependency,
  installed locally; environment settings and the explicit read-only
  connection/extension check are implemented. Alembic is selected, installed
  and configured for manually written raw-SQL revisions. The owner authorized
  application on 2026-11-07; `0001` created the retrieval tables and `0002`
  subsequently added tracing. The corpus/index are populated.
- Configure model, embedding and DB connections as needed. Review the small
  applied PostgreSQL trace/span migration and writers.
- Start with a command-line interface rather than a web UI.

**Done when:** a clean checkout can start the database and run the documented
starter checks.

## 3. Build fixed RAG first

- Clean, chunk, embed, and index the documents.
- Implement the approved Simple baseline: local dense document retrieval,
  followed by one final-answer call. Build and inspect retrieval first.
- Generate answers from retrieved evidence with source citations.
- Allow an insufficient-evidence response.
- Trace inputs, retrievals, outputs, latency, token usage, and estimated cost.

**Done when:** the baseline answers the development questions through an
end-to-end CLI and its question/step records can be inspected in PostgreSQL.

## 4. Add Enhanced RAG, then design Agentic RAG

- Share the baseline's ingestion, retrieval, model, and tool components across
  the three workflows where their behavior is the same.
- Implement the approved Enhanced document path: dense + PostgreSQL full-text
  retrieval, RRF merge/deduplication and reranking, then one shared answer call.
  Keep corpus/chunks, embedding and generator settings, answer prompt and maximum
  context token budget comparable with Simple. Measure component ablations on
  development data. Qwen3-Reranker-4B is selected for this project/demo; its live
  retrieval path, explicit evidence policies, accepted-context answer function
  and optional DB tracing are implemented. A live runner now passes three selected
  end-to-end cases; broader answer evaluation remains pending. The owner
  accepts its observed latency; no under-10-second gate or mandatory 0.6B
  comparison remains. Numeric budgets and final thesis settings are still open.
- Define bounded Enhanced tool steps in Python with explicit conditions/order;
  native LLM function calling is not required. Preserve the approved synthetic
  runbook/frozen-DB-state scope and comparable relevant tool access for the
  eventual fixed-versus-dynamic comparison.
- Defer detailed Agentic design until this stage after the fixed workflows.
- Use Python and the existing OpenAI SDK for Agentic orchestration. The bounded
  development controller groups independent calls, carries tool results and
  failure feedback across turns, and stops at a cited answer or the
  five-request budget.
- Expose document retrieval and the additional capability as tools.
- Give the Agentic model the entire registered tool set and generic controller
  instructions. Measure its decisions to select, repeat and stop, including
  unsuccessful choices and budget exhaustion.
- Validate tool arguments and results.
- Keep the [tool-specific Atlas follow-up](STATUS.md#agentic-whole-table-follow-up--2026-12-10)
  as a diagnostic. Extend the [generic-prompt checks](STATUS.md#live-agentic-checks-with-generic-prompts--2026-12-10)
  to further development cases and score traces after execution. Final study
  limits remain open.

**Done when:** the enhanced and agentic workflows both complete representative
questions; the agent uses tools without uncontrolled loops and both workflows
provide evidence for their answers.

## 5. Create a repeatable evaluation set

The batch command records new attempts for the same development questions
across all four policies. The live P01 check verified capture and offline
scoring. The updated Enhanced selector passed the live P01 retest. A matched
three-question batch then checked a tool lookup, a dependent lookup, and an
insufficient-evidence case. Expand the development evaluation and prepare the
held-out protocol.

Expand the pilot set to cover:

- straightforward lookup;
- evidence spread across documents;
- current-information questions;
- questions requiring a non-retrieval tool;
- ambiguous questions; and
- unanswerable questions.

Keep development questions separate from any future held-out thesis test set.
Include the approved prior-knowledge controls from the evaluation draft;
keep related scenario/state variants in the same development/test split.
Before final testing, turn the [evaluation draft](EVALUATION_PLAN.md) into a
fixed protocol: define each metric, its calculation, question-type breakdown,
primary comparison, and acceptable quality margin. Record answer
quality, evidence use, tool behavior, latency, token usage, cost, and failures
for every run with stable question/run IDs and the model/configuration used.
Preserve per-run results so aggregate tables can be reproduced; include router
overhead in routed-policy results.

## 6. Evaluate the adaptive routing hypothesis

The development Router uses `router_v5` and records the decision and usage in
the same trace as the selected workflow. The matched v3/v5 development run
supports the owner's choice. Next prepare the held-out question allocation
and scoring protocol alongside the broader development comparison. Start by
auditing the existing 120 v1.8 questions for the shared frozen document and
tool scope, then compare all four policies on them.

Compare always-simple, always-enhanced, always-agentic, and routed policies on
the same held-out questions. Report answer quality, cost, and latency by
question type, including router overhead. Define the acceptable quality
margin before final testing. Adaptive routing itself is not claimed as novel.

## Intentionally postponed

- Production web UI or hosted service.
- Multi-agent architecture.
- Long-term memory.
- GraphRAG.
- Multiple vector databases or orchestration frameworks.
- A new tracing or evaluation platform.
- Additional tools without evidence that the use case needs them.

## Immediate next step

The combined 0.95 gate → Luna mode and Enhanced accepted-context answer function
are implemented and offline-tested. Independent controls remain available;
blocked context never invokes the answer model. Enhanced DB tracing now also
passes offline and session-local DB checks. The live terminal runner and a
P07/P30/P19 check are complete with exact DB read-back and unchanged corpus.
Shared final-answer citation-label validation is now implemented and tested.
Enhanced now invokes `search_documents_v1` through a query-only bound interface,
with a tool span owning retrieval/reranking children. Its gate/checker and answer
policies are unchanged; Agentic registration remains pending. The
[`get_replica_lag_v1` contract](REPLICA_LAG_TOOL.md), frozen observations and
five separate development cases are prepared. Migration `0003` is applied and
five states/four observations are committed; all five read-only tool checks
match references. The owner now approved hybrid tool retrieval returning at most
three candidates, then one Luna selection/argument pass and Python execution;
document context remains five chunks. Ten versioned tool cards and 32 retrieval
dev references are prepared. All ten cards now have local pinned-Nomic vectors,
verified on 2026-12-01. The separate `tool_embeddings` migration `0004` is now
applied, and its immutable importer has committed all ten saved vectors with
exact read-back and identical-reimport checks. Hybrid tool retrieval and its
32-question diagnostic are complete: RRF full required-set @3 is 28/30, with
two no-tool cases separate. The 2 December increment resolves document-search
overlap by excluding it from additional candidates before SQL limits. It binds
the selected replica state in Python, validates up to three distinct calls in
one pass, executes in selection order and checks mixed evidence afterward.
The 0.95 gate applies only to documents and cannot stop the tool path.
Mixed-evidence, tool-only and NULL/no-row live checks now pass. Broader answer
evaluation remains open, with explicit paid-call opt-in. The
[schema-inspection tool](TABLE_SCHEMA_TOOL.md) is registered in Enhanced v3.
The [live SC01 run](TABLE_SCHEMA_TOOL.md#live-sc01-check) selected the right
tool and cited its result, then emphasized the conflicting reference DDL.
The [matched SC01 repeat](TABLE_SCHEMA_TOOL.md#live-sc01-prompt-comparison)
with `answer_tools_v2` answered the sandbox question correctly and labeled the
reference separately. [SC04](TABLE_SCHEMA_TOOL.md#live-sc04-document-and-schema-comparison)
verified a question that requests both definitions. The
[`list_table_indexes` contract, fixture and development cases](TABLE_INDEXES_TOOL.md)
are deployed in Enhanced v4. The [live IX04 check](TABLE_INDEXES_TOOL.md#live-ix04-multi-tool-check--2026-12-05)
verified both table tools for one question. The
[live IX02 check](TABLE_INDEXES_TOOL.md#live-ix02-document-and-tool-comparison--2026-12-05)
verified a document/sandbox index comparison. The
[live IX03 check](TABLE_INDEXES_TOOL.md#live-ix03-invalid-index-check--2026-12-05)
verified a tool-only invalid-index answer. The [recorded-plan tool](EXPLAIN_QUERY_TOOL.md)
is now deployed in Enhanced v5 with live index/plan and cost-unit checks.
The [backup-run tool](BACKUP_RUN_TOOL.md) is deployed in Enhanced v6. The
[table-statistics tool](TABLE_STATISTICS_TOOL.md) is deployed in Enhanced v8,
bringing the current scope to seven capabilities. The other three proposals
are optional; do not treat a ten-tool implementation as required.
[Verified source context](SOURCE_CONTEXT.md)
resolved the original BK02 identity gap for the pinned backup source. Broader
identity coverage requires corresponding source annotations and checks.
Concurrency and dependent planning remain later work.
Start Agentic design with a [single decision exercise](AGENTIC_ARCHITECTURE_OPTIONS.md#first-decision-exercise)
using the existing tool contracts. Define the remaining development cases and
call limits as the controller is designed. Broader Enhanced evaluation, final
catalog size, budgets and grounding/retry policy remain open.

The authorized P07/P05/P19 Luna sample is complete after replacing the expired
key. All three original responses pass the updated quote check offline; see
[results](EVIDENCE_CHECK_SAMPLE.md). The checker and 0.95 gate make the same
three decisions. The subsequent eight gate-passing unanswerable questions are
now complete: all blocked by the checker. The twelve-positive sample is also
complete: all model-sufficient, originally ten runtime passes/two quote errors.
The subsequent `source_span_v2` offline repair resolves both and preserves nine
negative blocks across all 23 saved responses. After the combined gate/checker
increment, shared final-answer generation and optional tracing are also implemented.
A subsequent three-question live check is complete. The following paragraphs retain the earlier development
sequence; [HANDOFF](HANDOFF.md#next-small-increment) is the current resume point.

The connectivity smoke and one Simple P04 answer passed on 2026-11-17.
The [single/batch runner](COMMANDS.md#simple-rag) completed P01–P06;
post-run editorial review found four answers meeting recorded requirements
and two partial answers (P03/P05). The live LLM-only control also completed;
the [paired editorial comparison](LLM_ONLY_COMPARISON.md) found Simple more
complete on P02/P04 and LLM-only on P05, with both partial on P03.
The Atlas inventory and policy now have verified local snapshots/parsed blocks.
Atlas token measurement/chunking and P07–P09/P19 references are complete.
The two Atlas snapshots/12 chunks are imported and embedded in a separate,
verified index. The first Atlas retrieval diagnostic found all positive
annotations in the top three across P07–P09; P19 returns Atlas policy text
without establishing a Boreal limit. Both runners now support dataset selection
and the first Atlas answer pair is complete: Simple has two complete answers
and one partial P09 (explicit reporting role omitted); LLM-only abstains on
the three answerable questions. Both abstain appropriately on P19. The subsequent
[changed-evidence pair](CHANGED_EVIDENCE_CHECK.md) is complete: P08 returns
5 seconds inclusive for v1 and 8 seconds inclusive for v2, both supported by
their own policy. The original states, baselines and P09 omission are preserved.
Final scoring remains open.

The [full-text component](FULL_TEXT_RETRIEVAL.md) is now implemented with
index-scoped English OR matching and read-only diagnostics. P05 has 2/3
annotated evidence records in the first five versus 0/3 for dense; other
top-five counts match. This is development evidence coverage, not answer quality.
The initial unsuccessful AND reports are preserved.

The [equal-weight RRF component](HYBRID_RETRIEVAL.md) is also complete with
initial development settings `k=60` and 20 candidates per method. P05 has
1/3 annotations at five and 2/3 at ten; full-text alone has 2/3 at five.
The mixed finding and the original baselines are preserved.

**Approved expansion:** 100 answerable questions (50 PostgreSQL-only, 30
Atlas-only, 20 combined) plus 20 unanswerable, with broader topics. The
[source/topic/evidence matrix](RETRIEVAL_DATASET_PLAN.md) and capture of four
new PostgreSQL 18 pages are complete. The expansion manifest reuses the four
original pinned scopes, giving eight saved HTML sources. The six-document
Atlas state and pinned manifest are authored and persistently parsed. All
fourteen selected sources have 638 parsed blocks and 151 verified saved chunks,
matching the fit check. Both source groups are imported: ten new snapshots/
102 new chunks, with all old records preserved. The shared Nomic index now
contains the fourteen exact snapshots/151 vectors; all three old indexes are
preserved. A separate [expanded reference file](../data/evaluation/dev/expanded_questions.json)
now revalidates the unchanged ten questions against the complete shared scope,
including Atlas evidence rebinding and P19's absence review. The first new batch,
P21–P30, is verified in cumulative
[version 1.1.0](../data/evaluation/dev/expanded_questions_v1_1.json): twenty dev
questions, 17 answerable/3 unanswerable. The second batch P31–P40 is verified
in [version 1.2.0](../data/evaluation/dev/expanded_questions_v1_2.json): thirty dev
questions, 25 answerable/5 unanswerable, with all prior records/source pins preserved.
The third batch P41–P50 is verified in
[version 1.3.0](../data/evaluation/dev/expanded_questions_v1_3.json): forty dev
questions, 33 answerable/7 unanswerable. All prior records/source pins remain;
all 23 planned topic buckets now have records, including all five combined buckets.
The fourth batch P51–P60 is verified in
[version 1.4.0](../data/evaluation/dev/expanded_questions_v1_4.json): fifty dev
questions, 41 answerable/9 unanswerable, preserving all earlier records/source pins.
The fifth batch P61–P70 is verified in
[version 1.5.0](../data/evaluation/dev/expanded_questions_v1_5.json): sixty dev
questions, 50 answerable/10 unanswerable, preserving all earlier records/source pins.
The sixth batch P71–P80 is verified in
[version 1.6.0](../data/evaluation/dev/expanded_questions_v1_6.json): seventy dev
questions, 58 answerable/12 unanswerable, preserving all earlier records/source pins.
Completion batch P81–P130 is verified in
[version 1.7.0](../data/evaluation/dev/expanded_questions_v1_7.json): all 120 dev
questions, 100 answerable/20 unanswerable, with all 23 topic budgets met and
all seventy inherited records/source pins preserved. Question preparation is
complete. Development diagnostic definitions are now implemented as
`annotated-evidence-v1`: unique annotated chunks, any/all required-claim support,
answerable-only means and separate negative/candidate-review records.
The owner agreed to [six quality metrics plus timing](EVALUATION_PLAN.md#agreed-metric-extension--2026-11-24).
Precision/MRR/nDCG were implemented and offline-tested on 2026-11-25 as
`annotated-evidence-v2` / schema 4. All six quality metrics are ready at 5/10/20.
The [expanded comparison](EXPANDED_RETRIEVAL_COMPARISON.md) completed on
2026-11-25: three methods × 120 questions, read-only on the shared index.
The subsequent [reference review](REFERENCE_REVIEW.md) creates version 1.8.0
with twelve annotation corrections and common offline rescoring. Raw questions,
source state, negatives and original results remain preserved. The targeted
review is not exhaustive. Final held-out allocation and scoring remain open;
no expanded answer comparison ran.

The owner requested Qwen4B preparation: a pinned config, separate locked
environment and tokenizer fit check are now complete. All 2,400 saved RRF pairs
fit; pinned weights are now local and the MPS/float16 two-passage smoke passed.
A four-question/80-pair real-candidate probe completed in 110.40 seconds of
scoring. The earlier latency requirement led to a Qwen0.6B paired trial. Its pinned profile and
runtime are ready: mean 5.95 seconds versus 27.90 for a fresh 4B run, with P05
support loss. The owner then requested a batch-four 4B command; it is prepared
and one P05 correctness check passed, but was slower (46.36 versus 30.85 seconds).
The subsequent 120-question 4B run is verified: full support @5 rises from
82/100 to 92/100, averaging 43.69 seconds per question. The owner now selects
**Qwen3-Reranker-4B**, accepts this wait for a short school-project demo and
withdraws the 10-second requirement. Full 0.6B/batching comparisons are optional.
The RRF top-20 → Qwen4B → initial top-5 retrieval path is now live-verified;
explicit evidence modes and accepted-context answer generation are implemented.
Optional Enhanced tracing, the live runner and shared citation-label validation
are also tested. Next define the first DB tool/fixture. Keep candidates/references
fixed and preserve all baseline reports.
See [results](QWEN_RERANKER_COMPARISON.md) and [setup](QWEN_RERANKER_SETUP.md).
Final candidate/context limits remain open.
Simple remains dense-only; broader Enhanced answer evaluation and fixed tools
remain separate work. Final thesis settings are not frozen.

Preserve the P01–P06 questions and five-result baseline. Build Simple before
hybrid/RRF/reranking and fixed tools; Agentic details come later. Use
[HANDOFF](HANDOFF.md) for code/local inputs, [STATUS](STATUS.md) for checks and
[PROJECT_CONTEXT](PROJECT_CONTEXT.md) for decisions. Changed source states, DB
fixtures/tools and the final protocol still need work; review the method design with the supervisor
and continue literature research in parallel.
