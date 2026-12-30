# Session handoff

**Updated:** 2026-12-30. Use [STATUS](STATUS.md) for the current boundary and
[STATUS_HISTORY](STATUS_HISTORY.md) for dated evidence. Scaffolds are not features.

## Read first

Verify `/Users/cankoc/Desktop/rag-workflow-lab`, then read [AGENTS](../AGENTS.md),
[README](../README.md), [PROJECT_CONTEXT](PROJECT_CONTEXT.md), [STATUS](STATUS.md)
and [ROADMAP](ROADMAP.md), in that order. Read METHOD_DESIGN/EVALUATION_PLAN
before experiment changes and LITERATURE_GAPS before novelty claims.

The [local browser demo](../ui/README.md) replays the 800 attempts from the
first complete medium run. Use its Recorded mode for the presentation.
Live mode requires explicit startup and a funded API key.

## Resume snapshot — 2026-11-26

This is the current stopping point for a new assistant, including Claude.
The 2 December tool-enabled Enhanced increment is complete below; earlier dated
records describe their original checkpoints, not current missing features.
Refreshed on 1 December after producing and verifying local tool-card embeddings.
The tool-reference set was then extended to 32 questions (v1.1.0); see below.
The owner applied migration `0004`; the saved ten tool vectors are imported and
verified in the separate table. The application DB is now at `0009`.
The longer preparation records below are historical; use this snapshot and
the current owner decisions in PROJECT_CONTEXT when their older next-step
wording differs. [AGENTS.md](../AGENTS.md) remains the repository entry point.

### Current implementation boundary

- **Luna reasoning-low test:** Run
  `caffeinate -i bash scripts/run_evaluation_200_low.sh --call-api`.
  The new `v11-all` mode runs all 800 attempts with explicit `low` on all
  four policies. Standalone status mode and the split reranker profiles
  match the saved baseline. The pilot keeps `none`; the comparison
  records the effective generator settings. The offline checks passed.
  For only the Router, run
  `caffeinate -i bash scripts/run_router_v11_200_low.sh --call-api`.
  The four-arm low run is now verified and graded: Simple 127, Enhanced
  162, Agentic 175 and Router V11 Joint 181 out of 200. One Agentic
  attempt failed due to an API connection error. All 800 attempts use
  low as recorded in their traces. The Router has 381 calls and 6.23 s
  median latency versus Agentic's 454 and 43.10 s. Known API usage costs
  $0.127321 and $0.118389 respectively; full costs are unknown because
  of missing request usage. See [low results](LUNA_LOW_200_RESULTS.md).
  Sixteen persistent Router failures remain for development.
  The matched medium run is complete and graded: Simple 125, Enhanced
  168, Agentic 185 and Router V11 Joint 182 out of 200. All 800 attempts
  matched their PostgreSQL traces, with complete usage and medium effort.
  The Router uses 392 calls, $0.149705 and 6.37 s median latency versus
  Agentic's 484 calls, $0.147129 and 40.15 s. See
  [medium results](LUNA_MEDIUM_200_RESULTS.md). The
  [failure analysis](ROUTER_V11_MEDIUM_FAILURE_ANALYSIS.md) is complete:
  14 Simple failures had the necessary initial chunks, three lacked
  complementary evidence, and one Agentic abstention was incomplete.
  All ten medium Agentic-only successes used document searches only.
  Next, test requirement-linked joint answer fragments and atomic
  evidence coverage with successful controls. The pilot reasoning
  setting remains none.
  Before presentation, the owner requested an unchanged medium repeat
  on Always Agentic and Router V11 Joint. Run
  `caffeinate -i bash scripts/run_router_agentic_200_medium.sh --call-api`
  for the 400 attempts. The repeat is now complete and graded:
  both Always Agentic and Router score 181/200. Across both medium
  runs the Router scores 363/400 versus Agentic's 366/400 and reduces
  pooled median latency by 84.32% and total API calls by 19.88%,
  with a 3.15% higher estimated API cost. See the
  [repeat results](LUNA_MEDIUM_REPEAT_200_RESULTS.md). Next, prepare
  presentation material using the verified results.
  For the presentation aggregate, the owner requested two additional
  complete medium comparisons (1,600 attempts). Run
  `caffeinate -i bash scripts/run_evaluation_200_medium_repeats.sh --call-api`.
  Both repetitions finished. `evaluation-20261221T150758708470Z` has
  800 successful attempts and is now graded.
  `evaluation-20261221T183138637664Z` has 728 successful attempts and
  72 failed attempts on N062–N080 (90 failed hosted requests with
  `RateLimitError`). The owner confirmed that API credit was exhausted
  and declined further credit. Use the [two complete full runs](LUNA_TWO_FULL_MEDIUM_RESULTS.md)
  as the primary aggregate. Retain the incomplete third run, including its
  missing-usage caveat. Do not send more paid model requests. Continue
  the presentation using the saved results. Keep the two-policy medium
  repeat separate from the primary four-workflow comparison.
  The [local processing time review](LOCAL_PROCESSING_TIME.md) uses
  the union of recorded local spans on 399 matched attempts per policy
  to estimate a local elapsed-time proxy. Router uses 0.940 h versus
  Agentic's 4.277 h. Keep this measure separate from API cost and
  physical hardware utilization.
  The timed SEDS 590 presentation is
  `docs/presentations/final-presentation/presentation-main.pdf`.
  The navy-and-turquoise deck has 16 slides and a 9:20 target in
  `SLIDE_PLAN.md`. Rebuild it with `render_main_presentation.py` and the
  existing ReportLab runner. Prepare the report before its January 11
  deadline and rehearse the talk. The slides are due January 15.
  For the report's Results and Discussion, include the
  [question-mix analysis](LUNA_TWO_FULL_MEDIUM_RESULTS.md#effect-of-the-question-mix).
  Identify the alternate mix as a reweighting of the two saved runs.
  The separate detailed `presentation.pdf` remains available for Q&A.
  Chunk Examples shows two verified database rows
  and the first four values of each corresponding embedding. Simple RAG uses
  the recorded P07 question, chunk citation and answer. Enhanced RAG uses
  the recorded N035 document citations and replica lag tool result. Agentic
  RAG shows the N015 query plan to table statistics dependency.
  Tool Architecture, including tool-card embeddings, remains an extended
  reference topic. Public README enrichment needs
  the owner's approval at each relevant slide step.

- **Joint-answer V11:** The `v11-joint` policy generates a cited Simple
  answer in the routing response. Existing output validation, conditional
  repair and Agentic fallback remain in place. All 507 unit and 122 DB
  integration tests passed. Use
  `bash scripts/run_router_v11_200.sh --call-api` for the full Router-only
  benchmark. The earlier `v11-coverage` mode remains available.
  The matched 14-question live run has 10/14 fully correct versus 11/14
  in coverage, with 21 versus 33 API calls and $0.007729 versus $0.011102
  in estimated API cost. N030 is the only regression. All eleven Simple
  answers came from one routing request. The 200-question run is now fully
  scored and verified: 178/200 correct, 387 calls, $0.122814 estimated API
  cost, 7.58 s median, 49.93 s p95, and 0.986 abstention F1. Compared with
  Always Agentic (181/200), V11 loses three correct answers with 20.04%
  fewer calls and 79.86% lower median latency. See the
  [full results](ROUTER_V11_200_RESULTS.md) and 22 failure reasons.
  The unchanged-launcher repeat is also graded: 177/200, 384 calls,
  $0.124209, 5.60 s median, and 1.000 abstention F1. Eighteen failures
  persist, five regress and four recover; all paired initial Router
  inputs and model route choices match. See the
  [repeat benchmark](ROUTER_V11_REPEAT_RESULTS.md).
  A third unchanged-configuration execution scores 176/200, 379 calls,
  $0.124564, 6.58 s median and 1.000 abstention F1. All 600 saved attempts
  match PostgreSQL; the same 18 failures persist across all three runs.
  Mean accuracy is 88.5%. See the
  [three-run comparison](ROUTER_V11_THREE_RUN_RESULTS.md).
  The [paired failure audit](ROUTER_V11_REPEAT_FAILURE_ANALYSIS.md)
  verifies 54 attempts across 27 failed-at-least-once questions. Ten
  persistent misses omit available evidence; four lack selected
  document details. Atomic scope classification matters for N030 and
  N049; Agentic evidence recovery matters for P05. Proposed first change:
  requirement-linked same-call answer fragments, measured separately.
  The [failure-localization review](ROUTER_V11_200_FAILURE_ANALYSIS.md)
  shows thirteen available-evidence omissions and four missing document
  details. Focused local searches recovered all four missing chunks in
  the first five; increasing the candidate pool to twenty alone did not.
  Requirement-linked same-call answers and stronger source-scope handoff
  are proposals for the next increment.
  [Status](STATUS.md#router-v11-joint-routing-and-answer-generation--2026-12-19).

- **V11 improvement research:** [Review](ROUTER_V11_IMPROVEMENT_REVIEW.md)
  records academic and industry sources and the local 8-question comparison.
  At fixed ten-candidate reranking, RRF achieved 6/8 complete annotated
  contexts versus dense 2/8, with 0.309 s greater mean local latency.
  The owner subsequently approved and implemented the hybrid candidate,
  source-grounded requirements and focused Agentic handoff.

- **Router V11:** Ten hybrid RRF candidates are reranked by the pinned
  `Qwen/Qwen3-Reranker-0.6B` profile. `router_v11.md` asks for per-requirement
  evidence coverage over the five highest-scoring full chunks, with
  evidence types, source labels, findings, gaps and optional search queries.
  Both routes inherit these assessments and chunks;
  `answer_status_v2.md` strengthens completeness and consistency guidance
  for both routes. The saved `v10-all` remains reproducible, and
  `--compare-routers v11-coverage` selects the new candidate. All 507 unit
  and 118 DB integration tests passed. A live 14-question failure/control
  diagnostic scored 11/14 versus V10's 4/14, Enhanced's 10/14 and Agentic's
  11/14. Median latency was 6.40 s against Agentic's 32.13 s; V11 cost
  $0.011102 versus $0.008719 for Agentic. The three remaining misses are
  P58, P77 and P122. Read the grading and matched metrics before choosing
  further changes.
  [Status](STATUS.md#router-v11-hybrid-retrieval-and-grounded-handoff--2026-12-19).

- **V10 full benchmark failure localization:** All 152 traces on the 38
  failures were verified. Only two clear frozen-record routing errors were
  found, with nine document-coverage gaps, three Agentic evidence/recovery
  failures, 20 completeness omissions and four factual/consistency errors.
  All failures passed technical validation. Consider preserving the Router's
  existing retrieved evidence for direct Agentic, improving evidence-aware
  selection and answer completeness. No runtime change was made.
  [Detailed analysis](ROUTER_V10_200_FAILURE_ANALYSIS.md).

- **Matched 200-question V10 comparison:** The recovery of 91 API connection
  failures is complete and verified under `evaluation-20261218T233634083577Z`.
  All 800 selected traces match PostgreSQL, 709 original records are unchanged,
  and no terminal failures remain. All 800 answers are now graded: Simple
  120/200, Enhanced 169/200, Agentic 181/200, and Router V10 162/200. V10 costs
  $0.115719 versus Agentic's $0.130137, with medians of 2.53 s and 37.62 s.
  The initial Router distribution is 99 Simple/101 Agentic with two
  Simple-to-Agentic fallbacks. The review notes and replayed summary are saved;
  assess the quality/efficiency tradeoff before selecting a final policy.
  [Scored comparison](ROUTER_V10_200_RESULTS.md).
  [Integrity and runtime results](STATUS.md#matched-v10-benchmark-recovery-complete--2026-12-19).

- **V10 failure localization:** Five errors passed technical validation.
  Three lacked requested details, N049 contradicted its own verdict, and N070
  used the wrong timestamp and missed policy retrieval. Route-level analysis
  isolates +4 correct on Simple routes and +3 on the updated Agentic routes.
  The next matched Always Agentic variant should use the same V10 status and
  controller behavior to isolate Router value. [Analysis](ROUTER_V10_FAILURE_ANALYSIS.md).

- **Router V10 conditional answer status:** `answer_status.py` uses the new
  answer/status schema, technical checks, and one repair only for an invalid
  output. Valid Simple insufficiency goes straight to Agentic with the existing
  evidence; the Agentic controller returns the final status in its last turn.
  All 503 unit and 113 DB integration tests pass. The live 40-question
  comparison completed: V10 35/40, V9 32/40, Enhanced 29/40, Agentic 28/40,
  Simple 20/40. V10 cost $0.024104 versus V9 $0.047005; its median was 2.70 s
  versus 6.48 s. Zero review calls, zero fallbacks and zero terminal errors.
  See the saved question-by-question answers and five remaining V10 failures.
  [Results](STATUS.md#router-v10-40-question-results--2026-12-18).

- **40-question matched diagnostic:** `scripts/run_evaluation_40.sh --call-api`
  selects the original 29 cases plus 11 regression and control questions
  and runs all 160 attempts (Simple, Enhanced, Agentic, repaired V9).
  The live run completed: Simple 20/40, Enhanced 29/40, Agentic 28/40,
  V9 32/40, with zero terminal errors. V9 costs $0.047005 versus Agentic's
  $0.024617, with a 6.48 s versus 25.03 s median. V9 improved 20 to 23 on
  the original 29; review validation failures fell from 17/32 to 3/30.
  N047, N068 and N055 tool-call repairs succeeded, but review removed
  requested facts in V9 N047/N068/P125. Decide on a selective or simpler
  review before the next full run. All 160 records matched PostgreSQL.
  [Results](STATUS.md#four-workflow-40-question-results--2026-12-18).

- **Standalone tool validation repairs:** Enhanced now uses
  `tool_selection_v5` and permits distinct arguments for repeated function
  calls within three total calls. Agentic extracts ISO calendar dates from
  successful plan parameters (`agentic_tool_evidence_v2`). Read-only replay
  of N047, N068 and N055 succeeded, with 499 unit and 109 integration tests.
  Earlier runs retain their saved answers and judgments.
  [Verification](STATUS.md#standalone-tool-validation-repairs--2026-12-18).

- **Router v9 repairs:** `answer_evidence_v3.py`, `answer_review_v1.md`, and
  `agentic_controller_v5.md` apply the diagnosed fixes. The candidate uses the
  v8 initial router prompt with one bounded answer review per answer attempt,
  grounded deterministic calculations and evidence-preserving Agentic fallback.
  The three-route repair variant is `v7-repaired`. The focused 29-case run
  completed with 20 correct answers, one terminal error, 121 model requests,
  $0.044500 total estimated API cost and a 7.86 s median. On the same 29 questions,
  Always Agentic had 25 correct at $0.021432; V7 had 19 at $0.031360.
  Review alone accounts for 49.2% of V9 cost; 17 of 32 reviews failed the
  structured check. P21 lost a correct operator during review, and N074 failed
  after correct tool results due to reference formatting. Decide on the review
  policy before running the pending full 200-question test. The subsequent
  `answer_reference_v2` validation repair recovered 12 of 17 rejected reviews
  (27/32 pass) and three of five rejected first answers in offline replay.
  N074 now renders the correct tool data. Five reviews still fail calculation
  or literal-quote validation. Re-run the same 29 cases with the existing
  launcher only when authorized.
  [Validation repair](STATUS.md#router-v9-reference-validation-repair--2026-12-18).
  [Matched diagnostic results](STATUS.md#router-v9-targeted-failure-evaluation--2026-12-18).

- **Routed answer failure localization:** 56 failed attempts on 29 distinct
  questions had a successful corresponding standalone initial or final
  workflow. The evidence checklist sometimes triggered fallback despite an
  adequate initial answer. The owner paused ongoing evaluations to investigate.
  [Detailed cases and proposed repairs](ROUTED_FAILURE_ANALYSIS.md).

- **Evidence-aware Router v8:** Same dense previews as v7, with only Simple
  and Agentic available to the routing model and direct Agentic fallback.
  Run `scripts/run_router_v8_200.sh --call-api` for its development comparison.
  The runtime default remains v5. [Commands](COMMANDS.md#run-evidence-aware-router-v8).

- **Evidence-aware Router v7:** `router_v7.md` and `workflows/router.py`
  implement dense top-five previews before one routing decision. Simple
  reuses the complete retrieved chunks; Enhanced and Agentic retain their
  normal retrieval and fallback. The completed 200-question run scored
  169/200, with 715 API requests, $0.181493 estimated cost and an 8.13 s
  median. The v6/0.6B run was suspended at 36/200; complete it before a
  matching-model comparison. V5 remains the default.
  [Results](STATUS.md#evidence-aware-router-v7-evaluation--2026-12-18).

- **Oracle routing diagnostic:** The saved standalone results give a
  hindsight oracle of 186/200 with Enhanced 0.6B and 184/200 with Enhanced 4B.
  The 0.6B oracle with recorded v6 decision overhead estimates $0.080464 and
  a 2.11 s median. It does not change the runtime router. See the
  [analysis and reproduction command](ORACLE_ROUTER_ANALYSIS.md).

- **Enhanced default, 2026-12-17:** Standalone and routed Enhanced now use
  `Qwen/Qwen3-Reranker-0.6B`; Agentic document search uses 4B. The explicit
  4B comparison remains available. Router v5 remains the initial-choice default.
  Next evaluate the full v6 policy with the split model configuration on the
  200-question manifest using `scripts/run_router_v6_06b_200.sh --call-api`.
  [Run command](COMMANDS.md#run-router-v6-with-enhanced-06b-on-the-200-question-set).
  [Paper/presentation results](QWEN_RERANKER_COMPARISON.md).

- **Fixed-route reranker comparison:** The 24 Enhanced routes from v6
  scored 18/24 with 4B and 17/24 with 0.6B. When the recorded routing
  overhead is added, the medians are 64.99 s and 18.40 s, respectively.
  Both arms use 4B inside Agentic. All 48 live attempts matched PostgreSQL.
  [Results](STATUS.md#fixed-route-enhanced-reranker-comparison--2026-12-17).

- **Full v5/v6 comparison:** V5 scored 169/200 and v6 scored 166/200.
  V6 reduced estimated API cost by 14.6% and median latency by 36.3%.
  All 400 attempts matched PostgreSQL. V5 remains the default.
  Both scores and the paired review are saved.
  [Results](STATUS.md#router-v5-and-v6-direct-fallback-comparison--2026-12-17).

- **200-question reranker benchmark:** Standalone 0.6B Enhanced scored 165/200
  against 168/200 for the saved 4B run. The 0.6B judgments, replayed summary,
  and paired comparison are saved.
  [Results](STATUS.md#enhanced-answer-quality-with-06b-and-4b).

- **Agentic foreign-key follow-up:** A successful schema result now grounds
  calls on its foreign-key target. All three policies ran the previously
  rejected index lookup on RTF10 and found the expected index. RTF04 passed
  as a control. [Fix and recheck](STATUS.md#agentic-foreign-key-follow-up-fix--2026-12-16).

- **New-question Router follow-up:** On 12 new questions, Router v5 scored
  10/12, the Simple-or-Agentic candidate 9/12, and standalone Agentic 9/12.
  Standalone Agentic used the fewest calls and had the lowest estimated API
  cost. All 36 attempts matched PostgreSQL. RTF10 exposed a shared Agentic
  validation gap for foreign-key targets from schema results. Router v5
  remains the default. [Results](STATUS.md#simple-or-agentic-router-follow-up--2026-12-16).

- **Live two-route Router pilot:** Router v5, the Simple-or-Agentic
  candidate, and standalone Agentic each scored 26/30. The candidate
  had the lowest median latency and recorded-price API estimate, plus
  one terminal error. V5 remains the default. The next comparison should
  use previously unused questions. [Results and artifacts](STATUS.md#simple-or-agentic-router-pilot--2026-12-16).

- **Router-only 200-question result:** The checklist Router scored 167/200
  versus 166/200 for the previous Router and 176/200 for standalone Agentic.
  The 72 fallbacks raised request volume and tail latency. All 200 results
  matched their traces. [Results](STATUS.md#router-only-200-question-result--2026-12-16).
  The [offline two-route replay](ROUTER_EVALUATION.md#offline-two-route-comparison)
  reached 168/200 at an estimated $0.09639.

- **Router-only launcher:** `bash scripts/run_router_200.sh --call-api` runs
  the current Router on the existing 200-question manifest. The IDs and texts
  match the saved workflow baseline.
  [Command and outputs](COMMANDS.md#run-only-the-router-on-the-200-question-set).

- **Router default:** Normal routed runs use Router v5 for the initial choice
  and `answer_evidence_v2` for one possible direct Agentic fallback.
  Historical comparisons select their original evidence policies explicitly.
  The seven-question live diagnostic scored 6/7 for direct Agentic and 5/7
  for Enhanced. The direct policy used five more API requests.
  [Results](STATUS.md#live-fallback-destination-comparison).

- **Evidence checklist follow-up:** Ten additional development questions
  yielded 10/10 rubric correctness and two fallbacks per policy. Both policies
  used the same routes. The checklist's final P30 answer cited a repository-ID
  lookup in place of the backup job, despite correctly abstaining.
  [Results](STATUS.md#evidence-checklist-follow-up--2026-12-16).

- **Evidence checklist experiment:** `--compare-routers v5-checklist` compares
  the existing fallback signal with per-fact quotes from the same answer
  request. The checklist recovered RB03 through Enhanced and both control
  questions stayed on Simple. The paired development result was 3/3 versus
  2/3. [Results](STATUS.md#evidence-checklist-development-check--2026-12-15).

- **Evidence fallback experiment:** `--compare-routers v5-fallback` compares
  the same Router v5 prompt with and without one evidence-triggered retry.
  Both policies scored 2/3 on the live boundary check. Luna marked the
  incomplete RB03 answer sufficient. On the separate P21 diagnostic, the
  signal triggered Simple-to-Enhanced and recovered the missing source.
  Both P21 answers omitted the rubric's explicit `=` operator.
  See [results](STATUS.md#live-luna-development-check)
  and [the evaluation command](COMMANDS.md#compare-router-v5-with-and-without-evidence-fallback).

- **Document routing boundary checked, 2026-12-15:** Both routers answered
  7/8 new development questions completely. Single-pass Simple retrieval
  answered two cross-document cases. On `RB03`, both Simple attempts missed
  the required inventory source and a separate Enhanced run recovered it.
  [Results](STATUS.md#simple-and-enhanced-routing-boundary-check--2026-12-15).

- **Three-route Router v6 tested, 2026-12-15:** V6 improved route agreement
  from 5/8 to 7/8, with both prompts at 7/8 full correctness. V5 remains the
  default. [Results](STATUS.md#router-v5-and-v6-development-comparison--2026-12-15).

- **Router literature reviewed, 2026-12-14:** The [literature review](RAG_ROUTER_LITERATURE_REVIEW.md)
  records which decisions each study routes, comparison baselines, measured
  trade-offs, and the tool inventories evaluated. Use it alongside the project
  router evaluation for the thesis discussion of when routing saves resources.

- **Router v5 errors and net benefit reviewed, 2026-12-14:** Route counts,
  routing overhead, and paired failure cases are recorded in the
  [Router evaluation](ROUTER_EVALUATION.md). The strongest route-choice issue
  was assigning frozen-record lookups to Simple. Dependent tool cases also
  exposed downstream failures after routing to Agentic. The paired group
  results and offline Enhanced-to-Agentic substitution support testing a
  two-route policy on development questions. Reconcile the flagged Agentic
  document-search span times before using component-time aggregates.

- **200-question working evaluation scored, 2026-12-14:** All 800 outcomes
  have correctness and abstention judgments in
  `outputs/evaluation/evaluation-20261213T204224941202Z-agentic-recovered/`.
  Use its `summary.json` for aggregate and split metrics. The score is from one
  editorial review and includes nine Agentic replacement attempts.
  [Results](STATUS.md#scored-200-question-working-evaluation--2026-12-14).

- **Working evaluation updated, 2026-12-14:** Use
  `outputs/evaluation/evaluation-20261213T204224941202Z-agentic-recovered/`.
  Nine Agentic attempts and their judgments were replaced with the verified
  recovery records. The original matched run and retry remain archived.
  [Details](STATUS.md#working-evaluation-with-agentic-replacements--2026-12-14).

- **Live Agentic recovery recheck, 2026-12-14:** The updated controller
  completed all nine previously failed cases. Manual reference review scored
  eight fully correct, including P05 and P102. P116's six proposed calls
  reproduced the prior trigger while the valid search and rejection feedback
  let the workflow continue. The diagnostic report and review are in
  `outputs/evaluation/agentic-recovery-20261214T111911432735Z/`.
  [Recheck results](STATUS.md#live-agentic-recovery-recheck--2026-12-14).

- **Agentic recovery and API retry, 2026-12-14:** Agentic keeps at most three
  valid calls per turn and returns feedback for excess calls. The shared
  evaluation request path retries eligible connection failures once and records
  both attempts. Retry requests count within Agentic's five-request budget.
  Offline replay of the recorded P05 and P102 first turns passed. See the
  hosted recheck above.
  [Details](STATUS.md#agentic-tool-limit-recovery-and-api-retry--2026-12-14).

- **Agentic failure recheck, 2026-12-14:** Retried the nine failed Agentic
  attempts using their original settings. Seven produced answers. `P05` and
  `P102` again exceeded the per-turn tool limit before any tool executed.
  The retry is a separate diagnostic record. Use the original matched
  attempts for answer grading.
  [Retry results](STATUS.md#agentic-retry-of-nine-failed-attempts--2026-12-14).

- **200-question run captured, 2026-12-14:** The 800 attempt records match
  PostgreSQL and runtime replay reproduces the saved summary. Agentic had
  nine terminal errors. The local run directory is
  `outputs/evaluation/evaluation-20261213T204224941202Z/`. Grade the saved
  answers against the manifest and replay `judgments.json` to compute answer
  quality and abstention metrics.
  [Results](STATUS.md#200-question-workflow-run-captured--2026-12-14).

- **Combined 200-question manifest prepared, 2026-12-13:** The
  [manifest](../data/evaluation/workflow_comparison_200_v1.json) preserves
  all 120 development and 80 held-out questions with common document and
  tool scope. Use its split labels for offline replay and its case
  requirements for answer review. The
  [launcher](COMMANDS.md#run-the-200-question-workflow-comparison) was used
  to capture the 800-attempt run recorded above.
  [Status](STATUS.md#combined-200-question-manifest-prepared--2026-12-13).

- **All 80 new questions prepared, 2026-12-13:** `N001`–`N080` have verified
  document and tool references, answers, and grading requirements in the
  same frozen scope. With the existing 120 cases there are 200 distinct
  question texts and IDs. The combined audit is recorded above.
  [Status](STATUS.md#all-80-new-workflow-questions-prepared--2026-12-13).

- **Router v5 default, 2026-12-12:** the owner selected v5 after a single edit narrowed the v3 Enhanced
  rule. Both versions scored 6/6, and v5 avoided one unnecessary Enhanced
  route. Next audit the existing 120 questions for a matched end-to-end
  development run. [Evaluation plan](EVALUATION_PLAN.md#full-120-question-development-comparison).
  [Comparison](STATUS.md#router-v3-and-v5-enhanced-rule-comparison--2026-12-12).

- **Router v2/v3/v4 live comparison, 2026-12-12:** the three versions used
  the same six questions. Strict full-answer scores were 4/6, 5/6, and
  4/6. V3 matched all six target routes. V4 misrouted two recorded-fact
  cases to Simple. [Results](STATUS.md#router-v2-v3-and-v4-live-comparison--2026-12-12).

- **Router v4 development check, 2026-12-12:** the example-free prompt selects Simple,
  Enhanced, or Agentic based on the required evidence and its dependencies.
  The updated default and trace are tested locally.
  [Status](STATUS.md#example-free-router-v4--2026-12-12).

- **Router v3 candidate tested, 2026-12-12:** v3 scored 8/9 against v2's
  6/9; both scored 5/6 on the new cases. Median end-to-end time rose from
  4.20 s to 21.77 s. Both missed the new backup case when the document
  gate excluded the deadline. The v2/v3 benchmark is available through
  `--compare-routers`. [Results](STATUS.md#router-v2-and-v3-live-comparison--2026-12-12).

- **30-question workflow batch complete, 2026-12-12:** all 120 trace-linked
  answers were reviewed. Simple scored 20/30, Enhanced 26/30, Agentic 29/30,
  and Router v2 26/30. On the original 20 questions, Agentic improved from
  16 to 19 complete answers and its failed attempts fell from three to zero.
  Review and matched metrics are in
  `outputs/evaluation/evaluation-20261212T183957097517Z/`.
  [Results and follow-up](STATUS.md#30-question-workflow-comparison-complete--2026-12-12).

- **Agentic five-request budget, 2026-12-12:** the direct, batch, and routed
  Agentic paths use the larger budget. Live rechecks of P47, P102, and P129
  delivered answers after initial argument errors. P47 and P129 met their
  full references, and P102 omitted a required footprint detail. Two cases
  used four calls. [Live results](STATUS.md#agentic-five-request-budget-and-live-recheck--2026-12-12).

- **Agentic tool error feedback, 2026-12-11:** `agentic_controller_v4` returns
  rejected arguments and execution errors to the next decision turn while
  preserving successful results as evidence. All three previously failed
  first decisions were replayed offline.
  [Status](STATUS.md#agentic-tool-error-feedback--2026-12-11).

- **20-question batch complete, 2026-12-11:** all 80 checkpoints were matched
  to their database traces and manually scored. Simple scored 16/20, Enhanced
  18/20, Agentic 16/20, and Router v2 17/20. Agentic had three pre-execution
  argument-validation failures. Router chose Simple 16 times and Enhanced four
  times. Saved review includes per-group scores and abstention F1. The batch
  used `agentic_controller_v3`.
  [Results](STATUS.md#completed-20-question-development-batch--2026-12-11).

- **Three-question live evaluation, 2026-12-11:** the matched batch completed
  all 12 attempts. Simple scored 1/3, Enhanced 2/3, Agentic 3/3, and Router v2
  3/3. Enhanced retrieved the table identity and offered table statistics, but
  chose only the plan tool on the dependent lookup. All four correctly withheld
  a Boreal limit. The judgments and offline replay are saved with the batch.
  [Results](STATUS.md#three-question-live-evaluation-batch--2026-12-11).

- **Enhanced evidence after tool failures, 2026-12-11:** `tool_selection_v4`
  filters calls by retrieved candidates and their contracts. Valid members of
  mixed selections run, and accepted chunks remain available after any
  selection or tool execution failure. The recorded P01 selection has been
  replayed offline. The live P01 rerun selected zero additional tools and
  answered correctly from the reference chunk.
  [Live result](STATUS.md#live-enhanced-p01-with-tool-selection-v4--2026-12-11) ·
  [Offline checks](STATUS.md#enhanced-evidence-after-tool-failures--2026-12-11).

- **Live evaluation batch, 2026-12-11:** the new runner captured all four P01
  attempts and replayed the separate 0/1 judgments. Simple, Agentic and Router
  v2 answered completely. Enhanced retrieved the reference chunk and then
  stopped on an invalid tool argument. Next verify a small matched set covering
  a tool lookup and an insufficient-evidence case.
  [Status](STATUS.md#live-evaluation-batch-check-p01--2026-12-11) ·
  [Batch command](COMMANDS.md#run-an-evaluation-batch) ·
  [Command](COMMANDS.md#replay-a-saved-evaluation).

- **Router v2 default and matched comparison, 2026-12-10:** v2 is the
  development default. On six matched questions, routed and Always Agentic
  scored 6/6. Routed total latency was lower and estimated API cost higher.
  Next expand the matched evaluation and define the final quality criterion.
  [Results](STATUS.md#router-v2-default-and-matched-fixed-workflow-comparison--2026-12-10).

- **Router v2 on six new questions, 2026-12-10:** all six routes matched the
  anticipated workflow and all six answers met their references. Both dependent
  Agentic questions completed their two tool calls. The runtime default at
  the time was `router_v1`.
  [Live results](STATUS.md#router-v2-check-on-six-new-questions--2026-12-10).

- **Router v2 live comparison, 2026-12-10:** v2 selected the anticipated route
  and answered correctly on all three development cases. The candidate prompt
  adds examples of document lookup, known tool identifiers, and dependencies.
  The runtime default at the time was `router_v1`.
  [Matched results](STATUS.md#router-v2-live-comparison--2026-12-10).

- **First live Router check, 2026-12-10:** `router_v1` chose Simple for all
  three cases. The database size answer was correct. Both sandbox estimates
  were missed. The selected path and Router overhead were verified in each
  trace.
  [Live results](STATUS.md#first-live-router-check--2026-12-10).

- **Routed Agentic path, 2026-12-10:** all three routes are connected in
  Python. The Agentic test offered all seven Atlas tools and verified a
  dependent plan/statistics lookup and one shared trace with model stubs.
  [Agentic integration](STATUS.md#routed-agentic-path--2026-12-10).

- **Routed Enhanced path, 2026-12-10:** the Router can dispatch Simple or
  Enhanced as of this checkpoint. The Enhanced integration test verifies a
  real table statistics lookup in PostgreSQL with model stubs.
  [Enhanced integration](STATUS.md#routed-enhanced-path--2026-12-10).

- **Routed Simple path, 2026-12-10:** `workflows/router.py::answer_question()`
  can run Simple and store routing overhead on the same trace as the answer.
  The PostgreSQL integration check uses model and retrieval stubs.
  [Simple integration](STATUS.md#routed-simple-path--2026-12-10).

- **Prior development prompt defaults, 2026-12-10:** Enhanced used
  `tool_selection_v3` and Agentic used `agentic_controller_v3`. The traces from
  those runs record these versions.
  [Historical status](STATUS.md#enhanced-and-agentic-v3-development-defaults--2026-12-10).

- **Enhanced example-based selector, 2026-12-10:** candidate `tool_selection_v3`
  corrected the Customer Lookup whole-table answer and passed both plan-output
  questions. Device Range whole-table missed when the document gate withheld the
  table identity and passed when the question supplied it. This experiment used
  one selection pass.
  [Live results](STATUS.md#enhanced-example-based-selector-check--2026-12-10).

- **Enhanced selector prompt check, 2026-12-10:** candidate `tool_selection_v2`
  kept single-pass selection. It chose the same plan tool as v1 for both
  row-estimate questions, passing the 24-row control and missing the 80,000-row
  whole-table estimate.
  [Matched live results](STATUS.md#enhanced-direct-evidence-selector-check--2026-12-10).

- **Row-estimate checks, 2026-12-10:** Enhanced and Agentic now show Luna the
  same clarified descriptions for the plan and table-statistics tools. Both
  still missed the whole-table estimate with their v1 prompts. The
  experimental `agentic_controller_v3` stop rule answered both prompts correctly
  and used a second tool only for the whole-table question.
  [Live results](STATUS.md#row-estimate-tool-descriptions-and-agentic-stop-rule-check--2026-12-10).

- **Matched dependent lookup and Router start, 2026-12-10:** all three workflows
  missed the requested whole-table estimate. Enhanced offered statistics to Luna
  and executed only the plan lookup. `workflows/router.py` now returns a
  question-only workflow choice, decision time, and usage. Next connect dispatch
  and trace the Router call. [Results and code](STATUS.md#atlas-dependent-lookup-comparison-and-first-router-decision--2026-12-10).

- **Full-registry Agentic dependent check, 2026-12-10:** Luna had all seven
  tools, called `explain_query`, identified `atlas_app.orders`, and stopped after
  giving the 24-row plan output estimate. The requested whole-table estimate
  was 80,000 rows. Use this observed early stop in the matched comparison.
  [Live result](STATUS.md#live-agentic-dependent-tool-check-with-all-seven-tools--2026-12-10).

- **Matched Atlas size check, 2026-12-10:** Simple, Enhanced, and full-registry
  Agentic all cited the inventory for the 10.0 GB reference. The one-question
  results include observed timing, token usage and estimated API cost. Next
  compare a dependent document-and-tool case. [Live results](STATUS.md#live-three-workflow-atlas-size-comparison--2026-12-10).

- **Full Atlas Agentic registry, 2026-12-10:** the runner binds all seven tools,
  including selectable `search_documents` on the shared expanded index. The
  earlier live results describe a three-tool development registry. Compare
  full-registry runs separately. [Runner and setup](COMMANDS.md#agentic-rag).

- **Agentic generic prompt checks, 2026-12-10:** these checks used
  `agentic_controller_v1` and `answer_v1`. Three live Atlas checks produced two
  complete answers and one partial whole-table estimate answer. All three had
  one tool call and two model requests. The tool-specific `agentic_controller_v2`
  remains a development diagnostic. [Results and review](STATUS.md#live-agentic-checks-with-generic-prompts--2026-12-10).

- **Enhanced tool bindings, 2026-12-10:** registry setup, candidate exclusions
  and required catalog card checks share one list in
  [enhanced_tools.py](../src/rag_workflow_lab/workflows/enhanced_tools.py).
  427 unit tests and 12 Enhanced PostgreSQL integration tests passed.

- **Live Agentic Atlas checks, 2026-12-10:** both [terminal commands](COMMANDS.md#agentic-rag)
  ran after fixing the `async_` field in replayed tool call items. The live
  independent case used three requests and gave a complete answer. The dependent
  case used two requests and stopped after `explain_query`, leaving the whole-table
  estimate unanswered. See [trace IDs, timings and token counts](STATUS.md#first-live-agentic-atlas-checks--2026-12-10).
  In the [follow-up](STATUS.md#agentic-whole-table-follow-up--2026-12-10), clearer
  wording alone led to a schema lookup and an incomplete answer. The diagnostic
  `agentic_controller_v2` then selected `get_table_statistics` on the original
  question and cited the 80,000-row estimate.

- **Agentic orchestration, 2026-12-09:** the owner chose Python with the
  existing OpenAI SDK. Start with the [first decision exercise](AGENTIC_ARCHITECTURE_OPTIONS.md#first-decision-exercise).

- **Agentic design decision, 2026-12-09:** `search_documents` will be selectable
  by the Agentic controller. The thesis covers technical QA, including
  insufficient-evidence cases. Casual conversation is out of scope. Final study
  limits remain open. See [architecture options](AGENTIC_ARCHITECTURE_OPTIONS.md).

- **Agentic architecture research, 2026-12-06:** the [source-backed options](AGENTIC_ARCHITECTURE_OPTIONS.md)
  compare controller, planning, checking, multi-agent and scheduling choices.
  A bounded single-agent loop is a proposal. Candidate visibility, limits and
  development cases require review; no Agentic implementation or benchmark ran.

- **Seventh tool completed, 2026-12-06:** [`get_table_statistics_v1`](TABLE_STATISTICS_TOOL.md)
  is deployed through `0009`, three states/six records and catalog v1.5.0.
  Enhanced v8 uses `--statistics-state-id` and `answer_tools_v6`. 425 unit and
  87 integration tests passed; all ten dev cases passed model-stub/real-SQL checks.
  Live ST09 selected statistics plus plan inspection and correctly cited 80000
  table rows versus 24 plan-output rows. Twelve spans matched read-back.
  The current scope may stop at seven tools; the remaining three are optional.

- **Table-statistics preparation, 2026-12-06:** [contract](TABLE_STATISTICS_TOOL.md),
  [three-state/six-record fixture](../data/sandbox/table_statistics_v1.json) and
  [ST01–ST10 references](../data/evaluation/dev/table_statistics_questions_v1.json)
  are prepared with four offline reference tests; all 419 unit tests passed.
  This was the preparation boundary; deployment and verification are above.

- **Verified source context, 2026-12-06:** backup-enabled Enhanced v7 attaches
  [versioned metadata](../data/corpus/source_metadata_v1.json) after the gate.
  The [helper](../src/rag_workflow_lab/source_context.py) checks the supporting
  chunk within the selected index/snapshot. Model inputs, grounding and a new
  span retain the verified facts and provenance. Original BK02 now passes
  with unchanged retrieved chunks and correct citations. 415 unit and 83
  integration tests passed. See [verification](SOURCE_CONTEXT.md#verification--2026-12-06).

- **Backup runs, 2026-12-05:** migration `0008` and the three-state/six-run
  fixture are deployed. Catalog v1.4.0 enables six tools. Enhanced v6 binds
  `--backup-state-id` and uses `answer_tools_v5`. 410 unit and 81 PostgreSQL
  integration tests passed. See [tool details and live verification](BACKUP_RUN_TOOL.md).
  Live explicit-job BK02 and BK03 passed. Original BK02 failed grounding
  because the first five chunks omitted its job ID. Preserve that historical
  finding and original report. The v7 fix is recorded above.
  Trace localization found the identity chunk at RRF rank 3 and Qwen rank 15.
  The matched follow-up verifies source identity metadata for this pinned source.

- **Recorded query plans, 2026-12-05:** `explain_query_v1` is deployed and
  registered in Enhanced v5 through `--plan-state-id`. Migration `0007`,
  three fixture states/four authored plans and catalog v1.3.0 are verified.
  402 unit and 77 integration tests passed. EQ04 and EQ08 passed with real
  Luna and independent trace read-back. See the [tool map and live runs](EXPLAIN_QUERY_TOOL.md).

- **Live IX03, 2026-12-05:** `gpt-6-luna` correctly reported a present index
  as invalid from the `list_table_indexes` result `[S1]`. The document gate
  rejected all chunks. Read-back confirmed zero document sources in both
  model requests, the exact SQL result and all ten successful spans. Two calls
  used 1,707 tokens. See [run and trace](TABLE_INDEXES_TOOL.md#live-ix03-invalid-index-check--2026-12-05).

- **Live IX02, 2026-12-05:** `gpt-6-luna` chose only index listing for
  `atlas_app.orders`. It correctly distinguished the documented index `[S1]`
  from the different sandbox index `[S6]`. Read-back verified the cited chunk,
  complete SQL result, provenance and all ten successful spans. Two hosted
  calls used 6,868 tokens. See [run and trace](TABLE_INDEXES_TOOL.md#live-ix02-document-and-tool-comparison--2026-12-05).

- **Live IX04, 2026-12-05:** `gpt-6-luna` chose both table tools for
  `atlas_app.customers` in one selection request. The answer meets the
  reference with `[S6]` for schema and `[S7]` for indexes. PostgreSQL read-back
  matched both tool results and all eleven spans. Two calls used 5,688 tokens.
  See [run and trace](TABLE_INDEXES_TOOL.md#live-ix04-multi-tool-check--2026-12-05).

- **Enhanced table index listing, 2026-12-04:** `enhanced_tools_v4` binds
  `--table-index-state-id` and uses `answer_tools_v3`. The separate
  [v1.2.0 tool collection](TABLE_INDEXES_TOOL.md#enhanced-verification) is
  imported and verified. IX01–IX07 exercised real local tool discovery and
  SQL with selector/answer stubs and temporary traces. The hosted IX04 check
  is recorded above. 395 unit and 73 DB integration tests passed.

- **Table-index deployment, 2026-12-04:** [migration `0006`](../migrations/versions/0006_create_table_index_states.py)
  is applied. The [importer](../scripts/import_table_indexes.py) committed eight
  index records across four table entries in `atlas-schema-v1-a`. A read-only
  connection verified the exact records and fixture hash. All [seven development cases](../data/evaluation/dev/table_indexes_questions_v1.json)
  passed earlier against temporary tables. The v1.2.0 registration is recorded above.

- **Live SC04, 2026-12-04:** `answer_tools_v2` correctly compared the deployed
  and documented column types using separate citations. Read-back matched the
  exact SQL result and pinned Atlas DDL chunk. Two requests used 5,317 tokens.
  See [the run and trace](TABLE_SCHEMA_TOOL.md#live-sc04-document-and-schema-comparison).

- **Live SC01 prompt follow-up, 2026-12-04:** `answer_tools_v2` answered the
  sandbox question correctly from `[S6]` and labeled the reference DDL `[S1]`
  separately. The selector input and answer evidence matched the baseline
  apart from the new tool call ID. See [paired runs and trace IDs](TABLE_SCHEMA_TOOL.md#live-sc01-prompt-comparison).

- **Schema answer prompt, 2026-12-04:** a bound schema state selects
  [answer_tools_v2](../src/rag_workflow_lab/prompts/answer_tools_v2.md). The
  exact SC01 evidence payload and selector input matched the pinned live run
  in an offline replay. An integration test checked the new rule, citations and
  trace provenance with model stubs. 390 unit and 68 DB integration tests passed.

- **Live SC01, 2026-12-04:** real `gpt-6-luna` chose only schema inspection and
  used the actual SQL result. It cited both the sandbox and the conflicting
  reference DDL, then concluded with the reference type. Treat the answer as
  partial even though citation validation and all ten spans passed. See the
  [live result and trace ID](TABLE_SCHEMA_TOOL.md#live-sc01-check).

- **Enhanced schema inspection, 2026-12-04:** `enhanced_tools_v3` binds an
  optional schema state and discovers the enabled card from
  [catalog v1.1.0](../data/tools/catalog_v1_1.json). The original collection is
  preserved. SC01 verified real local retrieval, reranking and SQL through a
  temporary trace with stubbed selection and answer. The follow-up audit checked
  both index versions, early CLI rejection of a planned schema card and table
  grounding from a qualified column name. All 390 unit and 67 DB integration
  tests passed. See [details](TABLE_SCHEMA_TOOL.md#enhanced-verification).

- **Schema-inspection deployment, 2026-12-04:** the
  [contract](TABLE_SCHEMA_TOOL.md), [fixture](../data/sandbox/table_schema_v1.json)
  and [six dev cases](../data/evaluation/dev/table_schema_questions_v1.json)
  cover one state with three tables. Migration `0005` and the permanent import
  are verified. All three exact tool results match, as do the missing-table and
  missing-argument checks. The 66 DB integration tests passed after deployment.
  The later v1.1.0 registration is recorded above.

- **Enhanced runtime, 2026-12-03:** the default is `threshold`. Tool-enabled
  `enhanced_tools_v2` proceeds directly from assembled sources to answer
  generation and citation validation. Empty sources return a fixed abstention.
  The saved-ranking checker remains an experiment. Treat earlier v1 live runs
  and their demo as historical. See [current flow](ENHANCED_TOOLS.md).

- **Resume check (2026-12-01):** clean checkout at `e022393`. Catalog/reference
  validation passed for ten cards (two enabled/eight planned), 31 questions and
  the pinned catalog hash. A read-only DB check confirms `0003`, 175 chunks/
  224 vectors and five lag states/four observations. The subsequent tool-card
  embedding increment is complete below. DB tool indexing/retrieval, Luna
  selection and the parallel executor remain unimplemented. Earlier test totals
  are historical; the latest embedding increment passed 350 offline tests.

- **Working:** versioned ingestion/chunking, local Nomic embeddings, raw-SQL
  PostgreSQL/pgvector storage, dense/full-text/RRF retrieval, Simple RAG and
  LLM-only runners, optional Enhanced answer tracing, shared citation-label
  validation and six retrieval metrics at 5/10/20.
- **Current data:** 14 expanded sources, 151 shared-index chunks; dataset
  [v1.8](../data/evaluation/dev/expanded_questions_v1_8.json) has 100 answerable
  questions (50 PostgreSQL, 30 Atlas, 20 combined) and 20 unanswerable. Earlier
  Atlas states/indexes are controls and must remain separate.
- **Selected reranker:** `Qwen/Qwen3-Reranker-4B`, revision
  `22e683669bc0f0bd69640a1354a6d0aebcfeede5`, local MPS/float16, batch-one default,
  [pinned config](../configs/reranker.toml). The owner accepts the wait for a
  one- or two-question school-project demo. The earlier 10-second limit is
  withdrawn; full-set 0.6B/batching experiments are optional. Keep reporting time.
- **Verified 4B result:** all 120 questions/2,400 saved RRF candidate pairs
  completed. Full annotated support @5 improves **82/100 → 92/100**, @10
  **93/100 → 100/100**. Mean reranking **43.69 s/question**, scoring total
  **87 min 23 s**. These are retrieval-support metrics, not Luna answer accuracy;
  the twenty negatives are outside positive means. See [results](QWEN_RERANKER_COMPARISON.md).
- **Live reranked retrieval (added 2026-11-25, live-verified 2026-11-26):**
  `retrieve_reranked(connection, embedder, index_id, question, score_passage, limit=5)`
  in [retrieval.py](../src/rag_workflow_lab/retrieval.py) calls
  `retrieve_hybrid(..., limit=20)`, scores `" > ".join(metadata["heading_path"]) + "\n\n" + text`
  for each candidate and returns the top `limit` (1–20) with `rrf_rank` and
  `reranker_score`. One real P05 check matches all saved candidate/passage/source
  fields, reranked positions, scores and metrics exactly. Enhanced's context
  hook and answer function call it; the later three-question live runner check
  is described below. Report:
  `outputs/validation/live-reranked-P05-20261126T170717699333Z.json`.
- **Evidence policies (added 2026-11-26):** independent `baseline`, `threshold`
  (maximum Qwen score >= 0.95, keep all five) and `sufficiency` modes in
  [evidence.py](../src/rag_workflow_lab/evidence.py). The sufficiency checker uses
  the existing Luna settings and `sufficiency_v1`, with structured status,
  source quotes and missing facts. Only `sufficient` allows generation. Python
  checks attribution, not semantic entailment. The owner replaced the expired
  key; the authorized sample completed: P07/P05 `sufficient`, P19 `insufficient`.
  `whitespace_v1` repairs quote line-wrapping rejection; all three original
  responses pass offline revalidation, with P19 still blocked. See [sample](EVIDENCE_CHECK_SAMPLE.md).
  The subsequent eight-negative follow-up returned `insufficient` for every
  selected gate pass (P30/P39/P40/P79/P80/P126/P128/P129), with no operational
  errors or runtime changes. Review input pins and selection limits before
  inferring quality beyond this diagnostic.
  The twelve-positive follow-up is also complete: all twelve model assessments
  are `sufficient`, but only ten pass runtime validation. P36 removes Markdown
  bold markers in quotes; P122 changes an initial `this` to `This`. These two
  operational errors are preserved in the original `whitespace_v1` reports.
  The subsequent `source_span_v2` repair replays all 23 recorded responses
  offline: 14 positives pass, 9 negatives remain blocked, no validation errors.
  Only P36/P122 change against the prior reviews. `verified_evidence` now
  contains literal source quotes; model assessments/raw responses are unchanged.
  [Enhanced `prepare_context()`](../src/rag_workflow_lab/workflows/enhanced.py)
  combines reranked retrieval and an explicitly selected policy; blocked usable
  context is empty, with original matches retained for inspection.
- **Document-only owner decision (2026-11-26):** keep the 0.95 question gate before Luna and accept
  rejection at 0.94. `threshold_sufficiency` is now implemented: gate on the
  top-five maximum, skip the checker below cutoff, retain all five on a pass
  and still require valid sufficient evidence. Independent controls are preserved.
- **Enhanced answer function (added 2026-11-26):** `answer_question()` calls
  `prepare_context()` and generates only from accepted context, using the shared
  `build_answer_input()`, `answer_v1` and Luna settings/client. Evidence rejection
  returns a fixed English abstention; invalid checker output returns an error
  with no answer, and provider exceptions propagate without retry. The result
  retains full retrieved chunks, source labels and separate checker/generation
  prompts, responses and usage. `outcome` is `answered`, `abstained` or `error`;
  `ok` describes execution, not answer quality. All 280 offline tests and Ruff
  `F` pass. No live model/DB/API calls ran for this increment.
- **Enhanced tracing (added 2026-11-26):** pass `writer` and the caller-loaded
  scorer's `reranker_settings` to `answer_question()`. A separate autocommit
  writer records one `enhanced` trace with hybrid retrieval, reranking, evidence
  validation and separate checker/answer LLM spans. The checker is a child of
  validation and is absent on gate rejection. Exact requests are saved before
  hosted calls; full candidates/ranking, decisions, raw responses and separate
  usage are retained. Errors are sanitized and logging failures abort. No new
  schema is needed. **290 offline tests and 7 tracing DB tests passed** using
  session-local tables and stubbed retrieval/models; no public trace writes,
  local model inference or API calls ran. [Trace map](TRACING_PLAN.md#enhanced-workflow--2026-11-26).
- **Enhanced runner (added 2026-11-26):**
  [run_enhanced_rag.py](../scripts/run_enhanced_rag.py), matching lock and
  [runner tests](../tests/unit/test_enhanced_runner.py). Defaults to expanded
  v1.8 and `threshold_sufficiency`; requires index ID, explicit question selection
  and `--call-api`. Repeat `--question-id` for a small batch or choose `--all`.
  Validates exact scope before models/clients, loads Nomic/Qwen once, reuses
  resources, traces every question and preserves partial reports on errors.
  The lock shares Simple's dependency resolution. **304 offline tests pass.**
- **Live runner check:** `enhanced-20261126T205344979041Z` processes P07/P30/P19
  with three hosted requests: P07 gives both correct names with S1, P30 is
  checker-insufficient and P19 is gate-rejected without Luna. Three `ok` traces
  and twelve `ok` spans match exact prompts/responses/usage, quote attribution,
  source IDs and code/dataset hashes in a fresh read-back. Corpus fingerprints
  are unchanged; DB totals are 27 traces/49 spans. Question times are
  32.82/31.46/63.87 s; model loads are separate. This is a selected execution
  check, not general answer accuracy. Raw report:
  `outputs/answers/enhanced-20261126T205344979041Z.json`;
  audit/source: `outputs/validation/enhanced-live-20261126.json` and
  `outputs/validation/verify-enhanced-live-20261126.py`.
- **Shared citation labels (added 2026-11-28):**
  [validation.py](../src/rag_workflow_lab/validation.py) checks completed
  Simple/Enhanced answers with `citation_labels_v1`. Unknown labels fail the
  workflow; raw text/provider status/usage stay intact. A traced check creates
  `answer_citations`, separate from the LLM span; no hosted call is added.
  Checks allow no citations and skip incomplete replies/fixed Enhanced abstentions.
  This is membership only, not factual support or citation completeness.
  **317 offline tests and 7 tracing DB tests passed**. Offline replay validates
  fourteen saved answers and skips two fixed abstentions; all source files and
  old traces are preserved. Audit: `outputs/validation/citation-replay-20261128.json`.
- **Latest owner direction (2026-11-29):** at least six shared tools, with ten
  considered. [TOOL_CATALOG](TOOL_CATALOG.md) proposes six initial capabilities
  and four diagnostic extensions; the exact catalog/contracts/budgets are not
  frozen. Count available tools, actual invocations and model decision rounds
  separately. Preserve v1.8; new tool observations/questions need separate versions.
- **Document tool (added 2026-11-29):**
  [tools/retrieval.py](../src/rag_workflow_lab/tools/retrieval.py) defines
  `search_documents_v1`, `TOOL_DEFINITION` and `make_search_documents(...)`.
  Bind connection/embedder/index/scorer once; the returned callable takes only
  `query`. Enhanced calls it through Python; Luna receives no tool catalog.
  Same hybrid/RRF/Qwen top five, whole text/order/scores and model prompts;
  returned metadata is restricted to the documented source/score fields and
  heading path. Gate/checker/generation remain outside the tool.
  Traced calls add a `tool:search_documents` parent for hybrid/reranking;
  root configuration records definition/version/fixed selection and the runner
  hashes the new module. **323 offline tests, 7 tracing DB tests and Ruff `F`
  passed**, with stubbed models and session-local DB tables. No new inference,
  hosted requests, migration, public traces or dataset changes.
- **Replica-lag tool (2026-11-29):**
  [Contract](REPLICA_LAG_TOOL.md), [fixture](../data/sandbox/replica_lag_v1.json)
  and [dev cases](../data/evaluation/dev/replica_lag_questions_v1.json).
  Five alternative states have 3/12/5/NULL/no-row observations; four records
  include stable IDs and invented UTC times. `get_replica_lag_v1` exposes
  only `replica_id`, with state/DB bound by the application, and returns
  `available`/`unavailable`/`not_found` plus measurement provenance. Thresholds
  stay in documents, gold expectations in evaluation data. Five cases share
  one question template, pin fixture/document hashes and remain separate from
  v1.8. Their case format is not accepted by current document runners.
  [Migration 0003](../migrations/versions/0003_create_replica_lag_tables.py)
  creates state/observation tables. [Importer](../scripts/import_replica_lag.py)
  validates/commits one immutable fixture atomically. SQL lives in
  [store.py](../src/rag_workflow_lab/store.py); bind a read-only reader with
  `make_get_replica_lag(reader, state_id, *, writer=None, trace_id=None)` in
  [tools/database.py](../src/rag_workflow_lab/tools/database.py). Optional tracing
  records one tool span, arguments, state/fixture provenance and exact result.
  **337 offline tests, 7 replica-lag DB tests, 7 tracing DB tests and Ruff `F`
  passed**. DB checks use session-local tables with the new DDL, not permanent
  migration. SQL previews and before/after audit are under
  `outputs/validation/replica-lag-implementation-20261129/`.
  The subsequent authorized deployment applied `0003` and committed five
  states/four observations. All five permanent-table tool results match
  references; six existing corpus/index/trace table content fingerprints and
  fixture/case/v1.8/runtime-code hashes are unchanged. No model calls or new
  public traces. Seven replica-lag DB tests passed again after deployment.
  Audit: `outputs/validation/replica-lag-deployment-20261129/verification.json`.
  That deployment left repository/database revisions at `0003`; the later
  `0004` preparation and subsequent application are recorded below.
- **Tool-selection decision (2026-11-29):** the owner approved hybrid search
  over tool cards alongside documents: five document chunks and at most three
  distinct enabled tool candidates from a planned catalog of at most ten.
  [Design/research note](TOOL_CATALOG.md#tool-retrieval-and-invocation--2026-11-29)
  distinguishes candidate retrieval from selection/arguments/execution, cites
  primary sources and records one bounded Luna selection pass for Enhanced.
  Zero selected tools is valid; Python validates and executes registered calls.
  No observation-driven replanning. At this checkpoint it was approved but not
  implemented (the 2 December increment below integrates it), and
  supersedes the five-candidate proposal and earlier rules-only selection.
  Recommended execution: independent calls in parallel, one per selected
  candidate and up to three simultaneous calls, with separate read-only DB
  connections. Those budgets, schemas, dependency/failure handling and document
  gate interaction remain open. Keep small-catalog/all-tools and fair
  shared-access controls; do not claim a measured benefit from retrieval.
- **Tool catalog v1 (2026-11-29):** [catalog_v1.json](../data/tools/catalog_v1.json)
  holds all ten cards at the owner's request. Two are enabled (`search_documents`,
  `get_replica_lag`) and must match their code `TOOL_VERSION`/`TOOL_DEFINITION`
  parameters. Eight are planned with draft schemas.
  [tools/catalog.py](../src/rag_workflow_lab/tools/catalog.py): `load_catalog`,
  `validate_catalog`, `card_text`; only purpose, use conditions, argument
  descriptions and examples are retrieval text.
  [Tool-retrieval references](../data/evaluation/dev/tool_retrieval_questions_v1.json)
  now have 32 questions (v1.1.0) in six case types and pin the catalog SHA-256. They store
  required/optional tools and missing arguments only, with no answers.
  [evaluation/tool_questions.py](../src/rag_workflow_lab/evaluation/tool_questions.py)
  validates them. **344 offline tests and Ruff `F` passed**; no model/DB/API work.
  Open: whether Enhanced's tool search includes `search_documents`.
- **Tool-reference extension (2026-12-01):** appended T32, a deployed-column-type
  question requiring `inspect_table_schema`. T01–T31, catalog bytes and saved card
  vectors are unchanged. Dataset v1.1.0 has 4/10/6/7/3/2 questions across the six
  existing case types. Catalog/reference checks and all 350 offline tests passed;
  no migration, DB or model call ran. Use all 32 references for the next diagnostic.
- **Local tool embeddings (2026-12-01):**
  [embed_tool_catalog.py](../scripts/embed_tool_catalog.py), matching lock and
  [tests](../tests/unit/test_embed_tool_catalog.py). Same pinned Nomic adapter,
  CPU/float32, one model load, one prefix and full-input token preflight. All
  ten descriptions are embedded (two enabled/eight planned); no tool executes.
  Real run: ten distinct normalized 768-dimensional vectors, 94–161 tokens,
  no truncation. Artifact version `tool-card-embeddings-v1`:
  `outputs/tool_embeddings/20261201T152133823698Z/tool_embeddings.json`.
  It preserves catalog/card/input/version/status, vector/token data and
  model/runtime/code/lock provenance. Existing outputs are not overwritten;
  partial failures do not publish an artifact. **350 offline tests and Ruff `F`
  passed**. Real artifact norm/prefix/hash/runtime checks passed; eight protected
  existing inputs/adapter files are unchanged. Network was blocked during local
  loading/inference. No DB, query embedding, retrieval evaluation, Qwen or API
  call ran. Audit: `outputs/validation/tool-card-embeddings-20261201/verification.json`.
- **Tool storage preparation (2026-12-01):** raw-SQL
  [0004](../migrations/versions/0004_create_tool_embeddings.py) creates one
  `tool_embeddings` table, keyed by `(index_id, tool_name)`, with card text,
  schemas/status/version, model/catalog provenance and `vector(768)`. Downgrade
  drops only this table. **Preparation checkpoint:** repository head `0004`,
  application DB `0003`, no permanent tool table. All nine public-table content
  fingerprints/counts are unchanged. **350 offline tests, four temporary-table
  schema tests and Ruff `F` passed.** SQL previews and before/after audit:
  `outputs/validation/tool-embedding-schema-0004/`. No importer or model call.
- **Tool migration applied/verified (2026-12-01):** the owner applied `0004`.
  Read-only verification confirms `0004 (head)`, zero tool rows, all 19 columns,
  `vector(768)`, the composite primary key and ten CHECK constraints. The eight
  prior application-table content fingerprints/counts are unchanged. Audit:
  `outputs/validation/tool-embedding-migration-0004-applied/verification.json`.
  No migration rerun, import or model call; no application test rerun for docs only.
- **Tool embedding import (2026-12-01):**
  [script](../scripts/import_tool_embeddings.py) `load_tool_embeddings()` validates
  the saved JSON/catalog/current model profile before a DB connection.
  [store.py](../src/rag_workflow_lab/store.py) `save_tool_embeddings()` writes
  immutable rows in the caller's transaction, rejecting conflicts/unexpected
  collection members. The CLI commits the complete artifact atomically.
  Collection: `tools-c7699f065b869e33014bec6d2e827d8e37ba362f8e007cac8b134f6c30c34be0`.
  Ten rows (two enabled/eight planned), exact metadata/float32 read-back and an
  identical second import are verified. Nine other public tables and eight
  protected inputs are unchanged. **357 offline tests, nine temporary-table
  tool schema/import DB tests and Ruff `F` passed.** The downgrade test now
  compares public table OIDs, avoiding name-shadowing false failures.
  No new migration, model call or tool execution. Audit:
  `outputs/validation/tool-embedding-import-20261201/verification.json`.
- **Tool hybrid retrieval (2026-12-01):**
  [module](../src/rag_workflow_lab/tool_retrieval.py) `retrieve_tools()` returns
  at most three distinct candidates, enabled-only by default. `rank_tools()`
  retains full dense/full-text/RRF lists and the single query embedding for
  diagnostics. SQL/profile lookup is in store.py; the shared fusion helper now
  accepts `id_field`, defaulting to document `chunk_id`. Tool pools are ten,
  English OR `card_text` search, equal RRF `k=60`; no tool reranker/selector.
  [Checker](../scripts/check_tool_retrieval.py) and exact reused dependency lock
  validate the complete stored artifact before one Nomic load, then run read-only.
  Raw report: `outputs/tool_retrieval/tools-20261201T195352180824Z.json`.
  Thirty positive cases: full-set @3 **27/30 dense, 26/30 full-text, 28/30 RRF**;
  two no-tool cases ungraded. RRF misses T16/T17 (`search_documents` rank four).
  All ten cards, including eight planned descriptions, were explicitly searched;
  this is discovery quality, not successful selection/execution or answer quality.
  Four saved-query runtime replays confirm enabled-only filtering separately.
  **372 offline tests, seventeen tool DB tests and Ruff `F` passed.**
  Audit: `outputs/validation/tool-retrieval-20261201/verification.json` independently
  verifies cosine/RRF/metrics; ten public tables/eight protected inputs unchanged.
  No Qwen, hosted request, tool execution or DB write. [Guide](TOOL_RETRIEVAL.md).
- **Tool-enabled Enhanced (2026-12-02):** [guide](ENHANCED_TOOLS.md), version
  `enhanced_tools_v1`. Document search runs once; 0.95 gates only its context.
  Rejection permits additional tools and tool-only answers. Discovery excludes
  `search_documents` before SQL limits; one Luna native selection pass chooses
  up to three distinct registered calls. The whole batch is validated before
  selection-order dispatch, then joint sufficiency sees actual tool results plus
  accepted documents. Currently only `get_replica_lag` is executable additionally.
  Source labels, quote checks and answer citations cover both source kinds.
  [enhanced_tools.py](../src/rag_workflow_lab/workflows/enhanced_tools.py) owns
  mixed evidence; [tool_selection.py](../src/rag_workflow_lab/tool_selection.py)
  owns selection/validation/dispatch. Prompts: `tool_selection_v1`,
  `sufficiency_tools_v1`, `answer_tools_v1`. Supply both `tool_index_id` and
  `replica_state_id` to `enhanced.answer_question()` or the matching runner flags;
  mode must be `threshold_sufficiency`. The runner also supports `--question`.
  Trace stages include document gate, discovery, native selection, argument
  checks, actual calls and joint checker. Existing document-only controls stay
  unchanged without the two flags. **392 offline tests, 62 temporary-table DB
  tests, Ruff `F` and locked CLI help passed.** Models were stubbed; actual tool
  SQL/traces were tested. Ten permanent tables/eight protected files unchanged;
  no paid calls, model inference, migration or permanent trace writes.
  Audit: `outputs/validation/enhanced-mixed-evidence-20261202/verification.json`.
- **Live tool-enabled check (2026-12-02):** real Nomic/Qwen/Luna completed the
  raw lag question for `atlas-lag-v1-b`. Documents passed at max Qwen 0.998286;
  five documents plus actual `get_replica_lag` result formed S1–S6. Luna selected
  the correct replica, checker accepted literal S6 quotes, and answer reported
  12.0 seconds with timestamp/synthetic provenance and S6 citation. Three hosted
  requests, 6,743 input/171 output tokens; 31.81 s excluding model loads.
  One new trace/12 successful spans; totals 28/61. Independent DB read-back
  matches requests/responses/usage/results/order; eight other tables and prior
  traces/spans are unchanged. No application code/settings changed or suite
  rerun. Report: `outputs/answers/enhanced-tools-20261202T200843222560Z.json`;
  audit/verifier: `outputs/validation/enhanced-tools-live-20261202/`.
  [Scope and limits](ENHANCED_TOOLS.md#first-live-check--2026-12-02).
- **Live tool-only check (2026-12-02):** raw question asks for observation ID,
  timestamp and replay-lag fields. Normal retrieval/reranking returned five
  candidates; max Qwen 0.665411 failed the unchanged 0.95 gate. No document
  context was forced/cleared. Luna selected the lag tool with zero document
  sources; actual SQL result was the only checker/answer source, S1. The answer
  correctly returned the state-b ID/time/12 seconds and cited S1. Three hosted
  calls, 1,852 input/243 output tokens; 31.25 s excluding loads. One new trace/
  twelve successful spans; totals 29/73. Independent read-back verifies empty
  selector documents, tool-only prompts, actual results, usage, quotes/citations,
  stage order/parents and unchanged prior DB rows/protected inputs/runtime code.
  Report: `outputs/answers/enhanced-tools-20261202T201803089713Z.json`;
  verifier/audit: `outputs/validation/enhanced-tool-only-live-20261202/`.
  No application code/settings/migration changed or suite rerun.
  [Details and limits](ENHANCED_TOOLS.md#live-tool-only-check--2026-12-02).
- **NULL/no-row live checks (2026-12-02):** same field-lookup question as the
  available state-b tool-only run; only bound state changes to d/e. Both document
  gates reject at 0.665411. Actual tool results are `unavailable`/NULL and
  `not_found`; sufficiency returns partial/insufficient. Both abstain normally,
  skipping final generation and citation checks. No fabricated numeric value.
  Four hosted requests total, 2,449 input/385 output tokens; 29.08/30.14 s
  excluding loads. Two new traces/twenty successful spans; totals **31/93**.
  Independent read-back verifies requests/responses/usage, quotes, source scope,
  tool results, call order/parents and skipped generation. Eight other tables,
  all old traces/spans, protected inputs and runtime code are unchanged. No
  application code/settings/migration changed or suite rerun.
  Reports: `outputs/answers/enhanced-tools-20261202T202337899288Z.json` and
  `outputs/answers/enhanced-tools-20261202T202435216278Z.json`.
  Audit/verifier: `outputs/validation/enhanced-unavailable-live-20261202/`.
  [Details](ENHANCED_TOOLS.md#live-nullno-row-checks--2026-12-02).
- **Supervisor materials (2026-12-02):** [package](presentations/2026-12-02/README.md)
  has a three-page English briefing PDF/Markdown, timed notes targeting 16 minutes
  plus four minutes of questions, and one runtime-only SVG/5400 x 3930 PNG/PDF
  diagram. It shows manual workflow selection, planned router/Agentic, current
  document gate/tool selection/joint sufficiency/citations and tracing. Preparation
  and evaluation are covered in the briefing, outside the runtime diagram.
  Saved manifests/reports verify its figures; every PDF page was rendered and
  visually checked. Renderer Ruff `F`, links and `git diff --check` pass; no model/
  DB calls, application changes or suite rerun. Audit:
  `outputs/validation/supervisor-presentation-20261202/verification.json`.
  Owner review/rehearsal is next for these artifacts; engineering scope is unchanged.
- **Pipeline visual revision (2026-12-03):** same runtime-pipeline PDF/PNG/SVG
  paths in the [package](presentations/2026-12-02/README.md). Blue Simple, teal
  Enhanced and purple Agentic lanes now have matching arrows and explicit status
  labels. Full action/input/output explanations replace terse cross-box references;
  the picture can be presented on its own. Named input/answer boxes are reflected
  in the speaking notes. Briefing PDF/text are unchanged. One-page PDF and
  6600 x 5220 PNG pass visual review, SVG/bounds checks, renderer Ruff `F`, links
  and `git diff --check`; no application changes or model/DB/API calls. Previous
  artifacts and revised audit/previews:
  `outputs/validation/runtime-pipeline-revision-20261203/`.
- **Local owner narrative (2026-12-03):** [Turkish project explanation](presentations/proje-anlatimi-tr.md)
  is a Git-ignored, untimed Markdown companion for discussion with the supervisor.
  It covers the work to date and distinguishes measured development results,
  current validation limits and planned Agentic/router work. The English corpus,
  prompts, existing briefing/diagram content and runtime behavior are unchanged.
- **Recorded Enhanced demo (2026-12-03):** [local package](presentations/enhanced-demo/README.md)
  includes a two-page PDF/PNGs and a Turkish walkthrough, generated from new run
  `enhanced-tools-20261203T170254658518Z`, trace
  `507d41c4-067b-4f12-9172-4e8ad88e1d61`. Pass-through observers preserve the real
  20 dense + 20 full-text outputs, 25-way RRF union, twenty scored pairs and five
  selected chunks. Ordinary DB tracing records the twelve actual spans. The
  native `get_replica_lag` call returned 12.0 seconds; answer cites S6. Three
  hosted calls used 6,898 tokens. One trace/twelve spans added (totals 32/105);
  eight non-trace table fingerprints unchanged. Full JSON is a sibling file and
  embedded PDF attachment. Offline source/DB-snapshot checks and visual/text/
  attachment checks pass. Read the saved package; do not rerun the paid capture
  merely to open or rebuild the PDF. Core source/configuration is unchanged.
- **Not built:** remaining eight sandbox tools/fixtures, concurrent/dependent
  tool execution, Agentic graph/registration, router,
  router spans, semantic grounding/citation completeness and retry policy.

### Next small increment

For the supervisor discussion, review the local Turkish narrative and recorded
Enhanced demo with the owner; the runtime diagram remains the architecture view.
The English timed notes remain separate earlier material. Keep the November
package historical.

Mixed-evidence, naturally rejected-document/tool-only and NULL/no-row live Luna
checks and independent DB read-back are complete. Do not repeat paid checks merely
to resume. The matched SC01 repeat and the SC04 document-plus-tool check are
complete. Live IX04 verified two-tool selection, IX02 compared document and
sandbox indexes, and IX03 verified a tool-only answer about an invalid index.
`explain_query`, `get_backup_run` and `get_table_statistics` are deployed.
The current scope is seven capabilities. Start with the [first Agentic decision
exercise](AGENTIC_ARCHITECTURE_OPTIONS.md#first-decision-exercise) in Python.
Candidate visibility, development cases and limits remain open. The other three
tool proposals are optional.
Verified source context resolved the recorded BK02
identity gap. The metadata registry currently covers the expanded backup source.
The remaining index, plan and backup cases have offline/model-stub coverage.
Broader live answer quality is not established. The owner resolved document-search overlap and gate placement:
do not reopen these as unanswered design questions. Keep the old 32-question
diagnostic and document-only controls unchanged. Do not re-embed/re-import or
repeat the 120-question Qwen benchmark merely to resume. Concurrency, dependent
planning, optional extra tools and the all-tools-present selector comparison
remain later work. The chosen development cutoff does not freeze a thesis policy.

`answer_question(connection, embedder, client, generator, index_id, question,
score_passage, *, mode, writer=None, reranker_settings=None, run_id=None,
question_id=None, configuration=None, tool_index_id=None, replica_state_id=None,
schema_state_id=None, table_index_state_id=None, plan_state_id=None, backup_state_id=None, statistics_state_id=None)`
is a Python API, not a CLI. In document-only combined mode it makes
zero hosted calls on gate rejection, one checker call on evidence rejection,
and two calls on sufficient evidence. `generation=None` means no answer call.
Otherwise `generation` holds prompt/version/hash/settings and the raw response
including usage. Invalid checker output and incomplete/empty answers have
`outcome="error"`; normal evidence abstention has `ok=true`. Completion/nonempty
checks do not establish factual support or answer accuracy. A completed,
nonempty generated reply now runs the shared citation check; invalid labels
set `ok=false`/`outcome="error"`. `citation_validation` contains the result or
is null when skipped. A traced accepted/completed path now has seven spans;
the historical 26 November run still has five for P07.

Use [the terminal runner](COMMANDS.md#enhanced-rag) to load real models and call
this Python API with tracing. Its summary separates `answered`, `abstained`
and `error`; operational failures stop the batch while normal abstentions
continue. Reports are under `outputs/answers/`; if an exception has no returned
trace ID, locate DB rows using the recorded run/question IDs. No retry is added.

When tracing, `reranker_settings` must describe the scorer actually loaded:
`model_id`, `revision`, `device`, `dtype`, `max_tokens`, `instruction`. The workflow
records sequential batch size one; it does not load or infer a model. Supply
safe dataset/code provenance through `configuration`. Without a writer the
previous untraced behavior and return fields are preserved. With a writer the
result additionally contains `trace_id`. No writer/client/connection is closed
or committed by the workflow. Normal rejection finishes as `ok`; malformed or
incomplete output finishes as `error`. Cost stays NULL unless separately known.

`threshold_sufficiency` is available in `assess_evidence()`, `prepare_context()`
and `check_evidence.py --mode`. It retains a nested `gate` decision and
`checker_called` on returned combined results. An all-rejected selection runs
without API credentials or client creation. If any gate passes, the runner
requires key/settings and `--call-api` before starting. Provider failures stop
as operational errors; no retry is added. See [commands](COMMANDS.md#compare-evidence-policies-on-saved-rankings).

`source_span_v2` first matches literal/whitespace text, then narrowly recovers
bold markers and model-initial capitalization. Recovery must be unique, retains
all remaining wording/casing and returns literal source text. The updated
`validate_assessment()` returns these `verified_evidence` records without
mutating the model assessment. Current offline decisions are 14 positives
allowed/9 negatives blocked. Original P36/P122 failure reports remain historical
evidence; use the versioned replay for the current validated decisions.
[Commands](COMMANDS.md#compare-evidence-policies-on-saved-rankings).

P05/P19's original runtime reports contain quote-validation errors, although
their model responses completed. Only whitespace differed from source quotes.
The earlier `whitespace_v1` repair fixed this; the paired review records an
offline replay of the same responses, not three new live calls. P05's S4
EXPLAIN ANALYZE passage is unannotated alternative support; its saved 2/3
coverage does not alone establish semantic insufficiency. No references changed.

Integration note: `build_answer_input()` is reused unchanged. Live SQL results
include `title`; fused full-text-only matches have `distance=None`. The source
labels preserve IDs and distance, while `retrieved_chunks` keeps RRF/reranker
metadata outside the answer prompt. Saved probe/evidence contexts omit `title`;
do not pass them directly to the answer builder without restoring source metadata.

The first live P05 check is complete; do not repeat it just to resume. Nomic
CPU and Qwen MPS/float16 loaded successfully in one environment using the
unchanged `check_retrieval.py.lock`. The scorer uses `[reranker]` settings from
[configs/reranker.toml](../configs/reranker.toml), raw question and complete
heading/body passages. The twenty live candidates, complete reranked order and
scores match the saved full run exactly. Coverage remains 2/3 at five and 3/3
at ten/twenty. Retrieval + reranking took 33.66 s, of which scoring took 32.74 s;
model loads were separate (0.90 s Nomic, 16.50 s Qwen). Final context token
budget remains open; the initial five-chunk target does not freeze the protocol.

Do not call the complete Enhanced workflow finished before its fixed tool
behavior is implemented. Simple stays dense-only. Do not repeat the 87-minute
benchmark or run paid calls just to resume.

**Threshold discussion, 26 November:** [research/replay](RERANKER_THRESHOLD_REVIEW.md)
compares question gating with individual chunk filtering. A maximum-score cutoff
of 0.95 passes every answerable question but also 8/20 negatives; applying that
cutoff to each chunk separately drops full annotated support @5 from 92 to 85.
The 0.95 question gate is now implemented as an explicit comparison mode,
not a selected final policy. These saved-score development results do not measure
answer accuracy. Retain the unfiltered baseline; any chosen policy needs
development/calibration and a separate held-out evaluation.

The owner requested broader alternatives research, then approved implementation
of the three independent modes. The [extended review](RERANKER_THRESHOLD_REVIEW.md#alternatives-review--2026-11-26)
distinguishes scope filtering, context sufficiency, post-answer grounding and
corrective retrieval. Only the evidence comparison is added: no fallback,
automatic context expansion or new model at that stage. The later shared
citation-label check is now implemented. The checker
is opt-in and fallible. Enhanced answer generation and optional tracing are
connected in Python. The subsequent document-only and tool-enabled live checks
are recorded in the resume snapshot; remaining tool capabilities are not implemented.

### Focused code and evidence map

| File | Why read it next |
| --- | --- |
| [retrieval.py](../src/rag_workflow_lab/retrieval.py) | Live dense/full-text/RRF and `retrieve_reranked()` (fused top 20 → caller scorer → top `limit`) |
| [tools/retrieval.py](../src/rag_workflow_lab/tools/retrieval.py), [tool tests](../tests/unit/test_retrieval_tool.py) | Query-only `search_documents_v1`, application-bound scope, explicit result contract and tool trace parent |
| [test_hybrid_retrieval.py](../tests/unit/test_hybrid_retrieval.py) | RRF tests and reranked-path tests, including passage/order parity with the probe |
| [store.py](../src/rag_workflow_lab/store.py), [llm.py](../src/rag_workflow_lab/llm.py) | SQL results already include chunk text/metadata; existing cited context construction |
| [reranker_smoke.py](../scripts/reranker_smoke.py) | Native `pair_tokens`, `score`, `score_batch`; no silent truncation |
| [reranker_probe.py](../scripts/reranker_probe.py) | Saved-candidate selection, whole-passage assembly, ranking and provenance |
| [tracing.py](../src/rag_workflow_lab/tracing.py), [test_enhanced_tracing.py](../tests/unit/test_enhanced_tracing.py) | Raw-SQL writers, `retrieve_reranked_with_trace()` and `generate_with_trace()`; stage/lifecycle, safe errors and logging-failure checks |
| [simple.py](../src/rag_workflow_lab/workflows/simple.py) | Existing Simple trace ownership, unchanged |
| [enhanced.py](../src/rag_workflow_lab/workflows/enhanced.py), [test_enhanced.py](../tests/unit/test_enhanced.py) | `prepare_context()` plus accepted-context `answer_question()`; optional root tracing; fixed tools pending |
| [validation.py](../src/rag_workflow_lab/validation.py), [test_validation.py](../tests/unit/test_validation.py) | Pure, versioned citation membership check; workflows call it after completed generation, with optional `answer_citations` tracing |
| [run_enhanced_rag.py](../scripts/run_enhanced_rag.py), its lock and [runner tests](../tests/unit/test_enhanced_runner.py) | Live question selection/scope checks, cached model loading, native scoring progress, traced answers and partial error reports |
| [evidence.py](../src/rag_workflow_lab/evidence.py), [sufficiency_v1.md](../src/rag_workflow_lab/prompts/sufficiency_v1.md) | Three independent policies, strict checker output and literal quote checks |
| [check_evidence.py](../scripts/check_evidence.py), its lock, [test_evidence.py](../tests/unit/test_evidence.py), [runner tests](../tests/unit/test_evidence_runner.py) | Saved top-five replay, paid opt-in, provenance and offline failure/decision coverage |
| [test_reranker_smoke.py](../tests/unit/test_reranker_smoke.py), [test_reranker_probe.py](../tests/unit/test_reranker_probe.py) | Existing offline scoring/candidate tests |

Saved local evidence, all present at handoff:

- Raw 4B run: `outputs/reranking/qwen4b-probe-20261125T202218873027Z.json`.
- Independent audit: `outputs/validation/qwen4b-full-20261125T202218873027Z.json`.
- Live P05 check: `outputs/validation/live-reranked-P05-20261126T170717699333Z.json`;
  includes the temporary verification source, runtime hashes and full twenty matches.
- RRF input: `outputs/retrieval/hybrid-20261125T133826756751Z.json`.
- Offline evidence replays: `outputs/evidence/evidence-baseline-20261126T184857860062Z.json`
  and `outputs/evidence/evidence-threshold-20261126T184857860354Z.json`. Baseline
  allows 120/120; threshold allows 100/100 positives plus 8/20 negatives.
  These are gate decisions, not answer accuracy. Contexts match exactly.
- Attempted P07: `outputs/evidence/evidence-sufficiency-20261126T190007781039Z.json`;
  sanitized auth diagnosis: `outputs/validation/luna-auth-check-20261126.json`.
  P07/P05/P19 editorial preparation: `outputs/validation/evidence-sample-preflight-20261126.json`.
  This authentication failure is historical; the owner replaced the key.
- Completed sample reports: `outputs/evidence/evidence-sufficiency-20261126T190542214886Z.json`
  (P07), `outputs/evidence/evidence-sufficiency-20261126T190554878399Z.json` (P05),
  `outputs/evidence/evidence-sufficiency-20261126T190623012759Z.json` (P19).
  Review/replay: `outputs/validation/evidence-sample-20261126.json`. The raw
  P05/P19 reports preserve pre-repair errors; use the paired review for current
  validation decisions and [the summary](EVIDENCE_CHECK_SAMPLE.md) for limitations.
- Negative follow-up: `outputs/validation/evidence-hard-negatives-preflight-20261126.json`,
  `outputs/validation/evidence-hard-negatives-runs-20261126.json` (all eight raw
  reports), `outputs/validation/evidence-hard-negatives-20261126.json` (audit/review).
  All eight were live-validated with the current unchanged checker. Mean 2.40 s;
  15,815 input / 1,183 output tokens; no final answers or DB access.
- Positive follow-up: `outputs/validation/evidence-positives-preflight-20261126.json`,
  `outputs/validation/evidence-positives-runs-20261126.json` (first five),
  `outputs/validation/evidence-positives-resume-runs-20261126.json` (remaining seven),
  `outputs/validation/evidence-positives-20261126.json` (paired review/audit).
  All twelve were called once under unchanged settings. Ten runtime passes,
  two quote errors; mean 2.72 s; 29,091 input / 1,734 output tokens.
- Current offline repair: `outputs/validation/evidence-quote-replay-20261126.json`.
  Reuses all 23 original responses, records old/new decisions and hashes, and
  verifies all 61 recovered quotes against their cited source bodies. No paid
  calls; 261 unit tests passed. No source/prompt/model-setting change.
- Combined-mode audit: `outputs/validation/evidence-combined-20261126.json`;
  real offline CLI P19: `outputs/evidence/evidence-threshold_sufficiency-20261126T201540745593Z.json`.
  23 records: 14 allow/9 block, P19 skipped, 22 saved checker responses reused.
  273 tests and Ruff passed; no new API/DB calls or final-answer generation.
- Shared index ID and earlier control indexes: STATUS's index list above its
  selected-reranker section. Do not substitute an Atlas-only index.
- Supervisor diagram: [presentation folder](presentations/2026-11-23/README.md),
  updated with selected 4B/full-run results; the older speaking notes are dated.

### Local state and verification boundary

Checkout checked at the start of this 29 November planning increment: `main`,
HEAD `60ca4fa` (`Implement shared citation-label validation and integrate into workflows`).
The worktree was clean at that point. Current uncommitted changes document the
owner's six-to-ten-tool direction and proposed catalog; application code is unchanged.
The combined evidence mode, live runner and citation membership checks are implemented.
Inspect `git status` and `git diff`; preserve existing work. Model files under `data/local/` and run reports under
`outputs/` are local/ignored artifacts, not guaranteed by a fresh clone.

The earlier 25-November handoff confirmed the pinned 4B model directory and both safetensors
shards exist. The saved full-run SHA-256 matches its audit; recorded runtime-code
hashes matched the files at that date. No weights were reloaded, inference rerun or live
DB/API state checked in that refresh. Earlier unit-test counts and service checks below are dated
evidence, not newly executed checks. Use [COMMANDS](COMMANDS.md) for existing
offline test/reference commands; verify services before later DB work. No new
Alembic migration is implied by a reranker adapter.

The reranked-retrieval increment (2026-11-25) passed 233 offline unit tests,
Ruff `F` checks and `git diff --check`. `reranker_smoke.py`, `reranker_probe.py`
and `check_retrieval.py` are unchanged, so the saved reports' code hashes still
match. No model, DB or API access occurred in that increment.

On 26 November, **233 offline tests passed again** and the live P05 check above
loaded both models and read the exact index scope. PostgreSQL was healthy and
`transaction_read_only` was verified `on`; there were zero DB/trace writes or
hosted calls. This is dated verification, not a guarantee for the next session.

The later evidence-policy increment passed **252 offline tests**, both real
offline replays and an installed-SDK/mock-HTTP structured-output check. It
made no network/model/DB calls and added no migration. Exact code/input hashes
are saved in the new evidence reports; old benchmark inputs/reports are unchanged.
The current worktree also contains existing presentation/review edits; inspect
and preserve them. Evidence checks are not yet written to DB traces.

The subsequent three-question live sample and whitespace-only quote repair
passed **254 offline tests** and Ruff `F`. Exactly three live responses were
revalidated offline after the repair; no additional hosted calls, benchmark
reruns or DB access were needed. The earlier expired-key issue is resolved.

## Goal and established decisions

Build a PostgreSQL documentation/sandbox assistant for an Agentic RAG thesis.
The working study compares Simple, Enhanced, Agentic and a later router;
the exact research question and final protocol remain open.

- English repository; Turkish chat. Small, testable steps and simple code.
- Docker PostgreSQL + pgvector; Psycopg raw SQL without ORM; Alembic migrations.
- Local Nomic for embeddings, Luna Responses API for the first generator.
- Selected Qwen3-Reranker-4B, pinned local MPS/float16, batch-one default; latency accepted for the project/demo.
- Project-owned PostgreSQL tracing and Python Agentic orchestration.
- Public docs + synthetic runbooks/frozen DB state; LLM-only, changed-evidence
  and insufficient-evidence controls. Keep development and held-out data separate.

## Approved initial workflow decisions

Simple = dense retrieval + one answer call. Enhanced = dense/full-text search,
RRF merge/deduplication, reranking + the same answer setup; relevant tools
follow fixed Python conditions. Share corpus/chunks, embedding and generator
settings, answer prompt and maximum context budget. Both cite evidence/may
abstain. Agentic tool access should be comparable; its dynamic control details
are deferred. Dense-only → hybrid-only → hybrid + reranking are development
ablations. Qwen3-Reranker-4B is selected; exact tools and final budgets remain open. See
[METHOD_DESIGN](METHOD_DESIGN.md#approved-initial-simple-and-enhanced-design).

## Earlier preparation and development records

The owner approved 100 answerable questions (50 PostgreSQL-only, 30 Atlas-only,
20 combined) plus 20 unanswerable and broader topics. The
[source/topic/question matrix](RETRIEVAL_DATASET_PLAN.md) is complete: eight
PostgreSQL scopes, six authored Atlas documents, exact budgets and evidence
requirements. [Version 1.7.0](../data/evaluation/dev/expanded_questions_v1_7.json)
completes all 120 development questions: 50 PostgreSQL-only, 30 Atlas-only,
20 combined answerable and 20 unanswerable. No question-preparation slots remain.
The development measurement step is implemented in `check_retrieval.py`:
schema 4 / `annotated-evidence-v2` implements all six quality metrics at
5/10/20: unique annotated-chunk recall, any/all required-claim coverage,
all-requirements-supported rate, Precision, MRR and nDCG. Retrieval time is
separate. Precision divides by fixed `k`; nDCG uses binary reference gains and
ideal `min(k, reference_count)` normalization. Negative scores stay `null` and
outside positive means. Alternatives remain unjudged. Details are in
[the metric definitions](EVALUATION_PLAN.md#implemented-ranking-metrics--2026-11-25).
The real [expanded comparison](EXPANDED_RETRIEVAL_COMPARISON.md) completed on
2026-11-25: three methods × 120 raw questions, read-only on the exact shared
151-chunk index. Full annotated support at five is dense 80/100, full-text
60/100 and RRF 77/100; RRF reaches 96/100 at twenty. Independent metric and
RRF reconstruction checks passed. A targeted review found equivalent evidence
and overstrict requirements; frozen scores and raw rankings are preserved.
The subsequent [reference review](REFERENCE_REVIEW.md) creates current
[version 1.8.0](../data/evaluation/dev/expanded_questions_v1_8.json), with twelve
source-backed annotation corrections, identical raw questions/source state and
unchanged negatives. All saved rankings were rescored offline. Full support at
five is now 83/65/82 and at twenty 88/95/100 for dense/full-text/RRF; these are
annotation-only score changes. The original scores reproduce exactly. Current
verification: 222 unit tests, eleven reference checks, 232 preserved local
artifacts, no DB/model/API access. The review is not exhaustive pooled judging.
The [local-paper review](RETRIEVAL_METRIC_REVIEW.md) supports retaining that
plan; MAP is optional and no additional metric was adopted. It distinguishes
paper-specific Hits/completeness formulas and stresses shared label review.
Final scoring/held-out settings remain open. No expanded answer generation ran.
The existing PostgreSQL container was started; all seven public-table contents
were unchanged afterward (18 snapshots, 175 chunks, four indexes/224 vectors,
24 traces/37 spans). This service check is dated 2026-11-25, not a guarantee
for the next session. All 213 protected artifacts were preserved; 23 diagnostic
unit tests and the current reference checker passed. Raw report paths, hashes
and local verification/review artifacts are in the comparison document.
The following records describe the earlier preparation stages. The separate
[expansion manifest](../data/corpus/postgres_expanded_v1.json) and
[acquisition config](../configs/corpus_expansion.toml) now exist. Four new HTML
pages were captured, bringing local PostgreSQL snapshots to eight; their IDs
and hashes are in [STATUS](STATUS.md#saved-official-documentation-snapshots).
All eight passed in-memory parsing and hash/source checks; 35 relevant offline
tests passed and 114 existing files are unchanged. No new parsed/chunk files,
question records, DB writes or model calls ran. Capture record:
`outputs/validation/postgres-expanded-v1-capture-20261123T175303Z.json`.
The six-document `atlas-expanded-v1` state and
[manifest](../data/corpus/synthetic/atlas-expanded-v1/sources.json) are now
authored: 4,149 words with the original inventory, lookup SQL and 5-second rule
preserved. New catalog/policies describe intended definitions, not observations.
Temporary ingestion/readback, cross-document checks and 14 Markdown tests
passed; 124 existing files were preserved during authoring. Report:
`outputs/validation/atlas-expanded-v1-authoring-20261123T180121Z.json`.
Persistent parsing is now complete: four added HTML JSON files under
`data/local/parsed/` and six Atlas snapshots/parsed files under
`data/local/markdown/atlas-expanded-v1-hyrbftbg/`. The four original HTML
outputs are reused. Selected totals: 14 sources/638 blocks (454 newly saved).
Read-back/reparse checks and 30 parser/Markdown tests passed; all 131 existing
source/data/code artifacts are unchanged. No new chunks, vectors or DB rows
were created. Exact scope/paths/hashes:
`outputs/validation/corpus-expansion-parse-20261123T181235Z.json`.
An in-memory chunking fit check now covers all 552 content blocks: 151
candidates, maximum 822 tokens, no overflows, all code/tables preserved.
Six Atlas metadata-only candidates and sixteen split follow-up adjacencies
are documented review points; no quality result or algorithm change follows
from this check. All 153 existing artifacts are unchanged. Report:
`outputs/validation/chunking-fit-20261123T182131Z.json`; see [CHUNKING](CHUNKING.md#expanded-corpus-fit-assessment--2026-11-23).
The two expanded chunk runs are now saved: PostgreSQL 113 and Atlas 38, with
the same settings and exact fit-check layout. Read-back preserves all 552
content blocks, 108 code blocks/nine tables; maximum 822 tokens. Original 49
chunks/IDs are identical. The import loader accepts both groups without a DB
connection, 43 offline tests passed and all 153 prior artifacts are unchanged.
No expanded DB records or vectors were written. Report:
`outputs/validation/corpus-expansion-chunk-20261123T182736Z.json`.
The expanded DB import is now committed: 10 new snapshots/102 new chunks,
with the original four PostgreSQL snapshots/49 chunks reused. All fourteen
selected snapshots/151 chunks matched local records on read-back. Old row
hashes, indexes/vectors/traces/spans and 169 local artifacts are unchanged.
Nine importer unit tests/four temporary-table DB tests passed; a repeated
import was accepted and rolled back. Report:
`outputs/validation/corpus-expansion-import-20261123T184700Z.json`.
The shared Nomic index is now committed:
`nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1`.
It contains exactly those fourteen snapshots/151 chunks, excluding original
Atlas v1/v2 controls. Input hashes, finite normalized 768-dimensional vectors,
index identity and a document-vector self-search passed. Old rows and 185
local artifacts are unchanged; 19 unit/17 DB tests passed. No hosted API call
or migration ran. Verification:
`outputs/validation/corpus-expansion-index-20261123T185609Z.json`.
The separate [expanded reference file](../data/evaluation/dev/expanded_questions.json)
is now verified against the complete shared scope: unchanged P01–P09/P19,
nine answerable plus one unanswerable. Six Atlas evidence records were rebound;
thirteen PostgreSQL records are unchanged. P19 received a fourteen-source absence/
policy-authority review. Bucket/family labels are recorded; all ten remain dev.
The checker supports plural pinned manifests and preserves the singular format.
All four dataset checks and 204 offline unit tests passed. A fresh read-only
DB check accepted the shared index and rejected the three old scopes; all
public rows and 182 protected files are unchanged; the development README was
updated. No retrieval/model call or
DB write ran. Record:
`outputs/validation/expanded-question-references-20261123T190949Z.json`.
The first new batch is complete in cumulative
[expanded_questions_v1_1.json](../data/evaluation/dev/expanded_questions_v1_1.json):
P21–P30 add four PostgreSQL, two Atlas, two combined and two negative records.
All original records, source pins and prior files are preserved. Batch-one totals
were 10 PostgreSQL/5 Atlas/2 combined/3 negative, all dev; 100 records remained.
The checker supports `missing_fact` editorial reviews about documented entities,
with complete-scope and entity-presence checks; it preserves P19's absent-entity
behavior. No automatic semantic absence test is claimed. All five reference
checks, 206 offline unit tests and Ruff passed; 188 protected artifacts are
unchanged. No DB/model/retrieval access ran. Verification:
`outputs/validation/expanded-questions-batch01-20261123T194352Z.json`.
The second batch P31–P40 is now verified in cumulative
[expanded_questions_v1_2.json](../data/evaluation/dev/expanded_questions_v1_2.json):
thirty dev questions, 25 answerable/5 unanswerable (14 PostgreSQL/7 Atlas/4 combined/
5 negative). All twenty inherited records and source pins are unchanged.
P39 lacks a promotion authorization policy; P40 lacks comparative performance
measurements. The existing checker/format handle both; no code changed.
Ten reference-boundary unit tests and all six dataset checks passed; all 191
protected artifacts are unchanged. No DB/model/retrieval access ran. Record:
`outputs/validation/expanded-questions-batch02-20261123T200722Z.json`.
The third batch P41–P50 is verified in cumulative
[expanded_questions_v1_3.json](../data/evaluation/dev/expanded_questions_v1_3.json):
forty dev questions, 33 answerable/7 unanswerable (18 PostgreSQL/9 Atlas/6 combined/
7 negative). All thirty inherited records/source pins and prior files remain.
MIX03 now connects the local NULL-lag decision to PostgreSQL idle behavior;
all 23 topic buckets have records. P49/P50 lack an individual index size and
current role membership respectively, with whole-corpus reviews. Ten reference
unit tests and all seven reference-file checks passed; 192 protected artifacts
are unchanged. Code is unchanged; no DB access or model/retrieval call ran. Record:
`outputs/validation/expanded-questions-batch03-20261123T201630Z.json`.
The fourth batch P51–P60 is verified in cumulative
[expanded_questions_v1_4.json](../data/evaluation/dev/expanded_questions_v1_4.json):
fifty dev questions, 41 answerable/9 unanswerable (22 PostgreSQL/11 Atlas/8 combined/
9 negative). All forty inherited records/source pins and prior files remain.
P59 lacks an event-row retention policy; P60 lacks evidence of the stated lag
event and its cause. P54/P58 share the foreign-key deletion family; related
EXPLAIN, isolation, statistics, lag and vacuum questions retain existing families.
Ten reference unit tests and all eight reference-file checks passed; 193
protected artifacts are unchanged. Code is unchanged; no DB access or model/retrieval call ran.
Record: `outputs/validation/expanded-questions-batch04-20261123T202711Z.json`.
The fifth batch P61–P70 is verified in cumulative
[expanded_questions_v1_5.json](../data/evaluation/dev/expanded_questions_v1_5.json):
sixty dev questions, 50 answerable/10 unanswerable (26 PostgreSQL/14 Atlas/10 combined/
10 negative), halfway toward the preparation target. This batch uses four
PostgreSQL, three Atlas, two combined and one negative record to follow the
remaining budgets. All fifty inherited records/source pins and prior files remain.
P70 lacks CPU allocation; related isolation/query/EXPLAIN/lag families are kept.
Ten reference unit tests and all nine reference-file checks passed; 194 protected
artifacts are unchanged. Code is unchanged; no DB access or model/retrieval call ran.
Record: `outputs/validation/expanded-questions-batch05-20261123T203929Z.json`.
The sixth batch P71–P80 is verified in cumulative
[expanded_questions_v1_6.json](../data/evaluation/dev/expanded_questions_v1_6.json):
seventy dev questions, 58 answerable/12 unanswerable (29 PostgreSQL/17 Atlas/
12 combined/12 negative). This batch adds three PostgreSQL, three Atlas,
two combined and two negative records. All sixty inherited records/source
pins and prior files remain. P77 contains hypothetical lag inputs, not an
imported observation. P79/P80 lack an observed setting and a measured usable
recovery point respectively. All negative buckets now have three records.
Ten reference unit tests and all ten reference-file checks passed; 195 protected
artifacts are unchanged. Code is unchanged; no DB access or model/retrieval call ran.
Record: `outputs/validation/expanded-questions-batch06-20261123T205144Z.json`.
Completion batch P81–P130 is verified in cumulative
[expanded_questions_v1_7.json](../data/evaluation/dev/expanded_questions_v1_7.json):
120 dev questions, 100 answerable/20 unanswerable (50 PostgreSQL/30 Atlas/20 combined/
20 negative). All 23 budgets are met, with five records per negative bucket.
The seventy inherited records and source state are unchanged. There are
252 requirements and 195 evidence records over 134 distinct blocks/73 chunks.
Ten reference unit tests and all eleven reference-file checks passed; all
196 protected files are unchanged. No app code, DB access or model/retrieval
call changed. Record: `outputs/validation/expanded-questions-complete-20261123T211259Z.json`.
Original datasets/indexes remain baselines; reranking is later work.

Four PostgreSQL sources produce 49 chunks; their Nomic index/49 vectors are preserved.
Atlas v1 adds two snapshots/12 chunks in its separate index. The later v2
control adds another two snapshots/12 chunks and an isolated index. Current
retrieval DB totals are 18 snapshots/175 chunks, four indexes/224 vectors and 24 traces/
37 spans, verified on 2026-11-23. Existing rows and baselines are preserved.
The unchanged P08 returns 5 seconds inclusive for v1 and 8 seconds inclusive
for v2 with the same workflow/settings. See [CHANGED_EVIDENCE_CHECK](CHANGED_EVIDENCE_CHECK.md).
The next full-text component is also complete: `store.search_chunks_full_text`
uses English OR matching within an exact selected index. The diagnostic has
`--method full-text`, needs no cached model and is read-only/untraced. Dense is
still its default. P05's annotated top-five count is 2/3 versus dense 0/3;
this is not answer quality. No DB row or artifact was overwritten. See
[FULL_TEXT_RETRIEVAL](FULL_TEXT_RETRIEVAL.md) for the initial AND failure,
final OR results and records. Equal-weight RRF is now implemented too:
`retrieval.reciprocal_rank_fusion()` and `retrieve_hybrid()` use `k=60` and
20 candidates per method; `--method hybrid` saves component ranks and RRF
scores. P05 has 1/3 annotations at five and 2/3 at ten, trailing full-text at
five. See [HYBRID_RETRIEVAL](HYBRID_RETRIEVAL.md). Latest implementation checks:
201 unit/32 DB tests. No API/trace writes ran in that retrieval step.
Dense retrieval and the P01–P06 checker work. P05's evidence ranks 17/11/46
show wording sensitivity; review the [diagnostic](../data/evaluation/dev/README.md#p05-wording-diagnosis).
The checker now accepts `--dataset` and validates exact index scope before
model loading. The Atlas check found all six positive annotations in the top
three across P07–P09. P19 returned Atlas policy text, not a Boreal answer.
The later live answer pair found P07/P08 complete and P09 partial (explicit
reporting role omitted) in Simple; LLM-only honestly abstained on all three.
Both appropriately abstained on P19. See the
[Atlas diagnostic](../data/evaluation/dev/README.md#atlas-retrieval-diagnostic--2026-11-18).
Revision `0002` and retrieval tracing are applied; one real P04 trace/span is
verified. The separate full-ranking traced retrieval-diagnostic batch has not run.

The Luna client and one full Simple P04 answer passed live checks on 2026-11-17;
credentials are in the ignored `.env`, with a blank tracked template. Simple
assembles source-linked whole chunks, uses `answer_v1` and records retrieval
and LLM spans under one trace. P04 passed editorial requirements/citation review;
this is not a benchmark or a prior-knowledge control. Enhanced, tools
and final evaluation remain unimplemented.
The P04 script/lock are now `run_simple_rag.py` and its matching lockfile.
The runner accepts one question ID or all pinned questions. Its first live
six-question batch completed and was independently checked: six new traces,
12 spans, full prompt/source/response/usage persistence and unchanged corpus.
Editorial review: P01/P02/P04/P06 meet recorded requirements; P03/P05 are partial.
P03 omits a distinction available in S3; P05 lacks multicolumn evidence and
acknowledges that gap while answering the EXPLAIN part. The final judging
protocol remains open.
The LLM-only implementation uses `llm_only_v1` to permit prior
knowledge for PostgreSQL 18, using the unchanged raw question and no source
text/tools/history. It records one trace/LLM span per question. Its live
P01–P06 batch then completed: `llm-only-20261117T191359474642Z`. Independent
checks confirmed input isolation and exact persisted records. Editorial
comparison: Simple more complete on P02/P04, LLM-only on P05, both partial
on P03; requirement-complete counts are four versus three, not general accuracy.
P07–P09/P19 now have a separate verified Atlas subset; P10–P18/P20 remain
drafts and the held-out set is empty. See STATUS for live-check dates
and counts; never infer current service health from this paragraph.

Two synthetic Atlas Markdown sources are now authored, version 1.0/state
`atlas-docs-v1`. They contain inventory facts and the local lag policy, with
no live observations or gold questions. They now have a separate pinned manifest
and offline snapshot/parser command. The first run produced 37 blocks under
`data/local/markdown/atlas-docs-v1-ssme1pql/`. Its 25 content blocks now form
12 local chunks in `data/local/chunks/atlas-docs-v1-section-blocks-v1/`,
with complete inputs between 59 and 268 tokens. Both snapshots and all 12
chunks are in the DB and embedded in an Atlas-only index.
The HTML-only manifest and existing source artifacts are unchanged.

## Code and local artifacts

| File | Responsibility |
| --- | --- |
| [config.py](../src/rag_workflow_lab/config.py) | TOML paths/model settings and explicit `POSTGRES_*` environment loading; no service initialization |
| [contracts.py](../src/rag_workflow_lab/contracts.py) | Source/snapshot/block/chunk contracts, not ORM entities |
| [ingestion/](../src/rag_workflow_lab/ingestion/) | Allowlist, immutable HTML download, scoped parsing and whole-block chunking |
| [ingestion/markdown.py](../src/rag_workflow_lab/ingestion/markdown.py) | Explicit local allowlist, immutable Markdown copies, scoped block parsing; no model/DB/network |
| [embeddings.py](../src/rag_workflow_lab/embeddings.py) | Pinned checksummed Nomic loading, exact task inputs, normalized vectors |
| [store.py](../src/rag_workflow_lab/store.py) | Read-only DB check, immutable writes, index metadata and dense/full-text SQL search |
| [retrieval.py](../src/rag_workflow_lab/retrieval.py) | Dense compatibility/query orchestration plus equal-weight RRF and bounded hybrid retrieval; no gold data |
| [tracing.py](../src/rag_workflow_lab/tracing.py) | Lifecycle writers and retrieval wrapper; independent autocommit writer |
| [llm.py](../src/rag_workflow_lab/llm.py) | Whole-chunk JSON context/labels and one Responses API call; no DB I/O or gold |
| [workflows/simple.py](../src/rag_workflow_lab/workflows/simple.py) | Dense top-five retrieval, `answer_v1`, one answer call and workflow-owned trace |
| [workflows/llm_only.py](../src/rag_workflow_lab/workflows/llm_only.py) | Own-knowledge answer, raw question only, one trace/LLM span; DB used solely for logging |
| [evaluation/dataset.py](../src/rag_workflow_lab/evaluation/dataset.py) | Shared selection that retains only question IDs/text and excludes gold from workflows |
| [import_corpus.py](../scripts/import_corpus.py) | Validate snapshots/chunks and commit one corpus transaction |
| [index_corpus.py](../scripts/index_corpus.py) | Embed stored chunks; repeatable source or exact snapshot selection, one index transaction, flushed progress |
| [check_retrieval.py](../scripts/check_retrieval.py) | Exact scope; all six quality metrics at 5/10/20, ranks, positive means and separate negative/manual-review records; schema 4, dense tracing only |
| [reranker_probe.py](../scripts/reranker_probe.py) | Explicit question/all selection and 4B/0.6B profiles, saved RRF top-20 reranking, per-pair progress/timing and existing metrics; no DB/API |
| [reranker_smoke.py](../scripts/reranker_smoke.py) | Native yes/no pair scoring, token checks and explicit preparation/runtime smoke modes; separate pinned uv environment |
| [check_document_questions.py](../scripts/check_document_questions.py) | Offline pinned-reference checks; single or multiple source manifests, exact evidence and negative-case scope |
| [llm_smoke.py](../scripts/llm_smoke.py) | Explicit `--call-api`; one fixed English test, no corpus/DB access |
| [run_simple_rag.py](../scripts/run_simple_rag.py) | `--dataset`, exact pinned index scope, explicit `--call-api` and one/all selection; shared resources/run ID, per-question records |
| [run_llm_only.py](../scripts/run_llm_only.py) | Same dataset/selection/paid-call flags without an index; question JSON only, one trace writer, no embedding/corpus reads |
| [migrations/versions/](../migrations/versions/) | Applied raw-SQL `0001` retrieval and `0002` trace/span schemas |

Store/search/retrieval functions accept existing connections; callers own
transactions. Identical stored records are accepted and conflicting IDs fail.
Dense SQL sorts by cosine distance then chunk ID and preserves citation fields.
The retrieval span records ranked references; the LLM span stores exact
instructions/input including chunk texts, source-label mapping and response/usage.
Logging failure aborts; finished observations cannot be overwritten and unknown
usage/cost stays NULL. `retrieve_with_trace(..., trace_id=...)` leaves the supplied
trace open for its workflow owner; standalone calls still finish their own root.
See [TRACING_PLAN](TRACING_PLAN.md). `sql/retrieval/001_initial.sql` is only an
old comment scaffold; Alembic revisions are authoritative.

| Local artifact | Path |
| --- | --- |
| Source allowlist | `data/corpus/sources.json` |
| Expanded PostgreSQL allowlist / acquisition config | `data/corpus/postgres_expanded_v1.json`, `configs/corpus_expansion.toml`; original four definitions plus four new pages |
| Atlas sources and pinned local allowlist | `data/corpus/synthetic/atlas_inventory.md`, `atlas_operations_policy.md`, `sources.json` |
| Expanded Atlas sources / pinned manifest | `data/corpus/synthetic/atlas-expanded-v1/`: six Markdown files plus `sources.json` |
| Expanded Atlas raw/manifest/parsed run | `data/local/markdown/atlas-expanded-v1-hyrbftbg/<snapshot_id>/`; six snapshots, 134 blocks |
| Expanded PostgreSQL chunks | `data/local/chunks/postgres-expanded-v1-section-blocks-v1/`; eight sources/113 chunks, imported |
| Expanded Atlas chunks | `data/local/chunks/atlas-expanded-v1-section-blocks-v1/`; six sources/38 chunks, imported and embedded in the shared index |
| Atlas raw copies/manifests/parsed blocks | `data/local/markdown/atlas-docs-v1-ssme1pql/<snapshot_id>/` |
| Atlas chunks, block token counts and summary | `data/local/chunks/atlas-docs-v1-section-blocks-v1/` |
| HTML + manifests | `data/local/snapshots/<snapshot_id>/` |
| HTML parsed blocks | `data/local/parsed/<snapshot_id>.json`; eight files, 504 blocks |
| Chunk JSON + summary | `data/local/chunks/pilot-section-blocks-v1/` |
| Model weights | `data/local/models/nomic-ai--nomic-embed-text-v1.5/<revision>/` |
| Six questions + gold evidence | `data/evaluation/dev/document_questions.json` |
| Four Atlas references, including scope-only P19 | `data/evaluation/dev/atlas_questions.json` |
| Ten unchanged questions revalidated against the shared fourteen-source/151-chunk scope | `data/evaluation/dev/expanded_questions.json`; nine answerable + one unanswerable, dev only |
| First new batch, cumulative version 1.1.0 | `data/evaluation/dev/expanded_questions_v1_1.json`; twenty questions, preserved |
| Second new batch, cumulative version 1.2.0 | `data/evaluation/dev/expanded_questions_v1_2.json`; thirty questions, preserved |
| Third new batch, cumulative version 1.3.0 | `data/evaluation/dev/expanded_questions_v1_3.json`; forty questions, preserved |
| Fourth new batch, cumulative version 1.4.0 | `data/evaluation/dev/expanded_questions_v1_4.json`; fifty questions, preserved |
| Fifth new batch, cumulative version 1.5.0 | `data/evaluation/dev/expanded_questions_v1_5.json`; sixty questions, preserved |
| Sixth new batch, cumulative version 1.6.0 | `data/evaluation/dev/expanded_questions_v1_6.json`; seventy questions, preserved |
| Completed cumulative expanded references, version 1.7.0 | `data/evaluation/dev/expanded_questions_v1_7.json`; 120 questions, 100 answerable + 20 unanswerable, dev only |
| Current annotation revision, version 1.8.0 | `data/evaluation/dev/expanded_questions_v1_8.json`; same raw questions/scope, twelve annotation corrections |
| Editorial review | `data/evaluation/dev/reference_review_v1_8.json`; exact accepted spans and requirement changes; [summary](REFERENCE_REVIEW.md) |
| Offline rescoring | `scripts/rescore_retrieval.py`; run as `python -m scripts.rescore_retrieval`; no DB/model |
| Atlas v2 source copies/manifest | `data/corpus/synthetic/atlas-docs-v2/` |
| Atlas v2 snapshots and chunks | `data/local/markdown/atlas-docs-v2-3jvgwbl6/`, `data/local/chunks/atlas-docs-v2-section-blocks-v1/` |
| Unchanged P08 with v2 references and pair metadata | `data/evaluation/dev/atlas_changed_evidence_v2.json` |
| Local reports | `outputs/validation/`, `outputs/embeddings/`, `outputs/retrieval/`, `outputs/llm/`, `outputs/answers/` |

Git ignores `.env`, `.venv`, `data/local/` and `outputs/`; a fresh clone lacks
these and the Docker volume. Preserve snapshot IDs/hashes in STATUS and keep
gold/project/paper documents outside ingestion. Fresh downloads may differ.

Nomic: revision `e9b6763023c676ca8431644204f50c2b100d9aab`, CPU float32,
768 dimensions, 1024-token application ceiling. Preserve exact task prefixes
and normalization. Existing indexes:

- PostgreSQL (49): `nomic-d4a8ebdbce1253c45ea50734d984a14a6258d9f1e7a332fd56964011eb886447`.
- Atlas (12): `nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf`.
- Atlas v2 (12): `nomic-5710f4359df83e693a0d994cbf59c45d6ebe9b08695f0ff4d9f75ec062825a55`.
- Shared expanded scope (151): `nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1`.

The indexer accepts mutually exclusive `--source-id` or `--snapshot-id`, both
repeatable. Source IDs include all versions; select exact snapshots for v1/v2.
The runner's exact dataset/index scope check rejects mixed or wrong states.

Index identity includes code/runtime fingerprints; do not re-index merely
because progress text or surrounding code changed.

Luna: `gpt-6-luna`, reasoning `none`, maximum 1000 output tokens; SDK `3.51.0`.
DB/migration/generation dependencies are installed in `.venv`; model and API
scripts also have separate locked uv environments. Bootstrap guides are linked
from README. The app loads `.env` only when explicitly requested through uv.

## Next small step

The owner's **120-question Qwen4B run is complete and verified**: 2,400 pairs,
MPS/float16, **batch size one**, version-1.8 references and unchanged RRF top-20
candidates. Full support @5 is RRF 82/100 → reranked 92/100; @10 93/100 → 100/100.
Mean reranking is 43.69 s/question, 87 min 23 s total scoring. All six metrics
and summaries were independently recomputed with preserved questions/candidates
and matching provenance; no model/DB/API call ran during verification.
Read [the full-set results](QWEN_RERANKER_COMPARISON.md#full-120-question-qwen4b-run).
Report: `outputs/reranking/qwen4b-probe-20261125T202218873027Z.json`;
audit: `outputs/validation/qwen4b-full-20261125T202218873027Z.json`.
The live document retrieval path is verified on P05 and the Enhanced answer
function, tracing, live runner/check and shared citation-label validation now
pass their recorded checks. **Next:** define the first read-only DB tool/fixture.
Do not rerun 4B
unnecessarily; the supervisor diagram now
includes the verified result and owner decision.

**Owner decision at the November checkpoint:** keep **Qwen3-Reranker-4B** for the school project and
a one- or two-question demo. The owner accepts the measured 43.69-second mean;
the earlier under-10-second gate is withdrawn. Timing remains recorded, not a
model-selection blocker. Full-set 0.6B and batching studies are optional.

Earlier, the owner chose Qwen0.6B for a trial. It is pinned/downloaded under
`configs/reranker_qwen06b.toml`; the native smoke and 2,400 input checks passed.
The paired four-question test averages 5.95 s for 0.6B versus a fresh 27.90 s for
4B, both MPS/float16/batch one. P05 top-five support is 0/3 versus 2/3; P07/P27
stay 2/2 and 3/3. All 227 offline tests and independent metric/input checks passed.
Read [the paired comparison](QWEN_RERANKER_COMPARISON.md) for limits/artifacts.
A batch-four 4B command is also prepared:
`--batch-size 4`, with schema-2 batch metadata and correct left-padding/masks.
All 229 offline tests passed. A native P05 check preserved the full ranking but
took 46.36 seconds versus batch one's 30.85; it does not show a speedup. Report:
`outputs/reranking/qwen4b-probe-20261125T184838008770Z.json`; verification:
`outputs/validation/qwen4b-batch4-20261125T184838008770Z.json`.
The [batch test](COMMANDS.md#run-qwen4b-with-batch-size-four) and full-set 0.6B
comparison remain optional. Scripts already default to selected 4B/batch one;
neither model is integrated into the answer workflow. Preserve both
profiles and all prior results. Ettin remains an untested alternative.

Read the [Qwen4B research review](QWEN_RERANKER_REVIEW.md). Qwen3-Reranker-4B
is the selected project reranker: [setup](QWEN_RERANKER_SETUP.md),
`configs/reranker.toml`, `scripts/reranker_smoke.py` and its separate uv lock.
Pinned tokenizer/config assets are local; all 2,400 saved RRF input pairs fit
without truncation (max 821 / limit 2,048). The pinned pretrained weights are now
downloaded (8.04 GB, ignored by Git); shard hashes match the download metadata.
The MPS/float16 smoke passed: load 18.51 seconds, two short passages 2.99 seconds,
relevant/unrelated scores 0.962953/0.000005104. Runtime report:
`outputs/reranking/qwen4b-20261125T180455418462Z.json`.
The earlier preparation passed 225 unit tests and a tiny random native forward;
this download ran the pretrained smoke without code/config/lock changes or DB/API
access. The subsequent four-question real-candidate probe is now complete:
P05/P07/P27/P19, 80 pairs, 8.18-second load and 110.40-second scoring. Required
claims supported at five are P05 0/3 → 2/3, P07 2/2 → 2/2 and P27 1/3 → 3/3.
P19 remains a separate negative; its high score is not calibrated answerability.
The probe preserves all candidates and original source/rank fields. All 227
offline tests and independent metric/preservation checks passed. Report:
`outputs/reranking/qwen4b-probe-20261125T181229740228Z.json`; audit:
`outputs/validation/qwen4b-probe-20261125T181229740228Z.json`.
No new retrieval, DB access, hosted call or answer generation ran. No prior
code/config/lock, dataset or baseline report changed. The small targeted sample
does not establish general quality. The runner now supports `--all` (120 questions,
2,400 pairs, selection checked offline); `--question-id` remains available for
subsets. This selector change ran no model inference. The full 4B comparison
is now verified above; a smaller-model comparison is not a prerequisite for
Enhanced integration. Preserve both annotation versions,
raw reports and rescores. Relevance review remains non-exhaustive; final
held-out/scoring decisions remain open. No live service was checked during
offline rescoring; recheck service state before any later DB work.

### Earlier verification records

One P04 Simple run is complete: trace `0a5c1437-8383-4702-b9a7-e676a24ddbee`,
report `outputs/answers/simple-P04-20261117T172725743636Z.json`; independent
checks use the same filename under `outputs/validation/`. Public totals are
two traces/three spans; corpus remains `(4, 49, 1, 49)`.
The later batch is `simple-20261117T183619008413Z`, with report under
`outputs/answers/`, integrity checks under `outputs/validation/` and a separate
`-review.json` editorial record. Public totals then reached eight traces/15 spans.
The later LLM-only batch added six traces/six spans, bringing totals to
14 traces/21 spans. Its raw report is under `outputs/answers/`; validation uses
the same basename under `outputs/validation/`. Paired answers, requirement
notes and calculations are in
`outputs/comparisons/simple-vs-llm-only-20261117T191359474642Z.json` and
[LLM_ONLY_COMPARISON](LLM_ONLY_COMPARISON.md).
Markdown ingestion passed 168 unit tests, including nine new tests; P01–P06
reference checks and read-back artifact/hash checks passed. Validation record:
`outputs/validation/markdown-ingestion-20261118.json`. No DB/API work occurred.
The later Atlas chunking step passed 173 unit tests and independent artifact
checks; a temporary HTML run reproduced the original 49 chunks exactly.
Record: `outputs/validation/atlas-chunking-20261118.json`.
The separate `atlas-document-dev` / `1.0.0` subset is now reference-verified:
three answerable records and one unanswerable P19, eight requirements/six
positive evidence records. P19 has no positive chunk and omits the draft's
answer-disclosing clause. Both reference checks and 178 unit tests passed;
the original six-question dataset/runtime defaults and corpus artifacts are
unchanged. Record: `outputs/validation/atlas-questions-v1-20261118.json`.
The owner then authorized Atlas import. The importer now accepts explicit
Markdown inputs. Two snapshots/12 chunks were committed, repeated without
duplicates and field-verified from a fresh read-only connection. Public totals
are six snapshots/61 chunks, one original index/49 vectors, 14 traces/21 spans.
All older row fingerprints and source/dataset/artifact hashes are preserved.
The local capture time maps to the legacy `downloaded_at` acquisition column;
no migration was required. All 181 unit/22 DB tests and both reference checks
passed. Record: `outputs/validation/atlas-import-20261118.json`.
The subsequent owner-authorized offline run used the new repeatable
`--source-id LOCAL-INVENTORY --source-id LOCAL-POLICY` filter. It committed
12 normalized 768-dimensional vectors in a separate Atlas index. Read-back
verified exact artifact membership/input hashes, norms and index provenance;
all older row fingerprints are unchanged. Totals: six snapshots/61 chunks,
two indexes/61 vectors, 14 traces/21 spans. All 181 unit/24 DB tests and Ruff
passed. Record: `outputs/validation/atlas-index-20261118.json`.
At that stage, source flags selected Atlas v1. With multiple versions now
stored, use exact snapshot IDs for state-specific indexing. The subsequent
`--dataset data/evaluation/dev/atlas_questions.json`
diagnostic checked all four unchanged questions in the Atlas-only index.
P07 E1 ranks 1, P08 E1/E2 rank 1, P09 E1/E2/E3 rank 1/3/2. P19 has no
positive evidence score and returns Atlas policy passages; no Boreal answer
is established. Read-only report: `outputs/retrieval/dense-20261118T202158580023Z.json`;
validation: `outputs/validation/atlas-retrieval-20261118.json`. All public rows
and 31 pinned file hashes are unchanged; 184 unit/24 DB tests and Ruff passed.
The later owner-authorized pair added `--dataset` support to both runners,
preserving their defaults/prompts/settings and reusing the diagnostic's scope
check for Simple before model/trace/API work. LLM-only ran first, followed by
Simple: eight completed paid calls. Runs `llm-only-20261118T203122477461Z` and
`simple-20261118T203140812238Z` have raw reports in `outputs/answers/`.
Editorial review: Simple P07/P08 complete, P09 core facts correct but explicit
reporting role omitted; LLM-only honestly abstains on all three. Both abstain
on P19 without inventing a Boreal limit. Review/raw pairs:
`outputs/comparisons/atlas-simple-vs-llm-only-20261118.json`;
integrity: `outputs/validation/atlas-paired-20261118.json`.
Read-back verified exact prompts, source text, outputs/usage/settings and
eight new traces/12 spans. All older rows, 39 protected files and 42 reports
are preserved. Totals: six snapshots/61 chunks, two indexes/61 vectors,
22 traces/33 spans, migration `0002`. All 187 unit/24 DB tests and Ruff passed.
The subsequent owner-authorized source-change step is complete. Separate v2
sources consistently change the limit to 8 seconds; P08 text, shared workflow,
prompt and generator settings are unchanged. Two fresh calls follow the
5 → 8 change with inclusive boundaries and supporting S1 citations. New traces:
`d3a20767-0fdb-414f-9962-585268ed48ad` (v1),
`a626e4f2-8c08-4ec6-8603-3828eb0ad73c` (v2).
Raw reports: `outputs/answers/simple-20261123T115533976548Z.json` and
`outputs/answers/simple-20261123T115600036150Z.json`.
Comparison: `outputs/comparisons/atlas-changed-evidence-20261123.json`;
read-back/preservation record: `outputs/validation/atlas-changed-evidence-20261123.json`.
All 188 unit/26 DB tests, three reference checks and Ruff passed. No migration
was needed; older rows, gold datasets and raw outputs are unchanged.
The full-text component subsequently passed its recorded checks, without API
calls, trace writes or public-table changes. Its comparison is
`outputs/comparisons/dense-vs-full-text-20261123.json`; preservation/rank checks
are in `outputs/validation/full-text-retrieval-20261123.json`.
The subsequent equal-weight RRF check is complete, with no parameter tuning
after the mixed result. New reports under `outputs/retrieval/`:
`hybrid-20261123T164729411936Z.json` (PostgreSQL),
`hybrid-20261123T164729409769Z.json` (Atlas v1) and
`hybrid-20261123T164729410070Z.json` (Atlas v2).
Comparison: `outputs/comparisons/dense-full-text-rrf-20261123.json`;
independent score/union/preservation record: `outputs/validation/rrf-retrieval-20261123.json`.
All public rows and 79 protected source/data/artifact/report files are unchanged.
Later component proposal: select and implement a reranker as a separate increment.
Preserve all baselines and P09's omission.
Do not infer general accuracy from either small pair.
The documents define no live lag or actual index/plan output; DB fixtures/tools follow later.
Preserve existing questions,
snapshots, chunks, index and `limit=5`. The current context sends all five
whole chunks without truncation; no final numeric context budget is chosen.
Synthetic-source ingestion/tools, Enhanced and Agentic follow the Simple baseline.

## Checks and resume commands

Supervisor materials originally prepared on 2026-11-23 are in
[presentations/2026-11-23/](presentations/2026-11-23/README.md): annotated
pipeline PDF/PNG/SVG and a one-page briefing PDF with editable Markdown.
The **25-November diagram revision** adds the 14-source/151-chunk scope,
dense/full-text/RRF and Qwen3 reranking stages, current/planned workflow and tool
statuses, tracing coverage and six retrieval metrics. It separates offline
evaluation from the live response. Router method remains open; Enhanced and
Agentic workflow composition and DB tools were not built at that date. Shared
validation was partial in that diagram snapshot; citation membership is now
implemented in code, while grounding/retry policy remains open. The verified 4B full run and the
owner's model selection are now shown. The [renderer](presentations/2026-11-23/render_pipeline.py)
regenerates all three exports. PDF visual/text checks and local links passed;
no model/DB/API work or experiment change ran for this revision. The briefing
PDF/Markdown remain the earlier 23-November snapshot, explicitly dated in the
presentation README.

The [command reference](COMMANDS.md) lists runnable commands, short descriptions
and supported options. Update it when commands or their options change.
Its [direct LLM section](COMMANDS.md#ask-the-llm-directly) has a free-form
question/answer snippet using the existing client, without dataset/retrieval/
DB access or saved traces. It was checked with a mock, not a paid call.

From the repository root:

```sh
PYTHONPATH=src python3.11 -m unittest discover -s tests/unit -v
python3.11 scripts/check_document_questions.py
docker compose ps --all
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python -m rag_workflow_lab check-db
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic current
```

Start the existing service with `docker compose up -d --wait postgres` if
needed, preserving its volume. See the [opt-in DB tests](COMMANDS.md#tests-and-local-checks)
and [retrieval commands](COMMANDS.md#retrieval-without-answer-generation).
On 2026-11-17, 159 unit tests and 21 DB tests passed, including LLM-only
request isolation and temporary-table trace checks. These tests preceded the
live control and were not repeated for execution/documentation-only work.
The later live batch made six explicit paid calls and added six traces/12 spans;
corpus/older trace hashes are preserved in its verification record. No code
changed for that run, so tests were not repeated. Paid calls are not ordinary tests.
Inspect Git before edits and load credentials without printing them.
