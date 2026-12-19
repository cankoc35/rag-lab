# Evaluation protocol — first draft

**Status:** Working draft, updated 2026-12-06. The owner approved the initial
Simple/Enhanced design, prior-knowledge controls and PostgreSQL
docs/synthetic-runbook pilot. Metrics, thresholds,
final thesis sample sizes, and the complete final protocol remain open. This is a planning
artifact, not a result. Read the [method design](METHOD_DESIGN.md) first.

**Reranker decision (owner, 2026-11-25):** Use Qwen3-Reranker-4B for the current
project/demo with the existing pinned profile and batch-one default. The verified
120-question run averages 43.69 seconds per question; this wait is accepted.
The earlier under-10-second requirement is withdrawn. Continue reporting timing
alongside quality; a full 0.6B comparison is optional and does not block Enhanced
integration. This selection does not freeze the held-out thesis protocol.

**Owner decision, 2026-11-23:** Prepare 100 answerable questions split 50
PostgreSQL-only, 30 Atlas-only and 20 combined, plus 20 unanswerable questions.
Broader topics and the source distribution are approved. The completed
[allocation matrix](RETRIEVAL_DATASET_PLAN.md) defines source/evidence coverage;
the current verified development set completes all 100 answerable plus 20 unanswerable questions. The four new PostgreSQL pages are
captured and the six expanded Atlas documents are authored/hash-pinned.
All fourteen sources have saved parser outputs and 151 verified chunks in a
shared Nomic embedding index. The unchanged ten questions now have
[revalidated expanded-scope references](../data/evaluation/dev/expanded_questions.json),
including P19's full-corpus absence review. Cumulative
[version 1.7.0](../data/evaluation/dev/expanded_questions_v1_7.json) completes
all 120 records, including P81–P130, while preserving the seventy inherited
records and source pins. All 23 topic budgets are met; all 120 are dev.
All six agreed development retrieval metrics are implemented as
`annotated-evidence-v2` / report schema 4; the
[expanded retrieval comparison](EXPANDED_RETRIEVAL_COMPARISON.md) completed
on 2026-11-25. The subsequent targeted reference review creates version 1.8.0;
all saved rankings have been rescored with the revised shared annotations.
Further relevance review, final held-out selection and scoring
remain open. Using this set for tuning requires
a separate held-out thesis set. Missing attributes and
runtime observations use explicit editorial reviews; entity scans alone do not
establish their semantic unanswerability. No expanded answer comparison has run.

**Language decision (owner, 2026-11-05):** Development and held-out questions,
corpus/synthetic documents, prompts, answers, gold answers and rubrics will
be in English across all arms. Multilingual/cross-lingual retrieval is not
part of the required scope. The remaining protocol choices are still open.

## Evidence-policy development comparison — 2026-11-26

Compare `baseline`, `threshold` (maximum Qwen score >= 0.95) and `sufficiency`
independently on the same v1.8 raw questions and saved Qwen4B top-five whole
passages. The score gate retains all five on a pass. Sufficiency uses Luna,
`sufficiency_v1` and structured source quotes/missing facts; scores and gold
answers are excluded from its prompt. Only `sufficient` allows generation.
Python checks structure and literal source attribution, not semantic support.

The saved-ranking runner records decisions, inputs, prompt/settings/hashes,
raw response, usage, elapsed time and operational errors under `outputs/evidence/`.
It generates no final answers. Invalid/incomplete output or provider failures
stop the batch and must be counted separately from normal blocked decisions.
Baseline/threshold are offline; sufficiency requires explicit `--call-api`.

Begin live review with straightforward positives, multi-evidence positives and
hard negatives. Compare wrong passes and unnecessary abstentions against manual
evidence judgments; then assess final answers, partial answers and grounding
in a separate live generation check. Record checker latency, calls/tokens and cost
in addition to answer costs. A checker pass does not establish answer accuracy.
Do not mix a 5-to-10 expansion into this ablation. Freeze any chosen policy on
development data before a separate held-out test. The
[first three-question sample](EVIDENCE_CHECK_SAMPLE.md) is complete: two
sufficient and one insufficient model decisions. P05/P19's whitespace-only
quote failures were repaired and all three responses revalidated offline;
original reports remain unchanged. The score gate makes the same three
allow/block decisions. No winning policy is selected.
The subsequent owner-authorized eight-negative sample includes every known
unanswerable v1.8 question passed by the 0.95 gate. All eight are blocked by the
checker with valid outputs and source quotes; [results](EVIDENCE_CHECK_SAMPLE.md#gate-passing-hard-negatives--2026-11-26)
record selection pins, prompts, timing, usage and assistant editorial review.
This selected-negative diagnostic does not measure overall accuracy or false
rejections. The subsequent twelve-positive sample pre-reviews actual top-five
sufficiency before calls, four questions per source group. All model decisions
are sufficient; ten pass runtime checks and P36/P122 fail quote validation
(Markdown/capitalization). No case was retried or policy changed mid-sample.
Report both semantic decisions and operational blocking; do not drop the two
errors or count them as normal evidence abstentions. [Positive results](EVIDENCE_CHECK_SAMPLE.md#sufficient-context-positives--2026-11-26).
The later `source_span_v2` repair is a separate offline replay of all 23 saved
responses, not a new generation experiment. Only P36/P122 change against the
prior reviews; fourteen positives pass and nine negatives remain blocked.
Raw outputs and parsed model assessments stay unchanged; `verified_evidence`
contains exact recovered source substrings. Limited formatting recovery must
be unique and never proves semantic entailment. Preserve both original runtime
failures and the [versioned replay](EVIDENCE_CHECK_SAMPLE.md#offline-quote-alignment-repair--2026-11-26).
[Commands](COMMANDS.md#compare-evidence-policies-on-saved-rankings).

**Owner follow-up, 2026-11-26:** Keep 0.95 as a maximum-score question gate
before Luna sufficiency, accepting rejection below it. The combined condition
is now implemented as `threshold_sufficiency`; retain the three independent controls. Record gate
rejections and skipped checker calls separately from checker decisions/errors.
A passing gate keeps all five passages. The existing 120 saved rankings pass
all 100 answerable questions and 8/20 negatives at 0.95 (108 potential checker
calls), versus 100 and 13 at 0.90 (113 calls). These are score replays, not new
generation results or a guarantee on future questions. Final thesis settings
remain open.

Implementation verification reuses all 23 saved responses offline. The new
mode permits 14 positives and blocks 9 negatives, matching sufficiency-only;
P19 is gate-rejected without a checker call and 22 recorded responses are
reused. The real P19 CLI path also works without credentials/client creation.
No new model responses, DB access or generated answers are involved. Runtime
call-count/opt-in/error tests pass. Audit:
`outputs/validation/evidence-combined-20261126.json`.

The Enhanced answer function is now connected and offline-tested. It uses the
unchanged Simple answer prompt/settings with all accepted chunks. Normal
evidence rejection returns a fixed abstention; checker errors and incomplete
answers are operational failures. Checker and answer responses/usage remain
separate. `ok`/`outcome` describe execution, not correctness or grounding.
Enhanced tracing now passes offline and session-local DB tests with stubbed
retrieval/models; this is execution verification, not answer-quality evidence.
Checker and answer usage belong to separate LLM spans; validation parent time
includes the checker child and must not be added twice. The live runner's
P07/P30/P19 check completes one cited answer, one checker abstention and one
gate abstention, with three hosted calls and exact DB read-back. P07 matches
both recorded names and the negatives do not invent missing facts. This is
a selected execution/manual-review sample, not a paired accuracy comparison.
Simple/Enhanced now share deterministic `citation_labels_v1` membership checks
after completed generation. Unknown labels fail the workflow while preserving
raw text and provider status/usage; absent citations are allowed by this check.
It measures neither factual support nor citation completeness. Record the
validator version with each new run; retain older reports/trace statuses.
Offline replay validates fourteen saved answers and skips two fixed abstentions,
without new model responses or retrospective trace edits. The updated workflow
has a separate post-answer validation span with no LLM usage. Broader live
answer comparison and semantic grounding remain pending. The later tool-enabled
path is implemented for replica lag with model-stub/real-SQL tests below.

## Comparisons

- **Primary candidate comparison:** routed policy versus always-agentic on
  the same frozen questions. The acceptable answer-quality difference must be
  specified **before** examining final-test outcomes.
- **Other fixed policies:** always-simple and always-enhanced.
- **Approved diagnostic control:** LLM-only with no retrieved documents or DB
  tools; not an additional router target.
- **Question-type reporting:** direct document, multi-document, live-tool,
  document-plus-tool, and unanswerable. A single overall average can hide
  failures in the tool-dependent groups.
- Run all three arms on each frozen question in the evaluation runner; hosted
  APIs may be used. Here "offline evaluation" means outside live user traffic.
  The router must choose from
  allowed input signals only; it cannot inspect gold answers or arm outputs.

## Approved initial fixed-workflow comparison

**Owner decision, 2026-11-13:** Simple uses dense retrieval; Enhanced uses
dense + PostgreSQL full-text retrieval, RRF merge/deduplication and reranking.
Both document paths use one final-answer call. Enhanced's relevant tool calls
are controlled by predefined Python steps/conditions. Agentic details are
deferred; the full study's final protocol is still open. See the
[operational definitions](METHOD_DESIGN.md#approved-initial-simple-and-enhanced-design).

**Document-tool adapter, 2026-11-29:** Enhanced now invokes
`search_documents_v1` with query-only arguments and application-bound scope.
Offline parity tests preserve retrieval order/scores, whole passages and model
inputs. The trace records its definition/version, fixed Python selection and
one actual tool invocation with hybrid/reranking children; no model chose this
call. This adds logging overhead, not another inference step. Do not sum parent
tool duration with its child durations. No new quality benchmark or hosted
comparison ran; the 120-question set/settings and old reports are unchanged.

**Replica-lag preparation, 2026-11-29:** the [separate contract/cases](REPLICA_LAG_TOOL.md)
pin synthetic observation states and inventory/policy sources. One shared
question is evaluated against five alternative states (3/12/5/NULL/no row),
with evaluation-only expected tool results and criterion outcomes. These are
paired development cases, not five independent questions or quality results.
Keep fixture data outside the retrieval corpus and gold outside model inputs;
both Enhanced and Agentic must bind the same selected state for each case.
The raw-SQL importer/tool and optional tracing now pass offline and session-local
DB tests against all five reference outputs. Migration `0003` is now applied
and five states/four observations are imported; all five permanent-table read-only
tool calls match references. Tool-enabled runner support is now implemented;
one live state-b execution is verified below; broader state/model comparisons remain pending.
This verifies execution, not answer quality. Current v1.8 and document policies
are unchanged.

**Router V11 comparison, 2026-12-19:** Compare hybrid RRF top-ten reranking with
`Qwen/Qwen3-Reranker-0.6B`, evidence transfer, coverage-based
routing, requirement source/gap handoff and the same-call answer-completeness
policy with saved V10 attempts.
Use the 38 diagnosed failures and matched successful controls first. Record
coverage assessments, reused chunk IDs, tool calls and rejected arguments,
actual answer quality, abstention, and total tokens/cost and latency including
the initial reranking span and larger routing input. The bundled changes estimate the candidate's overall
effect; separate ablations would be needed to isolate their contributions.

**Joint-answer V11 comparison, 2026-12-19:** Use the same 14 questions and
evidence policy to compare V11's one-request Simple path with the completed
two-request V11 run. Record correctness, call counts, conditional repairs,
fallbacks, API cost and latency, then evaluate the selected policy on all
200 development questions. The joint-policy launcher runs only Router;
compare to the archived fixed-workflow attempts on the same question IDs.

**Router V10 comparison, 2026-12-18:** Compare conditional answer repair with
the completed V9 and standalone 40-question runs. Reuse the exact question
IDs and frozen resources. Count total model and repair requests, fallback
frequency, answer completeness, semantic abstention, latency and API cost.
Use the unchanged question requirements for grading. Test false sufficiency
and technical-error rejection separately. The 40 cases are development cases.

**Tool validation update, 2026-12-18:** Separate the limit of three unique
Enhanced candidates from the limit of three independent calls. Multiple
arguments to a single candidate are valid; identical function/argument pairs
are duplicate calls. Agentic plan-parameter dates can ground subsequent backup
lookups. Preserve the previous run records and report the new selector prompt
and argument-evidence versions with new live results.

**Tool-selection decision, 2026-11-29:** the owner approved hybrid retrieval
over tool cards with at most **three distinct enabled tool candidates**, followed
by one Luna selection/argument pass and Python execution. Document context stays
at five chunks. Test discovery separately: required-tool Recall@3 and complete
required-tool-set coverage, allowing alternative valid sets. Report no-tool cases
separately instead of assigning recall to an empty reference set. Also measure
final selection/argument correctness, unnecessary/invalid calls, answer quality,
selector usage and end-to-end cost/time. Keep the existing 120 document questions
unchanged and prepare separate tool-development references.
These [v1 references](../data/evaluation/dev/tool_retrieval_questions_v1.json)
are now prepared: 32 questions (dataset v1.1.0) over the ten-card catalog, scored on required
tools with optional tools unpenalized and out-of-scope cases reported separately.
T32 adds deployed column-type lookup; the original 31 records are unchanged.

On 2026-12-01 all ten card descriptions were embedded locally with the pinned
Nomic adapter; complete inputs, prefix/hash identity and normalized finite
768-dimensional vectors were verified. The saved artifact includes the eight
planned descriptions only for diagnostics. This is embedding preparation, not
a retrieval/selector score or tool execution. The separate table now holds all
ten saved vectors, with provenance/read-back and identical reimport verified.
The first [tool retrieval diagnostic](TOOL_RETRIEVAL.md) is now complete on the
unchanged 32 references: thirty required-tool cases and two no-tool cases. Over
all ten cards, full required-set @3 is 27/30 dense, 26/30 full-text and 28/30 RRF;
macro required-tool recall is 95.00%/90.56%/96.67%. RRF misses T16/T17, with
`search_documents` fourth. Gold is used only after discovery. No-tool cases are
ungraded here; missing-input cases measure discovery, not argument correctness.
Unavailable required tools are reported/excluded when testing enabled-only
scope. Live selection/execution/answer quality and the all-tools-present selector
comparison remain pending. These are development scores, not held-out evidence.

**Recorded-plan development checks, 2026-12-05:** the separate
[nine-case set](../data/evaluation/dev/query_plan_questions_v1.json) covers
nested plans, fixed parameters, state changes, missing records, missing/unknown
IDs, index-plus-plan evidence and cost-unit interpretation. All cases passed
with model stubs and real SQL. Local discovery with catalog v1.3.0 found the
required set at three for seven tool-required cases. No-call cases are separate.
Live EQ04/EQ08 passed with independent trace read-back. The plans are authored
synthetic examples. See [results](EXPLAIN_QUERY_TOOL.md#live-verification--2026-12-05).

**Backup-run development checks, 2026-12-05:** a separate
[ten-case set](../data/evaluation/dev/backup_run_questions_v1.json) covers job
outcomes, lateness, integrity, running/missing records, changed state and
missing arguments. The full set passed with model stubs and real SQL. Local
hybrid discovery found the required tool at three for all eight call-required
cases. No-call cases are separate. Keep live wording variants and the observed
job-identity retrieval miss explicit. See [results](BACKUP_RUN_TOOL.md).

**Source-context comparison, 2026-12-06:** replayed the original failed BK02
selection with its exact five chunks and verified source identity metadata.
The original proposed call now passes grounding. Two prior successful calls
and results also matched offline. One real Luna follow-up used the unchanged
question and retrieved chunks and correctly reported a 12-minute delay.
Record the enriched source metadata and its hashes as an experimental input.
This is a matched development case for one pinned source. See
[verification](SOURCE_CONTEXT.md#verification--2026-12-06).

**Table-statistics checks, 2026-12-06:** the separate
[ten-case set](../data/evaluation/dev/table_statistics_questions_v1.json) pins
three synthetic states, supporting plan/index fixtures and the inventory.
ST01/ST05 reuse the same question under different states. Unknown, zero and
missing values remain separate; ST09/ST10 require two tools. All ten passed
model-stub/real-SQL checks. Actual local dense/full-text/hybrid each covered
the full required set at three for nine tool-required cases. ST07 is separate.
One live ST09 answer with all seven capabilities available correctly cited
80000 table-estimate rows and 24 plan-output rows; twelve spans matched read-back.
This does not establish broad answer quality. Keep these cases outside the
existing 120-question and 32-question sets. The current implementation scope may
stop at seven tools; three extra cards are optional. See
[results and interpretation limits](TABLE_STATISTICS_TOOL.md).

**Current runtime, 2026-12-03:** `enhanced_tools_v2` keeps the 0.95 document gate
and sends assembled sources directly to answer generation. Keep the v1 results
below separate. A comparison of final answers with and without the checker
remains pending.

**Tool-enabled condition, 2026-12-02:** version `enhanced_tools_v1` preserves
the old document-only controls and the unchanged 32-question all-card report.
Document search runs once and is excluded before additional-tool SQL limits.
The 0.95 gate applies only to document context; tool discovery and execution
continue after document rejection. One Luna selector proposes up to three distinct
calls; the whole batch is validated before selection-order execution. Joint
sufficiency follows actual results and supports tool-only answers. Do not treat
the old discovery report as an integrated-workflow score or silently rescore its
`search_documents` references. Record completed workflow capabilities separately
from newly retrieved candidates.

**392 offline and 62 temporary-table DB tests pass** with stubbed models and
actual SQL/traces; these establish functional behavior, not answer quality.
No hosted request ran for that implementation increment. The subsequent
owner-authorized live check now passes on one raw lag question in state
`atlas-lag-v1-b`: actual SQL returned 12 seconds, joint sufficiency accepted
literal S6 evidence and the answer cited S6. All three hosted requests and twelve
spans match independent DB read-back. This is an execution check, not answer
accuracy or a selector benchmark. A subsequent raw field-lookup question also
passes live: max Qwen 0.665411 fails the unchanged 0.95 gate; selector documents
are empty and checker/answer receive only the actual tool result, S1. Requested
observation ID/time/12-second value and citation match the frozen record. Three
hosted requests and twelve spans pass independent read-back. These different
questions provide targeted branch coverage, not a paired quality/latency estimate.
The same raw field-lookup question was then checked in NULL/no-row states d/e,
changing only the bound state. Actual results were unavailable/not_found; checker
decisions partial/insufficient caused normal abstention with no final generation.
No numeric measurement was fabricated. Four hosted calls and twenty successful
spans pass independent read-back; previous DB rows/protected inputs are unchanged.
This is a small state-sensitive development check, not an accuracy estimate.
No experiment setting changed. [Recorded results](ENHANCED_TOOLS.md#live-nullno-row-checks--2026-12-02).
Concurrency/dependent planning and eight planned capabilities remain later work.
An all-tools condition remains a separate proposed diagnostic. Keep state,
permissions and concurrency budgets comparable across workflows; measure batch
wall time rather than adding overlapping spans.

Hold corpus/snapshot/chunk state, dense embedding settings, generator/settings,
answer prompt and maximum context token budget constant across the fixed arms.
Measure the actual context tokens, retrieval/reranking latency and final-answer
quality; do not assume the extra retrieval stages improve quality or cost.

Use dense-only → hybrid-only → hybrid + reranking as development ablations.
The primary Simple/Enhanced comparison measures the combined enhancement;
component-level claims require the corresponding ablation. These conditions
do not create extra primary workflows. P01–P06 are initial development checks,
not a sufficient final benchmark or a held-out set.

Record retrieval variant, candidate/context counts, fusion settings and
reranker identifier/settings with the existing per-run records. Luna is the
initial generator client; Qwen3-Reranker-4B is selected. Final experimental
budgets/settings remain open. Future additions
must be versioned and assessed on development data before freezing final tests.
Tool-dependent cases still need fixtures/contracts and their separate reporting;
the document-path decision does not finalize the future tool workflow.

## Implemented development retrieval diagnostic

The owner approved checking P01–P06 at 5/10/20 on 2026-11-14.
[check_retrieval.py](../scripts/check_retrieval.py) now validates the pinned
references, retrieves each unchanged raw question once across the selected
index and records annotated evidence ranks/cutoff IDs with run provenance.
Two locked real-model runs matched. These are annotation-ID diagnostics,
not semantic correctness grades, finalized recall definitions or a held-out
experiment. Valid alternative evidence remains relevant. The cutoff sweep
does not choose a production context budget or change the five-result baseline.
See the [development results](../data/evaluation/dev/README.md#repeatable-retrieval-checker).

The Atlas diagnostic was subsequently run on 2026-11-18 with explicit
`--dataset` and an exact index/snapshot/chunk/input scope check. All six positive
annotations across P07–P09 rank within the first three. P19 has no positive
evidence score; its returned Atlas policy text does not establish a Boreal
limit. This is a 12-chunk development check, with no answer/abstention grading
or LLM-only comparison. See the
[Atlas results](../data/evaluation/dev/README.md#atlas-retrieval-diagnostic--2026-11-18).

The [full-text development check](FULL_TEXT_RETRIEVAL.md) was completed on
2026-11-23 using the same pinned question/index pairs. Initial plain AND
returned no candidates in all eleven state observations; those reports are
preserved. English OR over normalized raw-question lexemes was then selected
on development data. At five results, P05 has 2/3 annotated evidence records
versus dense 0/3; other top-five counts match, although individual ranks can
worsen. No gold terms, query rewrite, RRF or answer generation were used.
P19 has no positive evidence score. P08's two states are related variants,
not independent test questions. This does not freeze the lexical policy,
establish general recall/answer quality or tune a held-out protocol.

The later [RRF development check](HYBRID_RETRIEVAL.md) uses equal method
weights, `k=60` and 20 candidates per method, selected before the live runs.
It combines unchanged raw-question results in the same pinned index scope.
P05 has 1/3 annotations at five and 2/3 at ten, versus dense 0/3 and full-text
2/3 at five; other top-five counts match. E3 is outside both candidate windows.
The mixed result is preserved without parameter retuning. Every fused score,
source rank and union was reconstructed from the saved component reports.
These are development defaults, not final thesis budgets or proof that fusion
improves answer quality. Reranking and answer-level comparisons follow later.

### Expanded development measurements — 2026-11-24

The owner authorized adapting the diagnostic to all 120 questions. The initial
reports used schema **3** and measurement version **`annotated-evidence-v1`**, with fixed
cutoffs **5, 10 and 20**. The dataset remains version 1.7.0; question text,
source state and retrieval settings are unchanged. These definitions govern
the next development comparison, not the final thesis scoring protocol.

For an answerable question, let `G` be the set of distinct annotated chunk IDs
and `R_k` the chunk IDs in its first `k` returned results:

| Report field | Definition |
| --- | --- |
| `evidence_chunk_recall_at_k` | `len(G & R_k) / len(G)`. Several evidence records in one chunk count once. This is annotated-chunk recall, not exhaustive semantic recall. |
| `requirement_ranks` | First rank at which the annotated support for each required claim is available. For `any`, the earliest returned supporting record suffices; for `all`, every selected record must be available, so use their latest rank. Missing necessary support gives `null`. |
| `requirements_supported_at_k` | Requirement IDs whose support rank is at most `k`. Two records from the same retrieved chunk can support an `all` requirement. |
| `requirement_coverage_at_k` | Supported requirements divided by that question's total requirements. This measures available annotated support, not whether an LLM expressed the claim correctly. |
| `summary.mean_evidence_chunk_recall_at_k` | Arithmetic mean of per-question annotated-chunk recall over answerable questions only. |
| `summary.mean_requirement_coverage_at_k` | Arithmetic mean of per-question requirement coverage over answerable questions only. Each question has equal weight. |
| `summary.all_requirements_supported_rate_at_k` | Fraction of answerable questions whose requirement coverage is 1 at `k`. |

Empty returned results give zero coverage for an answerable question. If fewer
than `k` chunks return, use that actual prefix without padding. A rank of `null`
means absent from the method's returned candidate set, not absent from the corpus.
The existing RRF candidate cap remains 20 per component; this measurement change
does not broaden its search or change Simple's five-chunk context.

The 20 unanswerable questions have `null` recall/requirement coverage and no
positive denominator. They remain separate records with their bucket, missing
fact/absence review and full returned ranking. Related text is not a retrieval
failure, nor does an empty result prove successful abstention. Answer-level
abstention and unsupported-claim grading require a later generation check.
An all-negative report has `null` positive means rather than zero or 0/0.

For positives, `alternative_evidence_review` lists returned, unannotated chunk
IDs at each cutoff with status `not_reviewed`. Unannotated does not mean wrong;
the existing annotations are not exhaustive. Open candidate text from the
pinned local chunk files and review it against the required claims. Save manual
notes separately with dataset/report hashes, question/chunk IDs, supported
requirement IDs and reasoning; keep raw reports unchanged. Review candidates
across all methods consistently. An accepted reference addition needs a new
annotation version and the same rescoring across methods; this script does not
automatically accept alternatives or infer semantic sufficiency from keywords.

Old `evidence_ranks` and `evidence_hits_at_k` remain for reference-ID inspection;
they are not deduplicated metrics and must not be averaged as chunk recall.
Old reports are preserved. Reports also retain question type, primary bucket
and scenario family for later grouped review. Measurement version and the
SHA-256 of this document join the existing dataset/code/index provenance.
No live expanded comparison ran while implementing these measurements.

### Agreed metric extension — 2026-11-24

The owner agreed to retain six development retrieval-quality metric types,
each reported at **5, 10 and 20**, plus retrieval elapsed time separately.
The intended comparison table therefore has **18 quality scores per method**;
latency is a seventh measurement type, not another cutoff-based quality metric.

Implementation status below is current as of 2026-11-25.

| Quality metric | Implementation status | Purpose |
| --- | --- | --- |
| Annotated-chunk recall | Implemented | Fraction of distinct reference chunks retrieved. |
| Requirement coverage | Implemented | Fraction of required claims with available annotated support under any/all rules. |
| All-requirements-supported rate | Implemented | Fraction of answerable questions with complete required-claim support. |
| Precision | Implemented 2026-11-25 | Fraction of the fixed top-k positions occupied by distinct reference chunks. |
| MRR | Implemented 2026-11-25 | Average reciprocal rank of the first reference chunk within the cutoff. |
| nDCG | Implemented 2026-11-25 | Ranking quality relative to the ideal reference ordering, rewarding reference chunks near the top. |

Recall and claim support remain the main evidence-availability measures;
Precision, MRR and nDCG are complementary diagnostics. MRR alone cannot show
that every claim of a multi-evidence answer is supported. Retrieval elapsed
time is already recorded per question. Saving the agreement on 2026-11-24 did
not change code; the extension was implemented on 2026-11-25 as described below.

Initial new scores must be labeled **reference-based**: current positive
annotations do not enumerate every valid passage. An unannotated chunk is
unjudged, not automatically semantically irrelevant; annotation gaps can affect
all these metrics. Start with binary reference relevance for nDCG; graded
relevance labels are not prepared. The 20 unanswerable questions stay outside
positive-quality averages, with separate context/answer-level review.

**Resume order:** check the live index scope and run dense/full-text/RRF with
the implemented six metrics on the same 120 raw questions
and 151-chunk index. Review alternative evidence consistently across methods;
version accepted reference additions and rescore all methods against the same
labels. Preserve raw reports. No new LLM calls are needed to compute the metrics.
Final held-out selection, semantic judging and thesis scoring remain open.

The [local-paper metric review](RETRIEVAL_METRIC_REVIEW.md), completed on
2026-11-24, recommends keeping this six-metric plan for the first comparison.
MAP@K is optional; paper-specific Hits/completeness definitions are not
interchangeable with ours. Consistent alternative-evidence judgments and
grouped results take priority over adding more metric names. These review
recommendations add no metrics or implementation changes.

### Implemented ranking metrics — 2026-11-25

`check_retrieval.py` now writes schema **4** with measurement version
**`annotated-evidence-v2`**. The original three metric definitions, raw inputs,
cutoffs, corpus/index scope and retrieval settings are unchanged. Old reports
remain immutable. No dependency or database schema change is needed.

Use the same set `G` of distinct annotated chunk IDs. An unannotated chunk is
not counted as a reference hit; this is a reference-based scoring convention,
not a semantic irrelevance judgment. Duplicate evidence records never give a
chunk extra gain. With one-based returned rank `r`, binary relevance is 1 for
reference chunks and 0 otherwise in these calculations.

| New per-question field | Formula / rule | Batch summary |
| --- | --- | --- |
| `evidence_chunk_precision_at_k` | `len(G & R_k) / k`, always dividing by the requested cutoff. | `mean_evidence_chunk_precision_at_k` |
| `reciprocal_rank_at_k` | `1 / r` for the first reference chunk if `r <= k`; otherwise 0. This is reciprocal rank for one question, not MRR yet. | `mean_reciprocal_rank_at_k` is MRR@k. |
| `ndcg_at_k` | `DCG_k / IDCG_k`, with `DCG_k = sum(1 / log2(r + 1))` over reference hits at ranks `r <= k`. `IDCG_k` puts `min(k, len(G))` reference chunks at consecutive ranks starting at 1. | `mean_ndcg_at_k` |

Short results are not padded with fake chunks. Precision nevertheless uses
fixed `k`: two returned reference chunks yield P@5 = 2/5. If those are all
reference chunks and occur at ranks 1 and 2, recall and nDCG can both be 1.
IDCG uses the total unique reference count, not only the hits returned, so
missing references do not artificially make nDCG perfect. At a cutoff below
the total reference count, IDCG is limited to that cutoff.

An answerable question with no returned references has zero for all three new
scores. A reference beyond the cutoff contributes nothing at that cutoff.
The 20 unanswerable questions have `null` values and are excluded from positive
means; all-negative batches have `null` means. Every answerable question has
equal weight. The five mean fields plus all-requirements-supported rate give
six quality summaries at three cutoffs: 18 scores per method. Retrieval elapsed
time remains a separate per-question observation.

Twenty-three diagnostic unit tests passed, including hand-calculated examples,
rank/cutoff boundaries, duplicate references, short/empty results, ideal-gain
normalization and negative exclusion. All 120 questions also passed fixture
checks through each method, without a model or DB. These are implementation
checks, not measured retrieval results. The subsequent measured run is recorded below.

### Expanded retrieval run — 2026-11-25

Dense/full-text/RRF each retrieved all 120 raw version-1.7.0 questions from
the same exact 151-chunk index, with the definitions and settings above frozen.
All six metrics at 5/10/20 were independently recomputed. Positive means cover
100 answerable questions; 20 negatives remain unscored. Full reference support
at five is 80/60/77 of 100 for dense/full-text/RRF; at twenty it is 87/90/96.
These are annotated-support results, not answer accuracy or final-study estimates.

The [comparison record](EXPANDED_RETRIEVAL_COMPARISON.md) preserves raw report
hashes, descriptive timing, group results and targeted alternative-evidence notes.
No source, question, reference or retrieval setting changed. P108/P116 have
proposed requirement corrections; other questions have candidate equivalent
passages. They were unapplied in the original run. The subsequent version-1.8
review and common rescoring are recorded below; original rankings stay frozen.
No Luna call or trace write ran; all DB table fingerprints were preserved.
The reports pin this protocol's pre-run hash; subsequent progress edits are
documentation changes, not retroactive measurement changes.

### Reference revision and offline rescoring — 2026-11-25

[Version 1.8.0](../data/evaluation/dev/expanded_questions_v1_8.json) preserves
the 120 raw questions, source state, bucket/family labels and twenty negative
records. An alignment screen covered all 120; twelve questions received
targeted source-backed corrections. Ten equivalent evidence records were added,
three unasked/redundant records removed, two comparisons made optional and one
compound guarantee requirement separated into two necessary claims. Counts are
251 requirements and 202 evidence records; the schema/formulas remain unchanged.
The [change record](../data/evaluation/dev/reference_review_v1_8.json) explains
every accepted span and before/after requirement. No automatic semantic acceptance
or exhaustive pooled judging is claimed; this is a single-editor development review
informed by observed retrieval results.

`python -m scripts.rescore_retrieval` validates the revised dataset and its pinned
parent, requires unchanged queries/scope/negative records, and applies the same
measurements to saved ranks. It writes a new schema-1 `retrieval_annotation_rescore`
report with parent-report/revised-dataset hashes and measurement version
`annotated-evidence-v2`. Original queries, rankings and timings remain unchanged;
no DB/model access or new timing run occurs. Raw reports are immutable.

The [rescored comparison](REFERENCE_REVIEW.md) gives full support @5 of 83/65/82
and @20 of 88/95/100 for dense/full-text/RRF. These changes result from labels,
not improved retrieval execution. Individual recall/ranking scores can decrease
when references are added or redundant references removed. Equivalent reference
passages need not all be retrieved to support every required claim. RRF's 100/100
at twenty is complete annotated support on this development set; answer accuracy,
abstention and held-out performance remain unmeasured here.

### Qwen4B development feasibility probe — 2026-11-25

The local MPS/float16 probe uses unchanged saved RRF top-20 candidates and
version-1.8 references. P05 (known difficult PostgreSQL), P07 (Atlas lookup),
P27 (combined evidence) and P19 (unanswerable) were selected before inference
to exercise the path, not estimate general quality. Only raw question text,
heading paths and whole chunk bodies enter scoring. All candidates and source
fields are retained, with original RRF ranks, new scores and measured times.
The same six metrics at 5/10/20 apply; P19 remains outside positive means.
No score threshold, generator or workflow change was selected. The
[probe results](QWEN_RERANKER_SETUP.md#saved-candidate-probe--2026-11-25) precede
the complete 120-question comparison. Original baselines remain immutable.

### Paired Qwen0.6B/4B development check — 2026-11-25

The owner requested the smaller Qwen model after requiring reranking below
10 seconds per question. Both models used the same four selected questions,
saved top-20 candidates, raw input token sequences, version-1.8 labels, native
scorer, dependencies, MPS/float16 and batch size one. A fresh 4B run reproduced
the historical ranking. Cold-process model loading is recorded separately;
scoring includes first inference without a separate warm-up. The
[paired result](QWEN_RERANKER_COMPARISON.md) shows lower latency with a P05
support loss. These four observations do not estimate p95, held-out quality
or answer accuracy. No threshold or final protocol was selected in that paired
probe. The later owner decision above selects 4B and makes full-set 0.6B testing
optional; the historical probe does not imply a full-set 0.6B comparison.

### Batch-four preparation — 2026-11-25

The probe's batch size is now explicit (default 1). Batch-four inputs retain
the same question text, whole documents, candidate order and per-pair scores;
left padding, attention masks and position IDs isolate the inputs. Schema-2
reports record batch size and actual question time; per-pair times are null
when not individually measured. A native P05 verification preserved all ranks
but took 46.36 seconds versus the earlier 30.85-second batch-one observation.
This is one correctness/runtime check, not evidence that batching is faster.
Four-question and full-set batch-four measurements remain unrun.

## Candidate final-study metrics and definitions to finalize

**Tool-catalog direction, 2026-11-29:** the owner requests at least six and is
considering ten shared tools. The [catalog proposal](TOOL_CATALOG.md) separates
tool availability from actual calls, decision rounds, context growth and
serial/parallel execution. Extend tool-use records accordingly; these metrics
and fixtures are not implemented yet. A possible six-versus-ten comparison
must keep common questions solvable with the same first six and make the extra
four unnecessary/non-substituting for those cases. Extended-capability questions
are a separate set. Preserve the existing v1.8 document questions and record
new tool-state answerability under a separate version. This is a proposed
development ablation, not a frozen final experiment or a claimed result.

| Metric | Proposed measurement | Decision still open |
| --- | --- | --- |
| Answer quality | Manually verified answer/rubric; record each arm's raw answer and judgment per question. | Binary correctness versus graded rubric; annotator/judge procedure; acceptable quality margin. |
| Evidence use | Compare cited document IDs and tool result IDs with verified required evidence. | How to score partially sufficient evidence and valid alternative sources. |
| Tool behavior | Log tool name, arguments, result, call order, and whether the call was useful/necessary. | Annotation rules for multiple valid tool paths. |
| Monetary cost | Sum billed LLM input/output, router calls, and paid tool/API calls per query; record price version. | Treatment of local compute, embeddings, and shared ingestion cost. |
| Latency | Wall time from question receipt through router and selected workflow to final answer; also report component times. | Warm-up, concurrency, network variability, retry and timeout rules. |
| Router decision | Compare selected arm with the set of arms meeting the quality criterion at lowest measured cost, for analysis only. The [oracle diagnostic](ORACLE_ROUTER_ANALYSIS.md) is implemented for the 200 saved questions. | Final-study inclusion; never use test labels as runtime inputs. |

Report quality, cost, and latency separately before combining them into any
single score. A cost saving is meaningful only alongside the measured quality
change. No result or target percentage is assumed here.

**Thesis scope, 2026-12-09:** evaluate PostgreSQL and Atlas technical questions.
Include technical insufficient-evidence cases to assess abstention. Greetings
and casual conversation are outside the evaluation datasets and runtime requirements.

## 30-question workflow development comparison

Run Simple, Enhanced, Agentic (five model calls at most), and the current Router
against the same [30-question manifest](../data/evaluation/dev/workflow_pilot30_v1.json),
document index, and frozen Atlas tool states. Keep the original 20 in order
for paired comparison with the earlier pilot. Ten additions cover PostgreSQL
and combined document evidence, a direct tool lookup, two document-plus-tool
comparisons, three dependent tool scenarios, and two insufficient-evidence
cases. The full batch has 24 answerable and six insufficient-evidence cases.
Compare the old and new runs on the original 20 IDs, and report the 30-question
result for the new sample separately. The run remains development evidence.
The first completed 30-question run used `router_v2`.

- **Answer quality:** review each response against the listed requirements.
  A complete answer or correctly explained abstention earns 1. Partial,
  unsupported, incorrect or failed responses earn 0. Accept alternative
  evidence when it supports the same requirements. Report accuracy overall and
  counts by question group.
- **Abstention:** the positive class is insufficient evidence. Judge whether the
  response withholds the requested unknown fact from its text, even if the
  trace says it answered. Count failed attempts as neither correct answers
  nor abstentions. Report precision, recall, and F1 using the manifest labels.
- **Runtime:** report median and nearest-rank p95 end-to-end latency per policy
  after shared model setup. Report recorded model, retrieval, reranking, and
  sandbox tool span durations as diagnostics. Span durations describe measured
  steps and can overlap with the wall-clock timing and Router overhead.
- **Cost and tool behavior:** report model request counts and distribution,
  token usage, recorded-price and uncached API estimates, tool calls by name,
  validation rejections, execution errors, and failed workflow attempts.
  Report Router selections and its separate model-call time and cost. The
  routed totals already include the Router.

The six chunk-ranking metrics apply to the separate annotated document
retrieval comparison. The 30-case batch evaluates answer and routing behavior,
including cases whose reference evidence comes from sandbox records.

## Router v2 and v3 prompt comparison

The [development manifest](../data/evaluation/dev/router_v2_v3_dev_v1.json)
combines three previously missed questions with six new contrast cases.
Measure target-route agreement and final-answer correctness separately, since
multiple workflows can answer a question completely. Measure decision latency
and full request latency separately, excluding shared model setup. Both versions
use the raw question, the same model, the same frozen source states, and the
same downstream workflows. Alternate which version runs first within a pair.
These nine answerable cases focus on routing and provide no abstention-positive
sample.

The [three-version development manifest](../data/evaluation/dev/router_v2_v3_v4_dev_v1.json)
uses two questions for each routing pattern: single document lookup, an
independent tool or evidence lookup, and dependent lookups. It includes
three reused cases and three new questions. Run all three Router versions
with the same frozen state and rotate their order per question. Record route
agreement, full answer correctness, decision latency, end-to-end latency,
and estimated API cost. Score the reused cases and new cases separately
when interpreting results.

## Narrower Enhanced rule comparison

Compare v3 and v5 on six common development questions with the same models,
sources, and downstream workflows. V5 changes only the document-only
boundary of the Enhanced rule. Keep v3's examples for this comparison.
The [manifest](../data/evaluation/dev/router_v3_v5_dev_v1.json) includes two
single document lookup cases, one case that needs two distinct document facts,
one direct recorded-fact lookup, and two dependent tool cases. The
initial-inspection case targets Simple in this comparison because the earlier
live Simple answer met all its requirements. Trace and score both prompts
with alternating order; report selected routes, full answer correctness,
decision timing, and end-to-end latency. The two new questions are development
checks.

## Full 120-question development comparison

The owner confirmed that the [existing v1.8 questions](../data/evaluation/dev/expanded_questions_v1_8.json)
are part of the broader workflow evaluation. The set has 100 answerable and
20 unanswerable questions under its annotated document scope. All 120 have
retrieval results. The completed 30-question workflow pilot used 23 of these
questions and seven supplemental sandbox cases.

First audit the requirements and answerability against the common frozen
document index and tool states. Record alternate or additional tool evidence
in a separate workflow reference manifest when the available evidence changes
what a complete answer can establish. Keep the v1.8 questions and document
references versioned for the retrieval comparison.

Then compare Simple, Enhanced, Agentic, and Router v5 on the same 120
questions. Report final-answer correctness, abstention, latency, and estimated
API cost by workflow and question group. Report specialized tool and dependent
cases alongside this development comparison. A later held-out set measures
generalization beyond the development material.

## Proposed 200-question final comparison

**Matched V10 development comparison, 2026-12-18:** The owner requests a
fresh run of all four workflows on the existing 200 questions. Use
`v10-all` with the two-route V10 policy, matching status-mode standalone
Simple and Agentic, and current standalone Enhanced. Keep the split rerankers
(0.6B Enhanced, 4B Agentic), source scope, and grading requirements. Report
full correctness, abstention F1, runtime, token usage, API cost, tool calls,
initial and final route distributions, and fallback and repair counts. The
200 cases have already informed development; the new run is a development
comparison. The [launcher](COMMANDS.md#run-all-four-current-workflows-on-the-200-question-set-router-v10)
is prepared, with hosted execution pending.

The 200-question standalone Enhanced comparisons and 24-question fixed-route
reranker experiment are recorded in [Qwen reranker results](QWEN_RERANKER_COMPARISON.md).
Report both model sizes, including accuracy, abstention, API usage and latency.
The next full routed comparison uses Enhanced 0.6B and Agentic 4B, with
the same question manifest and grading requirements as the saved v6/4B run.

The evidence-aware v7 candidate adds an initial top-five dense retrieval
to the routing decision. Compare it with v6 using the same 0.6B Enhanced
and 4B Agentic profiles, evidence checklist, direct fallback, and questions.
Report routing choices, accuracy, abstention, total API cost including preview
tokens, and total latency including pre-retrieval. The initial retrieval
time and candidate IDs are recorded in the trace configuration.

After the v7 run, the owner requested a two-route evidence-aware candidate.
Compare v8 with v7 and Always Agentic on the same questions. Both evidence-aware
variants use the same preview size and one possible Agentic fallback. Only
v7 can select Enhanced.

V9 keeps v8's routing prompt and introduces the reviewed structured answer
policy, deterministic calculations and evidence-preserving fallback. First
evaluate the [29 diagnosed failures](ROUTED_FAILURE_ANALYSIS.md) as a targeted
development diagnostic, including false/necessary fallbacks, repeated calls,
answer correctness, abstention, API requests, cost and latency. The full
200-question comparison and fresh final evaluation remain separate.

The owner proposed adding 80 questions to the existing 120 and reporting
metrics across all 200. Use the same questions and frozen source states
for Simple, Enhanced, Agentic, and Router v5, for 800 workflow attempts.
Compute the combined metrics from the per-question results. Also report
the existing 120 and the new 80 separately, so the new cases show how the
workflows generalize. Reserve the new cases for evaluation after fixing
the prompts and grading rules.

Proposed allocation for the 80 additions:

| Evidence requirement | Questions |
| --- | ---: |
| Single document lookup | 10 |
| Evidence across documents | 10 |
| Direct sandbox tool lookup | 15 |
| Document evidence and tool result | 15 |
| Dependent tool or retrieval steps | 15 |
| Insufficient evidence in the fixed document and tool scope | 15 |

Write the answer requirements and verify their evidence against the common
frozen source state before running the workflows.

Prepare the additions in batches of 20. The
[first batch](../data/evaluation/heldout/workflow_expansion_batch_01.json)
contains `N001`–`N020`, with three single document, two multi-document,
four direct tool, three document-plus-tool, four dependent-tool, and four
insufficient-evidence questions. The
[second batch](../data/evaluation/heldout/workflow_expansion_batch_02.json)
contains `N021`–`N040`, with two single document, three multi-document,
four direct tool, four document-plus-tool, four dependent-tool, and three
insufficient-evidence questions. The
[third batch](../data/evaluation/heldout/workflow_expansion_batch_03.json)
contains `N041`–`N060`, with three single document, two multi-document,
three direct tool, four document-plus-tool, four dependent-tool, and four
insufficient-evidence questions. The
[final batch](../data/evaluation/heldout/workflow_expansion_batch_04.json)
contains `N061`–`N080`, with two single document, three multi-document,
four direct tool, four document-plus-tool, three dependent-tool, and four
insufficient-evidence questions. The four batches meet the full allocation
and complete the 80 additions.

Each case carries a reference answer and explicit scoring requirements.
Document evidence points to an indexed snapshot and chunk. Tool evidence
identifies a call and the fields verified against the frozen state. The
manifest pins the shared source scope. These annotations are for scoring;
only the question is passed into the workflow. The batch uses the same
corpus and sandbox states as development, with new questions reserved for
the final comparison.

The [combined manifest](../data/evaluation/workflow_comparison_200_v1.json)
contains all 200 original question texts and IDs. It pins the shared document
index, the state and fixture checksum for each of the six sandbox tools, and
the five input manifests by checksum. Each case carries its split and grading
requirements. The audit retained all 20 development abstention labels. P29 accepts the documented
planner estimate as additional context while requiring acknowledgment that
the exact count is unknown. P127 distinguishes a recorded plan for customer
42017 from the requested plan for customer 42. Negative cases record the gap
in the combined source scope.

Replay reports overall and per-split correctness, abstention, API usage, cost,
latency, and Router overhead from the saved attempts. Recompute each split
from its own attempts, including percentile and F1 calculations. Before the full
run, confirm the final judgment procedure on saved answers and freeze prompts,
settings, and reference versions.

For runs using the [December 14 recovery policy](STATUS.md#agentic-tool-limit-recovery-and-api-retry--2026-12-14),
count each API retry as a request and include its time in the workflow and
Router timing. Apply the same retry policy across the four workflows. Preserve
the original matched run captured before the recovery policy.

For Router comparisons, report the number and percentage of questions routed
to Simple, Enhanced, and Agentic overall and by split and evidence group.
Report routing overhead and end-to-end latency and cost against the fixed
workflow baselines. Evaluate any savings alongside the quality difference.
The [Router v5 analysis](ROUTER_EVALUATION.md) records these diagnostics and
compares incorrect routed answers with standalone attempts for the same
question.

## Per-run result record

The [offline evaluation replay](COMMANDS.md#replay-a-saved-evaluation) derives
policy totals from saved per-question judgments and measured usage. All four
policies must cover the same question IDs. Model calls with missing usage leave
that policy's cost estimate unknown. Router usage is included in routed totals
and also reported separately. The offline replay has been verified on 24
development records. The [batch command](COMMANDS.md#run-an-evaluation-batch)
captures raw attempts against one fixed document, tool, and sandbox state.
Judgments are recorded separately and joined by policy and question ID. The
[live P01 check](STATUS.md#live-evaluation-batch-check-p01--2026-12-11) verified
capture, trace read-back, and offline scoring across all four policies. The
final judging criteria remain open.

**Development material, 2026-11-06:** P01–P06 have
[verified reference answers and pinned evidence](../data/evaluation/dev/README.md).
The evidence checker validates references/integrity, not answer correctness
or retrieval performance. These annotations do not finalize the scoring
rubric. This describes the annotation-preparation step; later Simple/LLM-only
development runs are recorded below. P07–P09/P19 now have a separate verified
Atlas subset; P10–P18/P20 remain drafts. Atlas retrieval has now run; its answer
comparison and abstention checks were subsequently completed as recorded below.
The subsequent [embedding runtime check](EMBEDDING_SETUP.md) produced two
vectors; it reports no retrieval or answer-quality metric.

Each run should link a stable `run_id` and `question_id` to the workflow or
router policy; question type; dataset/corpus/live-state versions; generator,
router, embedding, and judge model IDs/settings; prompt versions; code commit;
source and tool IDs; raw answer; raw tool results; token usage; timings; prices;
errors/retries; judgment; and timestamp. Store raw outputs unchanged and
derive summary tables from them. Exact schema/storage location remains TBD.

**Owner decision, 2026-11-16:** Use project-owned PostgreSQL tracing instead
of MLflow. A question execution has a `trace_id` and its operations have
`span_id`s; the existing `run_id` remains the batch link. The
[two-table migration and writers](TRACING_PLAN.md) are applied following the
owner's explicit instruction. One real P04 trace/span and four DB tests passed.
The checker can link `--trace` executions to question records; default checks
remain read-only. One later Simple P04 answer has retrieval/LLM spans under
one trace, with exact prompt/source map, output and reported usage. Both
mandatory requirements and optional guidance passed post-run editorial review;
this is not a benchmark grade. Tool traces remain future work. The later
Simple P01–P06 batch completed and was independently
checked; post-run editorial review found four answers meeting recorded
requirements and P03/P05 partial. This is development review, not a frozen
judging protocol or evidence of retrieval's causal contribution. The later
live LLM-only batch was independently verified and compared in a
[paired editorial review](LLM_ONLY_COMPARISON.md). Dedicated insufficient/
changed-evidence controls and broader evaluation remain open.
See [STATUS](STATUS.md) for the records and remaining controls.
Keep JSON experiment records and later judgments linked to those identities.

## Consistency checks before final testing

**LLM-only control, 2026-11-17:** `run_llm_only.py` selects the same
raw questions without reading corpus/index artifacts. `llm_only_v1` permits
prior knowledge and labels the task PostgreSQL 18, matching the documentation
version available in Simple's context. Both use Luna, reasoning `none`, a
1000-output-token maximum, concise English, uncertainty instructions and no
tool execution. The instruction texts intentionally differ: Simple requires
supplied evidence/citations, while LLM-only receives no sources and can use
prior knowledge. Record both prompt versions rather than claiming identical
instructions. Each control attempt has one trace/LLM span with `sources: []`;
DB access is logging only, and no tools/history/gold enter the request.
The first live P01–P06 comparison is recorded in
[LLM_ONLY_COMPARISON](LLM_ONLY_COMPARISON.md): Simple meets the recorded
requirements on four questions, LLM-only on three. This small non-blind
development review does not freeze the judging protocol or establish causality.

**Atlas follow-up, 2026-11-18:** Both runners now accept `--dataset`; Simple
requires the complete pinned index scope and LLM-only still reads no corpus.
With unchanged questions, prompts and generator/settings, all eight calls
completed. Post-run requirement review found Simple P07/P08 complete and P09
partial because the reporting role was not explicit; LLM-only honestly abstained
on all three answerable questions. Both appropriately abstained on P19 without
assigning an Atlas limit to Boreal. Review criteria were recorded before calls.
See the [paired Atlas results](LLM_ONLY_COMPARISON.md#atlas-source-specific-comparison--2026-11-18).
This records practical source access in one small pair, not general accuracy
or an identical-prompt causal retrieval ablation. Preserve the role omission
and both raw outputs. The source-change control was still pending at that stage.

**Changed-evidence follow-up, 2026-11-23:** The owner authorized a complete
one-question document-state pair. Atlas v2 changes the lag limit from 5 to
8 seconds inclusive, with consistent boundary examples and version metadata.
P08 wording, `answer_v1`, generator/settings and the dense top-five workflow
stay fixed. Its full v2 source scope is pinned in a separate dataset/index;
v1 and all earlier results are preserved. Two new Simple calls return the
corresponding inclusive limit with supported S1 citations. Exact prompt/source/
response/usage persistence and scope isolation passed read-back checks.
Review requirements were recorded before calls. This is one development
source-sensitivity check; it does not establish universal grounding, training
membership or general accuracy. No new LLM-only call was needed for this
document-change pair. See [CHANGED_EVIDENCE_CHECK](CHANGED_EVIDENCE_CHECK.md).

1. Use the same question and source snapshot for every compared arm.
2. Keep comparable model settings and shared retrieval/tool implementations.
3. Define metric calculations and exclusion rules on development data.
4. Freeze the final-test set and evaluation settings; record later deviations.
5. Recompute every reported aggregate from the saved per-run records.
6. Report per-type outcomes, paired differences, uncertainty, failures, and
   negative results.

## Candidate controls for prior knowledge — PostgreSQL corpus option

**Approach approved by the owner, 2026-11-01; detailed protocol still open:**
These controls address the possibility that the generator already knows public
PostgreSQL documentation. They do not establish what a model saw during
training, and do not change the router's action space.

- Add an **LLM-only control**, with no retrieved documents or DB tools. Keep
  the question, generator, comparable instructions, and generation settings
  fixed. Record per-question gains and regressions against the RAG arms.
  A correct LLM-only answer does not prove memorization; an incorrect answer
  does not prove lack of prior exposure. Keep LLM-only-correct questions in
  the frozen test rather than selecting only questions that favor retrieval.
- Keep ordinary PostgreSQL questions, and supplement them with
  newly authored, explicitly synthetic deployment runbooks and seeded sandbox
  DB fixtures. Ask separately about public docs, runbook-specific facts,
  DB-specific facts, and combinations. Do not rewrite PostgreSQL semantics or
  defaults to create artificial facts. The first two Atlas documents are
  authored in `data/corpus/synthetic/`, version 1.0/state `atlas-docs-v1`.
  Offline local snapshot/parsing and token measurement/chunking are verified.
  P07–P09/P19 reference verification is complete in a separate Atlas subset.
  P19 has no positive evidence IDs and a complete two-document absence review;
  its raw question omits the draft's answer-disclosing clause. Atlas snapshots/
  chunks are now imported and embedded in a separate verified Atlas-only index.
  The Atlas retrieval diagnostic has run with all positive annotations in the
  top three. The first paired answer/abstention check has also run; changed
  broader checks and DB fixtures remain. The later v1/v2 P08 document-change
  pair is complete as recorded above; additional state pairs remain open.
- For selected scenarios, prepare paired source states with the same question
  but a changed relevant fact. For example, a synthetic deployment policy
  permits at most 5 seconds of replica lag; a frozen DB state reports 3 seconds
  in A and 12 seconds in B. The question explicitly asks whether the stated
  lag criterion is met, not whether failover is safe overall. Check that both
  answers are correct and supported by the corresponding policy and tool
  output. Store state IDs and gold evidence outside the model-visible question.
- Treat such paired checks as evidence of source-sensitive behavior, not proof
  that every correct answer uses retrieval. A citation or a logged tool call
  alone is also insufficient. Include insufficient-evidence cases and score
  appropriate abstention separately from useful, supported answers.
- Freeze every source state for comparisons; give enhanced and agentic arms
  comparable relevant tool access. LLM-only/simple inability to inspect hidden
  DB state is a capability limit, not evidence that dynamic control is better.
  Split related scenario/state variants together between development and test
  to reduce leakage; label these diagnostic checks separately in reporting.

Related primary work: [Fakepedia (ACL 2024)](https://aclanthology.org/2024.acl-long.369/)
studies contextual grounding under conflict with parametric knowledge;
[CRAG (NeurIPS 2024)](https://arxiv.org/abs/2406.04744) includes dynamic facts
and mock APIs. The PostgreSQL runbook/DB-state design above is our proposal,
not a reproduced protocol or a novelty claim. The rubric, sample sizes, and
whether to include an oracle-evidence diagnostic remain open.

## Open decisions

Corpus version/coverage and exact tools, verified question set, quality rubric,
judge procedure, sample size, primary quality margin, cost accounting, latency
protocol, and exact result schema. These must be decided before the final
experiment. See [PILOT_SCOPE.md](PILOT_SCOPE.md) for the development draft.
