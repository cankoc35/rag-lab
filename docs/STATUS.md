# Current status

**Last updated:** 2026-12-30. This is the current implementation boundary.
Detailed dated records are in [STATUS_HISTORY.md](STATUS_HISTORY.md);
plans are in [ROADMAP](ROADMAP.md), decisions in [PROJECT_CONTEXT](PROJECT_CONTEXT.md),
and code/artifact paths in [HANDOFF](HANDOFF.md).

## Local browser demo — 2026-12-30

The [demo](../ui/README.md) exports and replays 800 saved traces for all
200 benchmark questions and all four workflows. It supports question
selection by number, ID, or random draw, plus step and citation inspection.
Timed replay uses stored span start and finish times. It reveals steps,
retrieved chunks, tool outputs, and the final answer as the playback advances.
Step details show readable inputs, routing decisions, model outputs, and
tool results. Raw trace data is available in a collapsed section.
The local recordings live under `outputs/ui/recorded/`. Recorded mode runs
without PostgreSQL or a hosted model. The optional Live setting reuses the
medium evaluation workflows and reads their PostgreSQL traces as they run.
All 800 replay endpoints and the Chrome controls passed verification. Live
dispatch passed for all four workflows with local models, a stubbed hosted
response, and temporary PostgreSQL traces. The 507 unit tests passed.
Use Recorded mode for the next presentation rehearsal.

**Assistant handoff refreshed, 2026-11-25:** [AGENTS.md](../AGENTS.md) records
the repository rules; [HANDOFF's resume snapshot](HANDOFF.md#resume-snapshot--2026-11-26)
records the selected 4B model, completed run, exact evidence/code paths, local
artifact caveats and next live-retrieval increment. Its report/runtime-code hash
checks passed without inference, DB/API access or a repeated benchmark. No
application code or experiment setting changed for this handoff. Documentation
links and `git diff --check` passed; application tests were not repeated.

## Router V11 joint routing and answer generation — 2026-12-19

The owner approved generating the Simple answer in the routing request. The
`v11-joint` policy composes the existing V11 coverage and answer-status
prompts with `router_v11_joint.md`. The structured response includes the
workflow, requirements, answer and status. If Simple is selected, the
candidate is passed into the existing answer-status pipeline, which performs
technical completion and citation-label checks without another generation
request. A technical failure permits its existing single repair request;
an insufficient answer or unresolved evidence can transfer to Agentic with
the initial chunks and requirements. For direct Agentic, the Router provides
the assessment and leaves answer generation to Agentic. The two-request
`v11-coverage` mode remains reproducible.

All 507 unit and 122 local DB integration tests pass. The new integration
cases cover one-request Simple success, technical repair, evidence-preserving
fallback and discarding a candidate when the question needs a sandbox tool.
The 200-question launcher is `scripts/run_router_v11_200.sh`.

### Luna reasoning-low comparison prepared — 2026-12-20

The owner requested a matched 200-question evaluation of Simple, Enhanced,
Agentic and Router V11 Joint with `gpt-6-luna` reasoning effort set to
`low`. The new `v11-all` comparison and
`scripts/run_evaluation_200_low.sh` launcher are ready. The runner applies
the same generator override to all four arms and saves it in the
comparison metadata and per-call traces. Use the original standalone
answer-status policy, V11 Joint Router policy, local reranker profiles,
frozen state and output/token limits for the comparison. The pilot
configuration retains the baseline `none` setting.
All 507 unit tests passed. An offline mocked runner check verified
200 questions, four workflow bindings with `low`, and expected prompts
and rerankers. The locked CLI and shell checks passed.
Next, run the [launcher](COMMANDS.md#compare-all-four-workflows-with-luna-reasoning-set-to-low)
and grade all 800 attempts against the saved `none` results. Live results
are pending.
The separate Router-only launcher
`scripts/run_router_v11_200_low.sh` runs the same 200 questions with
`low` for a direct comparison with the three saved Router-only runs.

### Completed Luna reasoning-low comparison — 2026-12-20

Run `evaluation-20261219T212641029577Z` recorded all 800 attempts.
One Agentic attempt (N003) failed with an API connection error. All
attempts were verified against PostgreSQL traces, with `low` effort on
every hosted request. Editorial scores are Simple 127/200, Enhanced
162/200, Agentic 175/200 and Router V11 Joint 181/200. The Router gains
four correct answers against its three-run `none` mean, six against
Agentic `low`, and uses 381 versus 454 API calls with 6.23 s versus
43.10 s median latency. Recorded-usage estimates are $0.127321 and
$0.118389 respectively; missing usage prevents exact total costs.
The [complete comparison](LUNA_LOW_200_RESULTS.md) includes paired
scores, question groups, reasoning tokens, latency, route shares and
verification limitations. Two persistent Router failures recover
(N030 and N058); sixteen remain. The pilot config still uses `none`.
Review the quality/efficiency trade-off before a default change.

### Luna reasoning-medium comparison prepared — 2026-12-20

The owner requested a full comparison at `medium` reasoning effort.
Run `scripts/run_evaluation_200_medium.sh --call-api` for 800 attempts
with the same four policies, questions, prompts, rerankers, and output
and tool budgets as the completed low comparison. The runner now accepts
`medium` as an explicit reasoning-effort override and records the effective
settings. Compare the saved medium results with the low and none runs.
All 507 unit tests pass. An offline launcher and runner check verifies
200 questions, four workflows and medium reasoning effort on all
generator bindings.

### Completed Luna reasoning-medium comparison — 2026-12-20

Run `evaluation-20261220T125134562341Z` completed all 800 attempts.
All attempts and their medium reasoning settings were verified against
PostgreSQL traces. The editorial scores are Simple 125/200, Enhanced
168/200, Agentic 185/200 and Router V11 Joint 182/200. The Router uses
392 versus Agentic's 484 API calls, 6.37 s versus 40.15 s median
latency, and $0.149705 versus $0.147129 estimated API cost. Its
abstention F1 is 1.000. Router routes 113 questions to Simple and 87
to Agentic. Seventeen of its eighteen incorrect answers use Simple.
The [medium comparison](LUNA_MEDIUM_200_RESULTS.md) includes paired
results, costs, reasoning tokens and the verified artifacts.
The [failure analysis](ROUTER_V11_MEDIUM_FAILURE_ANALYSIS.md) verifies
all 72 attempts for the 18 Router failures. Fourteen Simple answers had
the necessary document evidence, three lacked a complementary chunk,
and one Agentic abstention omitted a required explanation. All 17
Simple failures were marked answered with valid citations. Ten were
correct in standalone Agentic through document searches only.
Next, test a joint response with requirement-linked answer fragments
and more atomic evidence assessments against these failures and
successful controls. No default reasoning setting has changed.

### Medium repeat prepared for the presentation — 2026-12-20

The owner requested a repeat of Always Agentic and Router V11 Joint on
the same 200 questions with medium reasoning effort (400 attempts).
The [launcher](COMMANDS.md#repeat-router-v11-and-always-agentic-with-luna-medium)
uses the new `v11-agentic` comparison mode. The workflow implementations,
prompts and model settings remain unchanged. All 507 unit tests passed.
An offline mocked runner check verified the two policies, 200 questions
and matching generator, data, prompt and reranker settings against the
saved medium run. The locked CLI and launcher argument checks passed.


### Completed medium repeat for the presentation — 2026-12-21

Run `evaluation-20261220T174135867732Z` completed all 400 attempts.
The read-only trace audit and editorial review are complete. Both
Always Agentic and Router V11 Joint score 181/200. Router uses 390
versus 492 API calls, 6.47 s versus 41.65 s median latency, and
$0.150051 versus $0.143471 estimated API cost. Across both medium
executions, Router scores 363/400 (90.75%) versus Agentic's 366/400
(91.50%), with 84.32% lower pooled median latency, 19.88% fewer calls
and 3.15% higher estimated API cost. Routing decisions agree on 198/200
questions. See the [repeat comparison](LUNA_MEDIUM_REPEAT_200_RESULTS.md)
for the presentation metrics, paired results and verification limitations.
The [combined reasoning comparison](LUNA_REASONING_COMPARISON.md)
reports none, low and medium for all four policies and the medium repeat.
The [local processing time review](LOCAL_PROCESSING_TIME.md) merges
local span intervals for the saved medium runs. On 399 matched attempts
per policy, Router uses 0.940 h versus Agentic's 4.277 h of measured
local span time (78.02% lower). One inconsistent P123 clock record
is excluded from this timing comparison. Hardware utilization and
energy were not measured.
The public README diagram now shows the evaluated V11 Joint retrieval,
two-route decision and evidence-preserving fallback, with Enhanced as a
standalone comparison workflow.
Next, prepare the presentation from both medium runs and the historical
comparisons. Preserve the proposed coverage improvements for development.

### Three full medium comparisons planned — 2026-12-21

The owner requested at least three full four-workflow medium evaluations
for the presentation. The existing full run is scored. The new
`scripts/run_evaluation_200_medium_repeats.sh` launcher runs two additional
full comparisons sequentially (1,600 attempts), using the existing medium
launcher and unchanged workflow settings. Both repetitions finished. Run
`evaluation-20261221T150758708470Z` has 800 successful attempts and complete
usage. Run `evaluation-20261221T183138637664Z`
has 800 finalized attempts, of which 728 succeeded and 72 failed. All
failed attempts concern N062–N080. Their traces include 90 failed hosted
requests with `RateLimitError`; the underlying quota or throttle cause
is unavailable in the saved error details. All 2,400 full-run trace
statuses and hosted model/medium-effort settings were verified. The
saved comparison metadata agrees across the three runs except for Git
and setup metadata. Exclude the third run from the primary complete-run
comparison. The owner confirmed that API
credit ran out and declined additional credit. Continue offline with the
two completed full runs; retain the third run for inspection. The second
run is now graded and its 800 attempt records have been checked against
the PostgreSQL traces. The [two-run aggregate](LUNA_TWO_FULL_MEDIUM_RESULTS.md)
has 400 answer attempts per arm: Simple 247, Enhanced 332, Agentic 370,
Router 365. Router scores 91.25%, uses 20.88% fewer API requests and
71.83% lower mean latency than Always Agentic, with 0.76% lower estimated
API cost. It uses 80.23% less recorded local time on the 399 matched timing
attempts. Use these results for the presentation; report the incomplete run
and the historical none/low and two-policy repeat separately. Continue
the presentation without further paid model calls.

The [question-mix analysis](LUNA_TWO_FULL_MEDIUM_RESULTS.md#effect-of-the-question-mix)
records routing, correctness, time, and API cost by workload mix. Include
the observed and reweighted comparison in the paper's Results and Discussion.

### Final presentation started — 2026-12-21

The SEDS 590 announcement allows ten minutes for the talk and five for
questions. The 16-slide main deck is at
`docs/presentations/final-presentation/presentation-main.pdf`.
Its 9:20 outline gives separate slides to motivation, the research goal, experiment design, scoring,
results and discussion. Slide 11 compares the three recorded P07 attempts
from the same medium run. Simple, Always Agentic, and Router all earned
full credit. The Router selected Simple and took 4.08 s versus 28.28 s
for Always Agentic, with 37% lower estimated API cost. The speaking script
uses the same example. Slide 13 presents the binary grading rule and
defines the result-table metrics. It identifies GPT-6.2 Sol with very
high reasoning for question preparation and answer grading, as supplied
by the owner. The results use the two complete medium runs.
The detailed deck remains
available for questions. The report is due January 11, 2027, before the
slide deadline of January 15. Continue with the report and a timed rehearsal.

A draft 16:9 PDF cover is in the local, ignored
`docs/presentations/final-presentation/` folder, with a reproducible
renderer. The owner approved the presentation title, Evaluating the
Impact of Workflow Routing in RAG Systems.
The owner approved the presentation research question and its inclusion
in the public README: what is the impact of adding an adaptive workflow
router to a RAG system on answer accuracy, latency, and API cost?
The navy-and-turquoise theme is applied to the cover and body slides.
The owner approved a
flexible outline, now 34 main slides and four backups, saved locally as
`docs/presentations/final-presentation/SLIDE_PLAN.md`.
The detailed PDF contains slides 1–15: title, Abstract, Motivation & Problem
Definition, Research Question, Related Research, System Overview,
PostgreSQL Documentation Corpus, Synthetic Atlas, Document Processing, and
Chunking Strategy, Chunk Examples, Embedding & Retrieval, Simple RAG, and
Enhanced RAG, and Agentic RAG. The related work
slide compares Adaptive-RAG, Ferrazzi et al., R2RAG, and RouteDRAG by
method and project scope. The corpus slide focuses on the eight PostgreSQL
sources and selection rationale. The Atlas slide shows its six documents,
reference environment, and a document-policy plus frozen SQL-record example.
Document Processing shows 638 parsed blocks across the two source formats.
Chunking Strategy shows whole-block grouping, token limits and the 151
resulting chunks. Chunk Examples uses the stored PG-STATS and
Q-ATLAS-UNBILLED texts, IDs and first four values from their matching
768-dimensional embeddings. Both examples were verified against the
shared index in a read-only query. Embedding & Retrieval shows the Simple
dense-only path and the hybrid path with rank fusion and reranking. Simple RAG
shows standalone retrieval, answer generation, and output validation with
the verified P07 question, first cited chunk, and answer from the saved medium run
`evaluation-20261220T125134562341Z`. Enhanced RAG shows document retrieval,
the top-score gate, tool selection, and evidence assembly. The N035 example
from the same run combines the Atlas inventory with a recorded lag observation.
Agentic RAG shows the model and tool feedback loop and the model-call budget.
In the verified N015 trace from the same run, the second call uses the table
name returned by the first. Tool Architecture remains an extended reference topic.
Revisit System Overview after the individual workflow slides. Propose public README additions at
each relevant presentation step and apply them after the owner's approval.

### Completed 200-question benchmark

Run `evaluation-20261219T134226545463Z` completed 200/200, with no terminal
errors. All traces and model/manifest/reranker hashes were verified and
the 200 answers were graded by one editorial reviewer using the existing
requirements. V11 joint scores **178/200 (89%)**, compared with V10's
162/200, Enhanced's 169/200 and Always Agentic's 181/200 in the saved
same-question comparison. It uses 387 API calls, $0.122814 estimated API
cost, 7.58 s median and 49.93 s p95 latency. Abstention F1 is 0.986.
The initial route is Simple on 118 questions and Agentic on 82; one
successful Simple-to-Agentic fallback leaves 117 one-request Simple
answers and 83 Agentic attempts. Relative to Always Agentic, the Router
has three fewer fully correct answers, 20.04% fewer hosted calls,
5.63% lower estimated API cost and 79.86% lower median latency.

The [full results and 22 failure reasons](ROUTER_V11_200_RESULTS.md)
include group comparisons, paired outcomes and local artifact paths.
No separate hosted evaluation or code changes were performed during review.
The [failure-localization follow-up](ROUTER_V11_200_FAILURE_ANALYSIS.md)
inspected all 22 failed traces. Thirteen omit available information,
four lack required document evidence in the five selected chunks, two
give incomplete abstention explanations, one misroutes recorded-state
evidence, one chooses the wrong Agentic tool, and one miscalculates time.
For the four document gaps, a wider twenty-candidate rerank recovered
none within the top five; focused diagnostic searches recovered all four
within the top five using ten candidates. The proposed next step is
requirement-linked same-call answer generation, followed by evidence
scope and focused retrieval improvements. No workflow or grades changed.

### Repeated 200-question benchmark

Run `evaluation-20261219T175510230066Z` completed and was graded using the
same requirements. The repeat scores 177/200 (88.5%) with 384 API calls,
$0.124209 estimated API cost, 5.60 s median, 38.66 s p95 and 1.000
abstention F1. Both runs' 400 attempts were verified against database
traces. Initial reranking outputs, model inputs and model route choices
match across all 200 pairs. Four answers recover, five regress and
eighteen remain incorrect. Final routes are 119 Simple and 81 Agentic.
The [repeat benchmark report](ROUTER_V11_REPEAT_RESULTS.md) preserves the
paired comparison and reproducibility limitations. Focus next on the
persistent requirement-completeness and evidence-scope failures.

The [paired failure analysis](ROUTER_V11_REPEAT_FAILURE_ANALYSIS.md)
verified 54 attempts across all 27 questions that failed at least once.
Of the 18 persistent failures, ten omit available evidence, four lack
specific selected document chunks, one misclassifies a recorded-state
requirement, two have incomplete abstention explanations, and one
miscalculates or selects the wrong timestamp. P05 and N049 expose
unstable evidence recovery and scope classification. The proposed next
increment is same-call requirement-linked answer fragments, followed
by atomic evidence-scope classification and focused recovery. Review
question/rubric alignment separately. No grades or runtime code changed.


### Third 200-question execution — reviewed 2026-12-20

Run `evaluation-20261219T185806918708Z` completed and was graded using
the same requirements: 176/200 (88.0%), 379 API calls, $0.124564 in
estimated API cost, 6.58 s median, 47.79 s p95 and 1.000 abstention F1.
All 600 attempts across the three runs match their DB traces. All three
initial reranking outputs and Router model inputs match for each question.
Mean accuracy is 88.5% (sample standard deviation 0.5 percentage points);
171 questions are correct across all three, 18 wrong across all three
and 11 variable. The [three-run comparison](ROUTER_V11_THREE_RUN_RESULTS.md)
reinforces the existing persistent-failure analysis. The next proposed
development increment stays requirement-linked answer generation.

### Matched 14-question live comparison

Run `evaluation-20261219T133822651163Z` completed all 14 attempts. The
question manifest, underlying V11 prompt, answer policy, reranker profile,
and pricing match the earlier V11 diagnostic. A single editorial reviewer
applied the same full-correctness rubric.

| Policy | Fully correct / 14 | API calls | Tokens | Estimated API cost | Median latency | p95 | Abstention F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V11 coverage | 11 | 33 | 97,926 | $0.011102 | 6.40 s | 25.67 s | 1.000 |
| V11 joint | 10 | 21 | 68,450 | $0.007729 | 5.44 s | 24.57 s | 1.000 |

Joint V11 reduces requests by 36.4%, estimated API cost by 30.4%, and median
latency by 15.0%. It selects Simple on eleven questions and Agentic on
three, with every Simple answer produced by one model request and zero
fallbacks or repair calls. The earlier coverage policy selected Simple on
ten and Agentic on four. N030 is the only correctness regression: the model
classified the recorded index predicate as supported by the catalog
and incorrectly answered that the NULL-billed row is included. P58, P77
and P122 retain completeness omissions. All four successful controls remain
correct. The call reduction includes the changed route on N030; the sample
is too small and deliberately enriched with prior failures.

All fourteen attempts were re-read from PostgreSQL and matched to the
saved records. Each of the eleven Simple final answers matches the
original routing response, passes technical validation and has exactly one
hosted span. The three Agentic attempts inherit the five selected chunks and
requirement assessments. Prompt, manifest and reranker hashes match.
Keep the artifacts in `outputs/evaluation/evaluation-20261219T133822651163Z/`
(`comparison.json`, `judgments.json`, `summary.json`, `editorial_review.tsv`,
`matched_comparison.json`, `run_integrity.json`). The full benchmark was
subsequently completed as recorded above.

## Router V11 hybrid retrieval and grounded handoff — 2026-12-19

The owner approved the first three improvements from the
[V11 review](ROUTER_V11_IMPROVEMENT_REVIEW.md). The existing V11 policy now
uses dense and full-text retrieval (20 candidates each), equal-weight RRF
with k=60, and the ten fused candidates scored by
`Qwen/Qwen3-Reranker-0.6B`. Five full chunks receive stable S1–S5 labels.
Luna's existing routing request reports each requirement, evidence type,
support flag, supporting source labels, a concise finding or gap, and an
optional focused document search query. Python checks the structured
response and label membership, and treats unsupported requirements or
required sandbox records as requiring Agentic. The whole assessment
travels with the initial chunks to both answer workflows, including
Simple-to-Agentic fallback. Search hints are advisory; Agentic decides
which tools to call. No additional mandatory hosted request was added.

The `router_hybrid_retrieval` and `router_rerank` spans record all ten
candidates and the selected five. All 507 unit and 118 DB integration
tests pass, including a focused-gap handoff, unavailable source labels,
question premises, and inherited document evidence.

### Live 14-question diagnostic

Run `evaluation-20261219T133016605449Z` completed with zero failed attempts.
The sample contains ten V10 failures (P37, P38, P57, P58, P77, P122,
N030, N054, N059 and P94) and four successful controls (P01, P07, N001
and P125). The same question text, reference requirements and prices are
used to subset the saved 200-question comparison. One editorial reviewer
graded the new answers with the existing binary full-correctness rubric.

| Workflow | Fully correct / 14 | API requests | Estimated API cost | Median latency | p95 | Abstention F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 5 | 14 | $0.001861 | 1.11 s | 2.58 s | 0.800 |
| Enhanced | 10 | 28 | $0.012078 | 8.75 s | 13.64 s | 1.000 |
| Always Agentic | 11 | 31 | $0.008719 | 32.13 s | 95.29 s | 1.000 |
| Router V10 | 4 | 32 | $0.006425 | 1.97 s | 68.86 s | 1.000 |
| Router V11 | 11 | 33 | $0.011102 | 6.40 s | 25.67 s | 1.000 |

V11 recovers seven failures and retains all four controls. It selects ten
Simple and four Agentic routes, with no fallbacks. Compared with the saved
Agentic attempts, it has equal correctness and about 80% lower median
latency, with about 27% higher estimated API cost and two more requests.
This is a failure-enriched development sample with earlier saved comparison
arms and bundled V11 changes; it does not establish performance on the
full 200 questions or isolate the effect of each improvement.

- P37, P38 and P57 now include the previously missing document detail.
- N030 and N054 use recorded tool evidence instead of catalog assumptions.
- N059 correctly withholds an exact count using inherited customer-table
  evidence and the estimate returned by the statistics tool.
- P94 includes the committed-deletion and updated-row/WHERE cases.
- P58 still omits the precise foreign-key columns and constraint consequence.
- P77 omits the distinct write/replay milestones, and P122 omits the
  reporting-export profile and possible serialization-failure retry.
  All three were marked sufficient by the Router. Their plans also omit
  those reference requirements, so routing alone cannot establish correctness.

P125 demonstrates the unresolved-document handoff: Luna marks the storage
URI unsupported and suggests a focused search; Agentic chooses a similar
query, then abstains correctly. All 14 persisted attempts match a read-only
DB replay, including the ten fused candidates, five selected source labels
and the complete requirement assessments in the next workflow's input.
Prompt, dataset and Router reranker configuration hashes match.

Local report directory: `outputs/evaluation/evaluation-20261219T133016605449Z/`.
Preserve `comparison.json`, `judgments.json`, `editorial_review.tsv`,
`summary.json`, `matched_comparison.json` and `run_integrity.json`.
Next, decide whether to address remaining requirement omissions or evaluate
the full 200-question development set. A combined routing/answer call
remains a separate proposed efficiency experiment.

## Earlier Router V11 evidence coverage and initial context — 2026-12-19

The owner approved three repairs from the V10 failure analysis. The new
`router_v11` candidate retrieves ten dense candidates and reranks them
with `Qwen/Qwen3-Reranker-0.6B`. It reads the five highest-scoring full
chunks without a score gate, asks Luna for
question-derived requirements and a Boolean support assessment per requirement,
and permits Simple only if all reported requirements have support. A missing
requirement sends the question to Agentic. The model still decides the evidence
assessment; Python uses its structured response. Frozen-record questions
require a matching observation or tool result, not merely reference DDL.

Both routes receive the same question-derived requirements. Direct Agentic
now receives the full initial retrieval, with stable source labels and the
document text available for argument grounding. It can make further document
and sandbox calls or answer directly. A Simple-to-Agentic fallback retains
its initial evidence and requirements. The `answer_status_v2` prompt asks
Luna to verify completeness, scope, timestamp choice, calculations and verdict
consistency during the existing answer request. The answer/status JSON schema,
technical-only repair trigger and Agentic request budget remain the same.
Trace configuration records the coverage assessments, initial chunk IDs,
reranker profile and answer prompt version. The `router_rerank` span records
all ten candidate ranks and scores plus the selected IDs. Full routing context
can increase input-token usage; local reranking adds latency without API cost.
The evaluation runner reuses the loaded small model for routing. Agentic's
additional document searches use its existing 4B profile.

Router prompt review: V1–V6 and the question-only two-route prompt classify
from the question alone. V7–V8 use truncated document previews; V9 and V10
reuse V8 with different answer policies. These historical prompts remain
available. V11 now clarifies that relevance ranking does not establish
sufficiency, that requirements should describe information needed without
guessing values, and that multiple chunks can collectively support Simple.
The answer-status prompt explicitly permits hypothetical calculations using
question premises. Its technical repair and Agentic controller prompts
already cover available sources, corrections and bounded additional lookups.

All 505 unit tests and 117 local PostgreSQL integration tests pass, including
ten-to-five reranking and trace order with a stub scorer,
the document-grounded customer statistics call, insufficient Simple fallback,
immediate answers from inherited chunks, and the existing V10 tests. The
`v11-coverage` evaluation mode preserves the older configurations and outputs.
An additional read-only local smoke loaded the real Nomic and 0.6B models once
and retrieved/reranked ten candidates for P07, P37 and N059. P07 took
0.07 s dense + 2.37 s reranking (selected dense ranks 1, 3, 4, 5, 2).
P37 took 0.05 s + 2.55 s (ranks 1, 10, 4, 6, 9).
N059 took 0.04 s + 2.34 s (ranks 1, 2, 6, 4, 5).
These three timings exclude model setup and answer generation; they establish
local execution and rank changes, not answer accuracy.
No hosted requests were made. Next run a paired failure/control diagnostic
and measure accuracy, abstention, routing distribution, latency and cost.
[Command](COMMANDS.md#run-router-v11-with-initial-evidence-and-coverage-checks).

**Follow-up research:** The [V11 improvement review](ROUTER_V11_IMPROVEMENT_REVIEW.md)
compares routing literature and industry patterns. A read-only, eight-question
retrieval diagnostic holds the ten-candidate 0.6B scoring budget and five-chunk
context fixed. Dense and RRF provide full annotated support in 2/8 and 6/8
cases respectively after reranking, with mean local retrieval-plus-reranking
times of 2.657 s and 2.966 s. Six selected cases are known V10 coverage failures.
The proposed next candidate uses hybrid initial retrieval, followed by
requirement-level evidence grounding and gap-focused Agentic handoff.
No workflow changes or hosted tests were made during the review.

## V10 full benchmark failure localization — 2026-12-19

All 152 existing traces on V10's 38 incorrect questions were independently
matched to PostgreSQL. Twenty cases have a completion/explicitness omission
with supporting evidence, four have an incorrect scope/date/verdict/timestamp,
nine lack a needed document detail, three stop with incomplete tool/policy
evidence or failed recovery, and two frozen-record questions were routed to
Simple. All 38 passed technical answer-status validation, and all 27 failed
Simple routes reported `answered`. Six of these failed routes succeeded in
standalone Simple with identical full model request inputs.

Enhanced is correct where V10 fails on 18 questions; V10 is correct where
Enhanced fails on 11. Fourteen Enhanced-only successes were routed to Simple.
N059 shows a direct Agentic handoff problem: the Router preview contains the
required table identifier, but direct Agentic starts without that evidence and
its tool calls are rejected. N030 and N054 require frozen records and should
not rely on reference DDL alone. The [full failure analysis](ROUTER_V10_200_FAILURE_ANALYSIS.md)
records all 38 IDs, trace evidence, paired grades and proposed repairs. No
runtime settings, grades or prompts changed. Next discuss and select a small
repair for a controlled regression comparison.

On the same 40 questions from the earlier diagnostic, the new evaluation
scores V10 30/40 versus its previous 35/40 and Agentic 35/40 versus its
previous 28/40. The prior standalone Agentic used V4; the new one uses V5
and the status policy. V10's initial route distribution is identical on
those 40 IDs; four previously correct Simple answers lose required details
with identical traced model request inputs. The [overlap comparison](ROUTER_V10_200_FAILURE_ANALYSIS.md#why-the-40-question-diagnostic-and-full-benchmark-differ)
records the paired results and variability. No new hosted requests ran.

## Matched V10 benchmark answer evaluation — 2026-12-19

All 800 answers in the verified recovered comparison have been graded against
the unchanged explicit requirements by one editorial reviewer. The complete
judgments, notes for incorrect answers, and replayed summary are saved locally.
No additional model requests were made. The binary rubric requires every
requested fact; evidence insufficiency is judged separately from technical
validation and factual correctness.

| Workflow | Correct / 200 | Accuracy | Abstention F1 | API cost | Median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 120 | 60.0% | 0.609 | $0.045142 | 1.13 s |
| Enhanced | 169 | 84.5% | 0.921 | $0.166139 | 9.04 s |
| Always Agentic | 181 | 90.5% | 0.958 | $0.130137 | 37.62 s |
| Router V10 | 162 | 81.0% | 0.971 | $0.115719 | 2.53 s |

V10 has 19 fewer fully correct answers than Always Agentic, with 11.08%
lower API cost and 93.27% lower median latency. On its 99 initial Simple
routes, V10 scores 72 versus Agentic 87; on its 101 initial Agentic routes,
it scores 90 versus Agentic 94. All judgments replay successfully. See the
[full comparative results](ROUTER_V10_200_RESULTS.md) for question-group,
split, paired-route and abstention measurements. Review the remaining errors
before selecting a final Router policy; this is a single-reviewer development
comparison on questions used during development.

## Matched V10 benchmark recovery complete — 2026-12-19

The owner completed recovery run `evaluation-20261218T233634083577Z`.
Exactly 91 failed records were replaced; the other 709 are identical to
the original records. All 800 selected traces match PostgreSQL. All 91
recovery traces ended successfully, with zero new API connection errors.
The original 800 traces are preserved. The source hash, question manifest,
prices, prompt hashes, reranker configurations and dependency versions match,
and offline replay reproduces the new runtime summary.

| Workflow | Completed / 200 | Requests | Tokens | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 200 | 200 | 470,242 | $0.045142 | 1.13 s | 1.67 s |
| Enhanced | 200 | 398 | 1,264,193 | $0.166139 | 9.04 s | 14.07 s |
| Agentic | 200 | 484 | 1,188,890 | $0.130137 | 37.62 s | 87.71 s |
| Router V10 | 200 | 569 | 1,081,380 | $0.115719 | 2.53 s | 68.86 s |

The selected attempts have complete token usage. Router V10 costs 11.08%
less and has 93.27% lower median latency and 21.49% lower p95 latency than
Always Agentic, with 17.56% more model requests and 9.04% fewer tokens.
It selects Simple 99/200 and Agentic 101/200 initially, and finishes with
Simple 97/200 and Agentic 103/200 after two fallbacks (N005 and N032).
Enhanced is not a V10 routing option. There were 18 nonterminal incomplete
Enhanced selector responses, with answer generation continuing where evidence
was available. The Router decision requests cost $0.026439275 in total.
The selected-attempt cost is $0.457136725 across all four arms. The discarded
connection-failed attempts contain 228 requests, 226 with missing usage;
their full cost cannot be established. Their two recorded usages cost $0.0002697.
The selected runtime comparison excludes their execution overhead, which is
recorded separately in `run_integrity.json` alongside the recovery lineage.

No semantic judgments have been assigned. The next step is to grade all 800
answers consistently against the unchanged 200-case requirements, then replay
quality and abstention metrics. The verified combined record and integrity
report are under `outputs/evaluation/evaluation-20261218T233634083577Z/`.
No new hosted calls were made in this verification.

## Matched V10 benchmark integrity check — 2026-12-19

The 200-question run `evaluation-20261218T133017043069Z` completed its
800 records and wrote its runtime summary. All records match the PostgreSQL
traces, the manifest hash and question texts match, and offline replay
reproduces the runtime summary. Standalone Simple and Agentic use the intended
status policy and Agentic V5 controller. There are 91 terminal API connection
failures: all four arms on P85–P106, Simple and Router on P84, and Simple on
P107. Affected calls have missing usage, so full-run API cost is unknown.
The connection failure's external cause is unverified. Enhanced also has 15
nonterminal incomplete selector responses and continued to generate answers.

The following provisional runtime comparison uses the same 176 question IDs
with a successful root trace in every arm, excluding 24 single-document
questions with a terminal error in at least one arm.

| Workflow | Successful / 200 | Requests on 176 | Estimated API cost on 176 | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 176 | 176 | $0.041238 | 1.15 s | 1.68 s |
| Enhanced | 178 | 350 | $0.145698 | 8.80 s | 12.89 s |
| Agentic | 178 | 434 | $0.113971 | 34.72 s | 87.71 s |
| Router V10 | 177 | 516 | $0.103077 | 2.56 s | 71.60 s |

On the matched subset, the Router initially selected Simple 80 times, Agentic
96 times and Enhanced zero times. N005 and N032 escalated from Simple to
Agentic. No answer judgments have been recorded for this run. Recover only
the 91 connection-failed attempts before grading a complete matched set.
Preserve the original comparison and traces, and report recovery overhead
separately. The local integrity report is at
`outputs/evaluation/evaluation-20261218T133017043069Z/run_integrity.json`.
No new hosted calls were made during verification.

The recovery launcher `scripts/recover_evaluation_200_v10.sh --call-api`
selects the 91 failed policy/question pairs and checkpoints an independent
comparison with the successful 709 retained records. It checks the saved
manifest, policy questions, prompt, reranker, pricing and library metadata.
The new report preserves source and replaced-trace IDs; the original run
remains available for recovery-overhead reporting. All 504 unit tests and
114 local DB integration tests passed. The owner will start the paid recovery.
[Command](COMMANDS.md#recover-the-91-failed-v10-benchmark-attempts).

## Matched 200-question evaluation with Router V10 — 2026-12-18

The owner requested a fresh comparison of all four current workflows on all
200 existing questions. `scripts/run_evaluation_200_v10.sh --call-api` selects
the `v10-all` mode (800 attempts). Standalone Simple and Agentic use the same
answer-status policy as V10, and Agentic uses `agentic_controller_v5` in both
arms. Enhanced retains its latest standalone selector and 0.6B reranker;
Agentic retains 4B document search. The existing benchmark and historical
launchers are preserved. The runner rotates the policy order and saves all
runtime records for a new review against the existing rubric.

All 503 unit tests and 114 local PostgreSQL integration tests passed. The
launcher arguments, four-policy selection and 200-case count were checked
offline. The hosted evaluation is pending the owner's execution.
[Command](COMMANDS.md#run-all-four-current-workflows-on-the-200-question-set-router-v10).

## Router V10 failure localization and route-level comparison — 2026-12-18

The five V10 failures all passed technical validation and had no rejected tool
arguments. P84 and P115 omitted support already in the retrieved chunks; N058
withheld the correct unavailable measurement but did not identify both counters;
N049 gave contradictory verdicts despite correct arithmetic; N070 stopped
before retrieving the maintenance policy and used snapshot time rather than
completion time. All 42 V10, V9 and Always Agentic traces on the 14 distinct
failure or V10-only success IDs matched PostgreSQL. No hosted calls were made.

On V10's 15 Simple routes, V10 scored 14/15 versus Always Agentic 10/15;
API cost was $0.006927 versus $0.010627. On the other 25 questions, V10's
Agentic path scored 21/25 versus standalone Agentic 18/25; API cost was
$0.017177 versus $0.013990. The nine V10-only successes and two Agentic-only
successes explain the seven-answer net gain. N071 shows a direct benefit from
same-turn tool argument revalidation; several other gains reflect different
model retrieval and answer decisions. A matching Always Agentic V10 controller
and status-policy arm would isolate the routing contribution from the revised
Agentic path. [Detailed analysis](ROUTER_V10_FAILURE_ANALYSIS.md).

## Router V10 40-question results — 2026-12-18

All 40 V10 attempts completed without terminal errors. The new run uses the
same question text, manifest hash, document dataset, reranker configurations
and prices as the saved four-arm run. All 200 attempts across the five arms
matched PostgreSQL, and offline replay reproduced both runtime summaries.
The existing four-arm judgments are reused. A single editorial review scored
the new answers against the same explicit requirements.

| Workflow | Fully correct / 40 | Abstention F1 | Requests | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 20 (50.0%) | 0.480 | 40 | $0.011328 | 1.08 s | 1.86 s |
| Enhanced 0.6B | 29 (72.5%) | 0.800 | 80 | $0.033588 | 9.12 s | 12.41 s |
| Always Agentic | 28 (70.0%) | 0.714 | 108 | $0.024617 | 25.03 s | 76.42 s |
| Router V9 | 32 (80.0%) | 1.000 | 164 | $0.047005 | 6.48 s | 55.76 s |
| Router V10 | 35 (87.5%) | 1.000 | 121 | $0.024104 | 2.70 s | 34.17 s |

Compared with V9, V10 gained three correct answers (7.5 percentage points),
reduced API cost by 48.7%, model requests by 26.2%, and median latency by
58.3%. It has seven more correct answers than the matched Always Agentic
arm, 2.1% less estimated API cost and 89.2% lower median latency, despite
12.0% more requests. V10 retained every question that Simple or Enhanced
answered correctly in the saved comparison. It gained nine Agentic misses
and lost two Agentic successes. These are observed results for a failure-enriched
development set and a single generation per arm, not general performance claims.

| Question group | Simple | Enhanced | Agentic | V9 | V10 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single document (12) | 10 | 9 | 10 | 11 | 11 |
| Multi-document (9) | 6 | 7 | 4 | 6 | 8 |
| Direct tool (4) | 0 | 4 | 4 | 2 | 4 |
| Document plus tool (4) | 0 | 2 | 1 | 3 | 2 |
| Dependent tools (5) | 0 | 2 | 5 | 5 | 5 |
| Insufficient evidence (6) | 4 | 5 | 4 | 5 | 5 |

V10 made zero repair/review requests. The model selected Simple 15 times
and Agentic 25 times and no fallback ran. All 40 technical checks succeeded.
The model returned `answered` on 33 cases and `insufficient_evidence` on seven;
editorial semantic abstention identified the six expected cases (F1 1.0).
N070's model status was insufficient, but the actual answer gave a definite
negative verdict with incorrect age evidence. Citation validation recognized
bracketed labels in 21 answers and recognized none in 19 answers, which passed
under the existing label-membership rule. This is relevant when interpreting
citation-validation results; no review was triggered by an unknown label.

V10 recovered P58, P69, P125, N004, N047 and N068 from V9's failures. It lost
P115 (missing WHERE filter detail), N049 (contradictory initial Yes), and
N058 (missing shared hit/read counters). P84 (missing subset-search detail)
and N070 (wrong timestamp field) remain incorrect in both versions. In
particular, N047 and N068 now retain the numeric values that V9's
unconditional review removed. V10 addresses the observed review/formatting
cost problem, but the remaining content errors still require evaluation.

The local run `outputs/evaluation/evaluation-20261218T124701797725Z/` contains
`comparison.json`, `judgments.json`, `summary.json`, `validation_diagnostics.json`,
`paired_comparison.json` and `question_comparison.md` (the 40-by-five score
matrix and all recorded answers side by side). V10 is the strongest candidate
on this diagnostic. A full matched 200-question comparison remains pending.

## Router V10 conditional answer status — 2026-12-18

The owner approved a simpler answer policy. V10 uses the existing evidence-aware
`router_v8` two-route prompt, full Simple chunks and evidence-preserving Agentic
fallback. Its `answer_status_v1` schema contains the user-facing answer and a
model status (`answered` or `insufficient_evidence`). The model assesses whether
its sources are sufficient. Python checks completion, the JSON contract and
citation-label membership. It uses the model's status to accept the answer or
escalate insufficient evidence from Simple to Agentic once. Agentic returns its
answer or abstention after its existing bounded tool loop. An exact source quote
or calculation schema is no longer required in V10. A valid status and citation
label do not establish semantic correctness.

`answer_status_repair_v1` allows one additional model request per workflow
attempt only after a technical output failure. A valid status response skips
review even if it reports insufficient evidence. The Agentic controller can
return its status object in the same model turn that finishes the tool loop;
its evidence-preserving controller, tool reuse, argument validation and five
model-request budget remain in place. The trace records the original output,
technical validation result, optional repair and routing decision. Earlier
Router policies and the runtime default remain available.

All 503 unit tests and 113 PostgreSQL integration tests passed, including
successful Simple without review, a citation repair, direct Agentic abstention,
status-driven fallback that preserves document evidence, and a demonstration
that a semantically wrong but technically valid answer can pass validation.
The launcher was verified offline against the exact 40 IDs in the completed
four-arm run. No hosted model call was sent. Run
`scripts/run_evaluation_40.sh --call-api --v10-only` to compare the new Router
with the saved V9 and standalone results. The live 40-question comparison is complete (see the results above).

## Four-workflow 40-question results — 2026-12-18

The owner completed all 160 attempts. All records matched their PostgreSQL
traces and the offline replay reproduced runtime metrics. Trace configuration
confirms the latest `tool_selection_v5`, `agentic_tool_evidence_v2` and
`answer_reference_v2`. A single editorial review scored all 160 answers
against the unchanged explicit requirements. The historical runs retain their
original judgments, which included some less strict treatment of omitted
operators, counters and small arithmetic discrepancies.

| Workflow | Fully correct / 40 | Abstention F1 | API requests | Estimated API cost | Median | p95 | Rejected tool calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 20 (50.0%) | 0.480 | 40 | $0.011328 | 1.08 s | 1.86 s | 0 |
| Enhanced 0.6B | 29 (72.5%) | 0.800 | 80 | $0.033588 | 9.12 s | 12.41 s | 1 |
| Agentic 4B | 28 (70.0%) | 0.714 | 108 | $0.024617 | 25.03 s | 76.42 s | 9 |
| Router V9 | 32 (80.0%) | 1.000 | 164 | $0.047005 | 6.48 s | 55.76 s | 2 |

All four paths completed without terminal errors. V9 has four more fully
correct answers than the current Agentic arm and three more than Enhanced,
but 90.9% higher API cost than Agentic. Its median latency is 74.1% lower.
All six unanswerable questions produced a semantic abstention in V9; five
met the full explanation rubric. The total measured API cost of the four arms
is $0.116538. On the same 40 IDs, historical saved grades were Simple 22,
Enhanced 0.6B 28, Agentic 33, V5 original 25, V5 direct 23, V6 24, and V7 29.
Those are historical comparisons, with model variation and rubric differences,
so the new 32/40 does not establish superiority over Always Agentic generally.

| Question group | Simple | Enhanced | Agentic | V9 |
| --- | ---: | ---: | ---: | ---: |
| Single document (12) | 10 | 9 | 10 | 11 |
| Multi-document (9) | 6 | 7 | 4 | 6 |
| Direct tool (4) | 0 | 4 | 4 | 2 |
| Document plus tool (4) | 0 | 2 | 1 | 3 |
| Dependent tools (5) | 0 | 2 | 5 | 5 |
| Insufficient evidence (6) | 4 | 5 | 4 | 5 |

### Repair results and remaining failures

On the original 29 questions, V9 improved from 20 to 23 correct, from
121 to 116 requests, and from $0.044500 to $0.037687 (15.3% lower). The
newly correct cases were P21, P115, N023, N058 and N074; P125 and N004
regressed. Review validation failures decreased from 17/32 to 3/30 on those
same questions. Across all 40, 38 of 41 reviews passed. V9 initially selected
16 Simple and 24 Agentic, with one P106 fallback, giving 15 Simple and 25
Agentic final routes. Review cost $0.019938 (42.4% of the V9 API total).

N047 and N068 both succeeded in standalone Enhanced with two statistics calls
and zero rejections. N055 succeeded in standalone Agentic and V9 with the
previously rejected date lookup now accepted. N074's correct V9 tool results
now reach the user as a fully correct answer. N034 and N076 also succeeded in
standalone Agentic and V9.

V9's remaining eight incomplete answers are P58, P69, P84, P125, N004,
N070, N047 and N068. In three cases (P125, N047 and N068) the initial
Agentic answer was complete but its accepted review dropped necessary facts.
N047's numeric estimates and N068's byte counts appear in the reviewer
references but the user-facing claim strings omit the actual values.
Three clear review content gains were P115 (actual WHERE filters), P120
(sampling and policy explanation), and N049 (correct negative verdict and
computed margin). These observations compare saved candidates with reviews,
not a live review-free ablation. The review's semantic completeness remains
an issue even when validation passes.

The local run `outputs/evaluation/evaluation-20261218T092927652886Z/` contains
`comparison.json`, `runtime_summary.json`, `judgments.json` (rubric-based
scores and failure notes), `summary.json` and `paired_comparison.json`
(the matched historical subsets and review diagnostics). The next decision
is whether to keep the unconditional review, which adds substantial API cost
and can remove correctly answered facts, or test a simpler selective policy.
The 40-question set is failure-enriched and used for development.

## Four-workflow 40-question diagnostic — 2026-12-18

The owner requested a matched live test of the latest standalone Simple,
Enhanced, Agentic and Router V9. `scripts/run_evaluation_40.sh --call-api`
uses the `v9-all` comparison mode on the unchanged 200-question manifest.
It preserves the original 29 diagnostic IDs and adds N047, N068 and N055
(new validation repairs), N034 and N076 (dependent foreign-key controls),
P01 and P07 (straightforward document questions), N009 and N028 (direct
record lookups), and P19 and P30 (insufficient evidence). The 40 cases span
12 single-document, nine multi-document, four direct-tool, four
document-plus-tool, five dependent-tool, and six insufficient-evidence
questions. It is a failure-enriched development diagnostic.

The four arms run the latest code and their usual answer policies:
standalone Simple and Enhanced use normal citation validation, standalone
Agentic uses its latest tool-evidence validation, and V9 uses the revised
structured answer review and one direct Agentic fallback. The runner loads
both pinned rerankers once and rotates the first arm for each question.
All 160 attempts use the same reference manifest and state. The launcher,
exact IDs, paid-call opt-in, and four-arm checkpoint order passed offline
checks. All 499 unit and 109 integration tests passed. The live run is now
complete (results above).
[Command](COMMANDS.md#run-the-current-four-workflows-on-40-diagnostic-questions).

## Standalone tool validation repairs — 2026-12-18

The owner approved both tool-validation repairs. Enhanced uses
`tool_selection_v5`, with up to three calls in its single selector response.
One eligible function may run with different validated arguments. Identical
function-and-argument pairs still fail duplicate validation. All successful
results retain separate call IDs and source labels. Agentic now records
`agentic_tool_evidence_v2` in its trace configuration and grounds a date from
an available query plan's ISO date or timestamp parameter. Unrelated dates
still fail the argument check. Both changes also apply when these workflows
run under the Router. Earlier Router prompt versions retain their original
routing criteria and historical comparisons.

Replayed the original model-proposed calls using the current validators and
read-only PostgreSQL tool execution. All five previously necessary calls ran
successfully across the three corrected cases (the plan itself was also read
back and matched its saved result).

| Question | Workflow | Verified tool results |
| --- | --- | --- |
| N047 | Enhanced | `atlas_app.orders`: 80,000 rows; `atlas_app.customers`: 12,000 rows; difference 68,000 |
| N068 | Enhanced | `atlas_app.devices`: unknown rows, 16,777,216 bytes; `atlas_app.orders_staging`: zero rows, zero bytes |
| N055 | Agentic | Plan parameter `2026-11-01T00:00:00`; backup lookup for `2026-11-01`: `not_found` |

The replay artifact is
`outputs/evaluation/standalone-tool-validation-replay-20261218.json`.
All 499 unit tests and 109 PostgreSQL integration tests passed, including
separate source labels for the two Enhanced statistics calls and rejection
of an unrelated Agentic backup date. No hosted model calls were sent; final
answer accuracy and API usage need a new matched run with these revisions.

## Standalone validation check — 2026-12-18

The individual benchmark workflows use citation-label validation rather than
V9's additional structured answer review. The saved 200-question runs had
zero terminal errors for Simple, Enhanced 0.6B and recovered Agentic. Enhanced
0.6B rejected 14 tool calls on 14 questions (four incorrect final answers);
Agentic rejected 42 tool calls on 30 questions (five incorrect final answers).
These are historical rejection counts, not a causal accuracy measurement.

Two remaining issues were reproduced with the current validators and saved
inputs. Enhanced rejected the second valid `get_table_statistics` call for
N047 and N068 because it allows at most one call per distinct function.
Agentic N055 rejected a backup lookup for `2026-11-01` even though the preceding
plan result contained that date in its lower-bound parameter: plan observation
validation currently extracts table names but not dates from parameters.
Historical foreign-key target rejections (N034, N054 and N076) are addressed by
the 16 December grounding repair. No runtime changes or hosted requests were
made for this check.

## Router v9 reference validation repair — 2026-12-18

The owner requested a fix for false reference rejections. The reviewed V9
answer path now records `answer_reference_v2` in the router configuration
and validation spans. The validator checks quoted search result text against
the original decoded chunks, accepts a JSON key-value fragment when its key
and value match the referenced field, and supports an initial case difference
in text quotes. A wrong text source label is corrected only when exactly one
other supplied source matches. The calculation prompt now asks the model to
combine totals or elapsed times with their threshold and cite the policy in
the calculation claim itself. Earlier non-reviewed policies are unchanged.

Offline replay used all 46 structured generation and review responses from
the completed 29-question run, with the original inputs and model outputs.
The review validation pass count increased from 15/32 to 27/32. Twelve of
17 previous review failures passed; three of five previously rejected first
structured answers also passed. All previously accepted results still pass.
The N074 first answer and review both now render the correct table and
statistics (4,000 pages and 50,331,648 bytes). P09 and P83's original Simple
answers and reviews now pass, which could avoid their unnecessary fallback.

Five review outputs remain rejected: N004 (two incompatible calculation
structures), N049 (uncited calculated operand), N070 (age comparisons omit the
limit source), and N071 (a nonliteral source quote). The repaired prompt
addresses calculation formatting on future calls. The replay measures validation,
not live answer quality; e.g. P127's newly accepted review gives the wrong
reason for withholding the scan node. Keep the historical 29-question scores
and compare a fresh run with the same question IDs before deciding on review.
The offline artifact is `outputs/evaluation/evaluation-20261217T224521363988Z/reference_validation_v2_replay.json`.
All 497 unit tests and 108 PostgreSQL integration tests passed. No hosted
model calls were made. The existing `scripts/run_router_v9_failures.sh --call-api`
launcher uses the repaired validation for an owner-authorized live recheck.

## Router v9 targeted failure evaluation — 2026-12-18

The owner completed the 29-question diagnostic run, not the full 200-question
benchmark. All 29 attempts and their saved trace fields matched PostgreSQL.
A single editorial review applied the existing question requirements and saved
binary correctness and semantic abstention judgments. The historical judgments
remain intact. Some older scores for P21 and N058 used less strict interpretations
of the explicit operator and buffer-counter requirements. The matched comparison
uses those published scores and the new strict judgments, so the small accuracy
differences merit a consistent re-review before final reporting.

| Policy | Fully correct / 29 | API requests | Estimated API cost | Median | p95 | Abstention F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 18 | 29 | $0.008476 | 0.82 s | 1.53 s | 0.533 |
| Enhanced 4B | 24 | 57 | $0.022705 | 57.29 s | 67.10 s | 0.889 |
| Enhanced 0.6B | 21 | 58 | $0.024390 | 20.23 s | 30.68 s | 0.889 |
| Always Agentic | 25 | 83 | $0.021432 | 37.64 s | 83.63 s | 0.889 |
| V5 original | 21 | 82 | $0.017588 | 5.29 s | 40.58 s | 0.800 |
| V5 checklist | 16 | 115 | $0.026816 | 39.77 s | 126.57 s | 0.667 |
| V5 direct | 13 | 119 | $0.027331 | 33.15 s | 173.98 s | 0.727 |
| V6 direct | 14 | 105 | $0.022118 | 5.07 s | 163.38 s | 0.800 |
| V7 | 19 | 116 | $0.031360 | 14.19 s | 162.38 s | 0.800 |
| V9 | 20 | 121 | $0.044500 | 7.86 s | 86.73 s | 1.000 |

V9 scored 20/29 (69.0%), including three of the four unanswerable cases as
fully correct and all four as semantic abstentions. The initial routes were
13 Simple and 16 Agentic. P09, P83 and N004 escalated to Agentic, so the final
routes were 10 Simple and 19 Agentic. All three fallbacks answered correctly,
although the initial model candidates already contained the requested facts or
calculation. V9 corrected seven cases that V7 missed and lost six V7 successes.
It cost 41.9% more than V7 and 107.6% more than Always Agentic on this subset.
The total runtime was 680.92 seconds (excluding one-time model setup).

The 32 answer-review requests cost $0.021890 (49.2% of total API cost) and took
78.10 seconds in sum. Seventeen review outputs failed the structured evidence
check. Thirteen Agentic attempts retained their original controller answers
following invalid reviews; 12 of those were judged correct. N023's review
repaired the structured validation but omitted the specific DDL requirement.
P120's review added the missing sampling explanation. P21's accepted review
removed the explicitly requested equality operator from an otherwise complete
candidate. The final answer for N074 failed even though the correct tool data
were acquired: both structured responses used JSON key-value fragments instead
of field values for the scanned table references. N070 retained a controller
answer with incorrect age arithmetic. The remaining failures were P58, P69,
P84, P115, N023 and N058, which omitted rubric details.

An offline replay of all 17 rejected reviews reproduced the exact validation
results. Thirteen had tool reference representation problems: nine included
quotes that match decoded tool text but fail against its escaped JSON
serialization, and eight used complete JSON key-value fragments where a JSON
pointer requires a field value (four reviews had both problems). The four
remaining reviews had two calculation-contract failures (both N004), one
wrong source label (P09), and one nonmatching quote (P83). N071 also had a
nonmatching quote alongside tool formatting failures. Exact rejected references,
resolved field values and calculation errors are saved in
`review_validation_failures.json` in the run directory. This diagnostic isolates
serialization and output-contract failures from answer correctness; no model
requests or runtime changes were needed.

The run and editorial grades are in
`outputs/evaluation/evaluation-20261217T224521363988Z/` (`comparison.json`,
`judgments.json`, `summary.json`, and `paired_comparison.json`). Offline replay
reproduced the recorded runtime summary. The 29 questions were selected from
previous failures, so this result estimates repair performance on that set.
The full V9 run remains pending. The next action is to decide whether to revise
or remove the costly review and address the remaining format-related rejection
before spending on a full matched benchmark. V9 is still experimental.

## Reviewed and evidence-preserving Router v9 — 2026-12-18

The owner approved repairs from the 29-question failure analysis. V9 uses the
same routing prompt and two workflow choices as v8. It introduces a versioned
structured answer and review policy, `answer_evidence_v3` and `answer_review_v1`.
The same repair policy can also run with the three-route v7 prompt through
`--compare-routers v7-repaired` to exercise Enhanced. Earlier evaluation
variants and the runtime default remain available.

- Question premises use label `Q`; derived claims cite their premises.
  Multiple exact source quotes and JSON tool-field references are supported.
  A supported abstention and invalid reference formatting have distinct
  statuses from a genuinely missing obtainable fact.
- Python renders verified claims and calculates grounded sums, differences,
  products and elapsed minutes with inclusive threshold verdicts. A bounded
  independent review checks completeness, sources and consistency and can
  repair a candidate before escalation. Structured answer and review calls
  allow up to 2,000 output tokens to reduce truncation risk.
- Direct Agentic fallback carries the original chunks, successful tool
  results, initial/reviewed candidates and requirements, with stable source
  labels. Agentic can reuse an identical successful tool result and revalidate
  a previously rejected model-proposed dependent call after obtaining evidence.
  It uses `agentic_controller_v5` for this policy while retaining the original
  bounded controller budget. One bounded answer-review request is additional.

All 15 previously identified adequate initial answers across eight questions
were replayed with manually structured claims and the original saved prompt
sources. The deterministic v3 validator accepted all 15, including the N071
index flag and N031/N049/N004/N070 arithmetic or question-premise cases.
The offline report is `outputs/validation/router-v9-checklist-replay-20261218.json`.
This verifies the correction mechanisms using historical evidence; live Luna
correctness and the added API cost are still unmeasured.
All 494 unit tests and 108 PostgreSQL integration tests passed, including
the reviewed Simple and Enhanced paths, inherited Agentic evidence, repeated
lookup reuse, same-turn dependency recovery, and incomplete-answer repair.
Both launchers and the exact 29-case diagnostic selection were checked without
hosted requests. `git diff --check` passed.

The focused 29-question development run is now complete (see the result above).
The full 200-question launcher is `scripts/run_router_v9_200.sh --call-api`.
The owner intentionally paused the earlier evaluations for this investigation.
[Commands](COMMANDS.md#run-reviewed-router-v9).

## Routed answer failure localization — 2026-12-18

Reviewed every scored failure in the five completed 200-question routed
policies and compared the initial and final workflows with the corresponding
saved standalone grades. There are 56 matched attempts across 29 distinct
questions; 51 match the initial workflow and 49 match the final workflow.
All 56 routed and 116 standalone trace records were verified against
PostgreSQL. All 19 final Simple matches had identical dense chunks; all
10 final Enhanced matches had identical reranked chunks. A re-read identified
15 apparently correct or equivalent initial answers across eight questions
that were replaced by incorrect fallback answers. No historical judgment
was changed, and no hosted model request was made.

The owner wants to investigate failures before continuing the incomplete
v6/0.6B and v8 evaluations. Proposed priorities: distinguish question premises,
derived facts, verified source facts and supported abstention in the evidence
checklist; preserve existing evidence across fallback; improve completeness
and verdict consistency; then verify dependent-tool recovery. The full
[question-by-question analysis](ROUTED_FAILURE_ANALYSIS.md) includes all 29
cases and the saved trace artifact. No runtime changes have been made for
these proposals at the time of the review. The subsequent v9 implementation
above applies the proposed mechanisms.

## Evidence-aware two-route Router v8 — 2026-12-18

The owner requested a more selective evidence-aware policy after v7 selected
Enhanced 68 times and fell back 72 times. V8 uses the same dense top-five
search and 700-character previews. Its response schema offers Simple and
Agentic only. Simple reuses the complete chunks and can fall back directly to
Agentic once. Enhanced remains available as a standalone workflow and in
previous router policies. The runtime default remains v5.
All 482 unit tests and 105 PostgreSQL integration tests passed. The user must
explicitly start the paid benchmark.

Run `scripts/run_router_v8_200.sh --call-api` and compare the new results
with the saved v7 and Always Agentic records. [Commands](COMMANDS.md#run-evidence-aware-router-v8).

## Evidence-aware Router v7 evaluation — 2026-12-18

The full v7 run completed all 200 questions with zero terminal workflow
errors. A single editorial review scored the saved answers against the
unchanged manifest. All 200 traces, router retrieval spans, preview inputs,
and reranker profiles matched PostgreSQL; offline replay reproduced the
runtime and graded summaries.

| Policy | Fully correct | Abstention F1 | API requests | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Router v7, Enhanced 0.6B | 169/200 (84.5%) | 0.946 | 715 | $0.181493 | 8.13 s | 136.42 s |
| Router v6, Enhanced 4B | 166/200 (83.0%) | 0.959 | 664 | $0.123069 | 3.98 s | 135.58 s |
| Router v5, Enhanced 4B | 169/200 (84.5%) | 0.933 | 720 | $0.144031 | 6.24 s | 150.75 s |
| Always Agentic 4B | 176/200 (88.0%) | 0.932 | 508 | $0.122475 | 37.18 s | 80.81 s |

V7 scored 97/120 development and 72/80 previously reserved questions.
All 35 insufficient-evidence answers were correct, with four additional
semantic abstentions on answerable questions. Seven questions were correct
only with v7 and four only with v6/4B. The initial v7 distribution was
Simple 110, Enhanced 68, Agentic 22. After 72 fallbacks (65 fully correct),
the final distribution was Simple 83, Enhanced 23, Agentic 94. V6/4B
initially chose Enhanced 24 times and fell back 48 times. V7 chose Enhanced
for nine of 15 direct-tool questions and 27 of 35 insufficient-evidence cases.

The v7 initial retrieval took 14.64 seconds in total. Its 200 router
requests used 234,646 tokens and an estimated $0.030154, compared with
69,327 tokens and $0.008006 for v6/4B. The 51 additional downstream requests
and more routing tokens contributed to a 47.5% higher total API estimate.
V7 had 7 fewer correct answers and 48.2% greater API cost than Always Agentic,
with a 78.1% lower median latency. These are descriptive comparisons across
different Enhanced profiles and run times.

Artifacts: `outputs/evaluation/evaluation-20261217T195938946790Z/` contains
`comparison.json`, `judgments.json`, `summary.json` and `paired_comparison.json`.
The v6/0.6B run `evaluation-20261217T194321247546Z` had 36/200 completed
records and a suspended process at the time of review. The matching-model
v6/v7 comparison remains pending. Keep v5 as the runtime default.

## Evidence-aware Router v7 — 2026-12-17

The owner approved evidence-aware routing. V7 performs dense top-five
retrieval before a single Luna routing request. It sends the question and
up to five text previews capped at 700 characters each. If Simple is chosen,
its answer receives the original complete chunks without a second retrieval.
Enhanced and Agentic retain their existing retrieval and tool behavior. The
answer evidence checklist and single direct Agentic fallback are retained.
The `router_dense_retrieval` span and router LLM inputs record the initial
search and prompt. Router configuration records the preview limit, retrieved
chunk IDs and elapsed retrieval time. Existing v5 and v6 policies remain
available for comparison. V7 uses Enhanced 0.6B and Agentic 4B in its launcher.
V5 remains the default until the candidate is evaluated. All 481 unit tests
and 105 PostgreSQL integration tests passed, including full-chunk reuse,
bounded previews and the Agentic fallback for empty initial results.
No hosted model requests were made for this increment.

The owner completed the 200-question v7 evaluation above. The matching
v6/0.6B run remains pending. [Commands](COMMANDS.md#run-evidence-aware-router-v7).

## Oracle routing analysis — 2026-12-17

The offline [oracle analysis](ORACLE_ROUTER_ANALYSIS.md) selected the least
expensive correct saved standalone answer for each of 200 questions. With
Enhanced 0.6B and Agentic 4B, the observed hindsight result is 186/200
(93.0%), versus 176/200 for Always Agentic. With recorded v6 routing overhead,
the reconstructed API cost is $0.080464 and median latency is 2.11 s.
Enhanced 4B produces 184/200 under the same selection procedure. The 0.6B
oracle selects Simple 129 times, Enhanced eight times and Agentic 63 times.
All 14 questions with no correct saved standalone answer select Simple and
score zero. These results use answer judgments and realized costs after
execution; they are an offline diagnostic, not a new runtime policy.
The replay script and per-question JSON are linked in the analysis.
Independent recomputation verified all 400 oracle choices and their totals;
479 offline unit tests also passed. No additional hosted requests were made.
The live Router v6/0.6B evaluation remains separate.

## Enhanced reranker default — 2026-12-17

The owner selected `Qwen/Qwen3-Reranker-0.6B` for Enhanced. Standalone
Enhanced and routed Enhanced now default to the pinned smaller profile.
Agentic document search retains the 4B profile, including routed fallback.
The evaluation runner records the two profiles independently. The historical
4B comparisons remain reproducible using explicit profile selection.
[Results for the paper and presentation](QWEN_RERANKER_COMPARISON.md).
Verification: 479 offline unit tests and 103 PostgreSQL integration tests
passed; CLI help and `git diff --check` passed. No hosted model calls were
made for the default change.

Next run the complete Router v6 policy on the same 200 questions using
Enhanced 0.6B and Agentic 4B, then compare with the saved 4B policy and
standalone Agentic. Router v5 remains the current runtime prompt.

The [200-question v6 launcher](COMMANDS.md#run-router-v6-with-enhanced-06b-on-the-200-question-set)
is ready for the owner to run. It selects only the v6 direct-fallback policy
with the split reranker profiles. The paid evaluation is pending.
All 479 unit tests passed. The launcher arguments, 200-question manifest,
and selected v6 policy were verified without hosted requests.

## Fixed-route Enhanced reranker comparison — 2026-12-17

The matched run used all 24 questions assigned to Enhanced by the complete
v6 benchmark. The initial decision was fixed in both arms. The document
gate, evidence checklist, and single direct Agentic fallback were shared.
Enhanced used the 4B or 0.6B reranker; fallback Agentic used 4B in both
arms. Both models loaded before timing. The first arm alternated by
question.

| Enhanced reranker | Fully correct | Agentic fallbacks | Live API requests | Live API estimate | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 4B | 18/24 | 17 | 101 | $0.0314413 | 64.36 s | 185.28 s |
| 0.6B | 17/24 | 15 | 93 | $0.0310196 | 17.48 s | 155.21 s |

Adding the same 24 recorded routing requests ($0.0009964, 22.58 s total)
to each arm gives the following estimated routed totals on this subset:

| Enhanced reranker | API requests | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: |
| 4B | 125 | $0.0324377 | 64.99 s | 187.03 s |
| 0.6B | 117 | $0.0320160 | 18.40 s | 155.81 s |

The 0.6B arm reduced the estimated routed median by 71.7%, the total
question time by 49.7%, and the API estimate by 1.3%. The 4B arm alone
met the rubric for P09 and P47, while 0.6B alone met it for P102.
Sixteen answers were complete in both arms. N036 returned the correct
backup record in both arms; 0.6B finished in Enhanced in 9.2 s and 4B
fell back to Agentic in 82.7 s. Both missed N031's 24-hour policy
threshold and N071's recorded index validity. These outcomes include
variation in subsequent tool decisions and answers.

All 48 attempts completed without a terminal workflow error and matched
PostgreSQL. The fixed routes matched the original v6 traces, model
identity was checked in each attempt, and fallback Agentic provenance
showed 4B in both arms. The 477 unit tests and 103 integration tests
passed. One editorial review applied the existing requirements.
All judgments, summaries and the paired comparison are saved under
`outputs/evaluation/evaluation-20261217T184105714604Z/`. The measured
result covers the selected Enhanced routes. This experiment preceded the
owner's 0.6B Enhanced default decision.
[Reproduce the run](COMMANDS.md#compare-enhanced-rerankers-using-fixed-router-v6-choices).

## Router v5 and v6 direct-fallback comparison — 2026-12-17

Both Router prompts completed the 200-question benchmark with the same 4B
reranker, evidence checklist, and one possible direct Agentic fallback.
One editorial review scored all 400 answers using the frozen requirements.
All trace records matched PostgreSQL, and offline replay reproduced the
runtime summary. Both prompts and the input manifest matched their saved
hashes. The earlier part of the run overlapped with the separate 0.6B
Enhanced benchmark.

| Policy | Fully correct | Abstention F1 | API requests | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Router v5, direct fallback | 169/200 (84.5%) | 0.933 | 720 | $0.144031 | 6.24 s | 150.75 s |
| Router v6, direct fallback | 166/200 (83.0%) | 0.959 | 664 | $0.123069 | 3.98 s | 135.58 s |
| Standalone Agentic, earlier run | 176/200 (88.0%) | 0.932 | 508 | $0.122475 | 37.18 s | 80.81 s |

V6 reduced the estimated API cost by 14.6%, the median latency by 36.3%,
and the total elapsed question time by 19.1% relative to v5. It had one
terminal workflow error, N004. V5 had zero. Both correctly withheld
unknown facts on all 35 unanswerable questions.

| Evidence group | V5 fully correct | V6 fully correct |
| --- | ---: | ---: |
| Single document | 73/87 | 71/87 |
| Multiple documents | 23/33 | 21/33 |
| Direct sandbox tool | 15/15 | 15/15 |
| Documents and sandbox tool | 12/15 | 11/15 |
| Dependent tools | 13/15 | 14/15 |
| Insufficient evidence | 33/35 | 34/35 |

| Decision | V5 | V6 |
| --- | ---: | ---: |
| Initial Simple | 118 | 118 |
| Initial Enhanced | 55 | 24 |
| Initial Agentic | 27 | 58 |
| Agentic fallbacks | 73 | 48 |
| Final Agentic | 100 | 106 |

Both prompts scored 95/120 on development questions. V5 scored 74/80 and
v6 scored 71/80 on the previously reserved split. They answered the same
158 questions completely. V5 alone answered 11 completely, and v6 alone
answered eight. On 15 of those 19 discordant outcomes, the initial route
was identical, so the comparison also reflects downstream answer
variation.

V6 sent all 15 direct sandbox questions to Agentic, while v5 chose Enhanced
for ten and Simple for five. Both achieved 15/15. P118 lost required
approval details under v6's Simple answer. V6 recovered the dependent
plan-and-statistics answer on N074. Both Routers scored N070 zero because
they used snapshot reference time instead of recorded completion for the
maintenance prerequisite.

V5 has the highest observed full-correctness score among the live
200-question Router runs. V6 has lower API cost and median latency in this
paired run. Router v5 remains the runtime default. The earlier standalone
Agentic baseline used a different code snapshot and nine recovery attempts.
The next proposed experiment holds the initial routing decision fixed and
changes only Enhanced's reranker to 0.6B.

The full `judgments.json`, `summary.json`, and
`paired_comparison.json` are saved in
`outputs/evaluation/evaluation-20261216T181219530830Z/`.

## 200-question reranker and Router benchmarks — 2026-12-16

Two launchers use the existing 200-question manifest. The
[standalone Enhanced run](COMMANDS.md#run-enhanced-with-the-06b-reranker-on-the-200-question-set)
uses `Qwen/Qwen3-Reranker-0.6B` and keeps the 0.95 document gate. The
[paired Router run](COMMANDS.md#compare-router-v5-and-v6-on-the-200-question-set)
uses `Qwen/Qwen3-Reranker-4B`, the same evidence checklist, and one possible
direct Agentic fallback for each prompt version. Both benchmarks record
the reranker profile and replay the saved timings and API usage separately
from the answer judgments. The owner will run the paid batches before
scoring and comparing them with the saved baselines.

The 476 unit tests and 103 PostgreSQL integration tests passed. A local
smoke test used both cached reranker models, the real database, temporary
trace tables, and a simulated hosted model. It verified the 0.6B model
identity and both Router prompts' direct Agentic fallback.

The standalone 0.6B run completed all 200 attempts with zero workflow
errors. All attempts matched PostgreSQL and the offline runtime replay.
It used 397 API requests at an estimated $0.165585 and had a median of
19.74 s and p95 of 30.74 s. The saved 4B Enhanced run used 391 requests
at an estimated $0.1511269, with a 54.87 s median and 70.36 s p95.
These timings came from separate runs. The 0.6B run overlapped with the
v5/v6 batch and shared local inference resources.

### Enhanced answer quality with 0.6B and 4B

One editorial review scored the 200 new 0.6B answers against the frozen
requirements. The comparison uses the saved 4B grades. Question IDs and
texts, prompt hashes, library versions, and recorded Enhanced settings
matched across the runs, with the reranker as the recorded settings
difference. The runs used separate code snapshots and execution times.

| Question group | 0.6B fully correct | 4B fully correct |
| --- | ---: | ---: |
| All questions | 165/200 (82.5%) | 168/200 (84.0%) |
| Single document | 76/87 | 77/87 |
| Multiple documents | 19/33 | 28/33 |
| Direct sandbox tool | 13/15 | 13/15 |
| Documents and sandbox tool | 12/15 | 13/15 |
| Dependent tools | 10/15 | 6/15 |
| Insufficient evidence | 35/35 | 31/35 |

Both runs scored 155 of the same questions as fully correct. Ten questions
were correct only with 0.6B and thirteen only with 4B. The original 120
questions scored 99/120 and 103/120, and the previously reserved 80 scored
66/80 and 65/80, respectively. Abstention F1 was 0.897 for 0.6B and 0.875
for 4B. Both withheld the missing fact on all 35 insufficient-evidence
questions. The 4B run omitted required details or made an unsupported
claim on four of those abstentions.

On P05, the 4B top five contained the multicolumn-index section and the
answer explained skip scan. The 0.6B top five omitted that section. On
N015, 0.6B retrieved the recorded plan and called the table-statistics
tool for `atlas_app.device_events`. The 4B attempt returned the plan cost
and omitted the table's recorded bytes. Different evidence and tool calls
can affect the final result.

The saved `judgments.json`, `summary.json`, and `paired_comparison.json`
are in `outputs/evaluation/evaluation-20261216T181139551714Z/`. Offline replay
recreated both runs' summaries from their saved judgments.

## Public README diagrams — 2026-12-16

The [README](../README.md) explains workflow selection and the single Agentic
fallback, describes PostgreSQL tracing, and includes six examples from the
200-question benchmark. Its static workflow diagram shows all three paths.
The ER diagram covers all 15 public tables, including Alembic metadata, and
the six foreign keys verified against local PostgreSQL.

## Agentic foreign-key follow-up fix — 2026-12-16

Agentic now accepts schema-qualified foreign-key targets from a successful
schema inspection as evidence for subsequent table tools. Only the target
in a foreign-key constraint is added. A regression test accepts
`atlas_app.customers` and rejects an unrelated table mentioned in a check
constraint. An offline replay validates the previously rejected call in
all three saved RTF10 attempts.

In the live RTF10 recheck, both Routers and standalone Agentic followed the
query plan to `atlas_app.orders`, inspected its schema, and obtained
`customers_external_code_key` from the `atlas_app.customers` index tool.
Tool argument rejections fell from two to zero per attempt. Both routed
answers explicitly stated the foreign-key link and named the index.
Standalone Agentic named the table and index but left the link implicit,
so it received zero under the complete-answer rubric. All three gave a
complete answer on the RTF04 control.

All six attempts matched PostgreSQL. All 475 unit tests and 103 PostgreSQL
integration tests passed. The targeted run and its separate judgments are
under `outputs/evaluation/evaluation-20261216T175512119617Z/`. The earlier
12-question comparison retains its original results.

## Simple-or-Agentic Router follow-up — 2026-12-16

The three policies from the 30-question pilot each ran on 12 new development
questions in the same frozen Atlas scope. The
[manifest](../data/evaluation/dev/router_two_route_followup_v1.json) gives
the source references and scoring requirements. The set includes two
document-only, four document-plus-tool, two dependent-tool, and four
insufficient-evidence questions. The reference facts were checked against
the corpus and PostgreSQL before the run. One editorial review scored the
answers with policy labels hidden during grading.

| Policy | Fully correct | Abstention F1 | API requests | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Router v5, three choices | 10/12 | 0.889 | 56 | $0.010584 | 35.41 s | 94.53 s |
| Router candidate, two choices | 9/12 | 0.889 | 48 | $0.006875 | 15.53 s | 60.30 s |
| Standalone Agentic | 9/12 | 0.800 | 38 | $0.006372 | 14.29 s | 59.59 s |

The candidate sent ten questions directly to Agentic and two to Simple.
V5 started eight questions in Enhanced, three in Agentic, and one in Simple.
Five Enhanced attempts fell back to Agentic. The candidate's API estimate
was 35.0% below v5 and 7.9% above standalone Agentic. Both Routers scored
4/4 on document-plus-tool questions. Standalone Agentic scored 3/4.
All policies withheld the unknown fact in all four insufficient-evidence
cases. Some answers omitted a required explanation and scored zero for
full correctness. With 12 questions, nearest-rank p95 is the maximum.

On RTF10 all three policies selected Agentic and resolved the foreign-key
target from the schema tool. The model proposed
`list_table_indexes(table_name="atlas_app.customers")` in each run. The
validator rejected it because argument grounding used only document search
results and tables from query plans. It did not include referenced tables
from schema results. An offline replay reproduced the rejection and
accepted the same argument when supplied with the recorded schema evidence.
This was a shared Agentic limitation.

All 36 attempts matched their PostgreSQL traces. No attempt ended in a
workflow error. The saved answers, judgments, and summaries are under
`outputs/evaluation/evaluation-20261216T141756760750Z/`. The follow-up used
the [comparison command](COMMANDS.md#compare-the-two-route-router-with-the-current-router-and-agentic).
Router v5 remains the default. See the
[targeted foreign-key fix and recheck](#agentic-foreign-key-follow-up-fix--2026-12-16).

## Simple-or-Agentic Router pilot — 2026-12-16

The matched development pilot ran the same 30 previously used questions
through Router v5, a Simple-or-Agentic Router candidate, and standalone
Agentic. Both Routers kept the same evidence checklist and allowed one
direct Agentic fallback. Each attempt used the same model and source
configuration. The order rotated by question and attempts ran serially
after shared model setup. One editorial review applied the saved rubric.

| Policy | Fully correct | Abstention F1 | API requests | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Router v5, three choices | 26/30 | 0.923 | 113 | $0.023404 | 26.53 s | 104.84 s |
| Router candidate, two choices | 26/30 | 0.833 | 103 | $0.015912 | 3.47 s | 80.20 s |
| Standalone Agentic | 26/30 | 0.923 | 74 | $0.016811 | 38.22 s | 76.86 s |

V5 initially selected Simple 20 times, Enhanced seven times, and Agentic
three times. It used 15 fallbacks and ended on Agentic for 18 questions.
The candidate selected Simple 19 times and Agentic 11 times. It used eight
fallbacks and ended on Agentic for 19 questions. Eleven answers stayed on
Simple. The candidate's recorded-price API estimate fell 32.0% from v5
and 5.3% from standalone Agentic. At uncached rates, the candidate was
22.5% below v5 and 14.2% above standalone Agentic.

Against v5, the candidate gained P102, P37, and ATLAS-LOOKUP, and lost
P84, P129, and ATLAS-BACKUP-TARGET. On ATLAS-LOOKUP it called table
statistics after the query plan and returned the whole-table estimate.
On the backup question, v5 used the correct backup job ID through
Enhanced. The candidate used the archive label and missed the completion
record. P129 ended with an invalid Agentic answer, the only terminal
workflow error. The candidate correctly abstained on five of six
unanswerable cases. V5 and standalone Agentic abstained on all six.

All 90 attempts matched PostgreSQL. Saved input and prompt hashes and
offline replay also matched. All 474 unit tests and 103 PostgreSQL
integration tests passed. The run contains uncommitted experiment code.
The comparison, judgments, and summary are under
`outputs/evaluation/evaluation-20261216T111420256915Z/`.
Router v5 remains the default. The next comparison should use previously
unused questions, especially document-plus-tool and insufficient-evidence
cases. See the [pilot command](COMMANDS.md#compare-the-two-route-router-with-the-current-router-and-agentic).

## Direct Agentic fallback — 2026-12-16

Simple and Enhanced now go directly to Agentic if their evidence is
insufficient. Router v5 still has all three initial choices. Each question
allows at most one fallback. The earlier Simple-to-Enhanced path is available
through the historical comparison commands. The last 200-question result
used that earlier path. All 473 unit tests and 103 local PostgreSQL
integration tests passed.

### Live fallback destination comparison

The paired diagnostic ran seven previously evaluated questions through the
same Router v5 prompt and evidence checklist. It changed only the configured
destination for a document gap in Simple. The sample contains six development
questions and one previously evaluated reserved case.

| Simple document fallback | Fully correct | API requests | Estimated API cost | Median | Total question time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Enhanced | 5/7 | 26 | $0.00651140 | 39.86 s | 246.50 s |
| Agentic | 6/7 | 31 | $0.00780358 | 38.39 s | 317.55 s |

On the four pairs that started in Simple and reported a document gap in
both runs, Agentic scored 4/4 and Enhanced scored 2/4. Both answered P121
and RB03 completely. Agentic included the equality operator in P21 and
identified the logical repository label while abstaining on the missing URI
in P125. Agentic made four document searches for P125 and took 115.45 s.
Enhanced stopped at 32.05 s with a generic abstention.

Agentic omitted the trailing-page and lock exception on P57. The first
attempt classified P57's gap as `document` under Enhanced fallback and
`unknown` under direct fallback. On N047, the initial workflow also differed,
although both final answers were correct. These cases limit attribution of
the aggregate timing and answer differences to the destination alone.
Both variants correctly withheld the URI in P125. Full correctness also
requires the repository-label distinction. Answer grades use final content
even when a trace's quote check reports insufficient evidence.

All 14 attempts matched PostgreSQL. The input hashes and offline replay
matched. The diagnostic uses
`outputs/evaluation/router-direct-fallback-diagnostic-v1.json`.
The scored results and matched subset are under
`outputs/evaluation/evaluation-20261216T105311643346Z/`.
[Comparison command](COMMANDS.md#compare-enhanced-and-agentic-as-the-simple-document-fallback).

## Router-only 200-question result — 2026-12-16

The checklist Router completed all 200 questions with zero terminal workflow
errors. All results matched their PostgreSQL traces. Question IDs and texts,
document dataset hash, shared prompt hashes, dependency versions and pricing
rates matched the saved comparison. The runs used different code snapshots.
The standalone Agentic baseline contains nine recovered attempts. One
editorial review scored the new answers against the existing requirements.

| Policy | Full correctness | Abstention F1 | API requests | Estimated API cost | Median | p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 122/200 | 0.619 | 200 | $0.05851 | 0.81 s | 1.43 s |
| Enhanced | 168/200 | 0.875 | 391 | $0.15113 | 54.87 s | 70.36 s |
| Agentic | 176/200 | 0.932 | 508 | $0.12248 | 37.18 s | 80.81 s |
| Router v5 | 166/200 | 0.864 | 520 | $0.10247 | 2.13 s | 39.61 s |
| Router v5 with checklist | 167/200 | 0.897 | 694 | $0.16014 recorded usage | 33.46 s | 126.57 s |

The checklist run had one Enhanced tool-selection request error (`N064`)
with no token usage. The workflow answered from document sources, and the
cost estimate covers the 693 requests with reported usage. The estimated
cost for that reported usage alone was 56.3% above the previous Router and
30.8% above standalone Agentic.

The new Router improved 13 paired answers and lost 12. It scored 99/120
versus 103/120 on development, and 68/80 versus 63/80 on the previously
reserved split. Agentic scored 74/80 on that split. Direct tool questions
improved from 11/15 to 14/15. Both Router runs abstained on all 35
unanswerable questions. The checklist reduced abstentions on answerable
questions from 11 to 8. Rubric completeness and semantic abstention are
scored separately.

The Router executed 72 fallbacks (36%). These were 29 Simple to Enhanced,
10 Simple to Agentic, and 33 Enhanced to Agentic. Thirty occurred on
unanswerable questions. The initial workflow changed on 14 paired questions
despite using the same Router prompt. Agentic finished 68 questions,
compared with 26 in the previous Router run. For `N068`, Enhanced returned
one table's statistics. The checklist flagged the missing second result and
Agentic retrieved both. `N004` still reached the wrong verdict even though
the answer calculated the 15-minute RTO miss.

The run and the scored comparison are in
`outputs/evaluation/evaluation-20261215T213141974469Z/` as `comparison.json`,
`judgments.json`, `summary.json`, and `paired_comparison.json`. The baseline is
`outputs/evaluation/evaluation-20261213T204224941202Z-agentic-recovered/`.
The offline runtime and quality replays matched the saved summaries.
[Failure analysis and two-route replay](ROUTER_EVALUATION.md#why-the-checklist-router-trailed-standalone-agentic)
record where routing, evidence checks and final answers lost points.

## Router-only 200-question launcher — 2026-12-16

The [Router-only command](COMMANDS.md#run-only-the-router-on-the-200-question-set)
uses the same 200 question IDs and texts as the saved workflow baseline.
The runner checkpoints one routed record per question and reports metrics for
the 120 development and 80 held-out cases separately. An offline dry run
verified all 200 routed calls using stubs before the hosted batch.

## Router checklist default — 2026-12-16

The owner selected `answer_evidence_v2` for normal routed runs. Router v5
still makes the initial choice. Simple and Enhanced return the checklist
with their answer, and insufficient evidence can trigger one fallback.
Standalone workflows retain their existing behavior. Historical Router
comparisons explicitly select their original evidence policies; the normal
evaluation runner records the checklist prompt hash. All 472 unit tests and
103 PostgreSQL integration tests passed.

## Evidence checklist follow-up — 2026-12-16

Compared both evidence formats on ten additional development cases. The sample
included the five unused document-boundary questions (`RB01`, `RB04`,
`RB06`, `RB07`, `RB08`), three tool-related questions
(`ATLAS-BACKUP-TARGET`, `ATLAS-DEVICE-RANGE-STATS`, `R4-BACKUP-INTEGRITY`),
and two expected abstentions (`P123`, `P30`). Both policies used Router v5;
the runner alternated which policy went first. Grading used the existing
answer requirements.

| Evidence format | Rubric correct | Correct abstentions | Fallbacks | API requests | Median end to end | Estimated cost | Uncached estimate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Status only | 10/10 | 2/2 | 2 | 32 | 25.20 s | $0.006066690 | $0.005862400 |
| Checklist | 10/10 | 2/2 | 2 | 32 | 25.69 s | $0.005873830 | $0.006389500 |

Both policies chose the same initial and final workflow on every question.
The only fallbacks were `P123` (Simple to Enhanced) and `P30` (Enhanced to
Agentic). Both still abstained as expected. On `P30`, the checklist variant
confirmed that the `not_found` quote was present and retained an insufficient
status. Its final Agentic answer correctly declined to infer success, but
cited a lookup for `ATLAS-ARCHIVE-DAILY` rather than the requested
`ATLAS-BACKUP-DAILY` job. The preceding Enhanced attempt had queried the
correct job and found no record. The answer rubric scores the conclusion;
the trace exposes the entity mismatch.

This batch showed equal answer and routing outcomes. The earlier RB03
recovery remains a single diagnostic gain from the development cases.

The local input is `outputs/evaluation/router-checklist-followup-v1.json`.
See `outputs/evaluation/evaluation-20261215T210408569326Z/` for the 20 attempts,
editorial judgments and summary. The input and prompt hashes, PostgreSQL
trace readback, and offline replay were verified.

## Evidence checklist development check — 2026-12-15

Added the opt-in `answer_evidence_v2` format. The existing Simple or Enhanced
answer request lists the requested facts first and supplies a source label and
quote for each. Python checks each quote against the source sent to the model
and marks missing or unverified evidence in the trace. The model is still
responsible for listing every requested fact and judging whether its quote
supports the fact. The alternate format makes no separate validation request.

Compared both evidence formats with Router v5 on the same three development
questions. The previous format and the checklist both allow one fallback.

| Evidence format | Fully correct | Fallbacks | Hosted requests | Median end to end | Estimated API cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Status only | 2/3 | 0 | 6 | 2.56 s | $0.000351280 |
| Checklist | 3/3 | 1 | 8 | 3.00 s | $0.002406550 |

- **RB03:** The checklist found quotes for four of five entries in Simple and
  marked the exact hostname missing. Enhanced found the hostname in
  `LOCAL-INVENTORY` and cited it as `[S3]`. The correct answer named
  `atlas-replica-01`, and all five quotes passed. The attempt took 39.55 s
  and four hosted requests, including one Enhanced tool selection. An
  `explain_query` tool ran, but its result was not cited.
- **RB02 and RB05:** Both formats gave complete answers using Simple, with
  two hosted requests each.
- **Cost:** The status-only run used more cached input. At uncached rates,
  the same recorded tokens would cost $0.000914500 and $0.002073400.

All six attempts matched PostgreSQL traces. The local artifacts
`outputs/evaluation/evaluation-20261215T205502534013Z/` include the saved
comparison, editorial judgments and replayed summary. All 472 unit tests and
103 PostgreSQL integration tests passed at this checkpoint.
[Reproduction command](COMMANDS.md#compare-the-fallback-status-and-evidence-checklist).

## Evidence-triggered Router fallback — 2026-12-15

Added an opt-in development policy that uses the existing final answer request
in Simple and Enhanced to return structured evidence status. An empty source
list reports insufficient evidence without answer generation. The Router
runs Enhanced for a document gap in Simple and Agentic for other Simple gaps
or insufficient Enhanced evidence. It tries at most one fallback. The trace
keeps the initial route, final workflow and calls from both attempts.

469 unit tests and 102 local PostgreSQL integration tests passed with model
responses stubbed where needed. These checks cover a sufficient Simple answer,
a document-gap recovery, a second insufficient answer that stops, and an
Enhanced-to-Agentic fallback.

### Live Luna development check

Both policies used Router v5 and started with Simple on the three boundary
questions. Editorial review scores complete answers against all frozen
requirements. Timings and token-based cost estimates include every hosted request.

| Policy | Fully correct | Fallbacks | Hosted requests | Median end to end | Estimated API cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Router v5 | 2/3 | 0 | 6 | 2.69 s | $0.000969450 |
| Router v5 with fallback | 2/3 | 0 | 6 | 2.69 s | $0.001068450 |

- **RB03:** Both versions received the same five chunks, none of which named
  `atlas-replica-01`. Both answers omitted the required hostname. Luna returned
  `sufficient` in the fallback variant, so the Router stayed with Simple.
- **RB02 and RB05:** Both variants met the frozen answer requirements and
  finished with Simple.
- **Separate P21 diagnostic:** Selected because Simple had previously reported
  missing documentation. Luna returned `insufficient_evidence` with type
  `document`. The Router ran Enhanced once and the final answer cited the
  recovered Hash-index documentation. The strict rubric still scored both
  answers 0 because both omitted the explicit `=` operator. The baseline took
  2.51 s, two requests, and $0.000379325. The fallback took 35.95 s, four
  requests, and $0.001089800. Each made one initial Router request.

All eight attempts matched their PostgreSQL traces and both offline runtime
replays matched the saved reports. Each run directory contains
`comparison.json`, `judgments.json`, and `summary.json`.
The boundary run is `outputs/evaluation/evaluation-20261215T204305369100Z/`;
the P21 diagnostic is `outputs/evaluation/evaluation-20261215T204441756382Z/`.
This development check demonstrated a live
fallback and one missed trigger, with no gain in full-answer correctness.

## Simple and Enhanced routing boundary check — 2026-12-15

Tested the unchanged Router v5 and v6 prompts on [eight new development
questions](../data/evaluation/dev/router_document_boundary_v1.json). Four
questions draw on one document and four need facts from distinct documents.
Both prompts ran first equally often in each group, with the same models,
frozen sources, and downstream workflows. One editorial review graded the
saved answers against the manifest. All 16 attempts matched PostgreSQL
traces, and the offline summary replay matched the saved results.

| Prompt | Fully correct | Target routes | Median end to end | Hosted requests | Estimated API cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| v5 | 7/8 | 4/8 | 2.20 s | 18 | $0.002670650 |
| v6 | 7/8 | 5/8 | 1.79 s | 17 | $0.002442965 |

Both prompts sent three of the four cross-document cases to Simple. Its
single retrieval request returned chunks from both required documents in
`RB02` and `RB05`, and both prompts answered these cases completely. On
`RB07`, v6 sent an end-time boundary and ordering question to Simple and
matched v5's correct Enhanced answer in 1.84 s versus 31.29 s. Treat the
manifest's route labels as development expectations about evidence paths.

Both prompts lost full credit on `RB03`. Simple found the reporting role and
transaction settings but did not retrieve the inventory chunk that names
the required server. A separate Enhanced run with the same question and
frozen configuration retrieved that inventory chunk and gave the complete
answer, including `atlas-replica-01`, in 34.43 s. The follow-up kept the
tool-enabled configuration, and the cited answer used the maintenance,
access, and inventory document chunks.

The paired run is in `outputs/evaluation/evaluation-20261214T220008846523Z/`.
The separate Enhanced result is in
`outputs/answers/enhanced-tools-20261214T220211087100Z.json`.
Router v5 remains the default. A next development test can measure whether
checking evidence coverage after retrieval catches missing named facts such
as `RB03` while retaining the faster Simple answers on `RB02` and `RB05`.

## Router v5 and v6 development comparison — 2026-12-15

[Router v6](../src/rag_workflow_lab/prompts/router_v6.md) keeps all three
routes. It uses Agentic for sandbox-only questions and for tool calls that
depend on earlier results or repeat a tool with different inputs. Enhanced
covers distinct document evidence and one-pass document-plus-tool questions.
Simple covers questions one document search can support. Router v5 remains
the runtime default.

Both prompts ran on the same [eight development questions](../data/evaluation/dev/router_v5_v6_dev_v1.json)
with unchanged downstream workflows and alternating order. One editorial
review required every frozen answer requirement for full credit. Both direct
sandbox cases target Agentic under the proposed policy. Route agreement
measures those development labels separately from answer correctness.

| Prompt | Fully correct | Target routes | Median decision | Median end to end | Hosted requests | Estimated API cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v5 | 7/8 | 5/8 | 0.64 s | 12.28 s | 24 | $0.004160785 |
| v6 | 7/8 | 7/8 | 0.62 s | 2.49 s | 23 | $0.003078155 |

- `R3-LOCAL-ENGINE` moved from Enhanced to Simple and retained full credit
  in 1.66 s instead of 36.79 s. `R4-BACKUP-INTEGRITY` moved from Enhanced
  to Agentic and retained full credit in 2.14 s instead of 24.37 s.
- `IX01` moved from Simple to Agentic. Both answers had the correct values.
  V6 obtained those values directly from the requested sandbox record.
- V6 routed `P37` to Simple. Its answer omitted actual row counts from the
  explanation of `EXPLAIN ANALYZE` and lost full credit. V5 lost full credit
  on `ATLAS-BACKUP-TARGET` because it gave both times and the correct verdict
  without stating the required 12-minute difference.

V6 reduced the recorded API estimate by 26.0% on this development set. Equal
total correctness covers different errors. Next, compare the two prompts on
fresh development questions around the Simple/Enhanced document boundary
and retain v5 as the reference before considering a default change.

Artifacts are in `outputs/evaluation/evaluation-20261214T215230328438Z/`
(`comparison.json`, `judgments.json`, and `summary.json`). All 467 unit tests
passed. All 16 attempts matched their PostgreSQL traces. Input and prompt
hashes and offline replay were verified.
[Reproduction command](COMMANDS.md#compare-router-v5-and-v6).

## Router literature review — 2026-12-14

The [RAG routing and tool use review](RAG_ROUTER_LITERATURE_REVIEW.md) compares
the ten adaptive RAG papers in the repository with additional primary papers.
It records fixed-policy baselines, measured answer quality and resource use,
and tool access. RouteDRAG shows measurable benefits against uniform Agent
execution. WorkSurface-Bench shows where unrestricted ReAct wins. Use the
[Router evaluation](ROUTER_EVALUATION.md) alongside the review when reporting
route share, total cost including routing, and held-out answer correctness.

The [router diagnosis](ROUTER_EVALUATION.md#enhanced-and-agentic-by-evidence-group)
now includes a paired evidence-group comparison and an offline substitution
of Agentic for Enhanced choices. Treat that substitution as a development
diagnostic and compare a two-route proposal with Always Agentic separately.
The saved Agentic document-search span totals have timing inconsistencies
and require reconciliation before component-level reporting.
The [fallback diagnostic](ROUTER_EVALUATION.md#signals-for-a-second-routing-decision)
shows that all seven incorrect held-out Simple routes completed successfully
at runtime. A proposed fallback would need an explicit evidence signal.

## Scored 200-question working evaluation — 2026-12-14

All 800 responses in the
`outputs/evaluation/evaluation-20261213T204224941202Z-agentic-recovered/`
working copy have binary correctness and semantic abstention judgments.
The nine recovery judgments were retained. A single editorial pass graded the
other 791 responses against the manifest. A full offline runner replay reproduced
`summary.json`. An independent review has yet to be performed.

| Workflow | Full correctness | Abstention F1 | Median latency | p95 latency | Estimated API cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 122/200 (61%) | 0.619 | 0.81 s | 1.43 s | $0.05851 |
| Enhanced | 168/200 (84%) | 0.875 | 54.87 s | 70.36 s | $0.15113 |
| Agentic | 176/200 (88%) | 0.932 | 37.18 s | 80.81 s | $0.12248 |
| Router v5 | 166/200 (83%) | 0.864 | 2.13 s | 39.61 s | $0.10247 |

The mean latencies were 0.92 s for Simple, 54.31 s for Enhanced, 37.46 s
for Agentic, and 13.58 s for Router v5. The Router reduced mean latency by
75.0% and estimated cost by 32.2% relative to Enhanced, with two fewer fully
correct answers. Relative to Agentic, it reduced mean latency by 63.7% and
estimated cost by 16.3%, with ten fewer fully correct answers. On the held-out
split, the Router mean was 23.18 s and the Agentic mean was 22.33 s.

On the 80 held-out questions, full correctness was 25/80 for Simple, 65/80 for
Enhanced, 74/80 for Agentic and 63/80 for the Router. The held-out medians for
Agentic and the Router were 22.79 s and 30.96 s respectively. The working report
includes the original attempts and nine Agentic replacements. Cost totals cover
the retained attempts, and the original matched run is preserved for comparison.

The dataset has 87 single-document cases (43.5% of all questions), including
10 of the 80 held-out cases. This evidence group provides a Simple-route proxy.
The Router actually chose Simple on 117 of 200 cases. The combined manifest
has evidence group labels and has yet to receive per-question routing targets.

An offline balanced diagnostic reused 30 held-out answers per workflow. It
selected the first ten question IDs in each of three groups: single-document
lookups, direct sandbox lookups, and dependent tool cases whose first recorded
evidence uses a schema or plan tool. These groups stand in for the Simple,
Enhanced and Agentic routes respectively. The insufficient-evidence cases
remain in the full evaluation.

| Workflow | Fully correct | Mean latency | Estimated API cost |
| --- | ---: | ---: | ---: |
| Simple | 11/30 | 0.84 s | $0.00856 |
| Enhanced | 22/30 | 62.67 s | $0.02009 |
| Agentic | 27/30 | 16.45 s | $0.01419 |
| Router v5 | 22/30 | 10.80 s | $0.01371 |

Router v5 selected Simple for all ten single-document cases and Agentic for
all ten selected dependent cases. It sent five of the ten direct sandbox cases
to Enhanced and five to Simple. The diagnostic uses existing attempts and
provides a balanced view of these three evidence groups.

The [router error analysis](ROUTER_EVALUATION.md) identifies 16 incorrect
routed answers where the chosen standalone workflow also failed and another
standalone workflow succeeded. Twelve were sent to Simple and four to Enhanced.
The note records route shares and net cost after router overhead overall and
by split. It also separates route-choice opportunities from downstream errors.

## Working evaluation with Agentic replacements — 2026-12-14

The working copy at
`outputs/evaluation/evaluation-20261213T204224941202Z-agentic-recovered/`
contains all 800 attempt records. Its `comparison.json` uses the new answers,
traces, and runtime data for nine Agentic cases that previously failed. It
preserves the other 791 attempts and records both original and replacement
trace IDs for each substitution. The original comparison and recovery report
remain intact.

The initial working `judgments.json` included the nine completed reviews.
Final grading and replay are recorded above. The runtime summary describes the
retained attempts across the two runs, with provenance in the comparison file.

## Live Agentic recovery recheck — 2026-12-14

The updated Agentic run `agentic-recovery-20261214T111911432735Z`
completed all nine previously failed cases. All nine terminal outcomes match
PostgreSQL traces. Manual review against the combined manifest scored eight as
fully correct. P114 identified the schema owner's approval and rejected
overwrite authority but omitted the backup operator's archive responsibilities.
P05 and P102 met all requirements after failing in both earlier runs.

P116 again proposed six tool calls in its first turn. Five had invalid or
unsupported arguments. The workflow ran the valid document search, returned
feedback for the rejected calls, and reached a correct answer. No turn proposed
more than three valid calls, and no API connection failure or timeout occurred.
The exact cap on valid calls and API retry remain covered by regression tests.

The local run directory under `outputs/evaluation/` contains `report.json`
and `review.json`. The diagnostic made 25 API requests and used 71,462 tokens,
with an estimated API cost of $0.00675. These nine selected cases are a
diagnostic. The original matched 200-question comparison remains separate.

## Agentic tool limit recovery and API retry — 2026-12-14

Agentic executes the first three valid tool calls in model order. It returns a
limit error under each excess call ID and includes the successful results in
the next controller turn. Argument validation continues to reject invalid calls
individually.

The four evaluation workflows share one retry for OpenAI connection errors and
timeouts. Each request gets its own LLM span and counts in runtime replay.
Agentic counts retries within its five-request budget and reserves the final
request for answer generation. Router decision latency includes any retry.

Offline replay of the recorded initial P05 and P102 model outputs reached a
follow-up turn in both cases with tool and follow-up model stubs. Separate tests
covered a turn with more than three valid calls, retry accounting, and the
PostgreSQL spans on success and repeated failure. All 467 unit tests and 99
PostgreSQL integration tests passed. The live recheck is recorded above.

## Agentic retry of nine failed attempts — 2026-12-14

The retry used the original question texts, model and prompt versions,
sandbox and retrieval scope, five-request model budget, three-call limit per
turn, and API timeout and retry settings. Seven attempts produced answers.
All five prior API connection or timeout failures and two earlier tool-limit
failures (`P116`, `N062`) completed on retry.

`P05` and `P102` again exceeded the three-call limit in the first turn.
The model proposed five and four calls respectively. The controller raised
`ValueError` before executing any proposed tool. No API connection or timeout
failures were observed in the nine retries. The 21 API requests used 46,295
tokens at an estimated $0.00458 using the original run's saved rates.

The local retry report is
`outputs/evaluation/agentic-retry-20261214T110252021444Z/report.json`.
Its nine terminal outcomes match PostgreSQL. The original 800 attempts and
judgments remain the matched comparison. The retry diagnoses runtime failures
and its answers await correctness review.

## 200-question workflow run captured — 2026-12-14

The matched run `evaluation-20261213T204224941202Z` recorded all 800
attempts against the [combined manifest](../data/evaluation/workflow_comparison_200_v1.json).
All 800 trace IDs, terminal statuses, and saved answers matched PostgreSQL.
Offline replay reproduced the runtime report. The 200 questions include
120 development and 80 held-out cases. The run recorded a dirty Git worktree.

| Workflow | Attempts with errors | Median latency | p95 latency | Estimated API cost |
| --- | ---: | ---: | ---: | ---: |
| Simple | 0/200 | 0.81 s | 1.43 s | $0.05851 |
| Enhanced | 0/200 | 54.87 s | 70.36 s | $0.15113 |
| Agentic | 9/200 | 36.46 s | 75.84 s | Unknown |
| Router v5 | 0/200 | 2.13 s | 39.61 s | $0.10247 |

Agentic lost five attempts to API connection errors or timeouts, which lack
token usage. Four other attempts (`P05`, `P102`, `P116`, `N062`) stopped
because the initial model turn proposed four to six tool calls and exceeded
the limit of three. The estimate for Agentic's recorded usage is $0.11667.
Router v5 selected Simple 117 times, Enhanced 57 times, and Agentic 26 times.
On the 80 held-out questions it selected these workflows 21, 39, and 20
times respectively, with a median end-to-end latency of 30.96 seconds.

Local results are in `outputs/evaluation/evaluation-20261213T204224941202Z/`.
`judgments.json` contains 800 ungraded entries. Next grade the saved answers
against the manifest and replay correctness and abstention metrics overall
and by split.

## Combined 200-question manifest prepared — 2026-12-13

The [combined manifest](../data/evaluation/workflow_comparison_200_v1.json)
keeps the original texts, IDs and reference requirements for all 120
development and 80 held-out cases, with scoped clarifications in the
development abstention references. Overall there are 165 answerable cases
and 35 with insufficient evidence. P29 now distinguishes the recorded
estimate from an exact row count, and P127 distinguishes the recorded plan
from the requested parameters. The 20 development abstention labels are
unchanged after the sandbox review.

Read-only PostgreSQL checks confirmed the pinned index, 264 document
references, 91 tool references, and 30 expected absent tool fields. The
evaluation runner preserves split labels and replays the aggregate and
split reports from the same attempts. The [200-question launcher](COMMANDS.md#run-the-200-question-workflow-comparison)
is ready and was checked without hosted requests. The 800-attempt hosted run
is recorded above. All 465 unit tests and 98 PostgreSQL integration tests
passed during manifest preparation.

## All 80 new workflow questions prepared — 2026-12-13

The [final batch](../data/evaluation/heldout/workflow_expansion_batch_04.json)
adds `N061`–`N080` with English reference answers, grading requirements,
and evidence. Read-only PostgreSQL verification confirmed 16 indexed
document references, 19 frozen tool references, and seven absent fields
in this batch. The four batches meet the planned allocation and share
the same frozen source scope.

The 80 new cases and the 120 existing v1.8 cases contain 200 distinct
question texts and IDs with reference answers. The combined audit and run
manifest are recorded above.

## Third 20 new workflow questions prepared — 2026-12-13

The [third batch](../data/evaluation/heldout/workflow_expansion_batch_03.json)
adds `N041`–`N060` with English answers, grading requirements, and source
references. It includes a case with two independent statistics lookups and
cases in which a recorded plan determines subsequent tool arguments.
Read-only PostgreSQL verification confirmed 17 indexed document references,
22 frozen tool references, and six absent fields for this batch. All three
batches load through the evaluation runner's question reader and share the
same frozen document and tool scope.

This brought the set to 60 prepared additions. The final batch is recorded
above.

## Second 20 new workflow questions prepared — 2026-12-13

Rechecked [`N001`–`N020`](../data/evaluation/heldout/workflow_expansion_batch_01.json)
against the indexed documents and frozen Atlas files and tool outputs.
The [second batch](../data/evaluation/heldout/workflow_expansion_batch_02.json)
adds `N021`–`N040` with English answers, grading requirements, and evidence
in the same source scope. Read-only PostgreSQL verification confirmed 16
document references, 19 tool references, and eight absent fields in the
second batch. Both batches loaded through the evaluation runner's question
reader and passed normalized question duplicate checks.

This brought the set to 40 prepared additions. The third batch is recorded
above.

## First 20 new workflow questions prepared — 2026-12-12

The [first 20 of the planned 80 additions](../data/evaluation/heldout/workflow_expansion_batch_01.json)
have English reference answers and scoring requirements. The existing v1.8
questions remain the 120-question development set. The new batch covers
all six evidence categories, including four dependent-tool cases and four
insufficient-evidence cases. A read-only PostgreSQL check found all 13
document references in the pinned index and verified 19 tool references
and nine absent fields against the frozen records.

The questions are ready for evaluation once the protocol is fixed. The next
batch is recorded above.

## Router v5 development default — 2026-12-12

The owner selected [`router_v5`](../src/rag_workflow_lab/prompts/router_v5.md)
after the matched development comparison below. The normal Router entry point
loads v5 and records the version in the workflow trace. The archived prompt
comparisons remain reproducible through their version-specific runner options.

The owner confirmed that the existing
[120 development questions](../data/evaluation/dev/expanded_questions_v1_8.json)
belong in the broader workflow evaluation. All 120 have retrieval results,
and 23 appeared in the completed 30-question workflow pilot. Next audit their
answerability and reference requirements against the frozen document and tool
state, then prepare the same 120 cases for all four policies with Router v5.
The owner proposed extending the final workflow comparison to 200 questions.
The [draft allocation](EVALUATION_PLAN.md#proposed-200-question-final-comparison)
adds 80 new cases and calls for combined and separate results by question split.

## Router v3 and v5 Enhanced-rule comparison — 2026-12-12

[Router v5](../src/rag_workflow_lab/prompts/router_v5.md) narrows v3's
Enhanced rule for document-only questions. One direct lookup can justify
Simple even when the question combines local policy and PostgreSQL behavior.
The examples and other routing rules are identical. Both versions ran on the
same [six development questions](../data/evaluation/dev/router_v3_v5_dev_v1.json).
One reviewer scored the answers, and all 12 attempts matched PostgreSQL traces.

| Prompt | Complete answers | Target routes | Median decision | Median end to end | Est. API cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| v3 | 6/6 | 4/6 | 0.61 s | 37.06 s | $0.00327 |
| v5 | 6/6 | 5/6 | 0.59 s | 18.12 s | $0.00270 |

The only route change was the routine VACUUM policy question. V5 chose Simple
and answered in 1.43 s; v3 chose Enhanced and answered in 46.17 s. Both
correctly named the command and the explicit transaction restriction. Both
selected Enhanced for the initial-inspection question that Simple answered in
an earlier run. Both also completed the direct recorded lookup and the two
dependent tool cases. Wall-clock measures also varied among cases with the
same route.

Comparison artifacts are in
`outputs/evaluation/evaluation-20261212T203037314432Z/`. The
[paired command](COMMANDS.md#compare-the-narrower-enhanced-rule-with-router-v3)
runs the same questions. All 464 unit and 98 PostgreSQL integration tests
passed.

## Router v2, v3, and v4 live comparison — 2026-12-12

Ran all three versions on the same [six development questions](../data/evaluation/dev/router_v2_v3_v4_dev_v1.json),
with three previously used questions and three new ones. The runner rotated
the order, and all 18 answer and decision traces were verified in PostgreSQL.
One reviewer applied the saved answer requirements.

| Prompt | Complete answers | New cases | Target route matches | Median decision | Median end to end | Est. API cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v2 | 4/6 | 3/3 | 5/6 | 0.48 s | 12.84 s | $0.00207 |
| v3 | 5/6 | 3/3 | 6/6 | 0.52 s | 2.72 s | $0.00186 |
| v4 | 4/6 | 2/3 | 4/6 | 0.61 s | 1.37 s | $0.00160 |

V4 chose Simple for the Device Range estimates and for the new dated backup
integrity question. Both answers withheld the requested recorded values. It
used Agentic successfully on the new plan-to-index lookup. V3 answered both
dependent cases using Agentic. On the late-backup case all three correctly
reported that the run missed its deadline and gave the two times. The strict
rubric also required the explicit 12-minute margin, which only v4 stated.
Accepting the timestamps and late conclusion alone gives v2, v3, and v4
scores of 5/6, 6/6, and 4/6.

V4's faster end-to-end median coincided with four Simple routes, including
the two missed lookup cases. The six-case diagnostic compares prompt versions
whose wording and use of examples differ. Artifacts are in
`outputs/evaluation/evaluation-20261212T201920556399Z/`. The
[comparison command](COMMANDS.md#compare-router-v2-v3-and-v4) can replay the
same question selection. Next review how the example-free rule handles
requests for recorded sandbox facts before selecting the study prompt.

## Example-free Router v4 — 2026-12-12

[Router v4](../src/rag_workflow_lab/prompts/router_v4.md) was the development
default during this check. Its ordered rules route dependent lookups to Agentic, direct tool
lookups or independent evidence gathering to Enhanced, and single document
lookups to Simple. The Router classifies the raw question in one request.
The integration test verifies that the shared trace records v4.

The [three-version development comparison](#router-v2-v3-and-v4-live-comparison--2026-12-12)
reports route and answer quality for the initial live check.

## Router v2 and v3 live comparison — 2026-12-12

Compared the [Router v3 candidate](../src/rag_workflow_lab/prompts/router_v3.md)
with v2 on [nine development cases](../data/evaluation/dev/router_v2_v3_dev_v1.json):
three prior misses and six new cases. Each version received the same raw
question, then executed its chosen workflow. First execution alternated per
question. One reviewer scored final answers, and all 18 attempts were
verified against their database traces.

| Prompt | Complete answers | Prior misses | New cases | Target route matches | Median decision | Median end to end | Est. API cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v2 | 6/9 | 1/3 | 5/6 | 6/9 | 0.59 s | 4.20 s | $0.00252 |
| v3 | 8/9 | 3/3 | 5/6 | 9/9 | 0.69 s | 21.77 s | $0.00503 |

V3 routed P37 to Enhanced and the device-range plan/statistics case to
Agentic. Both changes recovered a full answer. Agentic answered the latter
in 2.96 s, compared with 37.07 s for v2's incomplete Enhanced answer.
Both versions answered the original late-backup question correctly in this
run. On the new initial-inspection case, both gave a full answer, with
Simple at 1.34 s for v2 and Enhanced at 38.14 s for v3.

Both missed the new November 28 backup case. The Enhanced tool returned
01:42 UTC, and the retrieved chunk supplied the 02:00 UTC policy deadline.
That chunk had the highest reranker score, 0.941223. The 0.95 document gate
removed it from the final answer context. The required answer
was that the backup finished 18 minutes early.

The candidate remains available through the
[paired runner](COMMANDS.md#compare-router-v2-and-v3-on-the-development-cases).
V2 was the development default for that comparison. All artifacts are in
`outputs/evaluation/evaluation-20261212T200317843936Z/`. All 464 unit tests
and 98 PostgreSQL integration tests passed.

## 30-question workflow comparison complete — 2026-12-12

The owner ran the [30-question development manifest](../data/evaluation/dev/workflow_pilot30_v1.json)
through all four policies. All 120 checkpoints matched their PostgreSQL
traces, and one reviewer scored the saved answers against the versioned
[requirements](EVALUATION_PLAN.md#30-question-workflow-development-comparison).
All attempts completed. Costs are API estimates from recorded token usage.
Median and p95 exclude shared model setup.

| Policy | Complete | Abstention F1 | Median | p95 | API calls | Est. API cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 20/30 | 0.625 | 0.89 s | 2.23 s | 30 | $0.00862 |
| Enhanced | 26/30 | 0.857 | 53.86 s | 68.91 s | 58 | $0.02237 |
| Agentic | 29/30 | 1.000 | 53.94 s | 136.88 s | 79 | $0.01854 |
| Router v2 | 26/30 | 0.857 | 1.63 s | 49.01 s | 74 | $0.01205 |

On the original 20 questions, Simple moved from 16 to 17 complete answers,
Enhanced stayed at 18, Agentic moved from 16 to 19, and Router v2 moved from
17 to 18. Agentic completed and fully answered P47, P102, and P129, which
previously ended on argument rejections. Four Agentic calls were rejected in
the new batch and all their attempts completed. Agentic used more than three
model calls on six questions and reached five on P126. The paired comparison
measures the controller and call-budget changes together; latency and cache
activity varied between the two runs.

Agentic answered all three dependent-tool cases, versus two for Router v2,
one for Enhanced, and zero for Simple. Router selected Simple 20 times,
Enhanced six times, and Agentic four times. Its decision calls cost an
estimated $0.00118, included in its total. Router sent the late-backup question
to Simple and the device-range table-statistics question to Enhanced; both
answers omitted the required runtime value. P105 was incomplete across all
four policies because each omitted the independent observation identity and
limits of a current-deployment inference.

Raw checkpoints, the runtime summary, 120 judgments, the scored summary, and
the paired review are in `outputs/evaluation/evaluation-20261212T183957097517Z/`.

The failure review identified three questions with a complete answer in at
least one separately run fixed workflow. P37 needs both Atlas policy and
PostgreSQL behavior; the routed Simple answer received a runtime caveats
chunk and omitted actual row counts. Enhanced answered both parts.
`ATLAS-BACKUP-TARGET` asks about a dated run against a policy deadline;
Enhanced retrieved the policy and called the backup tool. For
`ATLAS-DEVICE-RANGE-STATS`, both Enhanced traces offered table statistics
and query plans as candidates, then selected the plan alone. Agentic used
the returned table identity to call table statistics. For P105, the routed
prompt contained the missing policy details, and all fixed workflows scored
zero under the current rubric.

The [Router prompt follow-up](#router-v2-and-v3-live-comparison--2026-12-12)
tests these route boundaries with six new cases. Review P105's question and
requirements together before changing the answer prompt or the held-out
protocol.

## Agentic five-request budget and live recheck — 2026-12-12

The development controller allows five model calls, including up to four
tool decision turns and a final answer request. The direct, batch, and routed
Agentic paths use this budget. The Router has its own preceding call.

Rechecked P47, P102, and P129 against the same generator, document index, Atlas
states, and reference requirements. Each run originally ended on an invalid
tool argument. In the recheck, all three initial calls were rejected again,
the controller returned error feedback, and the model switched to document
search. All three produced a response.

| Case | Previous score | New score | Model calls | Outcome |
| --- | ---: | ---: | ---: | --- |
| P47 | 0 | 1 | 4 | Explained the local unknown classification and the idle-standby behavior. |
| P102 | 0 | 0 | 3 | Identified the largest table and its 6.2 GB footprint, with the index and auxiliary-storage inclusion missing. |
| P129 | 0 | 1 | 4 | Withheld a reclaimable-space estimate and explained why the total footprint was insufficient. |

The recheck combines `agentic_controller_v4` error feedback with the larger
budget and does not isolate their effects. Each CLI run includes lazy local
model loading, while the 20-question pilot preloaded the models. The three
reports and reproducibility summary are in
`outputs/evaluation/agentic-five-call-recheck-2026-12-12.9b7eIAZH/`.
The traces show 11 model calls and an estimated API cost of USD 0.00262884
using the pilot's saved rates. All 459 unit and 98 PostgreSQL integration
tests passed. Next broaden the development evaluation with the new limit recorded.

## Agentic tool error feedback — 2026-12-11

`agentic_controller_v4` sends argument-validation rejections and tool execution
failures back as tool outputs under the original call IDs. Valid peer calls run
and successful results receive source labels. Error feedback can guide the
next decision within the existing three-request budget. Development traces
retain validation errors and execution failures even when the final answer
succeeds.

All 459 unit tests and 98 PostgreSQL integration tests passed. An offline
replay reused the recorded first decisions for P47, P102, and P129 with model
stubs. Rejected calls produced feedback, document evidence reached the answer
stage, and all three paths stayed within the budget. The completed 20-question
pilot used v3. The live v4 recheck is recorded above.

## Completed 20-question development batch — 2026-12-11

The [background command](COMMANDS.md#run-the-20-question-development-batch-in-the-background)
runs a fixed subset of the expanded v1.8 questions. The launcher pins 8
PostgreSQL, 5 Atlas, 3 combined, and 4 insufficient-evidence questions. All 80
attempts were recorded and verified against PostgreSQL traces and spans. A
single-reviewer pass applied the existing 0/1 reference requirements. An
abstention can be correctly detected while its explanation is incomplete.

| Policy | Complete answers | Abstention F1 | Median time | Est. API cost for 20 questions (USD) |
| --- | ---: | ---: | ---: | ---: |
| Simple | 16/20 | 1.000 | 1.02 s | 0.005928125 |
| Enhanced | 18/20 | 1.000 | 39.72 s | 0.01544225 |
| Agentic | 16/20 | 0.857 | 44.82 s | 0.0105304 |
| Router v2 | 17/20 | 1.000 | 2.05 s | 0.003153645 |

Each policy met all eight PostgreSQL references. Router v2 selected Simple
16 times and Enhanced four times. Agentic aborted before tool execution on
P102, P47, and P129. Replaying the saved first decisions against the argument
validator reproduced all three failures. The model proposed table names or a
replica identifier unsupported by the text available in that turn. The review
records three operational errors. The other policies withheld an answer on
all four insufficient-evidence questions. Agentic did so on three.

Median times exclude 13.36 s of shared model setup. Cost estimates use the saved
rates and observed cache activity from the fixed sequential run order. At
uncached rates, Simple costs USD 0.0048803 and Router v2 costs USD 0.0065575.
The pilot covers four insufficient-evidence questions and few opportunities
for dependent sandbox actions. The raw `comparison.json`, `judgments.json`,
`review.json`, and `summary.json` are in
`outputs/evaluation/evaluation-20261211T171029962861Z/`. The review contains
question-level reasons, group scores, and abstention labels. The Agentic
failure-handling follow-up is recorded above.

## Three-question live evaluation batch — 2026-12-11

Ran the same three development questions through Simple, Enhanced with
`tool_selection_v4`, Agentic, and Router v2 using the pinned expanded index
and frozen Atlas states. Each complete answer earned one point. The P19
reference expects the workflow to report that there is insufficient evidence
for a Boreal policy. All 12 attempts finished, and answers, tool outputs,
and token usage matched the PostgreSQL traces.

| Policy | Atlas lag | Atlas lookup | P19 | Total time | API calls | Tokens | Est. API cost (USD) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 0 | 0 | 1 | 3.74 s | 3 | 5,261 | 0.000704275 |
| Enhanced | 1 | 0 | 1 | 92.68 s | 5 | 13,708 | 0.00176765 |
| Agentic | 1 | 1 | 1 | 37.34 s | 7 | 7,932 | 0.000976825 |
| Router v2 | 1 | 1 | 1 | 45.21 s | 9 | 11,499 | 0.0009503 |

Enhanced and Agentic retrieved the 12-second replica observation. In the
lookup case, Enhanced's accepted inventory chunk identified `atlas_app.orders`,
and `get_table_statistics` was among the candidates. The selector chose only
`explain_query`, so the answer reported the 24-row scan-output estimate and
omitted the requested 80,000-row whole-table estimate. Agentic called the plan
tool and then the statistics tool. Router v2 chose Enhanced for lag, Agentic for
lookup, and Simple for P19. All four correctly withheld a Boreal limit.

Times exclude 14.21 s of shared local model setup. Costs use saved rates and
recorded cache activity. Router overhead accounts for 3 requests and 992 tokens
within its totals. Pricing all input tokens as uncached would put Router v2 at
USD 0.0012515 and Agentic at USD 0.0008796. These are single runs per case.

Artifacts are in `outputs/evaluation/evaluation-20261211T164218775268Z/`.
The pre-run references are in
`outputs/evaluation/matched-cases-2026-12-11.wg3mng88/questions.json`.
Next expand development evaluation with the Enhanced lookup miss recorded.

## Live Enhanced P01 with tool selection v4 — 2026-12-11

The Enhanced-only rerun used the same P01 question, dataset, document and tool
indexes, Atlas states, generator, retrieval limits, and 0.95 gate as the earlier
four-policy comparison. The gate retained five chunks (maximum score 0.98647).
Luna returned zero additional calls with the same three candidates available.
The answer cited the reference chunk as `[S1]` and met both requirements
(estimates versus measurements, and `EXPLAIN ANALYZE` executes the query).

The run used two API requests and 7,158 tokens, with estimated cost of
USD 0.00093435 at the same saved rates as the earlier batch. It took 36.61 s
excluding model loads, including 30.50 s in reranking. The previous Enhanced
attempt ended after a rejected tool argument. The live v4 run completed with
zero additional calls; the recovery path was verified offline below.

Report `outputs/answers/enhanced-tools-20261211T163459090547Z.json` and DB trace
`f182d36c-28ec-461c-8e44-4bf16f6aaf6e` were checked against each other.

## Enhanced evidence after tool failures — 2026-12-11

Enhanced keeps all chunks accepted by the document gate. The single
`tool_selection_v4` call may select up to three tools from the retrieved
candidates. Python keeps candidate and argument-contract checks and no longer
requires values to appear verbatim in text. It records rejected calls, runs
valid calls in order, and includes their successful results. A failed
selector request or failed tool leaves the remaining evidence available.

457 unit tests and 97 PostgreSQL integration tests passed. They cover mixed
selection, documents after invalid or incomplete selection, and recovery from
a tool SQL error. An offline replay of the recorded P01 selection, which used
the old prompt, sent all five original chunks and the actual sandbox plan
result to a stubbed answer model. The live run with the new selector is recorded
above.

## Live evaluation batch check (P01) — 2026-12-11

Ran P01 on all four policies with `gpt-6-luna`. The question asks for the
difference between plain `EXPLAIN` and `EXPLAIN ANALYZE`. A complete answer
distinguishes estimates from measured rows and timing and states that
`EXPLAIN ANALYZE` executes the query.

| Policy | Complete answer | API calls | Tokens | Estimated API cost (USD) | Time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simple | 1/1 | 1 | 2,500 | 0.000332675 | 5.67 s |
| Enhanced | 0/1 | 1 | 3,530 | 0.00045205 | 33.17 s |
| Agentic | 1/1 | 2 | 4,556 | 0.00059015 | 36.13 s |
| Router v2 → Simple | 1/1 | 2 | 2,825 | 0.00008703 | 2.02 s |

Enhanced placed the reference chunk first after reranking and passed its 0.95
document gate (maximum score 0.98647). The model proposed `explain_query` with
`Q-ATLAS-CUSTOMER-LOOKUP`, an identifier unsupported by the question and its
documents. The argument guard rejected the call before execution. Enhanced
stopped before answer generation. Agentic selected only `search_documents`.
The routed answer reused 2,443 cached input tokens. Timings exclude 11.73 s of
shared local model setup. These are observations from one question.

The first launch stopped before tracing or API use because the tool factories
also require the driver's `read_only` flag. After the setup fix, 454 unit and
95 PostgreSQL integration tests passed. Read-back matched all four DB traces,
answers, and token counts against `comparison.json`. The separate manual
`judgments.json` and offline `summary.json` are in the same local directory,
`outputs/evaluation/evaluation-20261211T161049620050Z/`. Next check a small
matched set including a tool lookup and an insufficient-evidence case.

## Matched evaluation batch — 2026-12-11

The [batch command](COMMANDS.md#run-an-evaluation-batch) records each question
under Simple, Enhanced, Agentic, and Router v2 with one pinned source and tool
configuration. Each completed trace adds the answer, runtime, tools, and model
usage to `comparison.json`. Local model setup time is recorded separately.
Manual 0/1 judgments go in `judgments.json` and the offline replay joins them to
the raw records. No reference answers are sent to the models.

All 454 unit tests and 95 PostgreSQL integration tests passed. The four-policy
check used mocked model calls. A separate read-only check verified the actual
151-chunk document index, tool index, and 120-question input file. Offline
replay still reproduces the aggregate for the 24 earlier attempts.

## Offline evaluation replay — 2026-12-11

The [evaluation runner](../src/rag_workflow_lab/evaluation/runner.py) now
rebuilds a matched comparison from scored records. It checks that all four
policies cover the same question IDs and uses the saved judgments, times,
token counts, and prices to calculate policy totals and Router overhead.

Replayed the 24 existing attempts and matched every number in the previous
summary, including the Router's 1,987 tokens. The local output is
`outputs/answers/router-fixed-comparison-2026-12-10.Njx15D/replay-summary.json`.
All 452 unit tests passed. The replay uses local files and performs no API or
database calls.

## Router v2 default and matched fixed-workflow comparison — 2026-12-10

The owner selected [`router_v2`](../src/rag_workflow_lab/prompts/router_v2.md)
as the development default. The ordinary Router entry point and its trace now
use that version. All 449 unit tests and 94 PostgreSQL integration tests passed.

Ran Simple, Enhanced, and Agentic once each on the same six development
questions and reused the existing live Router v2 traces. Verified the exact
question, index and model settings, trace usage, and cited sources. A complete
answer earned one point against the requirements recorded before the runs.

| Policy | Complete answers | Model requests | Estimated API cost (USD) | Total question time |
| --- | ---: | ---: | ---: | ---: |
| Always Simple | 1/6 | 6 | 0.001021 | 11.79 s |
| Always Enhanced | 3/6 | 10 | 0.002578 | 227.93 s |
| Always Agentic | 6/6 | 14 | 0.002242 | 122.58 s |
| Router v2 | 6/6 | 18 | 0.002644 | 78.03 s |

Router v2 used 36% less total time and 18% more estimated API cost than
Always Agentic in these runs. The Router itself used six calls and 1,987 tokens.
Simple handled the document questions faster than the Agentic document tool;
Agentic skipped reranking on the two direct sandbox lookups that Enhanced
reranked. The estimated Router cost was also higher when every input token was
priced at the uncached rate. In the separate Simple run, the plain `EXPLAIN`
answer abstained despite the routed Simple answer being correct.

Costs apply published Standard rates to observed cache reads and writes.
Question times include lazy model loading and exclude shared preflight and
process startup. These are once-per-question runs from separate sessions on a
small development sample. The full comparison, per-answer judgments, and 24
trace IDs are in `outputs/answers/router-fixed-comparison-2026-12-10.Njx15D/`.
The next evaluation should repeat a broader sample and keep quality, latency,
and monetary cost separate before setting the final thesis criteria.

## Router v2 check on six new questions — 2026-12-10

Ran six additional development questions with `gpt-6-luna` and `router_v2`.
The anticipated route and answer reference were set before the runs. The Router
selected the anticipated workflow in all six cases, and all six answers met
their reference requirements.

| Question target | Route | Answer from cited evidence |
| --- | --- | --- |
| Primary server in the Atlas inventory | Simple | `atlas-primary-01` |
| Whether plain `EXPLAIN` executes a `SELECT` | Simple | It shows the plan without executing the `SELECT`. |
| Recorded replay lag for `atlas-replica-01` | Enhanced | 12 seconds via `get_replica_lag`. |
| Scan type in the recorded `Q-ATLAS-UNBILLED` plan | Enhanced | Sequential scan via `explain_query`. |
| Columns of the table scanned by `Q-ATLAS-UNBILLED` | Agentic | Six columns of `atlas_app.orders` via `explain_query` followed by `inspect_table_schema`. |
| Total bytes of the table scanned by `Q-ATLAS-DEVICE-RANGE` | Agentic | 6,442,450,944 bytes for `atlas_app.device_events` via `explain_query` followed by `get_table_statistics`. |

Trace read-back confirmed each route, actual tool calls, cited evidence, and
separate Router usage of 326–337 tokens per question. The references and
scored traces are in `outputs/answers/live-router-v2-new-2026-12-10.YYZhUh/`.
This targeted development check measured agreement with anticipated routes.
The runtime default at the time was `router_v1`.

## Router v2 live comparison — 2026-12-10

Tested [`router_v2`](../src/rag_workflow_lab/prompts/router_v2.md) on the same
three live development questions. The candidate prompt distinguishes direct
document lookup, sandbox lookups with known identifiers, and dependencies
between tool calls. It illustrates the rules with fictional resources. The
Router received the same question text, generator settings, and output schema
as in v1.

| Question target | v1 route / answer score | v2 route / answer score | v2 answer |
| --- | --- | --- | --- |
| Atlas database size | Simple / 1 | Simple / 1 | Documented 10.0 GB. |
| Estimated rows in `atlas_app.orders` | Simple / 0 | Enhanced / 1 | Recorded 80,000 rows. |
| Estimated rows in the table scanned by `Q-ATLAS-DEVICE-RANGE` | Simple / 0 | Agentic / 1 | Recorded 1,000,000 rows for `atlas_app.device_events`. |

Enhanced executed `get_table_statistics`. Agentic executed `explain_query`
and then `get_table_statistics` using the relation from the plan. The v2 Router
used 323–335 tokens per question, up from 187–198 in the v1 runs. Read-back
verified the choices, cited evidence, and separate usage on each routed trace.
Local results are in `outputs/answers/live-router-v2-2026-12-10.8PC32c/`.

All 449 offline unit tests passed. The runtime default at the time was `router_v1`.
These three cases informed the v2 design. The six additional cases above were
run after this comparison.

## First live Router check — 2026-12-10

Ran three Atlas development questions with `gpt-6-luna` and `router_v1` on the
shared expanded index. The Router received the question text and its routing
prompt. The anticipated routes and frozen reference values were used for
review after execution.

| Question target | Anticipated route | Actual route | Answer review | Router tokens | Router time |
| --- | --- | --- | --- | ---: | ---: |
| Atlas database size | Simple | Simple | 1. Cited the documented 10.0 GB. | 187 | 2.70 s |
| Estimated rows in `atlas_app.orders` | Enhanced | Simple | 0. Reported insufficient evidence. The sandbox estimate is 80,000. | 189 | 2.81 s |
| Estimated rows in the table scanned by `Q-ATLAS-DEVICE-RANGE` | Agentic | Simple | 0. Reported insufficient evidence. The identified table's sandbox estimate is 1,000,000. | 198 | 0.71 s |

Each run produced one `routed` trace, one Router request, and one Simple
answer request. The tool routes were not selected during this live check.
The three trace IDs, exact questions, raw answers, and separate usage are in
`outputs/answers/live-router-2026-12-10.PB4rFE/comparison.json`. This is one
small development check. Next clarify the retrieval-versus-tool boundary in
the Router prompt and check the choices on this pair of tool cases and other
development examples.

## Routed Agentic path — 2026-12-10

[`router.answer_question()`](../src/rag_workflow_lab/workflows/router.py) now
dispatches Agentic using the caller's bound tool registry. The routed and
standalone Agentic paths share the same trace metadata and finalization logic.
Routed traces keep Router usage separately from Agentic model calls.

The offline integration test offered all seven Atlas tools. With stubbed model
responses, Agentic read the frozen `Q-ATLAS-CUSTOMER-LOOKUP` plan through
PostgreSQL, passed the identified `atlas_app.orders` table to the next model
turn, and fetched its 80,000-row estimate through `get_table_statistics`. The
test verified both citations, both tool calls, and separate usage for the
Router and three Agentic requests under one finalized trace.

All 449 unit tests and 94 PostgreSQL integration tests passed. The three
routes are connected in Python.

## Routed Enhanced path — 2026-12-10

The Router now dispatches `enhanced` to the existing Enhanced workflow. The
caller supplies the scorer and reranker settings plus sandbox tool bindings
when needed. A routed run keeps Enhanced's hybrid retrieval, reranker, document
gate, tool selection, tool calls, and answer under the Router's trace. Router
decision time and usage are available separately from the Enhanced model calls.

The integration test uses stubbed model and document retrieval responses and
reads the real synthetic `atlas_app.orders` fixture through PostgreSQL. It
verifies the 80,000-row estimate, its tool citation, and one trace with all
three model spans. A setup-error test checks that the routed trace closes when
Enhanced settings are incomplete. All 449 unit tests and 93 PostgreSQL
integration tests passed at this checkpoint.

## Routed Simple path — 2026-12-10

[`router.answer_question()`](../src/rag_workflow_lab/workflows/router.py)
dispatches a `simple` decision to the existing Simple workflow. The `routed`
trace keeps the selected workflow and the Router's decision time, and the
`router_decision` span records its input and token usage separately from the
answer call. Dense retrieval, answer generation, and citation validation use
the same trace. During this check, Simple was the only connected branch.

The offline PostgreSQL integration test used a stubbed Router choice, retrieved
chunk, and answer to verify one finalized trace, four spans, and separate token
usage for the two model calls. A second test checked that an unconnected choice
stops before retrieval. All 449 unit tests and 91 PostgreSQL integration tests
passed at this checkpoint.

## Enhanced and Agentic v3 development defaults — 2026-12-10

Enhanced now uses [`tool_selection_v3`](../src/rag_workflow_lab/prompts/tool_selection_v3.md)
for its single selection request. Agentic now uses
[`agentic_controller_v3`](../src/rag_workflow_lab/prompts/agentic_controller_v3.md)
within its existing three-request budget. The final-answer prompts remain
independently versioned. The Enhanced runner hashes the active selector prompt,
and traces record the active version for both workflows.

The [Enhanced comparison](#enhanced-example-based-selector-check--2026-12-10)
still shows that a table learned after the selection request cannot be used in a
second tool call. The [Agentic comparison](#row-estimate-tool-descriptions-and-agentic-stop-rule-check--2026-12-10)
shows the controller following that dependency in one development case.
Broader development checks and the final thesis configuration remain open.
All 449 unit tests and 20 targeted PostgreSQL integration tests passed with
stubbed model responses. The trace checks confirmed both v3 versions.

## Enhanced example-based selector check — 2026-12-10

The experimental [`tool_selection_v3`](../src/rag_workflow_lab/prompts/tool_selection_v3.md)
adds three fictional examples to v2's selection rules. Tested the same lookup
pair and a second pair for `Q-ATLAS-DEVICE-RANGE` on `gpt-6-luna`.

| Question | Expected | v3 result |
| --- | ---: | --- |
| Customer Lookup whole table | 80,000 | 1. Selected `get_table_statistics` for `atlas_app.orders` and cited 80,000. |
| Customer Lookup plan output | 24 | 1. Selected `explain_query` and cited 24. |
| Device Range whole table | 1,000,000 | 0. Selected `explain_query` and cited its 120-row scan estimate. |
| Device Range plan output | 120 | 1. Selected `explain_query` and cited 120. |
| Device Range whole table with `atlas_app.device_events` supplied | 1,000,000 | 1. Selected `get_table_statistics` and cited 1,000,000. |

The Customer Lookup v2 and v3 runs had the same accepted chunk IDs, tool
definitions, and model/retrieval settings. For the Device Range whole-table
question, the document gate rejected all chunks at `0.943348` versus `0.95`.
The table identity first appeared in the plan result, which arrived after
Enhanced's one selection request. Adding the table to the question also
changed document retrieval and the gate passed. All five v3 runs used one
selector request, one answer request, and one sandbox tool.

Local trace IDs, cited evidence, and the read-only reference checks are in
`outputs/answers/enhanced-selector-v3-2026-12-10.nv0gZO/comparison.json`.
The four main cases scored 3/4. The known-table control is reported separately.
`tool_selection_v1` was the default at the time of this check.
All 449 offline unit tests passed.

## Enhanced direct-evidence selector check — 2026-12-10

The experimental [`tool_selection_v2`](../src/rag_workflow_lab/prompts/tool_selection_v2.md)
asks Luna to match a candidate's output to the entity, measurement, and scope
requested in the question. Tested both Atlas row-estimate questions with the
same accepted chunk IDs, tool definitions, and model settings as the v1 runs.
Each run used one selection request and one answer request.

| Question | v1 | v2 |
| --- | --- | --- |
| Whole-table estimate (80,000 expected) | 0. Selected `explain_query` and reported 24 plan output rows. | 0. Same tool and estimate, despite `get_table_statistics` being offered. |
| Plan output estimate (24 expected) | 1. Selected `explain_query` and reported 24. | 1. Same tool and correct estimate. |

The two v2 traces are `a6b4bf3e-93e6-4605-a7c0-d1c70a8dd946` and
`fd5def74-3e71-4d1e-b2e3-65435f0f6af2`. Read-back confirmed the prompt versions,
calls, and cited tool evidence. The matched reports are in
`outputs/answers/enhanced-selector-v2-2026-12-10.Nv3TtY/`. Enhanced used v1
as its default at the time. All 449 offline unit tests passed.

## Row-estimate tool descriptions and Agentic stop-rule check — 2026-12-10

Clarified the model-facing `explain_query` and `get_table_statistics`
descriptions to distinguish plan output rows from whole-table estimates.
Enhanced uses those same two descriptions after candidate retrieval. It
continues to retrieve against the pinned tool cards. The first two Enhanced
reruns still sent the old card descriptions and are kept separately from the
corrected runs.

| Development variant | Whole-table question (80,000) | Plan-output question (24) |
| --- | --- | --- |
| Enhanced, clarified descriptions | 0. Selected only the plan, though statistics was offered. | 1. Selected the plan and reported 24. |
| Agentic v1, clarified descriptions | 0. Stopped after the plan and reported its output estimate. | 1. Selected the plan and reported 24. |
| Agentic v3 diagnostic, same descriptions and general stop rule | 1. Read the plan, used its table name to read statistics, and cited 80,000. | 1. Read the plan and reported 24. |

The [v3 diagnostic prompt](../src/rag_workflow_lab/prompts/agentic_controller_v3.md)
asks the model to check that evidence covers each requested fact at the same
scope before answering. It preserves model control over tool choice. The
successful dependent run used three requests and 2721 tokens (trace
`5d145db7-ba06-41a0-80d6-8624e395d41d`). The plan-only control used two
requests and 1754 tokens (trace `2c24823a-ad62-4f7e-a266-2675d19be322`).
The Agentic default at the time was `agentic_controller_v1`. Enhanced's
remaining issue was in the one selection pass for the whole-table question.

Local reports and independently read traces are under
`outputs/answers/atlas-tool-descriptions-2026-12-10.qGRSat/`. All 449 unit
tests and 12 targeted PostgreSQL integration tests passed.

## Atlas dependent lookup comparison and first Router decision — 2026-12-10

Ran the exact dependent lookup with Simple and Enhanced on the same expanded
index. The comparison reuses the full-registry Agentic run below. The reference
is 80,000 estimated rows for `atlas_app.orders` in `atlas-schema-v1-a`.

| Workflow | Observed answer | Full correctness | API requests / tokens | Estimated API cost (USD) | Question phase |
| --- | --- | ---: | ---: | ---: | ---: |
| Simple | Reported insufficient document evidence | 0 | 1 / 1680 | 0.000227175 | 2.81 s |
| Enhanced | Reported 24 plan output rows and distinguished them from a whole-table estimate | 0 | 2 / 6849 | 0.000900600 | 35.17 s |
| Agentic | Identified the table and reported 24 plan output rows | 0 | 2 / 1543 | 0.000178700 | 2.89 s |

Enhanced offered `explain_query`, `get_table_statistics`, and
`inspect_table_schema` after document retrieval. Luna selected `explain_query`
alone and cited its result. The full-registry Agentic controller also stopped
after that tool. Simple and Enhanced took 6.63 s and 48.73 s including eager
model setup. The Agentic run skipped document search and model loading. Costs
use public Standard API rates and reported cache usage. Trace IDs, raw answers,
tool choices, and the calculations are in
`outputs/answers/atlas-dependent-comparison-2026-12-10.5PJ4No/comparison.json`.

The first [Router decision function](../src/rag_workflow_lab/workflows/router.py)
uses one model request and a versioned `router_v1` prompt. It uses the question
as input and returns one of the three workflows with decision time and token
usage. The 448 offline unit tests passed, including Router choice and failure
cases with a stubbed Responses client. Next connect the decision to one workflow
and persist Router timing and usage in the routed trace.

## Live Agentic dependent tool check with all seven tools — 2026-12-10

Asked `What is the estimated row count of the table scanned by
Q-ATLAS-CUSTOMER-LOOKUP?` with `gpt-6-luna`, `agentic_controller_v1`, the full
seven-tool registry, and the existing three-request limit. On the first
turn Luna called `explain_query` for the query ID. The frozen plan identified
`atlas_app.orders` and estimated 24 output rows. Both the plan and all seven
tool definitions were present on the second turn. Luna answered with 24 plan
output rows and cited `[S1]` without requesting any further tool.

The runner reported `answered`. The requested whole-table estimate was
missing, so the answer was incomplete and the dependent tool check failed.
A separate read-only lookup after the run confirmed 80,000 estimated table rows
in `atlas-schema-v1-a`. This was the same early stop observed in the smaller
registry. No tool execution or citation-label error occurred.

Trace `57dc7249-5c53-4c0d-b5fa-ae19f407341a` recorded two model requests, one
tool call, 1482 input tokens, 61 output tokens and 2.89 seconds. The local
report and independent trace read-back are in
`outputs/answers/agentic-dependent-full-2026-12-10.0ih7qq/`. Use this run as
the Agentic development result for the next matched dependent-case comparison.

## Live three-workflow Atlas size comparison — 2026-12-10

Ran `what is the total db size of atlas` once per workflow with `gpt-6-luna`
and the same expanded document index. All three answered **10.0 GB** and
cited the Atlas inventory chunk that states the reference size.

| Workflow | API requests | Input / output tokens | Estimated API cost (USD) | Total elapsed |
| --- | ---: | ---: | ---: | ---: |
| Simple | 1 | 1880 / 36 | 0.000252925 | 5.14 s |
| Enhanced | 2 | 5735 / 77 | 0.000755225 | 34.88 s |
| Agentic | 2 | 3339 / 87 | 0.000447025 | 39.34 s |

Simple placed the source first with dense retrieval. Enhanced placed it first
after hybrid retrieval and reranking, and also called `get_table_statistics`
for `atlas_app.device_events`. The final answer cited the inventory alone.
Agentic chose `search_documents` from all seven tools and answered on its next
request. Elapsed times include local model initialization in separate Python
processes. API estimates use published Standard rates and trace-reported cache
writes. Local compute has no dollar estimate here.

Local trace IDs, source IDs, and per-call cost calculations are in
`outputs/answers/atlas-size-three-rag-2026-12-10.z8jADE/comparison.json`.
This was one development question. The next comparison should include the
dependent lookup that requires both document evidence and a sandbox result.

## Live Agentic Atlas database-size walkthrough — 2026-12-10

The full seven-tool runner sent `what is the total db size of atlas` to
`gpt-6-luna`. Luna chose `search_documents` with the reformulated query
`Atlas total database size total DB size database storage bytes`. Dense and
full-text search each returned 20 candidates. RRF fused them into 30 unique
chunks and Qwen reranked the top 20. The first of the five returned chunks
was the Atlas storage inventory, with a 0.999493 reranker score. The tool
result was supplied as `[S1]`. Luna returned the synthetic 10.0 GB reference
size and its WAL and backup exclusions on the second request.

Trace `0dc3ef01-215f-48b3-8ffb-4f8bd9a0f6f7` recorded two model requests, one
tool call, 3421 input tokens, 72 output tokens and 44.29 seconds total. The
document tool took 39.55 seconds including local model loading. The read-back
and observed retrieval steps are saved in
`outputs/answers/agentic-atlas-size-2026-12-10.2fWJFs/trace-detail.json`.
This is a live document-only development example using the full registry.

## Full Agentic tool registry — 2026-12-10

The [Atlas runner](../scripts/run_agentic_rag.py) now registers all seven tools
for every question. The earlier live checks used a fixed three-tool registry
for schema, recorded plans and statistics. The question and evaluation labels
had no role in that initial binding. The current document tool uses the same
shared expanded index and local embedding and reranking code as Enhanced.
Nomic and Qwen load when Agentic first calls `search_documents`.
An offline API-stub run offered all seven definitions. Real local document
retrieval returned the query-to-table mapping, and the following statistics
call read the 80,000-row estimate. The next live comparison should use the
seven-tool registry for the same question.

## Enhanced retrieval check for the dependent Atlas question — 2026-12-10

Ran the exact whole-table question from the generic Agentic check through the
Enhanced document and tool retrieval stages with the pinned shared Atlas index
and runtime tool catalog. The maximum reranker score was 0.959762, so the 0.95
question gate kept the top five chunks. The second chunk (`LOCAL-INVENTORY`,
score 0.934872) links `Q-ATLAS-CUSTOMER-LOOKUP` to `atlas_app.orders` before tool
selection. The tool candidates were `explain_query`, `get_table_statistics`
and `inspect_table_schema`. The Enhanced argument validator accepted
`get_table_statistics(table_name="atlas_app.orders")` using that context.
This was a local read-only check of the inputs available to the selector.
The subsequent [live comparison](#atlas-dependent-lookup-comparison-and-first-router-decision--2026-12-10)
records the selector's actual choice and answer.

## Live Agentic checks with generic prompts — 2026-12-10

These runs used `agentic_controller_v1` for decisions and `answer_v1` for
answer-only generation when the model reaches the final request budget.
The three live `gpt-6-luna` checks used all three Atlas tool definitions and the
same `atlas-schema-v1-a` snapshot. Review requirements were applied after the runs.

| Question target | Executed tools | Requests / total tokens | Elapsed | Answer review |
| --- | --- | ---: | ---: | --- |
| Whole-table row estimate | `explain_query` | 2 / 1179 | 4.67 s | Partial. The answer reports the scan estimate and omits the 80,000-row table estimate. |
| Scan output row estimate | `explain_query` | 2 / 1158 | 2.54 s | Complete. It cites 24 estimated output rows. |
| Recorded table columns | `inspect_table_schema` | 2 / 1275 | 2.13 s | Complete. It cites all six columns. |

All three runs finished without repeated tool calls or budget exhaustion. The
read-back check matched the tool spans and verified the citation labels. The
runner reported `answered` for all three because the citation labels were valid;
the manual review identified the incomplete whole-table answer. Local results
are in `outputs/answers/agentic-generic-2026-12-10.C5Q2kX/`. All 444 unit and 12
targeted PostgreSQL integration tests passed. A unit test confirmed that a
valid repeated call executes within the budget. Next give the remaining development
tool cases the same post-run review for answer quality, repetitions and early stops.

## Agentic tool-selection decision — 2026-12-10

The owner chose to give Luna the full registered tool set in Agentic runs and
leave selection, repetition and stopping decisions to the model. The generic
implementation should use native tool definitions and retain the development
budget. Tool-choice errors and repeated valid calls are development observations.
The original Atlas runner passed its three-tool registry in the first live tests.

## Agentic whole-table follow-up — 2026-12-10

One live check changed only the question to explicitly request the entire
table's estimated row count. With `agentic_controller_v1`, Luna followed
`explain_query` with `inspect_table_schema` and still omitted the estimate.
That run used three requests and 3198 tokens (trace
`74fad14a-87c0-4d88-b07f-1cbc05e3aca1`).

The diagnostic [`agentic_controller_v2`](../src/rag_workflow_lab/prompts/agentic_controller_v2.md)
directs whole-table estimates to `get_table_statistics` once the plan identifies
the relation. On the original question and the same `gpt-6-luna` settings, tool
definitions and Atlas state, Luna selected `explain_query` and then
`get_table_statistics`. The cited sources supplied the 24-row scan output
estimate `[S1]` and the 80,000-row table estimate `[S2]`. That run used three requests
and 3016 tokens in 3.35 seconds (trace `b61a3fb4-c7a2-4fba-94db-989a61db774c`).
Local reports and the read-back check are in
`outputs/answers/agentic-whole-table-2026-12-10.RieeHX/`. All 443 unit and 12
targeted PostgreSQL integration tests passed. Next verify scan-only questions
and other dependent tool cases before broader development comparisons.

## First live Agentic Atlas checks — 2026-12-10

Two real `gpt-6-luna` runs completed on `atlas-schema-v1-a` after fixing replay
serialization. The initial requests reached the first tool and then OpenAI
rejected `input[1].async_` on the follow-up. The Responses adapter now uses API
field aliases and omits null output fields when preparing items for replay.

| Development case | Observed tool selection | Model requests | Input / output tokens | Elapsed | Answer review |
| --- | --- | ---: | ---: | ---: | --- |
| Independent | `inspect_table_schema` and `get_table_statistics` in separate turns | 3 | 2940 / 158 | 4.65 s | Complete. Six columns [S1] and 80,000 estimated rows [S2]. |
| Dependent | `explain_query` only | 2 | 1098 / 88 | 2.50 s | Partial. The answer cited the 24-row scan output estimate and omitted the requested whole-table estimate. |

Successful trace IDs are `e0c6e699-6d0f-4d5d-9816-b78dd0a5f26f` and
`9756eaf1-4be5-438a-8055-8a013d7031e7`. The local reports and read-back check
are in `outputs/answers/agentic-luna-2026-12-10.T1mhjS/`. The initial attempts
reported 787 tokens before their follow-up errors. All 443 unit and 24 targeted
PostgreSQL integration tests passed. Citation labels matched the supplied
sources in both live answers. These cases establish the development baseline
for the follow-up above.

## Agentic Atlas runner and tracing — 2026-12-10

[`run_agentic_rag.py`](../scripts/run_agentic_rag.py) runs one English question
with the schema, plan and statistics tools from `atlas-schema-v1-a`. It uses a
read-only tool connection and an autocommit trace writer. The terminal prints
the answer, trace ID, model request count, per-span duration and provider token
usage. Both [documented commands](COMMANDS.md#agentic-rag) were exercised with
real local tool reads and mocked HTTP responses, using temporary trace tables.
The independent case produced two model and two tool spans. The dependent case
produced three model and two tool spans. All 442 unit and 12 targeted PostgreSQL
integration tests passed at that checkpoint.

## Agentic bounded controller — 2026-12-10

[`answer_question()`](../src/rag_workflow_lab/workflows/agentic.py) validates
up to three calls per selection turn before running them in order. It returns
a completed answer directly when a model turn proposes no tools. The final
request in the three-request development budget is reserved for answer generation
if tool selection continues. An independent schema/statistics example used two
model requests. The dependent plan/statistics example used three. Both read
local PostgreSQL with mocked model responses. All 441 unit tests and seven
query-plan and statistics PostgreSQL integration tests passed at that checkpoint.

## Agentic cited final answer — 2026-12-10

[`generate_final_answer()`](../src/rag_workflow_lab/workflows/agentic.py)
labels executed tool results using the existing answer input builder and sends
them with the question to `answer_tools_v6`. The shared `citation_labels_v1`
check rejects unknown labels. Empty evidence returns a fixed abstention.
The Atlas check used two PostgreSQL tool reads and three mocked model
responses, with `[S1]` for the plan and `[S2]` for the 80,000-row table estimate.
All 438 unit and seven query-plan and statistics PostgreSQL integration tests
passed at that checkpoint.

## Agentic dependent tool execution — 2026-12-10

[`run_next_action()`](../src/rag_workflow_lab/workflows/agentic.py) executes
the validated follow-up call through the same dispatcher as `run_first_action()`.
With two model responses stubbed, the read-only local Atlas check followed
`explain_query` with `get_table_statistics`. The recorded plan estimated 24
rows of scan output. The statistics tool returned 80,000 estimated rows for
the whole `atlas_app.orders` table in `atlas-schema-v1-a`.
All 436 unit and seven query-plan and statistics PostgreSQL integration tests
passed at that checkpoint.

## Agentic follow-up decision — 2026-12-10

[`propose_next_action()`](../src/rag_workflow_lab/workflows/agentic.py) sends
the original question, first model output and actual tool result in a second
Responses API request. The result is linked to the first tool by `call_id`.
Python can validate `get_table_statistics(table_name="atlas_app.orders")`
using the relation's `Schema` and `Relation Name` from the recorded plan.
All 436 unit tests and four query-plan PostgreSQL integration tests passed.
A local SDK check replayed the plan read from PostgreSQL through a mocked
HTTP transport.

## Agentic first tool execution — 2026-12-10

[`run_first_action()`](../src/rag_workflow_lab/workflows/agentic.py) offers
the caller's registered tools, validates the model's decision and executes at
most one call through the shared dispatcher. The Atlas example used a stubbed
model response and a read-only local PostgreSQL connection. `explain_query`
read `Q-ATLAS-CUSTOMER-LOOKUP` from `atlas-schema-v1-a` and returned an Index
Scan on `atlas_app.orders` with 24 estimated plan-output rows. All 435 unit
tests and four query-plan PostgreSQL integration tests passed at that checkpoint.

## Agentic first tool validation — 2026-12-10

[`propose_first_action()`](../src/rag_workflow_lab/workflows/agentic.py)
keeps the raw model proposals and returns `validated_calls` with decoded
arguments. Python checks the offered tool names, call IDs, and argument
contracts. Sandbox identifiers must appear in the question. Document search
accepts a reformulated query. All 434 unit tests passed using offline checks.

## Enhanced tool binding cleanup — 2026-12-10

Enhanced uses one list of [tool bindings](../src/rag_workflow_lab/workflows/enhanced_tools.py)
to prepare the registry, exclude tools without a configured state, and check
required catalog cards. The CLI, candidate ranking, tool results and trace
fields retain their existing behavior. 427 unit tests and 12 Enhanced PostgreSQL
integration tests passed.

## Agentic first model decision — 2026-12-10

[`propose_first_action()`](../src/rag_workflow_lab/workflows/agentic.py)
sends one model request with the question and tool definitions and returns the
proposed calls through the existing Responses API adapter. The Atlas example
passed with a fake API client. All 426 unit tests passed at that checkpoint.

## Agentic implementation decision — 2026-12-09

The owner chose Python and the existing OpenAI SDK for Agentic orchestration.
The [first decision exercise](AGENTIC_ARCHITECTURE_OPTIONS.md#first-decision-exercise)
walks through one illustrative tool proposal before tool execution or looping.
This is a design exercise; the Agentic runtime is still a scaffold.

## Agentic document search decision — 2026-12-09

The owner approved `search_documents` as a selectable Agentic tool. The
controller may skip document retrieval. The thesis scope is technical QA with
insufficient-evidence controls. Casual conversation is outside the implementation
and evaluation scope. Next specify controller limits, tool visibility and
development cases. See [architecture options](AGENTIC_ARCHITECTURE_OPTIONS.md).

## Agentic architecture research — 2026-12-06

Reviewed primary papers and official architecture/product documentation.
[Architecture options](AGENTIC_ARCHITECTURE_OPTIONS.md) separate controller
loops, planning, corrective retrieval, evaluation loops, multi-agent delegation
and parallel scheduling. A bounded single-agent loop is proposed for review;
controller, tool visibility, limits and development cases remain undecided.
No runtime, DB, model or experiment setting changed. Next review these choices
with the owner. New documentation links and whitespace checks passed; code tests
were not repeated for this documentation-only step.

## Seventh tool completed — 2026-12-06

Deployed [`get_table_statistics_v1`](TABLE_STATISTICS_TOOL.md), Alembic `0009`,
three synthetic states/six records and catalog v1.5.0 with seven enabled cards.
Enhanced v8 binds `--statistics-state-id` and uses `answer_tools_v6`.
425 unit and 87 PostgreSQL integration tests passed. All ten ST cases passed
with model stubs and real SQL; actual local dense/full-text/hybrid discovery
covered the full required set at three for all nine tool-required cases.

One live `gpt-6-luna` check selected statistics and plan inspection among all
six additional enabled capabilities. With documents rejected at Qwen 0.911180,
it cited 80000 whole-table estimated rows as S1 and 24 plan-output rows as S2.
All twelve spans and both SQL results matched independent read-back. Two
requests used 2809 tokens; question time was 36.52 seconds excluding model loads.
The current scope may stop at seven. The other three proposals are optional.
Next propose bounded Agentic control over the same capabilities and states;
broader answer evaluation and the final held-out protocol remain open.

## Table-statistics preparation — 2026-12-06

Prepared the [`get_table_statistics_v1` contract](TABLE_STATISTICS_TOOL.md),
three synthetic states/six records and ten separate development cases. The
cases cover estimates, unknown/zero/missing values, state isolation, document
allocation comparison and statistics combined with plans or indexes.
Four new offline tests verify hashes and references; all 419 unit tests passed.
No DB or hosted call ran for this preparation increment. The subsequent
deployment and live verification are recorded above.

## Verified backup source context — 2026-12-06

Backup-enabled Enhanced v7 attaches verified source identity metadata after
the document gate. The versioned registry currently pins the expanded backup
policy, its exact snapshot, identity quote and supporting chunk. Selection and
answer inputs retain the metadata. Argument validation uses its verified quote.
The original five chunks, text, scores and order are preserved.

415 unit and 83 PostgreSQL integration tests passed. Offline replay recovered
the failed BK02 call and preserved two earlier successful backup calls/results.
The original question then passed with real Luna using the same five chunks,
model files, indexes and backup state. It reported the 12-minute delay with
correct document/tool citations. All eleven spans matched independent read-back.
Two requests used 5,958 tokens. See [implementation and verification](SOURCE_CONTEXT.md).
The subsequent table-statistics preparation is recorded above.

## Backup identity failure localization — 2026-12-05

The original BK02 trace shows that the job-identity chunk was RRF rank 3 in
the twenty document candidates. Qwen reranked it to 15 with score
`0.006097562192575309`, excluding it from final context. The completion-target
chunk remained first, and tool discovery found the backup tool. This localizes
the missing identity to post-retrieval context selection. The v7 follow-up above
resolves this recorded case with verified source metadata. See the
[diagnosis](BACKUP_RUN_TOOL.md#resource-identity-coverage).

## Recorded backup run tool — 2026-12-05

Completed `get_backup_run_v1`, raw-SQL migration `0008`, the immutable importer
and Enhanced v6 integration. Three states and six authored synthetic run
records are deployed. Catalog v1.4.0 enables six capabilities. Job/date values
are validated and grounded before execution. 410 unit and 81 PostgreSQL
integration tests passed. Ten cases passed with model stubs and real SQL.
Local tool discovery covered all eight call-required cases at three.

Two live answers passed independent SQL and trace verification. The explicit-job
BK02 variant reported a 12-minute delay. BK03 distinguished zero exit status
from failed integrity and missing restore evidence. The original BK02 wording
failed argument grounding because the retrieved context omitted its job ID.
All three attempts are preserved in
the [live results](BACKUP_RUN_TOOL.md#live-verification--2026-12-05).
The later source-context follow-up is recorded above.

## Recorded query plan tool — 2026-12-05

Completed `explain_query_v1`, raw-SQL migration `0007`, the immutable fixture
importer and Enhanced v5 integration. The local DB holds three states and four
authored synthetic plans. Catalog v1.3.0 and its ten vectors are imported with
five enabled capabilities. The plan origin, fixture hash, fixed parameters and
full nested JSON survive SQL lookup, tool execution, tracing and citations.

402 unit tests and 77 PostgreSQL integration tests passed. All nine new cases
passed model-stub/real-SQL checks. Real local hybrid tool discovery covered the
required set at three for all seven tool-required cases. Two no-call cases are
separate. The full original retrieval benchmark remains historical evidence.

Two owner-authorized `gpt-6-luna` checks passed. EQ04 selected index listing and
plan inspection, citing actual results separately. EQ08 correctly interpreted
Total Cost 42.7 as planner cost units and reported missing measured runtime.
PostgreSQL read-back matched all 21 spans, prompts, results and citations.
See the [live runs](EXPLAIN_QUERY_TOOL.md#live-verification--2026-12-05).
The subsequent backup-run increment is recorded above.

## Live IX03 invalid-index check — 2026-12-05

`gpt-6-luna` correctly reported that `idx_atlas_orders_total_amount` exists
and is marked `valid: false` in the selected sandbox. The document gate
rejected all chunks (maximum score `0.8984105540811842`). The model selected
only `list_table_indexes` and cited its SQL result as `[S1]` in a tool-only
answer. Read-back verified the result, source, provenance and ten successful
spans. Two hosted calls used 1,707 tokens. See the
[run and trace](TABLE_INDEXES_TOOL.md#live-ix03-invalid-index-check--2026-12-05).
The subsequent recorded-plan tool increment is recorded above.

## Live IX02 document and tool comparison — 2026-12-05

`gpt-6-luna` selected only `list_table_indexes` for `atlas_app.orders` and
correctly distinguished the documented `billed IS NOT TRUE` index `[S1]` from
the recorded `billed = false` index `[S6]`. The answer meets the IX02 reference.
PostgreSQL read-back matched both cited sources, the complete tool result and
all ten successful spans. Two hosted calls used 6,868 tokens and the question
took 33.33 seconds excluding model loading. See the
[run and trace](TABLE_INDEXES_TOOL.md#live-ix02-document-and-tool-comparison--2026-12-05).
The subsequent IX03 invalid-index check is recorded above.

## Live IX04 multi-tool check — 2026-12-05

`gpt-6-luna` selected both `inspect_table_schema` and `list_table_indexes` for
`atlas_app.customers` in `atlas-schema-v1-a`. The answer correctly reported
the two columns and constraints from SQL `[S6]` and the two backing indexes
from SQL `[S7]`. Read-back matched both citation sources and all eleven spans.
Two hosted requests used 5,688 tokens. See the [run and trace](TABLE_INDEXES_TOOL.md#live-ix04-multi-tool-check--2026-12-05).
The subsequent IX02 comparison is recorded above.

## Enhanced table index listing — 2026-12-04

Enhanced v4 binds the frozen index fixture through `--table-index-state-id`.
[Catalog v1.2.0](../data/tools/catalog_v1_2.json) enables `list_table_indexes`
as the fourth capability, including fixed document search. The ten-card
collection was imported and verified, including exact vectors and input hashes.
Older collections remain available. The answer uses `answer_tools_v3` to
distinguish deployed index metadata from documented definitions.

Local tool discovery ranked the index tool first on all seven IX cases. With a
stub selector and answer, six cases executed their expected calls and placed
real SQL results in evidence and temporary traces. IX04 executed schema and
index tools. IX07 made no tool call and returned the fixed abstention because
it had no sources. IX02 used its stored reference chunk as controlled document
input. 395 unit and 73 DB integration tests passed. See
[Enhanced verification](TABLE_INDEXES_TOOL.md#enhanced-verification).

## Table-index fixture deployment — 2026-12-04

Applied Alembic `0006` and imported Atlas index fixture `1.0.0` into
`public.table_index_states`. A fresh read-only connection verified one state
(`atlas-schema-v1-a`), the pinned SHA-256, and all eight index records across
four table entries. The tool returned `available` with an empty list for
`atlas_app.orders_staging` and `not_found` for `atlas_app.order_archive`.
The schema fixture still matches its pinned hash in the shared state. The two
catalogs available at this checkpoint had the card `planned`. See the
[deployment notes](TABLE_INDEXES_TOOL.md#storage-and-local-verification).

## Table-index storage and lookup — 2026-12-04

Prepared Alembic `0006`, the fixture importer, and the read-only
`list_table_indexes` callable. `table_index_states` stores the versioned index
fixture separately from column and constraint metadata. Both use the same Atlas
state ID. A known table with zero indexes returns `available` and an empty list.
A table absent from the fixture returns `not_found` and an empty list.

All seven development cases passed against temporary PostgreSQL tables using
the migration SQL. The full suites passed (392 unit and 72 integration tests).
These checks preceded the local deployment above.

## Table-index contract and development data — 2026-12-04

Prepared the [read-only `list_table_indexes` contract](TABLE_INDEXES_TOOL.md),
one frozen state with eight indexes across four table entries, and seven
separate development cases. The fixture shares `atlas-schema-v1-a` with schema
inspection. The deployed partial index uses `billed = false`, while the Atlas
reference uses `billed IS NOT TRUE`. IX02 reuses T17 to compare the two. IX04
reuses T26 to exercise the schema and index tools on the same table.

Offline checks verified the fixture and document hashes, ordered keys, backing
indexes, argument grounding and expected evidence for all seven cases. The 390
offline unit tests passed. The tool remains planned in the catalog.
The SQL implementation and temporary-table checks are recorded above.

## Live SC04 document and schema comparison — 2026-12-04

Ran one owner-authorized SC04 question with `gpt-6-luna` and `answer_tools_v2`
using the same document/tool indexes, model files, and two sandbox states as
the SC01 follow-up. The model selected only `inspect_table_schema` for
`atlas_app.orders`. It correctly answered that the definitions differ, citing
the deployed `timestamp without time zone` from SQL `[S6]` and the documented
`timestamptz` from the Atlas query catalog `[S1]`.

PostgreSQL read-back verified both citations, the exact schema result, and all
ten spans. Two hosted calls used 5,317 tokens. This is a targeted development
case. See the [run and trace](TABLE_SCHEMA_TOOL.md#live-sc04-document-and-schema-comparison).
The subsequent `list_table_indexes` preparation is recorded above.

## Live SC01 prompt follow-up — 2026-12-04

Repeated SC01 once with `answer_tools_v2` and real `gpt-6-luna`. The question,
selected states, index and model files, selector input, and answer evidence
matched the baseline, apart from the provider's new tool call ID. The model
selected `inspect_table_schema` for `atlas_app.orders`. It led with the sandbox
type `timestamp without time zone` `[S6]` and labeled `timestamptz` `[S1]` as the
documented reference. The answer meets the SC01 expected answer. All ten spans
and both citations passed read-back. Two hosted calls used 5,298 tokens.

This is one matched development case. The
[comparison and trace IDs](TABLE_SCHEMA_TOOL.md#live-sc01-prompt-comparison)
are recorded. The subsequent SC04 comparison is recorded above.

## Deployed schema answer prompt — 2026-12-04

Enhanced uses [answer_tools_v2](../src/rag_workflow_lab/prompts/answer_tools_v2.md)
when a schema state is bound. For deployed-schema questions, the prompt leads
with the matching tool fact, treats reference DDL as a separately labeled source,
and asks the model to report any missing deployed fact. The document-only and
replica-only prompt versions are preserved. The new prompt version and its hash
are recorded with the answer.

An offline SC01 replay reproduced the original selector input and exact answer
evidence payload, including a fresh read of the same SQL result. The stubbed
answer cited `[S6]`. A PostgreSQL integration test also checks prompt version,
conflicting evidence and citation mapping on temporary tables. All 390 offline
unit tests and 68 DB integration tests passed. No hosted call ran.

The authorized live repeat is recorded above.

## Live SC01 schema inspection — 2026-12-04

The owner authorized one real Enhanced run with both sandbox states. Hybrid
discovery ranked `inspect_table_schema` first and `get_replica_lag` second.
`gpt-6-luna` called only `inspect_table_schema` with `atlas_app.orders`.
The tool's SQL result reported `timestamp without time zone` for `created_at`
and reached the answer as `[S6]`. The answer correctly reported that value and
the differing reference DDL (`timestamptz`, `[S1]`), then concluded with the DDL
type. SC01 asks for the sandbox schema, so the answer is only partially correct.
Both citations passed the label check.

The saved report and permanent trace agree. The two hosted calls used 5,132
input and 85 output tokens (5,217 total). One trace and ten spans were added.
This run remains the baseline for the follow-up prompt check. See the
[live check](TABLE_SCHEMA_TOOL.md#live-sc01-check).

## Tool catalog and schema selection audit — 2026-12-04

Verified both imported collections against their saved artifacts on revision
`0005`. Replayed the saved T32 query vector. The v1.0.0 runtime filters the
planned schema card, while the v1.1.0 runtime ranks it first when both states
are bound. A temporary audit queried the selected state and verified the
`created_at` type. It made no hosted calls.

The CLI now rejects a schema-state request with the old index before model
loading. The selector also recognizes `schema.table.column` in question or
document text as evidence for its `schema.table` argument. Both fixes were
checked with the local DB. All 390 offline unit and 67 DB integration tests
passed. The later opt-in Luna check is recorded above.

## Schema inspection in Enhanced — 2026-12-04

Enhanced binds `--schema-state-id` in `enhanced_tools_v3` and can also bind a
replica state for the same question. The schema card is enabled in
[catalog v1.1.0](../data/tools/catalog_v1_1.json). Its separate tool index is
imported, with all ten vectors identical to the original collection. The v1.0.0
collection and its pinned discovery questions remain available.

On SC01, real local retrieval/reranking returned five accepted document chunks.
Schema inspection ranked first and replica lag second. A stubbed selector chose
schema inspection. Actual SQL returned `timestamp without time zone`; the
stubbed answer cited the tool as `[S6]` and passed citation validation. The
trace used temporary tables. No hosted requests ran. All 388 offline unit
tests and 67 DB integration tests passed. See [the check and its scope](TABLE_SCHEMA_TOOL.md#enhanced-verification).

The later opt-in SC01 check with the real selector and answer model is recorded above.

## Schema-inspection migration and fixture deployment — 2026-12-04

Applied Alembic `0005` and imported one state (`atlas-schema-v1-a`) with metadata
for three tables. All three permanent read-only results match the pinned fixture
exactly. Five development cases match the returned evidence, including
`not_found` for the absent table. The missing-table-name case rejected an
unsupported tool argument at validation. An identical reimport preserved the
fixture, and all 66 DB integration tests passed again. Row counts and content
hashes match for the nine existing data tables. No model calls ran.

See the [contract and storage verification](TABLE_SCHEMA_TOOL.md#storage-and-verification).

## Schema-inspection SQL and tool lookup — 2026-12-04

Prepared raw-SQL migration `0005`, a transactional fixture importer, and the
read-only `inspect_table_schema_v1` callable. A metadata row stores each frozen
state with JSONB keyed by qualified table name. Temporary-table tests verified
the reference lookups, exact state boundaries, missing-input validation, import
rollback and tool trace output. All 385 offline tests and 66 DB integration tests
passed, along with Ruff `F` and both Alembic SQL previews. No model calls ran.

The application DB was at `0004` during these preparation checks. Deployment is
recorded above. See the [implementation](TABLE_SCHEMA_TOOL.md#storage-and-verification).

## Schema-inspection contract and development data — 2026-12-04

Prepared the [read-only contract](TABLE_SCHEMA_TOOL.md), a frozen Atlas schema
fixture with three tables and six separate development cases. The fixture's
`atlas_app.orders.created_at` differs from the type in the Atlas query catalog,
so a development check can distinguish deployed metadata from document evidence.
The cases cover column type, nullability/default, foreign keys, a document/tool
comparison, an absent table and a missing table name. Offline checks verified
fixture/source hashes, all six reference cases and the existing selector's
argument grounding. All 382 offline unit tests passed.

The 32-question discovery and 120-question document sets are unchanged.

## Enhanced generates directly from assembled sources — 2026-12-03

The owner removed E9 from Enhanced runtime. The 0.95 gate still controls
document context. Tool-enabled `enhanced_tools_v2` assembles accepted chunks
and tool results, then calls `gpt-6-luna` directly. Empty sources return a fixed
abstention. When sources are incomplete or a tool result is unavailable, the
answer prompt handles missing facts. Citation validation follows completed
answers. The live runner defaults to `threshold`. Document-only `baseline` and
the saved-ranking checker experiments remain available.

The diagram shows E8 feeding generation and labels the response as an output.
The supervisor briefing and notes reflect v2. The recorded v1 demo remains
historical. Offline unit tests (382) and DB integration tests (62) passed.
Broader live answer-quality comparison is pending. The next tool increment
remains the schema-inspection contract and fixture.

## Enhanced terminal answer output — 2026-12-03

The P07 run completed and saved a cited answer, but the terminal showed only
progress and the report summary. Enhanced now prints answers and normal
abstention messages alongside progress on stderr. Stdout still carries the JSON
summary. Failed responses remain in the report for inspection. The 46 focused
Enhanced tests passed. The local demo verifier can check changed source paths
against the recorded commit so the historical run remains verifiable.

## Recorded Enhanced demo — 2026-12-03

Prepared the [two-page real-run demo](presentations/enhanced-demo/README.md), with
Turkish explanations, unchanged runtime values/full DB IDs, two PNG pages,
an expanded walkthrough and complete captured JSON embedded in the PDF.
The old 2 December trace lacks the complete pre-fusion lists, so one new,
single-question run captured them with pass-through observers around the
unchanged application functions.

Question: `What replay lag is recorded for atlas-replica-01?` Run
`enhanced-tools-20261203T170254658518Z`, trace
`507d41c4-067b-4f12-9172-4e8ad88e1d61`. Dense/full-text each returned 20 records;
RRF's union had 25 unique chunks, its first 20 were reranked, and five were kept.
The 0.95 document gate passed at 0.998285961520812. One native tool selection
called `get_replica_lag`; actual SQL returned 12.0 seconds from
`atlas-lag-v1-b-01`. Sufficiency passed and the answer cited only tool source S6.

Read-back and offline checks verify full candidate/text/ID preservation, RRF
arithmetic, all twenty scored pairs, selected five, exact tool results, quotes,
prompts/responses and citation output. Eight data-table fingerprints are
unchanged. The run added one trace/twelve successful spans (totals 32/105),
used three hosted calls and 6,731 input + 167 output = 6,898 tokens, and took
32.690417249687016 seconds excluding separately recorded model loads.
Application source/configuration and prior runs are preserved.

The two PDF pages were visually reviewed; all 25 complete IDs and displayed
scores match the capture. Both embedded JSON attachments match their files
byte-for-byte. Renderer/capture/verifier Ruff `F`, local links, ignore rules and
`git diff --check` pass. The full application test suites were not repeated.
Audit/data: `docs/presentations/enhanced-demo/verification.json` and
`captured-run.json`; `artifact-validation.json` also records fresh exact DB
read-back and final PDF/image/attachment checks. Original report:
`outputs/answers/enhanced-tools-20261203T170254658518Z.json`.
**Next:** owner review of the demo; engineering remains the proposed
schema-inspection contract/fixture/dev cases.

## Local Turkish project narrative — 2026-12-03

Added the owner-requested [Turkish narrative](presentations/proje-anlatimi-tr.md)
under the Git-ignored presentation folder. It explains completed work, corpus
choices/Atlas, ingestion/chunking, models/storage, retrieval/reranking, development
metrics/results, tools, evidence/citation checks, tracing and remaining work.
It has no timed sections and is local discussion support, separate from the
English system/corpus and earlier English speaking notes. Source facts and links
were checked; no runtime code, experiment setting, model/API/DB call changed.
**Next:** owner review of the narrative; the engineering next step remains the
proposed schema-inspection tool contract/fixture/dev cases.

## Runtime pipeline visual revision — 2026-12-03

The owner requested a self-contained, easier-to-present diagram. Revised the
existing [pipeline](presentations/2026-12-02/runtime-pipeline.pdf) with blue
Simple, teal Enhanced and purple Agentic lanes, matching arrows, prominent
headers and explicit implemented/planned labels. Replaced terse code references
with explanations of each action, input, method and output. A named document-tool
bracket explains the search/merge/rerank scope; gate continuation, tool-only
evidence, joint sufficiency, abstention and actual citation checks are described
in the picture. Speaking-note navigation and the package README match the
revised diagram.
The input box now says only "The user asks a question in English", without
requesting a resource name or using an Atlas replica example.
The current presentation sources now use the full configured model identifiers:
`nomic-ai/nomic-embed-text-v1.5`, `Qwen/Qwen3-Reranker-4B` and `gpt-6-luna`.
The briefing PDF and diagram exports were rebuilt for this naming correction.
Chunk terminology and citation labels are now explicit: example chunks C1/C2/C3
receive answer-local labels [S1]/[S2]/[S3], while stored chunk IDs remain unchanged.
Simple step tags are now DENSE SEARCH / ANSWER INPUT to avoid confusion with
citation labels. The formatter's mapping was checked directly without model calls.
The final-validation panel now states Simple/Enhanced scope and planned Agentic
reuse, completed/nonempty response checks, valid/unknown citation examples,
missing-citation and factual-support limits, and error preservation without retry.
Speaking notes distinguish this Python check from pre-answer Luna sufficiency.

One vector PDF page and 6600 x 5220 PNG were rendered and visually inspected,
including enlarged Enhanced/validation details. SVG parsing, character bounds,
renderer Ruff `F`, local links and `git diff --check` pass. Previous artifacts
are backed up in the local audit directory. No application code/settings,
model/DB/API calls or experiment changes. The validation explanation was checked
with 38 focused offline citation/Simple/Enhanced/tool-workflow tests, all passing;
the full application suites were not repeated.
Audit: `outputs/validation/runtime-pipeline-revision-20261203/verification.json`.
**Next:** owner review of the clearer diagram; engineering scope remains unchanged.

## Supervisor briefing package — 2026-12-02

Prepared [current materials](presentations/2026-12-02/README.md): a three-page
English summary PDF/editable Markdown, 16-minute speaking notes plus four minutes
for questions, and one runtime-only pipeline exported as SVG/PNG/PDF. The talk
covers corpus rationale/Atlas, snapshots/parsing/chunking, Nomic/pgvector, Simple/
Enhanced/tools, tracing, six metrics, measured development results and remaining
Agentic/router work. The diagram excludes preparation/evaluation and distinguishes
manual entry, the planned router, built stages and open design choices.

All PDF pages were rendered/visually inspected; the briefing is three pages and
the diagram one vector page. The 5400 x 3930 PNG and SVG parsed successfully;
renderer Ruff `F`, local links and `git diff --check` pass. Source counts, ranking
figures and live-case outcomes were checked against saved manifests/reports.
No application code/settings, model/DB calls or experiment results changed;
application suites were not rerun. Audit: `outputs/validation/supervisor-presentation-20261202/verification.json`.

**Presentation next:** owner review, starting with the pipeline and then the brief/
notes; rehearse the estimated 16-minute script. The engineering next step remains
the proposed schema-inspection contract/fixture/dev cases below.

## Implemented

| Area | Current state |
| --- | --- |
| Sources | Eight PostgreSQL 18 HTML snapshots/113 chunks imported; original four sources preserved |
| Synthetic sources | Atlas v1/v2 preserved separately; six expanded Atlas snapshots/38 chunks embedded in the shared index |
| Parsing | Selected expansion scope: eight PostgreSQL + six Atlas sources, 638 blocks; four original HTML outputs reused |
| Chunking | Expanded scope: 552 content blocks → 151 saved chunks (113 PostgreSQL/38 Atlas); target 512 / ceiling 1024; maximum 822; original 49 unchanged |
| Embedding | Pinned local Nomic; normalized 768-dimensional vectors; shared fourteen-snapshot index has 151 vectors |
| Database | Applied Alembic `0004`; ten tool vectors imported separately; 18 snapshots, 175 chunks, four document indexes/224 vectors, 31 traces/93 spans, five replica-lag states/four observations (verified 2026-12-02) |
| Retrieval | Dense, English OR full-text and equal-weight RRF (`k=60`, 20 candidates/method); live `retrieve_reranked()` verified on P05 with exact saved-order/score parity; Simple remains dense with `limit=5` |
| Document tool | `search_documents_v1`: query-only bound interface, called by Enhanced's fixed Python path; tool span owns hybrid/reranking children; Agentic registration pending |
| Replica-lag tool | Deployed with five states/four observations; integrated into bounded Enhanced selection/execution and joint evidence checks; model-stub/real-SQL tests pass |
| Tool-enabled Enhanced | Four real Luna/SQL checks pass: mixed evidence, tool-only, NULL measurement and missing record; both missing-data cases abstain without generation |
| Tool catalog | Ten cards, two enabled/eight planned; 32 tool-retrieval dev references (v1.1.0); discovery tested separately from execution |
| Tool embeddings | Ten Nomic 768-dimensional vectors imported immutably; dense/full-text/RRF retrieval implemented with at most three enabled candidates by default |
| Tool discovery | All-ten-card diagnostic: full required-set @3 is 27/30 dense, 26/30 full-text, 28/30 RRF; two no-tool cases ungraded; T16/T17 miss `search_documents` at rank four |
| Reranker runtime | Selected Qwen4B: 120 questions/2,400 pairs verified, batch one, 43.69 s/question; full support @5 improves 82/100 to 92/100. Latency accepted; Enhanced live runner checked on P07/P30/P19 |
| Evidence checks | Four document-only controls preserved; tool-enabled Enhanced applies 0.95 only to documents, then checks documents + actual tool results together |
| Diagnostics | Schema 4 / `annotated-evidence-v2`: all six quality metrics at 5/10/20, answerable-only means, separate negatives and manual-review candidates; elapsed time retained |
| Expanded comparison | Same saved dense/full-text/RRF rankings rescored with v1.8 references; full support @5: 83/65/82 of 100; @20: 88/95/100. Original v1.7 scores preserved; relevance review is not exhaustive |
| Tracing | Prior document-only checks preserved; four tool-enabled live runs add four traces/44 spans, independently read back |
| Generator | Luna client, source-linked context and `answer_v1`; Enhanced P07 answer matches both names with S1, P30/P19 abstain through checker/gate |
| Answer validation | Shared `citation_labels_v1` in Simple/Enhanced, with `answer_citations` spans; unknown labels fail while raw answers remain intact; semantic grounding remains open |
| Answer runners | Simple/LLM-only plus Enhanced; Enhanced supports repeatable IDs/all, one model load, exact index scope, separate outcomes and partial reports on errors |
| Live Simple batch | P01–P06 completed; editorial review: P01/P02/P04/P06 meet recorded requirements, P03/P05 partial |
| LLM-only control | Live PostgreSQL and Atlas pairs completed; raw-question-only inputs verified, with one LLM span per question |
| Questions | Expanded dev version 1.8.0 refines twelve annotations; same 120 raw questions, groups, source pins and twenty negative records; all prior versions preserved |
| Changed evidence | P08 is unchanged across v1/v2; fresh Simple answers follow the source limit, 5 → 8 seconds, with supporting citations |

Nomic revision: `e9b6763023c676ca8431644204f50c2b100d9aab`, CPU float32,
1024-token application limit. Committed indexes:

- PostgreSQL, 49 vectors: `nomic-d4a8ebdbce1253c45ea50734d984a14a6258d9f1e7a332fd56964011eb886447`.
- Atlas, 12 vectors: `nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf`.
- Atlas v2, 12 vectors: `nomic-5710f4359df83e693a0d994cbf59c45d6ebe9b08695f0ff4d9f75ec062825a55`.
- Expanded shared scope, 151 vectors: `nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1`.

Keep pinned questions/snapshots/chunks/index unchanged when comparing workflows.

## Live NULL/no-row checks — 2026-12-02

The owner-authorized follow-ups reused the exact state-b field-lookup question,
changing only the selected observation state. Both document gates again rejected
at max Qwen **0.665411**, leaving zero documents. Actual lag calls returned
`unavailable`/NULL for state d and `not_found` for state e. Luna sufficiency
returned **partial / insufficient**, respectively. Both workflows abstained
normally, with no final generation or citation check. Neither fabricated a
numeric lag, replaced NULL with zero or reused another state's value. Detailed
reasons/quotes remain in traces; the user sees the fixed insufficient-evidence response.

Four hosted requests total; **2,449 input/385 output tokens**. Question times
excluding loads: **29.08/30.14 s**. Two successful traces/twenty successful
spans; totals **31/93**. Independent read-back verifies exact requests/responses/
usage, actual results, literal quotes, source scope, stage order/parents and
skipped generation. Eight non-trace tables and prior traces/spans are unchanged;
protected inputs and runtime code match their original hashes. No application
code/settings/migration changed or suite rerun. The read-only verifier passed.

Reports: `outputs/answers/enhanced-tools-20261202T202337899288Z.json` (NULL),
`outputs/answers/enhanced-tools-20261202T202435216278Z.json` (no row).
Audit/verifier: `outputs/validation/enhanced-unavailable-live-20261202/`.
[Detailed results](ENHANCED_TOOLS.md#live-nullno-row-checks--2026-12-02).
These are targeted development checks, not general answer accuracy.
**Next proposed increment:** prepare `inspect_table_schema` contract, frozen
fixture and separate dev references; keep the card planned until implementation.

## Live tool-only Enhanced — 2026-12-02

The owner requested a no-document check. A raw question asks for stored
`observation_id`, `observed_at` and `replay_lag_seconds` for `atlas-replica-01`.
The normal document search/reranker ran once; max Qwen **0.665411** rejected
all five candidates at the unchanged **0.95** gate. Context was not manually
emptied. Luna selected `get_replica_lag` without document sources. Actual SQL
returned the state-b record; joint sufficiency accepted four literal S1 quotes.
The final answer correctly reported the observation ID, time and **12 seconds**,
identified the frozen state and cited **S1**, the only supplied source.

Three hosted requests, **1,852 input/243 output tokens**. Execution **31.25 s**
excluding loads; reranking **26.04 s**. Independent read-back verifies tool-only
checker/answer inputs, exact prompts/responses/usage, actual result, citations,
stage order and parents. One new trace/twelve successful spans; totals **29/73**.
Eight non-trace tables, all older traces/spans and protected inputs/runtime code
are unchanged. No application code/settings/migration changed or suite rerun.

Report: `outputs/answers/enhanced-tools-20261202T201803089713Z.json`.
Read-only verifier/audit: `outputs/validation/enhanced-tool-only-live-20261202/`.
[Detailed result](ENHANCED_TOOLS.md#live-tool-only-check--2026-12-02).
This is targeted execution coverage, not general accuracy or a paired quality
comparison with the differently worded first question.
The subsequent NULL/no-row checks above complete this checkpoint's next action.

## Live tool-enabled Enhanced — 2026-12-02

The owner-authorized [prepared command](COMMANDS.md#tool-enabled-enhanced-rag)
completed on real Nomic/Qwen/Luna. Question: `What replay lag is recorded for
atlas-replica-01?`, state `atlas-lag-v1-b`. Document search ran once; maximum
Qwen **0.998286** retained five chunks. Luna selected `get_replica_lag` with
the exact replica ID. Actual SQL returned **12.0 seconds**; joint sufficiency
accepted its S6 evidence and the final answer cited S6, identifying the value
and observation as synthetic. Literal quotes and final citations passed.

Three hosted requests used **6,743 input/171 output tokens**. Question time
was **31.81 s**, including **21.94 s** reranking, excluding **4.15/21.96 s**
Nomic/Qwen loads. Fresh read-back verifies exact prompts/responses/usage,
call IDs/results, stage order and parent links: **one new trace/12 successful
spans**, totals **28/61**. Eight other tables, old traces/spans and protected
inputs/code hashes are unchanged. No application code or migration changed;
application suites were not repeated. The independent read-only verifier passed.

Report: `outputs/answers/enhanced-tools-20261202T200843222560Z.json`.
Audit/verifier: `outputs/validation/enhanced-tools-live-20261202/`.
[Detailed result and limits](ENHANCED_TOOLS.md#first-live-check--2026-12-02).
This is one successful execution, not general accuracy. The live document gate
passed; the subsequent tool-only check above verifies rejected-document behavior live.
The subsequent NULL/no-row checks above also complete this checkpoint's follow-up.

## Tool-enabled Enhanced implementation — 2026-12-02

The owner confirmed the flow in [ENHANCED_TOOLS](ENHANCED_TOOLS.md). Document
search runs once. A maximum selected Qwen score below 0.95 removes document
context only; tool discovery/selection/execution continue. A pass retains all
up-to-five chunks. `search_documents` is excluded from both additional-tool SQL
rankings before limits, so it cannot be called again.

One Luna native function-selection pass proposes zero to three distinct calls.
Python validates the whole batch before dispatch. Currently `get_replica_lag`
is the only executable additional capability; eight cards remain planned.
Calls execute in selection order, without dependent-call replanning or concurrency.
Joint sufficiency runs after actual results and supports tool-only answers.
Literal quotes and final citation labels use shared document/tool source IDs.

The runner accepts paired `--tool-index-id`/`--replica-state-id` and a raw
`--question`; historical document-only controls/reports remain unchanged.
New prompts are `tool_selection_v1`, `sufficiency_tools_v1`, `answer_tools_v1`.
Tracing records discovery, native calls, argument checks, actual results and
joint assessment separately. [Commands](COMMANDS.md#tool-enabled-enhanced-rag).

**392 offline tests, 62 DB integration tests, Ruff `F` and locked CLI help passed.**
DB checks use temporary tables, actual tool SQL and stubbed models. Ten public
table fingerprints and eight protected inputs are unchanged. No hosted request,
Nomic/Qwen inference, migration or permanent trace write ran.
Audit: `outputs/validation/enhanced-mixed-evidence-20261202/verification.json`.
The subsequent live check above completes this increment's next action;
broader answer-quality evaluation is pending.

## Hybrid tool retrieval — 2026-12-01

[`tool_retrieval.py`](../src/rag_workflow_lab/tool_retrieval.py) validates the
collection profile, embeds raw question text once, reads up to ten cards per
method and applies shared equal-weight RRF (`k=60`) by tool name. The public
`retrieve_tools()` API returns at most three distinct cards with schema/status
and ranking provenance. Both raw-SQL queries filter enabled tools before limits.
Planned descriptions require explicit diagnostic opt-in. The document RRF helper
now accepts an identity field; its default/document behavior is unchanged.

The [checker](../scripts/check_tool_retrieval.py) reuses the exact document-checker
dependency lock. It verifies all stored metadata/float32 vectors against the
pinned artifact before model load and runs in a read-only repeatable-read
transaction with model socket connections blocked. It records query vectors,
component rankings, candidate sets, metrics, timings and source/code/runtime pins.

The 32-question all-ten-card diagnostic completed: thirty tool-required cases
and two no-tool cases. Full required-set @3: **27/30 dense, 26/30 full-text,
28/30 RRF**. Macro required-tool recall: **95.00% / 90.56% / 96.67%**.
RRF misses T16/T17 because `search_documents` is fourth; their DB tools are
second/first. All seven multi-tool cases have full coverage. The two no-tool
questions return candidates but receive no recall grade. Selection/argument
correctness, tool execution and answer quality were not measured.

Raw report: `outputs/tool_retrieval/tools-20261201T195352180824Z.json`.
Audit: `outputs/validation/tool-retrieval-20261201/verification.json` independently
checks cosine distances, RRF scores/order and metrics. Four saved-vector runtime
replays confirm enabled-only output. Ten public-table fingerprints and eight
protected inputs are unchanged. Nomic loaded once; 32 query embeddings, no Qwen,
hosted request, tool execution, migration or DB write. Load: 34.13 s; all three
methods together: 42.46 ms/question after model load in this single local run.
**372 offline tests, seventeen tool DB tests and Ruff `F` passed.**

The subsequent 2 December integration resolves the overlap by excluding completed
document search from additional-tool slots. Preserve this original all-card
report and references; it is not a score for the new integrated workflow.
See [guide](TOOL_RETRIEVAL.md) and [commands](COMMANDS.md#check-tool-retrieval).

## Tool-embedding import — 2026-12-01

[import_tool_embeddings.py](../scripts/import_tool_embeddings.py) validates the
saved artifact against the pinned catalog and current Nomic embedding profile
before connecting. It checks complete card membership/order, text/prefix/input
hashes, status/version, model/task, token range and finite normalized vectors.
[`save_tool_embeddings()`](../src/rag_workflow_lab/store.py) uses parameterized
raw SQL, accepts identical rows and rejects conflicts/unexpected collection
members. The script owns one transaction; failures roll back the whole batch.

All **ten rows** are committed: two enabled/eight planned, 768 dimensions.
Collection ID: `tools-c7699f065b869e33014bec6d2e827d8e37ba362f8e007cac8b134f6c30c34be0`.
It derives from the source artifact SHA-256, without changing document indexes.
Fresh read-back matches every metadata field and float32 vector. A second CLI
import preserves all content and the ten-row count. Nine other public-table
fingerprints and eight protected input files are unchanged; DB stays `0004`.
No model, hosted request or tool execution ran. Audit:
`outputs/validation/tool-embedding-import-20261201/verification.json`.

**357 offline tests, nine tool schema/import DB tests and Ruff `F` passed.**
DB tests use temporary tables and cover immutable repeats, rollback, conflicts
and collection isolation. The existing downgrade test now compares table OIDs,
so temporary-table name shadowing does not cause a false failure after deployment.

The subsequent retrieval increment above completes this checkpoint's next action.
Runtime candidates remain enabled-only; the ten-card diagnostic includes planned
descriptions without executing them.
See [commands](COMMANDS.md#import-tool-embeddings).

## Tool-embedding migration verification — 2026-12-01

The owner applied `0004` from the terminal. A fresh read-only check confirms
`0004 (head)` and an empty `public.tool_embeddings` table. All 19 columns,
NOT NULL flags, `vector(768)`, the `(index_id, tool_name)` primary key and ten
CHECK constraints match the migration; there are no document-table foreign keys.
The eight prior application-table fingerprints/counts match the preparation
audit. Only Alembic's revision changed and the new empty table was added.
Audit: `outputs/validation/tool-embedding-migration-0004-applied/verification.json`.

No migration was rerun, data imported or model called during verification.
Only documentation changed; application tests were not repeated.
The subsequent importer/run above completes that checkpoint's next action.
Hybrid tool retrieval and the first 32-question diagnostic are now complete above.

## Tool-embedding schema preparation — 2026-12-01

Prepared [migration 0004](../migrations/versions/0004_create_tool_embeddings.py),
following `0003`. It creates one `tool_embeddings` table with a row per
`(index_id, tool_name)`: card/input text, schemas, status/version, catalog/model
provenance, hashes, token count, settings and `vector(768)`. No document-table
foreign keys or application queries change. Downgrade drops only this table.
See the [storage map](TOOL_CATALOG.md#storage-migration--2026-12-01).

**350 offline tests, four temporary-table DB tests and Ruff `F` passed.**
The new DB tests cover definition/vector round-trip, per-index uniqueness,
enabled/planned filtering, invalid metadata/dimensions and isolated downgrade.
Upgrade/rollback SQL previews are under
`outputs/validation/tool-embedding-schema-0004/`.
At that preparation checkpoint the DB was **0003** and `public.tool_embeddings` absent.
All nine existing public-table fingerprints/counts are unchanged.
Repository head was **0004**, prepared but **not applied**. No vector import,
model call, retrieval change or new dependency ran.

The owner subsequently applied `0004` and the saved vectors were imported,
verified above. Retrieval and its first diagnostic are now complete above.

## Tool-reference extension — 2026-12-01

At the owner's request, [tool references](../data/evaluation/dev/tool_retrieval_questions_v1.json)
now contain **32 questions**, dataset version **1.1.0**. T32 asks for the deployed
`atlas_app.orders.created_at` data type and requires `inspect_table_schema`.
The original T01–T31 records are unchanged. Counts are 4 document-only, 10
single-tool, 6 document-plus-tool, 7 multi-tool, 3 missing-input and 2 out-of-scope.
Catalog bytes and saved card embeddings are unchanged; no re-embedding is needed.
Catalog/reference validation and all 350 offline unit tests passed.
Migration `0004` was subsequently prepared above; storage import and retrieval
evaluation on the 32 references remain pending. No migration or DB operation
ran for the question extension itself.

## Local tool-card embeddings — 2026-12-01

[embed_tool_catalog.py](../scripts/embed_tool_catalog.py) reuses the existing
Nomic adapter and the embedding smoke's exact dependency lock. It validates the
catalog, checks every complete input before inference, loads the checksummed
local model once and writes to a fresh output directory. Only `card_text` plus
one `search_document: ` prefix is embedded; status/version stay metadata.
All ten cards are included for diagnostics, with eight still planned.

The real offline CPU/float32 run produced ten distinct 768-dimensional vectors.
Inputs contain 94–161 tokens, including prefix/special tokens, below the existing
1024-token limit. Native complete/forward token checks prevent truncation;
finite values, unit norms, exact prefixes and input hashes pass read-back checks.
Model load/integrity check: 35.74 s; ten-card preflight/embedding: 1.23 s.

Artifact:
`outputs/tool_embeddings/20261201T152133823698Z/tool_embeddings.json`.
It includes tool names/versions/statuses, card and embedding text, input hashes,
token counts/vectors, catalog/config hashes, model revision/manifest/settings,
dependency versions, Git/code/lock hashes and timings. Audit:
`outputs/validation/tool-card-embeddings-20261201/verification.json`.

**350 offline unit tests and Ruff `F` passed.** Tests cover all-card inclusion
without tool execution, prefix/input identity, oversized-card rejection before
any encoding, provenance, existing-output preservation and partial-run failure.
Eight protected catalog/reference/config/adapter files are unchanged. Inference
ran with socket connections blocked; no DB, tool call, query embedding,
retrieval measurement, Qwen or hosted request ran.

**Subsequent storage:** migration `0004` is now applied and verified above.
The saved artifact is now imported and its first 32-question retrieval diagnostic
is complete above. Reuse the saved vectors; runtime candidates
must stay enabled-only. Planned-card diagnostics do not execute planned tools.
The role of `search_documents` in Enhanced's candidate set remains open.

## Resume verification — 2026-12-01

Checkout is clean at `e022393` (tool catalog/retrieval-reference increment).
Fresh catalog/reference validation passed: ten cards, two enabled/eight planned,
31 questions, matching catalog SHA-256 and nonempty `card_text` inputs.
Read-only DB verification confirms revision `0003`, 175 chunks/224 vectors and
five replica-lag states/four observations. Prior test totals below are dated
evidence; no unit suite, embedding model or hosted API was run for this refresh.

The subsequent embedding increment above completes that resume checkpoint's
next action. The subsequent storage/discovery increments above also complete
the separate tool index and its first retrieval diagnostic.

## Tool catalog and retrieval references — 2026-11-29

At the owner's request, the versioned [catalog](../data/tools/catalog_v1.json)
contains cards for **all ten** candidates, not only the first six. Each card has
a name, version, stage, status, purpose, use conditions, examples, a strict input
schema and output fields. Only the two implemented tools are `enabled`; a check
requires their version/input schema to equal the code definitions. The other
eight are `planned`, with draft schemas and no fixtures or implementation.
[`tools/catalog.py`](../src/rag_workflow_lab/tools/catalog.py) validates cards and
defines the retrieval text (`card_text`). It embeds purpose, use conditions,
argument descriptions and examples, but not status, schemas or outputs.

[Tool-retrieval references](../data/evaluation/dev/tool_retrieval_questions_v1.json)
v1.0.0 pin the catalog hash. They contain 31 questions: 4 document-only, 9 single-tool,
6 document-plus-tool, 7 multi-tool, 3 missing-input and 2 out-of-scope.
Required tools (at most three), optional tools, missing arguments and rationales
are evaluation data. There are no reference answers. Every catalog tool is
required at least twice. A validator rejects copied card examples, unknown
tools, case-type mismatches and stray missing arguments.

**344 offline unit tests and Ruff `F` passed.** No model, DB, API or embedding
work ran. v1.8 and the replica-lag cases are unchanged. Planned cards can be
embedded for a retrieval diagnostic, but runtime candidates stay limited to
enabled tools. Whether Enhanced's tool search includes `search_documents` is
still open. Local card embeddings were subsequently produced on 1 December.
Next persist a separate DB tool index and measure Recall@3/full-set coverage on
these references against an all-tools baseline, before connecting the selector.

## Tool selection decision — 2026-11-29

The owner approved separate document/tool hybrid retrieval, with **five document
chunks and at most three distinct enabled tool candidates**. Luna then selects
relevant candidates and arguments once; Python validates and executes calls.
Zero selected tools is valid. This supersedes the five-tool-candidate proposal.
The planned catalog has at most ten tools. The
[catalog design/research note](TOOL_CATALOG.md#tool-retrieval-and-invocation--2026-11-29)
records primary-source findings from ToolLLM, ToolRet, ReWOO and workflow/agent
guidance. Enhanced's control flow stays bounded, with no observation-driven
replanning; this extends the earlier rules-only selection direction.

Recommendation: execute independent selected calls concurrently, initially one
call per selected candidate and up to three simultaneous calls; wait on explicit
dependencies. These execution budgets are proposals. Use separate read-only DB
connections, per-call traces and stable source ordering. Catalog schemas,
failure/dependency policy, the document gate's placement and final comparison
conditions remain open. Tool cards and retrieval dev cases are now prepared;
local card embeddings followed on 1 December. Next persist a separate DB tool
index and evaluate Recall@3/full-set coverage before selector integration.
No code, DB, model call or new runtime test changed in this decision
increment. Storage and discovery were subsequently implemented; the selector
and parallel executor remain unimplemented.

## Replica-lag deployment — 2026-11-29

The owner authorized the next deployment step. Applied migration **0003** and
ran [import_replica_lag.py](../scripts/import_replica_lag.py), committing five
states/four observations. A fresh read-only connection verifies the fixture
ID/version/hash/document-state metadata and all five tool results:

| Case | Recorded seconds | Tool status |
| --- | ---: | --- |
| RL01 | 3 | `available` |
| RL02 | 12 | `available` |
| RL03 | 5 | `available` |
| RL04 | NULL | `unavailable` |
| RL05 | No row | `not_found` |

All six existing corpus/index/trace table content fingerprints match their
pre-deployment values, not just counts. Counts remain 18 snapshots/175 chunks/
4 indexes/224 vectors/27 traces/49 spans. Fixture, case/v1.8 and reviewed runtime
code hashes also match. Tool verification used `writer=None`; no model calls or
new public traces were added. Seven session-local replica-lag DB tests passed
again after deployment. Audit and before-state:
`outputs/validation/replica-lag-deployment-20261129/verification.json` and `before.json`.
No application code changed in this deployment step.

**Next:** define Enhanced's fixed document-plus-tool evidence path: resource
resolution, invocation conditions, shared evidence format and gate/checker
behavior, then implement it without silently changing the document-only path.
Current answer runners do not invoke the DB tool yet.

## Replica-lag SQL/import/tool preparation — 2026-11-29

[Migration 0003](../migrations/versions/0003_create_replica_lag_tables.py) creates
`replica_lag_states` and `replica_lag_observations`. State metadata records the
fixture ID/version/hash and document state; measurements have a unique
state/replica pair, evidence ID, finite nonnegative seconds or NULL, and time.
[Importer](../scripts/import_replica_lag.py) validates the fixture before DB
access and imports in one transaction. Identical imports are accepted;
conflicting state metadata/measurements fail without overwriting records.

[store.py](../src/rag_workflow_lab/store.py) holds parameterized SQL;
[tools/database.py](../src/rag_workflow_lab/tools/database.py) exposes
`make_get_replica_lag(reader, state_id, *, writer=None, trace_id=None)`.
Only `replica_id` reaches the callable; the reader must be read-only and the
bound state must exist. Results match all five prepared cases. Optional tool
spans retain fixture/state provenance and exact outputs, including normal
missing data. No model call, threshold judgment or Agentic registration occurs.

**337 offline unit tests, 7 replica-lag DB tests, 7 existing tracing DB tests and
Ruff `F` passed.** The migration's DDL was replayed as session-local temporary
tables, covering constraints/downgrade, state isolation, idempotent import,
conflict rollback, NULL/no-row/zero, UTC output and trace round-trips.
SQL upgrade/downgrade previews and a before/after audit are under
`outputs/validation/replica-lag-implementation-20261129/`.

At the end of this preparation step the permanent DB remained **0002**, with
both replica-lag tables absent. The deployment above subsequently applied/imported them.
Counts remain 18 snapshots/175 chunks/4 indexes/224 vectors/27 traces/49 spans.
Fixture, five-case references and v1.8 dataset hashes are unchanged.
No hosted requests or local-model inference ran.

Deployment and permanent-table verification are complete, as recorded above.
Enhanced's document-only gate/checker and current runners remain unchanged.

## Replica-lag data and contract — 2026-11-29

[REPLICA_LAG_TOOL.md](REPLICA_LAG_TOOL.md) defines the next tool's single
resource input (`replica_id`) and exact result fields/statuses. The application
binds observation state and DB resources. Tool results report measurements,
not policy judgments; NULL values and absent records remain distinct.

[replica_lag_v1.json](../data/sandbox/replica_lag_v1.json) contains five explicit
states with 3/12/5/NULL/no-row observations. Four records have unique evidence
IDs and invented UTC timestamps. These are alternative synthetic states, not
live measurements. [Five dev cases](../data/evaluation/dev/replica_lag_questions_v1.json)
reuse one question template, pin fixture/document hashes and annotate expected
tool outputs plus criterion results. They are not independent held-out samples
and are not supported by the current document runners yet.

Offline checks verified state/record uniqueness, timestamps/units/numeric
validity, both source pins/sections, exact expected outputs, the inclusive
five-second boundary and NULL/no-row distinctions. All 99 protected existing
tracked code/config/corpus/dataset files are unchanged. Audit:
`outputs/validation/replica-lag-preparation-20261129.json`.
No application code, migration, DB import, model call or tool execution ran.
Prior unit/DB test counts below are historical; this artifact-only increment
used offline reference checks and local Markdown-link/diff checks.

The subsequent SQL/import/tool implementation is recorded above. The current
document-only gate/checker and 120-question dataset remain unchanged.

## Document-tool interface — 2026-11-29

[tools/retrieval.py](../src/rag_workflow_lab/tools/retrieval.py) now defines
`search_documents_v1`, its function schema and `make_search_documents(...)`.
The returned callable accepts only `query`; connections, index, embedder and
scorer stay application-bound. Enhanced calls it once before its existing
evidence checks. It returns up to five whole chunks with source IDs, headings
and component/reranker scores, excluding arbitrary metadata and gold fields.
The retrieval order/scores and checker/answer inputs remain unchanged.

Traced calls add `tool:search_documents`, with hybrid retrieval/reranking as
children. Arguments, bound index, version and exact returned chunks are saved;
root configuration records the definition and `fixed_python` selection. The
runner hashes the new module. There is no model-selected call, Agentic loop,
new model call, dependency, migration or corpus/dataset change.

**323 offline tests, 7 PostgreSQL tracing tests and Ruff `F` passed.** The DB
tests use temporary table clones and stubbed models; no public trace rows or
hosted requests were added. Offline parity checks cover ordering/ties, whole
text, prompts, scope restrictions, empty results and failures without retries.

The subsequent replica-lag contract/fixture preparation is recorded above.

## Shared tool catalog direction — 2026-11-29

The owner requests at least six tools and would like to explore ten. The
[proposed catalog](TOOL_CATALOG.md) defines six initial candidates plus four
diagnostic extensions, shared by Enhanced and Agentic. It separates catalog
size from actual calls/decision rounds and outlines a controlled six-versus-ten
comparison on common solvable questions. Exact contracts/count/budgets remain
open. This catalog-planning step itself added no tool, fixture or experiment;
the subsequent document-tool implementation is recorded above.

The current 120-question document set and prior results remain intact. New
tool observations need separately versioned questions because they can change
answerability. That planning increment changed only documentation; its prior
317 offline/7 tracing DB results were historical. The subsequent implementation
and current verification are recorded in the document-tool section above.

The first interface is now implemented. Lag observations are the next new
database capability; the other proposed tools still need concrete contracts.

## Shared citation-label validation — 2026-11-28

[validation.py](../src/rag_workflow_lab/validation.py) checks source membership
in completed Simple/Enhanced answers. It recognizes `[S1]`, adjacent citations
and comma/semicolon groups such as `[S1, S2]`; labels must match the supplied
source list exactly. Unknown labels produce `valid=false`, `ok=false` and an
error trace; Enhanced also returns `outcome="error"`. Raw answers/model status
and usage are preserved, with no source relabeling, retries or new API calls.

No-citation text passes this narrow check. It does not grade truth, source
entailment, missing citations or unsupported citation formats. Incomplete/empty
model responses and Enhanced's fixed gate/checker abstentions skip it, returning
`citation_validation=null`. LLM-only remains outside this source-based check.
Traced generated answers add a separate `answer_citations` span. A completed
LLM span can be `ok` while citation validation/root are `error`; unknown
usage/cost remain NULL. Both answer runners hash the new module and workflow
configuration records its version. Prompts, model settings and retrieval stay fixed.

**317 offline unit tests and 7 PostgreSQL tracing tests passed**, plus Ruff `F`.
The DB cases use temporary tables and stubbed models, covering valid/unknown
labels, skipped checks, raw-output preservation and stage status separation.
Offline replay of six saved Simple/Enhanced reports checks fourteen completed
answers: all fourteen have valid labels. Two fixed Enhanced abstentions are
skipped. Original report hashes are unchanged; audit:
`outputs/validation/citation-replay-20261128.json`. No hosted requests, local
model inference, migration or public trace writes ran for this increment.

The subsequent catalog direction above broadens planning to at least six tools.
Lag observations remain the proposed first implementation. Semantic grounding/
retry policy and broader answer evaluation remain open.

## Enhanced runner and live check — 2026-11-26

[run_enhanced_rag.py](../scripts/run_enhanced_rag.py) now loads cached Nomic and
native Qwen4B once, validates dataset/index scope before loading models or API
clients, reuses resources and always records traces. Its default policy is
`threshold_sufficiency`. Repeat `--question-id` for a small batch or explicitly
choose `--all`; hosted calls/trace writes require `--call-api`. Progress includes
each reranking candidate. Normal abstentions continue; operational errors stop
with prior results and a sanitized failure record preserved. The separate lock
reuses Simple's exact dependency resolution. [Commands](COMMANDS.md#enhanced-rag).

**304 offline tests passed**, including fourteen runner tests, plus Ruff `F`,
locked CLI help and the no-opt-in rejection path. One live three-question batch
then processed 60 candidate pairs and made three hosted requests:

| Question | Maximum Qwen score | Evidence decision | Hosted calls | Result | Question time |
| --- | --- | --- | --- | --- | --- |
| P07 | 0.999793 | sufficient | 2 | Correct `atlas_telemetry` / `atlas_app`, citing S1 | 32.82 s |
| P30 | 0.974043 | insufficient | 1 | No observed backup-run result; fixed abstention | 31.46 s |
| P19 | 0.906653 | score_reject | 0 | Gate skips Luna; fixed abstention | 63.87 s |

Batch question time was 128.14 s, excluding separate Nomic/Qwen load times
36.70/13.72 s. The three calls reported 5,522 input and 255 output tokens;
cost remains unknown in DB. A fresh read-only audit verified three `ok` traces
and twelve completed spans, exact prompts/responses/usage, source quotes,
parent links, selected IDs, code/dataset pins and unchanged corpus fingerprints.
Public totals are now 27 traces/49 spans. The P07 facts and conservative
negative outcomes were reviewed after generation; this selected sample is not
a general accuracy or latency result. No settings/references/migration changed.

Run: `enhanced-20261126T205344979041Z`; raw report:
`outputs/answers/enhanced-20261126T205344979041Z.json`.
Read-back audit: `outputs/validation/enhanced-live-20261126.json`;
verification source: `outputs/validation/verify-enhanced-live-20261126.py`.

The subsequent citation-label increment above is complete. Semantic grounding/
retry policy, fixed tools and the complete Enhanced workflow
remain open work; keep this run and previous baselines intact.

## Enhanced tracing connected — 2026-11-26

The [Enhanced answer function](../src/rag_workflow_lab/workflows/enhanced.py)
now optionally owns one trace using a separate autocommit writer. It records
hybrid retrieval, reranking, evidence validation and separate checker/answer
LLM spans. The checker is a child of evidence validation and is absent when
skipped. Inputs include full candidate passages, source/rank/score metadata,
model settings and exact prompts; outputs retain decisions, raw responses,
verified quotes and separate provider usage. Unknown usage/cost stay NULL.
See the [trace map](TRACING_PLAN.md#enhanced-workflow--2026-11-26).

Normal gate/checker rejection is a completed `ok` trace with an abstention.
Malformed output, incomplete answers and provider errors are operational
failures. Logging is required before each hosted request; logging failures
abort. Untraced calls, Simple behavior and the selected retrieval policy are
preserved. The shared reranking loop was extracted without changing scoring.

**290 offline unit tests and 7 PostgreSQL tracing tests passed**, plus Ruff `F`.
The new DB round trip covers five branches with real JSONB writes, timestamps
and parent links in session-local table clones. No public trace/corpus rows,
new migration, local model inference or paid API call were needed.

The subsequent runner/live-check and citation-label increments above are complete.
Semantic grounding, fixed tools and the complete Enhanced workflow remain pending.

## Enhanced answer generation connected — 2026-11-26

[Enhanced `answer_question()`](../src/rag_workflow_lab/workflows/enhanced.py)
now calls `prepare_context()` and honors its decision. Normal evidence rejection
returns a fixed English abstention without an answer call. Invalid checker output
returns an error with no answer; provider exceptions propagate without retry.
Accepted context uses the same `build_answer_input()`, `answer_v1`, Luna settings
and `generate_text()` as Simple. All five chunks retain their order and full text.

The result keeps retrieved chunks/RRF/reranker metadata, evidence decisions,
source labels, prompt/settings/hash and the separate checker/answer responses
and usage. `outcome` is `answered`, `abstained` or `error`; `ok` indicates
operational completion, not answer accuracy. At that stage generation checked
only completion/nonempty text; citation membership is now implemented above.
Semantic grounding remains open.

**280 offline unit tests passed**, including seven new Enhanced tests, plus
Ruff `F`. Tests verify zero calls below 0.95, one checker call on rejection and
two calls on sufficient evidence, independent controls, source preservation,
malformed checker output, incomplete answers and provider failures. No paid API,
DB, local model inference or migration ran. Simple behavior and prompts are unchanged.

The subsequent tracing and runner/live-check increments above are complete.
Fixed tools and the complete Enhanced workflow remain unfinished.

## Combined gate → checker implemented — 2026-11-26

`threshold_sufficiency` now composes the two checks in
[evidence.py](../src/rag_workflow_lab/evidence.py). A maximum below **0.95** returns
`score_reject` before model/client access. Passing keeps every selected chunk,
then requires `sufficient` plus valid source quotes. Partial, insufficient or
invalid checker output still blocks context. Independent controls are unchanged;
Enhanced `prepare_context()` accepts the new mode without another adapter.

The [saved-ranking runner](../scripts/check_evidence.py) exposes the mode. If all
selected gates reject, it requires no API key/flag and creates no SDK client.
If any pass, explicit `--call-api`, a key and generator settings are required
before processing. Gate decisions and skipped checks remain separate from
checker decisions/errors. [Commands](COMMANDS.md#compare-evidence-policies-on-saved-rankings).

**273 offline unit tests passed**, plus Ruff `F` and the locked CLI help/check.
Tests cover below-threshold zero calls, the exact 0.95 boundary, retention of
all five chunks, checker rejection/malformed output, provider failure without
retry, mixed batches and paid opt-in. A real offline P19 CLI run rejected at
0.906653, with `checker_called=false` and no checker settings/client.

All 23 recorded cases were replayed with model calls substituted by saved
responses: **14 allowed / 9 blocked**, matching sufficiency-only. P19's check
is skipped; the other **22 responses** are reused unchanged. A separate
gate-only replay on all 120 confirms 12 rejections/108 potential checker calls;
no checker results are invented for untested questions. There were **zero new
API calls**, no DB access, new retrieval/reranking, migration or final answers.

Audit: `outputs/validation/evidence-combined-20261126.json`; offline CLI report:
`outputs/evidence/evidence-threshold_sufficiency-20261126T201540745593Z.json`.
The next increment at that point was shared final-answer generation, now
implemented above. Tracing follows separately. Final thesis policy/evaluation remains open.

## Threshold decision and next increment — 2026-11-26

The owner confirmed **0.95** for the planned threshold → Luna sufficiency
sequence and explicitly accepts rejecting a question at 0.94. Compare the
maximum Qwen score of the top five with the cutoff. Below it, stop without
calling Luna; at or above it, send all five unchanged chunks to the checker,
then validate its source quotes. Preserve the three independent control modes.

At that decision point the constant was already 0.95 and the combined mode was
pending. The implementation above completes its branch and offline call-count
checks. Enhanced final-answer generation follows afterward. This decision did
not change earlier reports or freeze the thesis protocol; its original record
was documentation-only, before the implementation checks above.

## Quote alignment repaired offline — 2026-11-26

The owner authorized the next repair. `source_span_v2` in
[evidence.py](../src/rag_workflow_lab/evidence.py) preserves literal/whitespace
matching and adds narrow recovery for `**` markers and model-initial
capitalization. Recovery must find a unique span in the cited source; changed
words, numbers, negation, other punctuation, internal casing and source
substitution remain rejected. Actual source text is returned in
`verified_evidence`, while the parsed assessment and raw response stay unchanged.
This verifies attribution, not semantic entailment.

All **23 recorded responses** were replayed offline with identical inputs,
prompts/settings and raw outputs. The only changes against prior reviews are
**P36/P122: error → sufficient**. All twelve positive follow-up contexts now
pass; the two initial positives still pass and all nine negatives remain
blocked. Every one of **61 verified quotes** is a literal substring of its
cited source. No hosted call, new inference, DB access, migration or reranking
occurred. Original live reports and their failures are preserved.

**261 offline unit tests passed**, covering the two regressions and substantive
quote changes, wrong sources, ambiguous recovery, prefix removal and SQL
value/identifier casing. Audit/code/input hashes and full replay are saved in
`outputs/validation/evidence-quote-replay-20261126.json`.
See [repair details](EVIDENCE_CHECK_SAMPLE.md#offline-quote-alignment-repair--2026-11-26).
The subsequent threshold decision above adds the combined mode before wiring
Enhanced's shared answer-generation path; tracing follows separately. No final
thesis policy or held-out answer-quality result is selected.

## Twelve sufficient-context positives checked — 2026-11-26

The owner authorized four PostgreSQL, four Atlas and four combined questions.
Pre-call editorial review confirmed all twelve saved top-five contexts actually
support their questions, alongside full annotated coverage. Cases: PG
**P42/P93/P99/P100**, Atlas **P36/P46/P56/P107**, combined **P37/P48/P77/P122**.
Source pins, selection and expected decisions were frozen before calls; no
gold answers or editorial judgments entered Luna inputs.

All twelve responses completed and assessed context as **sufficient**. Runtime
allows **10/12**, recording two quote-validation errors: **P36** omits Markdown
bold markers in two S1 quotes; **P122** capitalizes `this` as `This` in an S3
quote. Both contexts are sufficient, but `whitespace_v1` correctly rejects
these nonliteral quotes under its current contract. Do not report either as a
model `insufficient` decision or silently turn it into a successful workflow pass.

After inspecting P36's local formatting error, the seven remaining independent
cases ran unchanged; P122 was last. Exactly twelve requests, no retries,
provider errors, source/prompt/policy changes, final answers, DB access or
reranking. Total **32.64 s**, mean **2.72 s**; **29,091 input / 1,734 output tokens**.
Full [results and limits](EVIDENCE_CHECK_SAMPLE.md#sufficient-context-positives--2026-11-26).

Offline audits verified input/source/code/report hashes, quote outcomes, group
counts and usage sums. Application code is unchanged; unit tests were not
repeated. Local selection, both run manifests and review are
`outputs/validation/evidence-positives-preflight-20261126.json`,
`evidence-positives-runs-20261126.json`, `evidence-positives-resume-runs-20261126.json`
and `evidence-positives-20261126.json` in the same directory.
At this stage the next action was the formatting-only quote repair; the later
section above records its versioned offline verification. Enhanced answer
generation remains pending.
No default policy or broader accuracy result is selected.

## Eight negative gate passes checked — 2026-11-26

The owner authorized the next diagnostic. Preflight selected exactly the eight
v1.8 unanswerable questions passed by maximum Qwen score >= 0.95: **P30, P39,
P40, P79, P80, P126, P128, P129**. Source state, saved top-five context, Luna
settings, `sufficiency_v1` and `whitespace_v1` were fixed before the calls.
Gold labels selected the diagnostic subset but did not enter model inputs.

All eight live responses returned **insufficient** and blocked generation;
baseline/threshold permit all eight. No schema, quote or provider error occurred.
Assistant editorial review confirms the missing observation/authority/measurement
in each selected context. Five quotes used the existing whitespace tolerance.
This demonstrates additional rejection on selected negatives, not overall
accuracy or a final-answer improvement. Full [results and limits](EVIDENCE_CHECK_SAMPLE.md#gate-passing-hard-negatives--2026-11-26).

Eight calls reported **15,815 input / 1,183 output tokens** and took **19.20 s**
in total, mean **2.40 s** (1.79–3.52). No further API verification, final answer,
new retrieval/reranking, DB access or migration occurred. Application code is
unchanged; the prior 254 unit tests were not repeated. Independent input/source/
prompt/code/report hashes, quote/schema checks and usage sums passed offline.

Local evidence: `outputs/validation/evidence-hard-negatives-preflight-20261126.json`,
`evidence-hard-negatives-runs-20261126.json` and `evidence-hard-negatives-20261126.json`
in the same directory. The manifest contains every raw report path.
The next proposed twelve-positive sample was subsequently authorized and
completed above, with actual context sufficiency reviewed before the calls.
Further paid calls require explicit opt-in.
No default policy is chosen; Enhanced answers and tracing remain pending.

## Luna sample completed and quote check repaired — 2026-11-26

After the owner replaced the expired key, all three authorized live requests
completed. Luna assessed **P07 sufficient, P05 sufficient, P19 insufficient**.
It quoted the Atlas identities, explained conditional index use/plan inspection,
and refused to transfer Atlas's five-second policy to Boreal. Full details and
raw paths: [first sample review](EVIDENCE_CHECK_SAMPLE.md).

The original P07 report passed validation. P05/P19 initially recorded operational
errors because the model replaced source line breaks with spaces in quotes.
The small `whitespace_v1` repair normalizes whitespace for comparison, retaining
the same source membership, wording, numbers and punctuation checks. Source
text and raw responses are preserved. All three unchanged responses passed an
offline replay of the updated checker: P07/P05 allow, P19 block. No new paid
call followed the repair. Prompt/model settings and benchmark inputs are unchanged.

The three calls took 4.73 / 3.23 / 2.03 seconds and reported 5,968 input plus
463 output tokens. No final answers, new retrieval/reranking, DB writes or
migration occurred. The gate and checker give the same three allow/block
decisions; this is implementation evidence, not comparative accuracy.

**254 offline tests**, Ruff `F`, replay input/response/source/hash checks passed.
Audit: `outputs/validation/evidence-sample-20261126.json`; original reports and
earlier auth failure are preserved. At this stage the proposed next sample was
the eight unanswerable gate passes; the later section above records its completion.
Enhanced answer generation and checker/reranker tracing remain separate
pending increments. The previous authentication block below is historical.

## Luna sufficiency sample attempted — 2026-11-26

The owner authorized the P07/P05/P19 live sample. P07's single sufficiency
request failed with `AuthenticationError` in 0.83 seconds, before any model
assessment or usage was returned. P05/P19 were not sent. The failure is an
operational error, not an insufficient-evidence decision or a checker result.

The command loaded the configured `.env` key correctly, with no shell override
or surrounding whitespace. A separate read-only model-metadata request confirmed
HTTP **401 / `expired_secret_key`**. No credentials were printed or saved.
The owner was asked to replace `OPENAI_API_KEY` locally; no automatic retry,
generation fallback, DB access or reranking occurred.

Saved local evidence:

- Failed P07: `outputs/evidence/evidence-sufficiency-20261126T190007781039Z.json`.
- Sanitized diagnosis: `outputs/validation/luna-auth-check-20261126.json`.
- Offline preparation: `outputs/validation/evidence-sample-preflight-20261126.json`.
  This records assistant editorial expectations, exact source quotes and both
  offline policies; it is explicitly not Luna output or a reference revision.

P07's selected context names both requested identities. P05's S2 explains
conditional B-tree skip scan and costs; S4 demonstrates EXPLAIN ANALYZE. The
latter is an unannotated alternative-support candidate, so the saved annotated
2/3 coverage must not automatically be interpreted as semantic insufficiency.
References and benchmark scores are unchanged. P19 supplies only an Atlas
policy; it cannot establish a Boreal limit. Baseline permits all three; the
0.95 gate permits P07/P05 and blocks P19. These remain offline gate decisions.

Source pins and editorial quotes passed read-only validation. Application code
was unchanged during this failed attempt, so unit tests were not repeated.
At that stopping point, replacing the key and retrying the sample was next.
The later completed sample above resolves this historical block.

## Evidence checks implemented — 2026-11-26

The owner approved the comparison after the alternatives review. New
[evidence.py](../src/rag_workflow_lab/evidence.py) and
[sufficiency_v1](../src/rag_workflow_lab/prompts/sufficiency_v1.md) implement:

- `baseline`: allow nonempty context without judging sufficiency.
- `threshold`: allow the original top five when maximum Qwen score >= 0.95;
  no individual chunk filtering.
- `sufficiency`: one explicitly enabled Luna call on the whole context, with
  structured status, exact source quotes and missing facts. Python validates
  structure, source membership and literal quotes. Only `sufficient` permits
  generation; `partial`, `insufficient` and invalid output block it. This does
  not prove semantic entailment or eliminate checker mistakes.

[Enhanced `prepare_context()`](../src/rag_workflow_lab/workflows/enhanced.py)
wraps live reranked retrieval with an explicitly selected policy. Rejected
context stays inspectable, while usable context is empty. Final Enhanced
answers/tools and reranker/checker spans remain pending; Simple is unchanged.

The locked [saved-ranking runner](../scripts/check_evidence.py) preserves
identical top-five passages, source/data/code hashes, decisions and timing.
Checker mode also records exact instructions/input/output/settings and usage.
Gold answers and Qwen scores never enter its prompt. Operational errors stop
the batch with a partial report and exit 2, distinct from normal blocked results.
See [commands](COMMANDS.md#compare-evidence-policies-on-saved-rankings).

Offline replay: baseline allows 120/120; threshold allows 108/120, including all
100 answerable questions and 8/20 unanswerable ones. These are gate decisions,
not generated-answer accuracy. All 120 paired contexts and provenance hashes
match; 97 passing questions retain at least one below-threshold chunk.
Reports: `outputs/evidence/evidence-baseline-20261126T184857860062Z.json` and
`outputs/evidence/evidence-threshold-20261126T184857860354Z.json`.

**252 offline unit tests passed**, along with v1.8 reference checks, Ruff `F`,
local Markdown links/anchors and `git diff --check`. The original Qwen report
still matches its independent audit hash. The installed OpenAI 3.51.0 client also
accepted the strict JSON request and parsed a mocked response with usage.
No network/model inference, paid call, DB access or migration occurred in this
increment. No live sufficiency assessment had run at this implementation stage.
The later three-question sample above completes the initial live review;
broader comparison, shared answer generation and tracing remain pending.

## Selected reranker — owner decision, 2026-11-25

Use **Qwen3-Reranker-4B** for the school project and a one- or two-question demo.
The owner accepts its measured runtime and withdraws the earlier under-10-second
requirement. Keep recording latency and quality; full 0.6B testing and further
batch-size experiments are optional. The pinned 4B config and batch-one default
already match this choice; no runtime/configuration change is needed.

The live RRF top-20 → Qwen4B → initial top-5 retrieval function is now added;
see the next section. Shared generation and reranker tracing follow in separate
increments; tools and the complete Enhanced workflow are still pending.
Core design/status/setup documents and the supervisor SVG/PNG/PDF now reflect
the choice and verified full run. Documentation links, SVG/PDF text and visual
layout were checked; no application tests, inference or DB/API calls ran.

## Live reranked retrieval function — 2026-11-25

`retrieve_reranked()` in [retrieval.py](../src/rag_workflow_lab/retrieval.py)
explicitly requests `retrieve_hybrid(..., limit=20)`, builds each passage from
the SQL match's stored `metadata.heading_path` and whole `text` (heading path
joined by ` > `, a blank line, then the chunk body), scores it with a
caller-supplied `score_passage(question, passage)` and returns the top `limit`
(default 5, allowed 1–20). Each result keeps the RRF match fields plus `rrf_rank`
and `reranker_score`; equal scores keep RRF order. No Nomic prefix, gold data or
truncation enters scoring. The caller loads Qwen once and wraps the unchanged
native `score()` from [reranker_smoke.py](../scripts/reranker_smoke.py), so the
`src` package needs no torch import and the saved-report code hashes still match.
All 151 shared-scope chunk files have a nonempty `heading_path`.

Verification: **233 offline unit tests passed** (4 new), Ruff `F` checks and
`git diff --check` passed. One new test confirms the live passages and ordering
match the saved-candidate probe's `rerank()` for the same chunks. No model,
DB, API or benchmark run occurred in that implementation increment. The later
live check is recorded below; no answer workflow calls the function yet.

## Live reranked retrieval verified — 2026-11-26

Ran unchanged P05 once against the exact shared 151-chunk index with local
Nomic (CPU) and selected Qwen4B (MPS/float16, batch one) in the same locked
environment. `retrieve_reranked(..., limit=20)` retained the complete ranking
for comparison; its first five are the initial context selection.

All twenty RRF candidates/source fields and complete passages match the saved
120-question run. Reranked order and scores match exactly (maximum difference
**0.0**), as do all reference metrics. P05 required-claim coverage remains
**2/3 at five, 3/3 at ten/twenty**; this confirms live-path parity, not a new
quality improvement. The callback scored only raw question and whole passage.

Model loads: Nomic **0.90 s**, Qwen **16.50 s**. Live retrieval + reranking:
**33.66 s**, including **32.74 s** scoring. These are one-question observations,
not a new average or end-to-end answer latency. PostgreSQL was healthy; the
connection's `transaction_read_only` was verified `on`. No DB/trace writes,
hosted call, new source/index or full benchmark run occurred.

Report: `outputs/validation/live-reranked-P05-20261126T170717699333Z.json`.
It preserves all matches, metrics, timing, baseline/code/lock hashes, package
versions and the temporary verification source. The environment reused the
unchanged `check_retrieval.py.lock`; no dependency/config change was needed.
**233 offline unit tests passed** again; application code was unchanged during
this live verification. Next: add Enhanced's shared answer-generation path,
then reranker tracing separately; fixed tools and shared validation remain pending.

## Reranker threshold review — 2026-11-26

Reviewed primary CRAG/selective-QA/context-sufficiency sources and replayed saved
scores, with no inference or DB/API access. The [review](RERANKER_THRESHOLD_REVIEW.md)
distinguishes a question gate from a per-chunk filter. A maximum-score gate at
0.95 passes 100/100 answerable questions but also 8/20 unanswerable questions.
Separately filtering each chunk at 0.95 reduces full annotated support @5 from
92/100 to 85/100. Score distributions overlap; no maximum-score threshold can
perfectly separate all current positive/negative questions. These are exploratory
development counts, not answer accuracy, a selected cutoff or a new runtime policy.
Replay: `outputs/validation/qwen4b-threshold-review-20261126.json`.
At this research stage, threshold choice and evidence-sufficiency handling
remained open. The later implementation above adds explicit comparison modes,
without choosing a winner. No ordinary tests were rerun for
this research-only update; raw reports and application/config files are preserved.

The subsequent [alternatives review](RERANKER_THRESHOLD_REVIEW.md#alternatives-review--2026-11-26)
covers scope filters, calibrated gates, whole-context sufficiency, answer
grounding and corrective retrieval, using primary papers and Azure/AWS/NeMo
documentation. The proposed 0.95 question gate remains a simple comparison;
a separately tested whole-context sufficiency check is the more directly
targeted candidate, not a measured improvement here. The owner requested this
research before implementation, then approved the three-mode comparison now
implemented above. No threshold, verifier, dependency, prompt or experiment
setting changed during the research-only stage.

## Full Qwen4B run verified — 2026-11-25

The owner's saved run is complete: **120 unique questions, 2,400 scored pairs**,
dataset v1.8, unchanged saved RRF top-20 lists and **batch size one**. Offline
checks independently reproduced all six metrics and summaries, verified raw
question/candidate/source preservation and provenance hashes, and confirmed
the timing totals. No model inference, DB/API access or application code change
was needed for this verification.

Full annotated support @5 rises **82/100 → 92/100**, and @10 **93/100 → 100/100**;
@20 stays 100/100. Mean reranking is **43.69 s/question**, scoring total
**87 min 23 s**, plus a 6.58-second load. This improves evidence ranking; the owner
now accepts this wait for the project/demo. Twenty negatives are outside
positive means; no generated answers were evaluated. Details and all six
top-five scores: [Qwen comparison](QWEN_RERANKER_COMPARISON.md#full-120-question-qwen4b-run).
Raw report: `outputs/reranking/qwen4b-probe-20261125T202218873027Z.json`;
audit: `outputs/validation/qwen4b-full-20261125T202218873027Z.json`.
Qwen4B is selected; full-set 0.6B testing is optional. Enhanced integration is next.

## Target full-flow diagram updated — 2026-11-27

The [target full-flow image](presentations/2026-11-23/README.md#target-full-flow)
now matches the current Enhanced code. Top five → evidence check (0.95 Qwen
gate, then Luna `sufficiency_v1` with verified quotes) → answer context, or a
fixed abstention with no answer call. Enhanced connections are solid but labelled
offline-tested: no live end-to-end Enhanced answer has run. Tracing lists
reranking/evidence-check spans as built. Luna is shown for both checks and
answers. Fixed DB-tool order relative to the check is marked open. Render, SVG
XML, one-page PDF and 3840 x 2160 PNG were checked; the status `pipeline.png` is unchanged.

## Target full-flow diagram — 2026-11-26

Added a separate 16:9 [target full-flow image](presentations/2026-11-23/README.md#target-full-flow)
(PNG/PDF/SVG + renderer) for slides: user question → router → Simple / Enhanced /
Agentic → answer context → generation → validation → final answer, with Enhanced's
dense/lexical top-20, RRF, Qwen3-Reranker-4B and top-five steps, the offline data
layer and tracing. Built, planned and OPEN items are marked; it is a target design,
not a result. The existing status pipeline is unchanged. Rendering, visual layout,
SVG XML and the one-page PDF were checked; no application code, tests, model,
DB or API work was involved.

## Supervisor diagram revision — 2026-11-25

Updated the existing [presentation diagram](presentations/2026-11-23/README.md)
in SVG/PNG/PDF, with a small renderer for later edits. It now shows the 14-source,
151-chunk scope, dense Simple path, Enhanced's dense/full-text → RRF → top-20
→ Qwen3 reranker components, planned tools/Agentic/router, and shared generation
and validation statuses. Tracing coverage and all six retrieval metrics at
5/10/20 are explained separately from the live response path. The earlier
23-November speaking notes remain unchanged and are marked as historical.

The diagram now includes the verified 120-question 4B result and the owner's
selection, with live workflow integration still marked partial. PDF rendering, visual review,
required labels, text bounds and local links were checked. No application code,
model inference, API/DB access, benchmark input or report changed; application
tests were not repeated for this presentation-only update.

## Retrieval findings and limits

The initial dense check found annotated evidence in the top five for five
questions. P05's E1/E2/E3 ranks are 17/11/46; adding `multicolumn` in an
exploratory probe moved E1/E2 to 1/2. SQL distances and stored inputs passed
independent checks. This shows wording sensitivity, not a selected rewrite policy.

The repeatable checker matched prior ranks in two real-model runs. P05 has
0/3, 0/3 and 2/3 annotated hits at 5/10/20; P06 has 2/4 at each cutoff, with
valid evidence alternatives. These are annotation counts, not answer grades
or a held-out result; the sweep did not select a new production context budget.
See the [development results](../data/evaluation/dev/README.md#repeatable-retrieval-checker).

The owner authorized migration `0002` on 2026-11-16. A real P04 check committed
one `ok` trace and retrieval span; E1/E2 ranked 1/2 and answer/usage/cost stayed
NULL. Trace ID: `db808e0d-76ed-4148-9996-2a8988cc4ce7`. The full six-question
traced retrieval-diagnostic batch is available but has not run.
Details: [TRACING_PLAN](TRACING_PLAN.md).

## Latest verification — 2026-11-17

- **159 offline unit tests passed**, including 13 new LLM-only isolation/runner tests.
- **21 local PostgreSQL integration tests passed**, using temporary tables and
  synthetic vectors. `check-db` confirmed read-only PostgreSQL 18.6 + pgvector
  0.8.7; Alembic reported `0002 (head)`. Service health was checked this date,
  not inferred from older records.
- Ruff's unused/undefined-name checks and installed-dependency compatibility
  checks passed. The CLI refinement matched the prior version in 11 cases,
  including outputs, error codes and mocked side effects.
- Earlier this date, three real-SDK mock-transport checks covered completed,
  incomplete and HTTP 429 replies without network access or retries.
- On the owner's explicit request, one live Luna smoke passed: `completed`,
  answer `Luna API smoke test passed.`, 27 input / 11 output tokens, zero
  reasoning tokens and 5.26 seconds. The key was moved from `.env.example`
  to the ignored `.env`; the tracked template is blank. Report:
  `outputs/llm/luna-smoke-20261117T170826Z.json`. Estimated Standard token cost:
  $0.0000082 before taxes/extra services. This is connectivity verification,
  not a RAG answer; no corpus was sent and no DB/LLM trace was written.
- The later P04 Simple run completed with five whole chunks and one Luna call.
  Both mandatory requirements and optional monitoring guidance passed a
  post-run editorial check; S1/S2 map to P04-E1/E2. Gold was not sent to Luna.
  Usage: 2,207 input / 81 output / 2,288 total, zero reasoning tokens;
  2,204 input tokens were 30-minute cache writes, zero cache reads.
  Retrieval took 0.719 s and generation 4.125 s; workflow total 4.854 s
  excludes model loading. Estimated Standard cost including cache writes:
  **$0.0003163**, not an invoice. DB cost remains NULL.
  Trace: `0a5c1437-8383-4702-b9a7-e676a24ddbee`.
  Report: `outputs/answers/simple-P04-20261117T172725743636Z.json`;
  independent checks: `outputs/validation/simple-P04-20261117T172725743636Z.json`.
  A fresh read-only connection verified exact prompt/chunk text, label mapping,
  answer/usage and both completed spans. Public totals are now two traces/three
  spans; corpus/index and the older trace/span fingerprints are unchanged.
- Generalized and renamed the P04 script/lock to `run_simple_rag.py` and its
  matching lockfile. `--question-id` and `--all` are mutually exclusive and
  required; invalid IDs fail before model loading or DB/API client creation.
  The runner loads Nomic once, reuses connections/client, shares one batch
  `run_id` and saves per-question trace/source/answer/usage/duration records
  in a schema-version-2 JSON report. Incomplete replies remain visible and
  produce exit code 2; provider/DB exceptions stop the batch without retries.
  The runner preparation used mocks and offline checks only; it made no API
  calls or DB writes. The earlier 20 DB integration checks were not repeated
  because the workflow/store/tracing implementation is unchanged.
- Added [COMMANDS.md](COMMANDS.md) with copyable commands, short descriptions,
  supported options and output locations. CLI help was checked locally;
  documentation preparation made no model calls or DB writes.
- On the owner's instruction, the live six-question Simple batch completed:
  `simple-20261117T183619008413Z`. Six Luna requests returned `completed`;
  a fresh read-only check verified six distinct traces and 12 retrieval/LLM
  spans, exact prompts/full chunk texts, responses and usage. Public totals
  are eight traces/15 spans; corpus/index and older records are unchanged.
  Post-run editorial review found P01/P02/P04/P06 meet recorded requirements;
  P03 omits the eligibility-versus-selection distinction despite retrieving
  its evidence at S3. P05 misses the multicolumn evidence, acknowledges that
  gap and answers the plan-inspection part; it remains partial. This is not
  an automated grade or a held-out accuracy result.
  Usage: 15,328 input / 457 output / 15,785 total; zero reasoning/cache reads,
  15,310 30-minute cache-write tokens. Batch workflow time: 19.262 s, excluding
  model loading. Estimated Standard token cost: $0.00214405, not an invoice;
  DB cost remains NULL. Report: `outputs/answers/simple-20261117T183619008413Z.json`.
  Integrity checks and editorial review are the same basename under
  `outputs/validation/`, with `-review.json` for the latter. No code or prompt
  changed; unit/DB tests were not repeated for this execution-only step.
- Prepared `workflows.llm_only`, `llm_only_v1` and locked `run_llm_only.py`.
  The control uses the same Luna/settings with a concise own-knowledge prompt,
  an explicit PostgreSQL 18 task label and unchanged raw questions. No source
  excerpts, answer hints, tools or prior responses enter generation. The sole
  DB connection writes traces; it reads no corpus/index tables or source files.
  Question selection is now shared through `evaluation.dataset.select_questions()`;
  existing Simple behavior and its prompt are preserved. SDK/database dependency
  versions match Simple; the control's environment has no ML packages. Unit
  tests and temporary-table DB round trips passed, including incomplete replies.
  All six public-table fingerprints are unchanged, including eight traces/15
  spans. Record: `outputs/validation/llm-only-prepared-20261117T190852Z.json`.
  No hosted LLM-only call ran during preparation. See
  [COMMANDS](COMMANDS.md#llm-only-control).
- The owner then requested the live LLM-only batch and comparison. All six
  calls completed in `llm-only-20261117T191359474642Z`. A fresh read-only
  check confirmed unchanged raw questions and generator settings, one LLM
  span/trace per question, exact prompt/output/usage and empty sources with
  retrieval disabled. Six traces/six spans were added: totals 14 traces/21
  spans. Corpus/index, older records and the Simple raw report are unchanged.
  Same-requirement editorial comparison: Simple meets P01/P02/P04/P06;
  LLM-only meets P01/P05/P06. Simple is more complete on P02/P04, LLM-only on
  P05, both partial on P03. These are completeness observations, not general
  accuracy rates or proof of training-data membership. LLM-only used 523
  input / 621 output / 1,144 total tokens; zero reasoning/cache tokens.
  Workflow batch time was 19.031 s; estimated Standard token cost $0.0003628.
  Compare Simple's 19.262 s excluding model loading and $0.00214405 estimate.
  The sample/prompt differences prevent a pure causal or latency conclusion.
  See [LLM_ONLY_COMPARISON](LLM_ONLY_COMPARISON.md) and
  `outputs/comparisons/simple-vs-llm-only-20261117T191359474642Z.json`.
  No application code, prompt or dataset changed; tests were not repeated
  for this execution/documentation-only step.

The review shortened repeated orientation prose and moved chronological
records intact to [history](STATUS_HISTORY.md). Source IDs, corpus artifacts,
embedding/index behavior, migrations and dataset annotations are unchanged.
Generated `.egg-info` metadata is ignored and no longer tracked; its files
remain on disk. All six public-table counts/fingerprints matched before and
after the review.
See `outputs/validation/refine-2026-11-17.json` for the final review checks;
older evidence paths are listed in the history.

## Atlas synthetic sources — 2026-11-17

Created two English corpus documents in `data/corpus/synthetic/`:
[inventory](../data/corpus/synthetic/atlas_inventory.md) (`LOCAL-INVENTORY`)
and [operations policy](../data/corpus/synthetic/atlas_operations_policy.md)
(`LOCAL-POLICY`), with 630 and 668 whitespace-separated words respectively.
Both use version 1.0 and document state `atlas-docs-v1`.
The inventory defines a fictional 120-table, 10.0 GB database, its important
tables, replica identity and customer lookup query. The policy retains the
5-second inclusive lag criterion and unknown outcome for missing/invalid data.
All values are synthetic; no live lag, index definitions or measured plans
were added. Document structure, storage totals, source references, protected-file
hashes and local links were checked. No runtime code, manifest, dataset or DB
changed, and no API call or ingestion ran. At that point, P07–P20 were still drafts.
Validation record: `outputs/validation/atlas-docs-v1-authored-20261117.json`.

## Markdown ingestion — 2026-11-18

Added the separate pinned [Markdown manifest](../data/corpus/synthetic/sources.json),
scoped `ingestion/markdown.py` reader and `ingest-markdown` CLI command. It
validates local source boundaries and hashes before writes, then preserves
raw copies and source/state/version/hash metadata in new snapshot folders.
Parsed output reuses `ParsedDocument`/`ParsedBlock`, including heading paths,
table cells, intact SQL and one-based source-line anchors. Lists/inline markup
remain text; this is not a general Markdown implementation. No dependency added.

Ran the command on both Atlas files. Output:
`data/local/markdown/atlas-docs-v1-ssme1pql/`.
Inventory: `LOCAL-INVENTORY-246a17e09e73d871`, 19 blocks
(6 headings, 11 paragraphs, 1 table, 1 code).
Policy: `LOCAL-POLICY-d7124ea3bb39455d`, 18 blocks
(6 headings, 11 paragraphs, 1 table).

**168 offline unit tests passed**, including nine new Markdown tests. Existing
P01–P06 reference checks, changed-file Ruff checks and whitespace checks passed.
Independent read-back verified source bytes/hashes and parsed metadata; all
24 protected source/evaluation/HTML artifact hashes stayed unchanged. Record:
`outputs/validation/markdown-ingestion-20261118.json`.
No token measurement, chunking, embedding, DB access or API call ran. The
HTML manifest/contracts/parser and existing 49 chunks/index are unchanged.
DB integration tests were not repeated; this change has no DB code.

## Atlas token measurement and chunking — 2026-11-18

The existing chunk runner now accepts `--markdown-run` with the separate Atlas
allowlist. A snapshot reader verifies pinned metadata/bytes and saved blocks
by reparsing the immutable copies. The chunking algorithm and settings are
unchanged: `section-blocks-v1`, 512 target / 1024 ceiling, no overlap/truncation.
Per-content-block body/contextual counts are saved alongside the chunks.

Output: `data/local/chunks/atlas-docs-v1-section-blocks-v1/`.

| Source | Content blocks | Chunks | Chunk token range | Largest contextual block |
| --- | ---: | ---: | ---: | ---: |
| LOCAL-INVENTORY | 13 | 6 | 60–268 | 113 |
| LOCAL-POLICY | 12 | 6 | 59–204 | 103 |

All 25 content blocks, one SQL block and two tables are preserved exactly once;
12 headings remain as context/heading records. Total complete chunk inputs:
1,861 tokens. No chunk exceeds the target. The cached pinned Nomic tokenizer
ran locally; no embedding model was loaded.

**173 offline unit tests passed**, including five new snapshot-reader tests.
Independent read-back reproduced all Atlas chunks/counts. A temporary HTML
regression run reproduced all 49 original chunks and heading records exactly;
P01–P06 reference checks and changed-file Ruff/whitespace checks passed.
All 35 protected source/evaluation/snapshot/old-chunk/core-algorithm hashes
were unchanged. Record: `outputs/validation/atlas-chunking-20261118.json`.
No DB/API access occurred; DB tests were not repeated.

## Atlas reference dataset — 2026-11-18

Added [atlas_questions.json](../data/evaluation/dev/atlas_questions.json),
`atlas-document-dev` / `1.0.0`: P07–P09 are answerable and P19 is unanswerable
within the complete pinned two-document Atlas state. The original PostgreSQL
six-question file/hash and answer-runner defaults are unchanged. P19's raw
question drops the draft clause that disclosed document absence; its ID/scope
remain unchanged. P07–P09 wording is unchanged.

Eight requirements and six positive evidence records reference five blocks/
four chunks. P09 records complementary inventory/policy support; P19 has no
positive answer evidence and instead binds a complete corpus-scope review.
The existing checker now handles Markdown source records and `any`/`all`/
`corpus_scope` references. It checks integrity; semantic support and absence
were reviewed against the complete saved documents.

Both dataset checks, **178 offline unit tests**, changed-file Ruff and
whitespace checks passed. Five new unit tests cover bad references/spans,
negative-case scope, state/hash mismatches and gold isolation without local
corpus fixtures. All 64 protected file hashes were unchanged. Record:
`outputs/validation/atlas-questions-v1-20261118.json`.
Runtime workflows, corpus/chunk files and DB state were unchanged. No API call ran.
At that point, Atlas import/indexing and runner selection were unimplemented;
these are reference annotations, not generated-answer results.

## Atlas database import — 2026-11-18

Added explicit Markdown inputs to `import_corpus.py`, reusing the pinned
snapshot reader. It verifies snapshot provenance, complete ordered block
coverage, intact table/SQL blocks and rendered text before opening a DB
connection. `save_snapshots()` uses local `captured_at` as the acquisition
timestamp in the legacy `downloaded_at` column. No schema change was needed;
repository/database head remains `0002`. HTML defaults are preserved.

The owner authorized the committed import. Fresh checks confirmed the Docker
service healthy, PostgreSQL 18.6/pgvector 0.8.7 and revision `0002`. Imported
two Atlas snapshots and 12 chunks in one transaction, then repeated the same
command. A fresh read-only connection verified both snapshot records and all
12 chunk payloads against their files. Repeat-import row counts and full
logical row fingerprints were identical.

Public totals: six snapshots, 61 chunks, one index/49 vectors and 14 traces/21
spans. Atlas has six inventory chunks, six policy chunks and zero embeddings.
All old snapshot/chunk/index/vector/trace/span rows retained their fingerprints;
all 35 protected source/dataset/artifact hashes were unchanged.
**181 offline unit tests and 22 DB integration tests passed**, including local
timestamp/immutability checks. Both dataset reference checks, changed-file
Ruff and whitespace checks passed. DB tests used temporary tables/rollback.
Record: `outputs/validation/atlas-import-20261118.json`, with separate before/
first-import records in the same directory. No real model inference or API call ran.

## Atlas embedding index — 2026-11-18

Added repeatable `--source-id` selection to `index_corpus.py`. It uses a
parameterized source/snapshot join, rejects any requested source without
chunks before inference/writes, and records sorted unique source IDs in index
settings. Omitting the flag retains the all-stored-chunks behavior.

The owner-authorized offline Nomic run selected `LOCAL-INVENTORY` and
`LOCAL-POLICY`: exactly 12 artifact-matched chunks, 1,861 input tokens.
It committed one separate index with 12 normalized 768-dimensional vectors.
Independent read-back verified exact membership/input hashes, finite vectors,
norms and reproducible index identity/code/lock/model-manifest fingerprints.
All older rows, including the PostgreSQL index/49 vectors, retained their
logical fingerprints. Totals: six snapshots, 61 chunks, two indexes/61 vectors,
14 traces/21 spans. Revision remains `0002`; no hosted API call ran.

**181 offline unit tests and 24 DB integration tests passed**, including
source isolation, missing-source rejection, repeatability and preservation of
other indexes. Ruff passed. Validation:
`outputs/validation/atlas-index-20261118.json`, with a separate before record.

## Atlas retrieval diagnostic — 2026-11-18

Added `--dataset` to `check_retrieval.py`, retaining the PostgreSQL default.
Before model loading it verifies exact index membership, snapshots, stored
inputs and hashes against the complete pinned dataset scope. Wrong Atlas/PG
pairing was rejected in a live read-only check. Reports use schema version 2;
unanswerable P19 retains its ranking with positive evidence scoring marked N/A.
Only unchanged question text enters the query embedder; gold does not guide search.

The offline Atlas run `dense-20261118T202158580023Z` checked all four questions:
P07 E1 rank 1; P08 E1/E2 rank 1 (one chunk); P09 E1/E2/E3 ranks 1/3/2.
All six positive annotations are present in the top three. P19 returns the
Atlas lag rule first and its Atlas-only scope third; these do not establish a
Boreal limit. No answer or abstention was generated or graded. The 12-chunk/
three-answerable-question check does not establish general retrieval quality
or improvement over LLM-only. No settings, rewriting or filtering were tuned.

Independent read-back verified ranks/cutoffs, all 12 memberships/source fields,
query/code hashes and unchanged fingerprints for all six public tables plus
31 pinned files. DB totals remain six snapshots/61 chunks, two indexes/61
vectors and 14 traces/21 spans; no trace, migration or paid call ran.
**184 unit tests, 24 DB integration tests and Ruff passed.**
Report: `outputs/retrieval/dense-20261118T202158580023Z.json`.
Validation: `outputs/validation/atlas-retrieval-20261118.json`.
See the [Atlas results](../data/evaluation/dev/README.md#atlas-retrieval-diagnostic--2026-11-18).

## Atlas paired answer check — 2026-11-18

Both answer runners now accept `--dataset`, preserving the PostgreSQL default.
Simple reuses the diagnostic's complete pinned index-scope check before model
loading or trace/API clients. LLM-only reads only question JSON and passes only
raw text to generation. Reports/configuration record dataset path/hash;
the prompts, model/settings and workflow behavior are unchanged.

The owner-authorized pair made eight independent completed Luna calls, first
LLM-only then Simple using the Atlas-only index/top five. Editorial review
against the pinned requirements found P07/P08 complete with supported citations;
P09 gives the correct replica/rule/inclusive limit but omits the explicit
`reporting` role (R1 partial). LLM-only honestly abstains on all three answerable
questions. Both appropriately abstain on P19; Simple mentions five seconds only
as an Atlas limit and rejects transfer to Boreal. No numeric Boreal limit was invented.

This shows practical access to source-specific facts in this pair, not general
accuracy or a pure causal retrieval estimate. One generation per arm, different
fixed prompts and the 12-chunk development scope remain limitations.
Simple used 6,772 input/186 output tokens; LLM-only 321/118. No price estimate
was added; DB cost remains NULL. See the [comparison](LLM_ONLY_COMPARISON.md#atlas-source-specific-comparison--2026-11-18).

Fresh read-back verified exact prompts/full source text, output/usage/settings,
eight new traces and 12 spans. Older rows, 39 protected files and 42 prior reports
retained their fingerprints. Totals: six snapshots/61 chunks, two indexes/61
vectors, 22 traces/33 spans; revision remains `0002`.
**187 unit tests, 24 DB integration tests and Ruff passed.**
Runs: `simple-20261118T203140812238Z`, `llm-only-20261118T203122477461Z`.
Records: `outputs/comparisons/atlas-simple-vs-llm-only-20261118.json` and
`outputs/validation/atlas-paired-20261118.json`; raw reports are in `outputs/answers/`.

## Supervisor discussion materials — 2026-11-23

Prepared the [presentation package](presentations/2026-11-23/README.md):
one-page pipeline PDF, slide PNG, editable SVG and a one-page briefing PDF
with Markdown source. The chart separates source preparation, question-time
routing, cross-cutting tracing and offline experiments, with explicit
DONE / NOT BUILT / PARTIAL / OPEN notes. It shows the current direct Simple
path and the proposed router selecting one workflow; router method is undecided.
The response is an output, not an extra model call after a RAG workflow.

Checked current code/design and the saved Atlas comparison. Experimental
results remain the 2026-11-18 development records. Both PDFs were rendered
and visually inspected; page counts, text and local links were checked.
This was an artifact/documentation update: no application code, corpus,
dataset, model experiment, migration or service state changed. Application
tests were not repeated for presentation-only work.

The owner then requested a clearer C section, an unambiguous tracing status
and an output-validation box. Revised the PDF/PNG/SVG in place: C now explains
the separate thesis evaluation process in four numbered steps, with an example
and an explicit definition of "offline". The partial-coverage label is integrated
into the tracing heading. RAG outputs now pass through a depicted shared
validation stage before Response. Its completion/nonempty checks exist in
Simple; citation checks are planned and grounding/failure/retry policy remains
open. No new validator or extra LLM call was implemented. The revised page was
rendered and visually checked; application/source files and the briefing PDF/
Markdown are unchanged. The next implementation step below remains a proposal.

## Direct LLM terminal command — 2026-11-23

Added a copyable free-form question/answer block to
[COMMANDS](COMMANDS.md#ask-the-llm-directly). It reuses the existing client and
configured generator, prints plain answer text and requires no corpus, dataset
or DB. It makes one explicitly invoked paid request and saves no project trace
or report. Syntax and mock-client checks passed without a real API call.
No application code, dependency, prompt file or experiment default changed.

## Atlas changed-evidence control — 2026-11-23

Completed the owner-authorized one-question source-change check. Separate Atlas
v2 documents change only the lag limit as a domain fact, from 5 to 8 seconds;
version metadata and references are updated consistently. Existing documents,
datasets, prompts, indexes and raw results remain preserved, including P09's
earlier reporting-role omission. The v2 dataset pins only the unchanged P08.

The existing ingestion/chunking/import pipeline produced two new snapshots and
12 chunks, all below 512 tokens. The import was repeated successfully.
The indexer now supports mutually exclusive, repeatable `--snapshot-id` and
`--source-id` filters. Exact snapshots keep v1/v2 separate; a source filter
includes all versions. No schema change was needed.

Two fresh Luna calls with identical question, `answer_v1`, generator settings
and top-five dense workflow answered **5 seconds inclusive** for v1 and
**8 seconds inclusive** for v2, each citing its own first-ranked policy chunk.
A fresh read-only check verified both complete prompts, source text, responses,
usage, two new traces/four spans and unchanged older DB rows/artifacts.
Both wrong-state index/dataset pairings were rejected before calls.

**188 offline unit and 26 DB integration tests passed**, including exact
same-source snapshot isolation, missing-selection rejection and unchanged
default/source selection behavior. All three reference checks, Ruff and
whitespace checks passed. Usage: 3,457 input / 60 output tokens; two paid
calls, no new LLM-only run or price estimate. One development pair does not
establish general accuracy or universal grounding.

See [CHANGED_EVIDENCE_CHECK](CHANGED_EVIDENCE_CHECK.md) for commands, trace IDs,
source versions and limits. Local records:
`outputs/comparisons/atlas-changed-evidence-20261123.json` and
`outputs/validation/atlas-changed-evidence-20261123.json`.

## Full-text retrieval component — 2026-11-23

Added `store.search_chunks_full_text()` using parameterized SQL, exact selected
index membership, English lexemes and `ts_rank_cd`. Results retain citation
metadata and expose `text_score` descending with deterministic chunk-ID ties.
The generic OR query policy uses only the unchanged raw question. No migration,
new dependency, embedding update or Simple workflow change was needed.

The existing diagnostic now accepts `--method full-text`; it uses the DB only,
without a cached model or ML runtime. Dense remains the default with its
existing optional tracing. Full-text diagnostics are read-only and untraced;
the unsupported `--trace` combination is rejected before service access.

The initial plain AND policy returned no candidates for all eleven question/
state observations. Those reports are preserved. OR was then selected on
development data and compared with dense on the same pinned datasets/indexes.
P05 E1/E2 rank 3/2 with full-text versus 17/11 with dense; top-five annotation
coverage is 2/3 versus 0/3. E3 remains low. Other top-five annotation counts
match dense, although some ranks worsen. P19 returns related Atlas text,
without establishing a Boreal limit. No answer/abstention quality was measured.

**193 offline unit tests and 31 DB integration tests passed**, including
stemming/OR matching, ranking/ties/limits, source-version isolation, quoted
input, transaction ownership and a CLI path without model dependencies. All
three reference checks passed; live rankings/scores were independently checked.
All DB rows/counts and 69 protected source/dataset/artifact/report file hashes
are unchanged. No API call or trace write occurred. Migration remains `0002`.
See [FULL_TEXT_RETRIEVAL](FULL_TEXT_RETRIEVAL.md) and the local records
`outputs/comparisons/dense-vs-full-text-20261123.json` and
`outputs/validation/full-text-retrieval-20261123.json`.

## Equal-weight RRF component — 2026-11-23

The owner approved equal method weights. Added `reciprocal_rank_fusion()` and
`retrieve_hybrid()` in `retrieval.py`: one index, unchanged raw question,
at most 20 candidates per method, `k=60`, rank-based summation and chunk-ID
deduplication. These development defaults were recorded before live runs and
were not tuned afterward. Results retain citation fields, both component
ranks/scores and `rrf_score`; missing component values are NULL.

The diagnostic now accepts `--method hybrid` using the cached Nomic runtime,
read-only SQL and the same exact dataset/index scope checks. It returns the
bounded union for cutoff analysis. Simple's dense function, full-text SQL,
prompts, corpus, indexes and older reports remain unchanged. Hybrid diagnostics
are untraced; the complete Enhanced answer workflow is not implemented yet.

Three real-model diagnostics covered PostgreSQL, Atlas v1 and the v2 P08
variant. P05 RRF evidence ranks are E1=9, E2=4, E3=absent from the candidate
union: 1/3 at five versus dense 0/3 and full-text 2/3; at ten RRF has 2/3.
Other top-five counts match the prior methods. This mixed result was retained;
RRF does not guarantee an improvement. No answer quality was measured.

**201 offline unit tests and 32 DB integration tests passed**, including
known score calculations, equal weights, missing/overlapping candidates,
tie order, citation preservation and index-isolated live SQL integration.
All three reference checks passed. Independent reconstruction from the preserved
component reports verified every union, score and component rank for all eleven
question/state observations. All DB rows/counts and 79 protected source/data/
artifact/report hashes are unchanged. No API call, trace write or migration ran.
See [HYBRID_RETRIEVAL](HYBRID_RETRIEVAL.md),
`outputs/comparisons/dense-full-text-rrf-20261123.json` and
`outputs/validation/rrf-retrieval-20261123.json`.

A subsequent read-only coverage audit reconfirmed all three dataset/index
scopes and the live 8/73/3/73 snapshot/chunk/index/vector counts. Existing
three-method results cover all ten verified unique questions plus P08 v2,
not all twenty pilot drafts. P10–P18/P20 need fixture/scope/reference work;
the sandbox tool module remains a scaffold. No inference or API call was
repeated. Audit: `outputs/comparisons/pilot-retrieval-coverage-20261123.json`.

## Retrieval dataset allocation — 2026-11-23

The owner approved 50 PostgreSQL-only, 30 Atlas-only and 20 combined answerable
questions, plus 20 unanswerable, and broader topics. Completed the
[source/topic/question matrix](RETRIEVAL_DATASET_PLAN.md): eight PostgreSQL
scopes (four existing/four new), six planned Atlas documents, combined evidence
requirements and four groups of five unanswerable cases. Existing IDs map to
their budgets; the verified set remains nine plus one, leaving 110 new records.
The plan preserves old states and specifies one shared expanded comparison
corpus. No source snapshot, corpus/question file, embedding, DB or API run was
created. Matrix totals, retained question IDs and local documentation links
were checked; this documentation step needs no application test run.

## PostgreSQL expansion capture — 2026-11-23

Added [postgres_expanded_v1.json](../data/corpus/postgres_expanded_v1.json)
with the four unchanged original source definitions plus Index Types,
Transaction Isolation, Routine Vacuuming and Constraints. The minimal
[corpus_expansion.toml](../configs/corpus_expansion.toml) reuses the downloader
without changing Python code or model settings. Only the four new pages were
downloaded, totaling 187,826 bytes. Their immutable HTML/manifest pairs and
hashes are listed below. The original config/manifest and all 114 protected
source, dataset, code and local artifact files are unchanged.

All eight selected snapshots passed byte/hash/source checks and parsing in
memory, including the new pages' expected subsection headings. Parsed results
were not persisted; chunking, embeddings, DB writes and model calls did not
run. **35 offline source/download/parser tests passed.** Capture/preservation
record: `outputs/validation/postgres-expanded-v1-capture-20261123T175303Z.json`.
The retrieval DB and ten verified questions were not modified by this step.

## Expanded Atlas authoring — 2026-11-23

Created six English documents and their [hash-pinned manifest](../data/corpus/synthetic/atlas-expanded-v1/sources.json)
under `data/corpus/synthetic/atlas-expanded-v1/`: inventory, operations policy,
query/index catalog, backup, maintenance and access. The 4,149-word corpus
retains the baseline inventory, original lookup SQL and 5-second lag rule.
The catalog adds three query patterns in total, four declared secondary indexes
and selected constraints; policies cover recovery targets, approvals and roles.
These are synthetic definitions and rules, not executed DDL or observations.

All six sources passed hash/metadata checks and temporary ingestion/readback,
producing 134 blocks in temporary storage only. Query IDs, parameter slots,
cross-references and preserved facts were checked; **14 Markdown tests passed**.
All 124 protected existing files remain unchanged, including Atlas v1/v2,
datasets and model/code/config artifacts. Report:
`outputs/validation/atlas-expanded-v1-authoring-20261123T180121Z.json`.
No persistent snapshots/chunks, new questions, DB writes or model calls ran.

## Expanded source parsing — 2026-11-23

Saved four new PostgreSQL parser JSON files in `data/local/parsed/` and
persistently ingested the six Atlas sources into
`data/local/markdown/atlas-expanded-v1-hyrbftbg/`. Each Atlas folder contains
the exact Markdown copy, snapshot manifest and `parsed.json`. The original
four PostgreSQL parser outputs were verified and reused unchanged.

The ten new documents contain 454 blocks. The complete selected scope has
14 sources/638 blocks: 86 headings, 435 paragraphs, 108 code blocks and nine
tables. These are parser blocks, not chunks. Saved records match re-parsed
sources exactly; all twelve Atlas SQL fences retain their text. All 131
protected existing files are unchanged, including source manifests, old
snapshots/chunks, datasets and code. **30 HTML/Markdown tests passed.**
No code change, download, tokenizer/model call or DB write ran. Scope,
snapshot/parsed paths and hashes are pinned in
`outputs/validation/corpus-expansion-parse-20261123T181235Z.json`.

## Expanded chunking fit assessment — 2026-11-23

An offline in-memory check of all 552 non-heading blocks produced 151 candidate
chunks: 113 PostgreSQL and 38 Atlas. The maximum complete input is 822 tokens;
none exceeds 1024, and all 108 code blocks/nine tables remain intact. Added
PostgreSQL/Atlas maxima are 508/380. The original 49-chunk baseline counts and
tokenizer/settings match. Six metadata-only Atlas candidates and sixteen
split code/table-following-paragraph adjacencies are review points, not
measured retrieval failures. See [CHUNKING](CHUNKING.md#expanded-corpus-fit-assessment--2026-11-23).
All 153 protected artifacts are unchanged. Report:
`outputs/validation/chunking-fit-20261123T182131Z.json`. No chunk files, vectors,
DB records or algorithm changes were made; no embedding/LLM inference ran.

## Expanded persistent chunks — 2026-11-23

Saved `data/local/chunks/postgres-expanded-v1-section-blocks-v1/` (113 chunks)
and `data/local/chunks/atlas-expanded-v1-section-blocks-v1/` (38 chunks).
Each source JSON contains chunks, heading records and block token counts;
each run has a settings/provenance summary. The 151-chunk layout exactly
matches the in-memory fit check. All 552 content blocks, 108 code blocks and
nine tables remain intact; complete inputs stay within 1024 tokens (max 822).
The original 49 chunks/IDs/heading records are identical to the baseline.

Independent read-back checked token counts, serialization, source hashes,
heading boundaries and neighbor links. Both groups passed the existing import
loader without a DB connection. **43 offline chunk/parser/Markdown tests passed.**
All 153 protected existing artifacts are unchanged. No code, chunking settings,
source text, model calls or DB records changed. Report:
`outputs/validation/corpus-expansion-chunk-20261123T182736Z.json`.
The metadata-only chunks and split follow-up review points are retained;
this is structural verification, not a retrieval-quality result.

## Expanded corpus DB import — 2026-11-23

Verified live PostgreSQL 18.6/pgvector 0.8.7, then committed both expanded
source groups with the existing importer. Added **10 snapshots and 102 chunks**;
the original four PostgreSQL snapshots/49 chunks were reused. DB totals are
now **18 snapshots/175 chunks**. The selected fourteen-source corpus contains
151 chunks; the other 24 chunks belong to preserved Atlas v1/v2 controls.

Read-back matched all fourteen selected snapshots and 151 chunks to local
records, including exact text, embedding inputs, metadata and acquisition
times. Every pre-existing row hash is unchanged. The three embedding indexes,
73 vectors, 24 traces, 37 spans and Alembic `0002` are preserved. A repeat
import was accepted and rolled back as an idempotency check.

**Nine offline importer tests and four DB integration tests passed.** The DB
tests use temporary tables/rollback. All 169 protected local artifacts remain
unchanged. No migration, model call or new vector ran. Record:
`outputs/validation/corpus-expansion-import-20261123T184700Z.json`.

## Expanded shared embedding index — 2026-11-23

Created the shared index listed above with the pinned local Nomic model,
CPU float32, 768 dimensions and unchanged normalization/token settings.
It contains exactly the fourteen selected snapshots/151 chunks (113 PostgreSQL,
38 expanded Atlas); original Atlas v1/v2 controls are excluded. DB totals are
now four indexes/224 vectors. The eighteen snapshots/175 chunks are unchanged.

Read-back verified every input SHA-256, finite 768-dimensional vector and L2
norm (0.99999982–1.00000020). Reconstructed index identity/settings match the
stored record. A document-vector self-search passed; this is a storage/search
smoke, not question-level retrieval quality. Repeated identical saves were
accepted and rolled back without rerunning inference.

**19 offline unit tests and 17 temporary-table DB tests passed.** All old row
hashes, three original indexes/73 vectors, traces/spans/schema and 185 protected
local artifacts are unchanged. Ten local model files passed checksum checks.
No hosted API call or migration ran. Indexer output and verification:
`outputs/validation/corpus-expansion-index-20261123T185609Z-result.json` and
`outputs/validation/corpus-expansion-index-20261123T185609Z.json`.

## Expanded question references — 2026-11-23

Created [expanded_questions.json](../data/evaluation/dev/expanded_questions.json),
version 1.0.0: the same P01–P09/P19 text, expected answers and requirements,
now pinned to all fourteen sources/151 chunks. The six Atlas evidence records
use expanded-state snapshots/chunks; all thirteen PostgreSQL evidence records
are unchanged. There are 21 requirements and 19 evidence records over fourteen
blocks/thirteen chunks. Topic buckets, related scenario families and explicit
answerability labels are recorded; all ten remain development material.

P19 was rechecked over all 638 blocks and 151 embedding inputs. Boreal is
absent; the Atlas policy remains local to Atlas and no selected source supplies
an approved Boreal limit. This combines a recorded scope/authority review with
an absence scan, not a general semantic proof. The reference checker now accepts
multiple pinned source manifests while preserving the original single-manifest format.

**204 offline unit tests and all four dataset reference checks passed.**
A fresh read-only DB check accepted the shared 151-vector index and rejected
all three smaller original indexes for this dataset. All public row hashes
and 182 protected artifacts are unchanged; the development README was updated.
No retrieval, embedding, hosted API
call or DB write ran. Verification:
`outputs/validation/expanded-question-references-20261123T190949Z.json`.

## First new question batch — 2026-11-23

Created cumulative [expanded_questions_v1_1.json](../data/evaluation/dev/expanded_questions_v1_1.json),
version 1.1.0. The original ten records and complete fourteen-source/151-chunk
state are unchanged; the earlier file is preserved. New P21–P30 add four
PostgreSQL-only, two Atlas-only, two combined and two unanswerable questions.
They cover all four added PostgreSQL scopes and the Atlas query catalog,
backup, maintenance and access policies. P29 asks for an unspecified table
row count; P30 asks for a backup outcome without a matching observation.

At this milestone there were **20 unique development questions: 17 answerable + 3 unanswerable**
(10 PostgreSQL-only, 5 Atlas-only, 2 combined, 3 negative). The cumulative
annotations have 44 requirements and 36 evidence records over 29 blocks/
23 chunks. Related VACUUM questions P23/P28 share a scenario family. P10–P18/P20
remain separate drafts, not automatically verified by reaching twenty records.

The checker now accepts an explicit `missing_fact` editorial review for a
documented entity, while preserving P19's default absent-entity check. It
checks complete scope, entity presence and missing-fact metadata; it does not
infer semantic unanswerability. Negative records still have no positive evidence.

**206 offline unit tests, all five dataset reference checks and Ruff's unused/
undefined-name checks passed.** All 188 protected source/data/code artifacts
are unchanged; gold is excluded from runtime question selection. No DB access,
retrieval, embedding or hosted API call ran. Record:
`outputs/validation/expanded-questions-batch01-20261123T194352Z.json`.

## Second new question batch — 2026-11-23

Created cumulative [expanded_questions_v1_2.json](../data/evaluation/dev/expanded_questions_v1_2.json),
version 1.2.0. P31–P40 add four PostgreSQL-only, two Atlas-only, two combined
and two unanswerable questions. They cover EXPLAIN units, unresolved partial-index
parameters, lag interpretation, UNIQUE/NULL semantics, unbilled-query filters,
retry limits, approved plan inspection and reporting-export isolation.
P39 asks for an unspecified emergency promotion decision-maker; P40 asks for
an unmeasured index-versus-Seq-Scan execution-time change. All four negative
categories now have records, with whole-corpus reviews rather than retrieval-miss labels.

At this milestone there were **30 unique development questions: 25 answerable + 5 unanswerable**
(14 PostgreSQL-only, 7 Atlas-only, 4 combined, 5 negative). The cumulative
annotations have 67 requirements and 53 evidence records over 41 blocks/
30 chunks. Related EXPLAIN, partial-index, lag and isolation questions retain
existing scenario families. All twenty inherited records and the complete
fourteen-source/151-chunk state are identical to version 1.1.0; prior files remain.

**10 reference-boundary unit tests and all six dataset reference checks passed.**
All 191 protected source/data/code artifacts are unchanged; no application code
or dependency changed. Gold stays outside runtime question selection. No DB
access, retrieval, embedding or hosted API call ran. Verification:
`outputs/validation/expanded-questions-batch02-20261123T200722Z.json`.

## Third new question batch — 2026-11-23

Created cumulative [expanded_questions_v1_3.json](../data/evaluation/dev/expanded_questions_v1_3.json),
version 1.3.0. P41–P50 add four PostgreSQL-only, two Atlas-only, two combined
and two unanswerable questions. Topics include multicolumn GIN, BRIN summaries,
sequence counters, ANALYZE, Atlas storage accounting and backup retention.
P47 connects the local NULL-lag decision to PostgreSQL idle-standby behavior;
P48 applies the partial-index implication rule to the declared unbilled index.
P49 asks for an unspecified individual index size; P50 asks for an unobserved
current membership list. Both have full-corpus missing-fact reviews.

At this milestone there were **40 unique development questions: 33 answerable + 7 unanswerable**
(18 PostgreSQL-only, 9 Atlas-only, 6 combined, 7 negative). The cumulative
annotations have 87 requirements and 66 evidence records over 50 blocks/
37 chunks. All 23 planned topic buckets, including all five combined buckets,
now have at least one record; their target budgets remain incomplete.
Related lag/partial-index questions retain their existing scenario families.
All thirty inherited records and the fourteen-source/151-chunk state are
identical to version 1.2.0; prior files remain unchanged.

**10 reference-boundary unit tests and all seven reference-file checks passed.**
All 192 protected source/data/code artifacts are unchanged. Application code and
dependencies are unchanged. No DB access, retrieval, embedding or hosted API call ran.
Gold remains outside ingestion and runtime question selection. Verification:
`outputs/validation/expanded-questions-batch03-20261123T201630Z.json`.

## Fourth new question batch — 2026-11-23

Created cumulative [expanded_questions_v1_4.json](../data/evaluation/dev/expanded_questions_v1_4.json),
version 1.4.0. P51–P60 add four PostgreSQL-only, two Atlas-only, two combined
and two unanswerable questions. Topics include EXPLAIN loops/averages,
Read Uncommitted, partition-parent statistics, foreign-key delete actions,
lag-observation validity and intended reporting-table access.
P57 connects the approved routine command to PostgreSQL space behavior;
P58 applies the NO ACTION default to the declared device/customer relationship.
P59 lacks an event-row retention policy; P60 lacks evidence of the stated lag
spike and its cause. Both have full-corpus missing-fact reviews.

At this milestone there were **50 unique development questions: 41 answerable + 9 unanswerable**
(22 PostgreSQL-only, 11 Atlas-only, 8 combined, 9 negative). The cumulative
annotations have 109 requirements and 82 evidence records over 61 blocks/
42 chunks. Related EXPLAIN, isolation, statistics, lag and vacuum questions
retain existing families; P54/P58 share the new foreign-key deletion family.
All forty inherited records and the fourteen-source/151-chunk state are
identical to version 1.3.0; prior files remain unchanged.

**10 reference-boundary unit tests and all eight reference-file checks passed.**
All 193 protected source/data/code artifacts are unchanged. Application code
and dependencies are unchanged. No DB access, retrieval, embedding or hosted
API call ran; gold stays outside ingestion and runtime question selection.
Verification: `outputs/validation/expanded-questions-batch04-20261123T202711Z.json`.

## Fifth new question batch — 2026-11-23

Created cumulative [expanded_questions_v1_5.json](../data/evaluation/dev/expanded_questions_v1_5.json),
version 1.5.0. P61–P70 add four PostgreSQL-only, three Atlas-only, two combined
and one unanswerable question, following the remaining source-group budgets.
Topics include partial uniqueness, lag stages, GIN components, serialization,
query time bounds/ties, backup coverage and maintenance prerequisites.
P68 connects unbilled-query filters to plan-node row estimates; P69 connects
conditional asynchronous replay-lag semantics to the local criterion's limits.
P70 lacks a documented CPU-core allocation for the named primary server.

At this milestone there were **60 unique development questions: 50 answerable + 10 unanswerable**
(26 PostgreSQL-only, 14 Atlas-only, 10 combined, 10 negative), halfway toward
the approved 120-record preparation target. The cumulative annotations have
132 requirements and 98 evidence records over 71 blocks/48 chunks.
Related isolation, query-range, EXPLAIN and lag questions retain existing
families. All fifty inherited records and the fourteen-source/151-chunk state
are identical to version 1.4.0; prior files remain unchanged.

**10 reference-boundary unit tests and all nine reference-file checks passed.**
All 194 protected source/data/code artifacts are unchanged. Application code
and dependencies are unchanged. No DB access, retrieval, embedding or hosted
API call ran; gold stays outside ingestion and runtime question selection.
Verification: `outputs/validation/expanded-questions-batch05-20261123T203929Z.json`.

## Sixth new question batch — 2026-11-23

Created cumulative [expanded_questions_v1_6.json](../data/evaluation/dev/expanded_questions_v1_6.json),
version 1.6.0. P71–P80 add three PostgreSQL-only, three Atlas-only, two combined
and two unanswerable questions. Topics include buffer counters, later-column
B-tree conditions, LIKE patterns/locales, selective inventory totals,
maintenance-window boundaries and access-record escalation.
P77 applies the local rule to explicitly hypothetical write/replay lag inputs;
P78 connects capacity approval to temporary VACUUM FULL rewrite space.
P79 lacks a matching autovacuum-setting observation; P80 lacks the usable
archive recovery point needed to quantify the incident's data-loss window.

There are **70 unique development questions: 58 answerable + 12 unanswerable**
(29 PostgreSQL-only, 17 Atlas-only, 12 combined, 12 negative). The cumulative
annotations have 152 requirements and 109 evidence records over 76 blocks/
51 chunks. All four negative buckets now contain three records each.
Related EXPLAIN, multicolumn, lag and vacuum families are retained. All sixty
inherited records and the fourteen-source/151-chunk state are identical to
version 1.5.0; prior files remain unchanged. P77's numeric inputs are raw
question data, not measured or imported observations.

**10 reference-boundary unit tests and all ten reference-file checks passed.**
All 195 protected source/data/code artifacts are unchanged. Application code
and dependencies are unchanged. No DB access, retrieval, embedding or hosted
API call ran; gold stays outside ingestion and runtime question selection.
Verification: `outputs/validation/expanded-questions-batch06-20261123T205144Z.json`.

## Completed 120-question development set — 2026-11-24

Created cumulative [expanded_questions_v1_7.json](../data/evaluation/dev/expanded_questions_v1_7.json),
version 1.7.0. P81–P130 complete the remaining fifty records: 21 PostgreSQL-only,
13 Atlas-only, eight combined and eight unanswerable. New topics include GiST/BRIN
design, predicate locks, visibility maps, freezing, primary/exclusion constraints,
and Atlas query, restore, maintenance and access boundaries. Combined questions
require both source groups; negative cases distinguish missing policies,
resource attributes, observations and unsupported quantitative/causal conclusions.

The completed distribution is **50 PostgreSQL-only + 30 Atlas-only + 20 combined
answerable questions, plus 20 unanswerable** (five in each negative bucket).
All 23 topic budgets are met. The 120 unique records contain 252 requirements
and 195 positive evidence records over 134 distinct blocks/73 chunks.
All seventy inherited records, fourteen-source/151-chunk pins and prior files
are unchanged. Gold remains outside ingestion and runtime question selection.
All 120 remain development material; this does not freeze the thesis test set.

**10 reference-boundary unit tests and all eleven reference-file checks passed.**
The 196 protected source/data/code files are unchanged. Counts, source-group
support, parent pins, raw-question-only selection and negative scope/context
reviews passed offline checks. No DB access, retrieval, embedding or hosted API
call ran. Reference integrity is not a model-quality result. Verification:
`outputs/validation/expanded-questions-complete-20261123T211259Z.json`.

## Expanded retrieval measurements — 2026-11-24

[check_retrieval.py](../scripts/check_retrieval.py) now implements
[`annotated-evidence-v1`](EVALUATION_PLAN.md#expanded-development-measurements--2026-11-24).
Schema-3 reports count each annotated chunk once and compute available claim
support using `any`/`all` rules at 5/10/20. Summary means give each answerable
question equal weight; the all-requirements-supported rate is also recorded.
Unanswerable questions retain their missing-fact review and full ranking with
`null` positive coverage. They cannot be graded for abstention without answers.

Unannotated returned chunks are listed separately with `not_reviewed` status.
They are not automatically wrong or accepted as sufficient; manual review and
versioned reference additions remain separate from raw reports. Old evidence-ID
fields remain for inspection. Question type, bucket/family and measurement/doc
hash provenance support later grouped review. Retrieval SQL, fusion settings,
model, questions, source scope and Simple's five-chunk context are unchanged.

**18 diagnostic unit tests and all eleven reference-file checks passed.**
Offline compatibility checks exercised all 120 records through each of the
three mocked retrieval paths (360 simulated question calls), including the
100-positive/20-negative split and raw-question-only inputs. These are test
fixtures, not measured retrieval runs. All 211 protected files, including
sixteen previous retrieval reports, are unchanged. No model loaded, DB connection
opened or hosted API called. Verification:
`outputs/validation/retrieval-measurements-20261123T215752Z.json`.

## Metric extension recorded for the next session — 2026-11-24

The owner agreed to [six quality metric types](EVALUATION_PLAN.md#agreed-metric-extension--2026-11-24)
at 5/10/20: recall, requirement coverage, all-requirements-supported rate,
Precision, MRR and nDCG. Retrieval elapsed time is tracked separately.
At that stopping point only the first three quality metrics were implemented;
Precision/MRR/nDCG were pending. Saving the plan changed no code, dataset, DB
or model. Measurement version/schema at that point were `annotated-evidence-v1`/3.

## Literature check of retrieval metrics — 2026-11-24

The [metric review](RETRIEVAL_METRIC_REVIEW.md) screens all 47 local PDFs
(44 distinct byte hashes) and checks the relevant evaluation sections in eight
papers. Five rendered pages verify core definitions/tables. The recommendation
is to retain the agreed six quality metrics plus time. MAP@K is optional;
Hits@K/completeness terminology varies, and our reference-based claim coverage
is not RAGChecker's semantic entailment evaluator. Label sufficiency, grouped
results and consistent alternative-evidence review remain important.
No new metric was adopted or implemented; no model/DB run occurred.

## Precision, MRR and nDCG implemented — 2026-11-25

[check_retrieval.py](../scripts/check_retrieval.py) now includes the three
additional metrics under `annotated-evidence-v2` / schema 4. All six quality
metrics are implemented at 5/10/20, giving 18 summary scores per method plus
separate retrieval time. Precision always divides by the fixed cutoff; each
question's reciprocal rank uses its first reference hit within that cutoff.
Binary-reference nDCG uses log2 discounting and an ideal ranking of
`min(k, unique_reference_count)` chunks. Definitions are in the
[evaluation plan](EVALUATION_PLAN.md#implemented-ranking-metrics--2026-11-25).

The original measurements and retrieval behavior are unchanged. Duplicate
references count once, empty positive results score zero, negative scores are
`null`, and only answerable questions enter quality means. Missing reference
annotations still need consistent semantic review. Schema-3 and older reports
remain preserved; there is no model, dependency, migration or dataset change.

**23 diagnostic unit tests and all eleven reference-file checks passed.**
All 120 records passed each of the three mocked retrieval paths (360 simulated
question calls), including strict JSON serialization, raw-question-only inputs,
six summary fields/18 cutoff scores, hand-calculated metrics and negative
exclusion. These are implementation checks, not measured retrieval results.
All 262 protected artifacts, including sixteen previous retrieval reports,
are unchanged. No DB access, model loading or hosted API call ran.
Verification: `outputs/validation/retrieval-ranking-metrics-20261125T113908Z.json`.

## Expanded retrieval comparison completed — 2026-11-25

All three methods retrieved the same 120 raw questions from the exact shared
fourteen-snapshot/151-chunk index: 360 method/question calls. All six metrics
at 5/10/20 and timing are recorded. Dense has the strongest first-five
reference scores; RRF reaches full annotated support for 96/100 at twenty.
Twenty negatives retain rankings and `null` positive scores. No answer or
abstention was generated or graded. See the
[measured comparison](EXPANDED_RETRIEVAL_COMPARISON.md) for tables, raw report
hashes, group breakdowns, timing limits and targeted evidence reviews.

Independent raw-ranking recomputation matched all scores; all 120 fused
rankings matched reconstruction from component top-20 lists. The existing
stopped PostgreSQL container was started. Exact index scope and all seven
public-table content fingerprints were unchanged afterward; no migration,
import, reindexing, trace write or hosted API call ran. All 213 protected
artifacts, including sixteen earlier retrieval reports, were preserved.
Twenty-three diagnostic unit tests and the 120-question reference checker passed.

Targeted review covered nine positives and four negative contexts. Valid
alternative passages and overstrict P108/P116 requirements limit interpretation
of strict scores. No frozen question/reference or raw report changed.
Audit prefix: `outputs/validation/expanded-retrieval-comparison-20261125T133609Z-`.

## Reference review and offline rescoring — 2026-11-25

[Version 1.8.0](../data/evaluation/dev/expanded_questions_v1_8.json) keeps all
120 raw questions, source state, group/family labels and twenty negative records.
The alignment screen covered all 120 records; twelve received targeted corrections:
P05/P48/P64/P81/P85/P91/P98/P101/P108/P116/P119/P122. Ten evidence records were
added, three removed; there are now 251 requirements and 202 evidence records
over 135 blocks/73 distinct chunks. The other 108 complete question records
are identical. Exact rationale and accepted spans are in the
[editorial change record](../data/evaluation/dev/reference_review_v1_8.json).

The new offline [rescorer](../scripts/rescore_retrieval.py) validates the pinned
parent and unchanged queries/scope, reuses `measure_evidence` and the extracted
shared `summarize` function, and preserves rankings/query hashes/original timings.
All three methods were rescored: full support at five is 83/65/82 of 100 and
at twenty 88/95/100 for dense/full-text/RRF. The original scores reproduce exactly;
independent revised calculations pass. No retrieval quality changed through this
annotation-only operation. See [REFERENCE_REVIEW](REFERENCE_REVIEW.md) for limits.

**222 offline unit tests and eleven reference-file checks passed.** All 232
protected local artifacts and all 360 rankings/query hashes/timings are unchanged.
No DB access, model/API call, retrieval, embedding, migration or reindexing ran.
This is a single-editor development review informed by earlier results, not
exhaustive pooled relevance judging or a held-out benchmark. Other unannotated
passages remain unjudged. Audit:
`outputs/validation/reference-review-20261125T140656Z-verification.json`.

## Qwen3-Reranker-4B research — 2026-11-25

The [source-backed model review](QWEN_RERANKER_REVIEW.md) compares Qwen's
published results with a separate English MTEB reranker evaluation. Both support
4B as a quality-oriented candidate; the latter directly includes ModernBERT.
These are external results, not PostgreSQL/Atlas measurements. Local model-file
sizes make a small-batch M3/24-GB trial plausible, but latency and total memory
are unmeasured. Runtime/template/quantization compatibility must be checked.
No model, dependency, index, dataset or experiment setting changed; no model
download, inference, DB access or paid call ran. Selection remains open.

## Qwen4B preparation — 2026-11-25

The owner requested preparing Qwen3-Reranker-4B. The separate
[config](../configs/reranker.toml) pins revision
`22e683669bc0f0bd69640a1354a6d0aebcfeede5`, MPS/float16 and a 2,048-token
application limit. The [smoke script](../scripts/reranker_smoke.py) has a separate
uv lock and uses native Transformers scoring with the pinned model's own template.
Nomic settings, environment locks and indexes are unchanged.

Tokenizer/config preparation completed: all 120 saved RRF questions × 20 candidates
fit without truncation, maximum 821 tokens. MPS availability is confirmed.
All 225 offline unit tests passed; a tiny random native Qwen3 forward also checked
the scoring API and oversized-input rejection. All 194 protected prior files
were preserved. No pretrained weights, DB access, hosted call or new retrieval ran.
The approximately 8-GB weight download/local smoke is an explicit separate mode.
See [setup and limits](QWEN_RERANKER_SETUP.md); report:
`outputs/reranking/qwen4b-20261125T152717058435Z.json`.

## Qwen4B weight download and local runtime — 2026-11-25

The owner authorized the download. Both pinned safetensors shards are local
under ignored `data/local/models/`, totaling 8.04 GB; their SHA-256 hashes match
the download metadata. The existing smoke passed on MPS/float16: loading took
18.51 seconds and scoring two short passages took 2.99 seconds. The relevant
EXPLAIN passage scored 0.962953 versus 0.000005104 for the unrelated passage.
Report: `outputs/reranking/qwen4b-20261125T180455418462Z.json`.
This is a runtime check, not a retrieval-quality result. No code/config/lock,
dataset or prior report changed; no DB access or hosted model call occurred.

## Qwen4B real-candidate probe — 2026-11-25

The new [probe runner](../scripts/reranker_probe.py) reuses the native smoke scorer
and existing metrics with a separate lockfile containing the same dependencies.
It reranked P05/P07/P27/P19's unchanged RRF top-20 lists: 80 pairs, MPS/float16,
one model load. Loading took 8.18 seconds; scoring totaled 110.40 seconds.
At five, supported required claims changed from 0/3 to 2/3 for P05, stayed 2/2
for P07, and changed from 1/3 to 3/3 for P27. P19 remains unscored as a negative;
its high top score (0.906653) is not evidence that Boreal's limit is known.
This targeted three-positive/one-negative check establishes feasibility, not
general quality. No references, baseline ranks, model settings or existing code
changed; no new retrieval, DB access, embedding or hosted call occurred.

All 227 offline unit tests passed. Independent checks verified candidate/source
preservation, all six metric summaries, negative exclusion and unchanged
recall/claim coverage at twenty. Results and limits are in
[Qwen setup](QWEN_RERANKER_SETUP.md#saved-candidate-probe--2026-11-25).
Report: `outputs/reranking/qwen4b-probe-20261125T181229740228Z.json`.
Audit: `outputs/validation/qwen4b-probe-20261125T181229740228Z.json`.

## Earlier reranker latency requirement — 2026-11-25, superseded

The owner initially required reranking below 10 seconds per question, preferably
much less. This requirement was later withdrawn when 4B was selected above.
The measured Qwen4B top-20 latency missed that earlier requirement. The
[source-backed shortlist](RERANKER_LATENCY_REVIEW.md) proposes Ettin 68M as the
first smaller-model probe, with Ettin 150M/GTE ModernBERT/Qwen 0.6B alternatives.
At that research step no smaller model was installed or locally verified.
The owner subsequently chose Qwen0.6B; measured results follow below.
Preserve Qwen4B results as a quality reference.

## Qwen0.6B preparation and paired comparison — 2026-11-25

The owner chose Qwen3-Reranker-0.6B for the next trial. Its separate
[profile](../configs/reranker_qwen06b.toml) pins revision
`e61197ed45024b0ed8a2d74b80b4d909f1255473`; weights are local (1.19 GB),
with a verified download hash. Smoke and all 2,400 token-fit checks passed.
Shared scripts now accept `--config`; the original 4B profile/default and
all dependency locks remain unchanged. The native scorer is unchanged.

Both models scored the same P05/P07/P27/P19 top-20 lists using MPS/float16,
batch size one and the same code. Fresh 4B rankings reproduce the historical
probe. Mean question time is 27.90 s for 4B versus 5.95 s for 0.6B (4.69x faster).
0.6B's observed range is 5.11–6.86 s, below the 10-second budget. P05 support
at five falls from 2/3 to 0/3; P07/P27 stay 2/2 and 3/3. Mean claim coverage
is 0.8889/0.6667 and nDCG@5 0.7380/0.6176 for 4B/0.6B over three positives.
Both still score related P19 text highly; no answerability threshold is selected.
This targeted sample is not general accuracy or a future latency guarantee.

All 227 offline tests passed. Independent checks verified all six metric
summaries, preserved candidates/sources, identical input token sequences and
model/code/lock hashes. No DB, embedding, new retrieval or hosted call ran.
See [comparison and report paths](QWEN_RERANKER_COMPARISON.md).

## Qwen4B batch-size-four command — 2026-11-25

The owner requested a runnable batch-size-four script. The probe now accepts
`--batch-size` (default 1), using left padding, attention masks and per-sequence
position IDs for batched native yes/no scoring. Inputs stay whole and all
candidates keep individual scores. New reports use schema 2, record batch size
and leave per-pair times null when only batch/question latency was measured.

All 229 offline unit tests passed. One native P05 check scored all 20 candidates
in five forwards, preserving the complete batch-one ranking and quality metrics;
maximum score difference was 0.003842. It took **46.36 seconds**, versus the
previous batch-one P05's 30.85 seconds. This check shows no speed gain and does
not establish general batch performance. No four-question/full-set batch-four
benchmark ran. Report: `outputs/reranking/qwen4b-probe-20261125T184838008770Z.json`.
Audit: `outputs/validation/qwen4b-batch4-20261125T184838008770Z.json`.

## Next small step

The Enhanced answer function, optional DB tracing and live runner are implemented
and checked on P07/P30/P19. Shared citation-label validation is now also tested.
Next define the first read-only DB tool and its frozen fixture. Full-set 0.6B and
additional batching comparisons are optional. Both
profiles, candidate/evidence state and prior reports are preserved.

The probe runner now accepts `--all` for the configured 120 questions, or
repeatable `--question-id` for a subset. The all-question selection was checked
offline (120 questions/2,400 pairs); that command-preparation step did not start model inference.
See [the command](COMMANDS.md#probe-qwen4b-on-saved-rrf-candidates).

The full 120-question Qwen4B comparison is now verified above: RRF top-20 →
rerank → top-5, using the same version-1.8 references and unchanged dense/RRF
baselines. Actual scoring took 87 min 23 s; the earlier small-probe projection
is superseded by this observation. Peak memory was not measured. Keep baselines
immutable; final scoring, held-out allocation and thesis settings remain open.

Dense, full-text, RRF and full-set Qwen4B diagnostics are complete. Reranker
workflow integration remains component work. Simple remains dense-only;
semantic grounding and Enhanced fixed tools follow separately. Final thesis
budgets remain open. Preserve both Atlas states, their results and P09's
explicit-role omission; no prompt was tuned to these results.
Keep all six public questions and both
raw baselines, including LLM-only-correct questions, P03's shared omission and
P05's retrieval gap. Keep gold outside generation; final scoring remains open.
Initial settings: `gpt-6-luna`, reasoning `none`, maximum 1000 output tokens;
OpenAI SDK `3.51.0`. Paid runs require `--call-api`, Standard processing,
`store=False`, a 30-second timeout and zero retries. The Simple runner writes
traces; the connectivity-only smoke does not. Current context is all five
whole chunks; a final numeric context token budget has not been selected.

The 2026-11-17 price check was $0.10 / million input and $0.50 / million output
tokens: 4,000 uncached input + 1,000 billed output would cost $0.0009 before
extra services/taxes. This is an estimate, not observed usage. Recheck
[official pricing](https://developers.openai.com/api/docs/models/gpt-6-luna) before budgeting.

Build Simple before Enhanced's hybrid/RRF/reranking and fixed tools.

## Not yet completed

- Broader paired evaluation and additional source-specific/abstention/changed-evidence cases.
- Semantic grounding/citation completeness, broader Enhanced answer evaluation and fixed tool conditions.
- Additional changed document states, frozen DB fixtures and validated tools.
- Agentic workflow, LangGraph installation and adaptive router.
- Verified P10–P18/P20 answers, a held-out test set, rubric/judges, metrics,
  quality margin, final model/settings choices, sample size and result runner.
- Supervisor review of the method design and a complete literature review.

The working study and controls are approved directions, not a frozen protocol
or evidence that Agentic RAG is better. Earlier observability/Enron proposals
are background. Detailed decisions live in PROJECT_CONTEXT and METHOD_DESIGN.

## Saved official-documentation snapshots

Each directory is under `data/local/snapshots/` and contains
`<source_id>.html` plus `manifest.json`. The original PG-EXPLAIN capture is
from 2026-11-02, the other three baseline pages from 2026-11-05; the four
expansion pages were captured on 2026-11-23. This is not an atomic capture.
The table covers HTML only; Atlas snapshots are recorded separately above.
All eight have persisted parser outputs and 113 imported/embedded chunks in
the shared index. The original four-source/49-chunk index remains separate.

| Source ID | Snapshot directory | Bytes | SHA-256 |
| --- | --- | --- | --- |
| PG-EXPLAIN | `PG-EXPLAIN-20261102T173311Z-yhdhybna` | 70029 | `22b29b578fe330ce2a1eca03dcc6ecfb540eb6211e21cfa4d61d93d55e87bf7e` |
| PG-MULTI | `PG-MULTI-20261105T191707Z-96nc6y0c` | 21135 | `df6631e673511c60f9ea45dab2b5c69ab80ff1a747117af72236006dc59063d1` |
| PG-PARTIAL | `PG-PARTIAL-20261105T191707Z-kmf7w4sp` | 26463 | `ab67b4a1909a9be617038dcea60e34b7d8f898ca9e8b5f0a569e4df389caa18e` |
| PG-STATS | `PG-STATS-20261105T191715Z-zm7b259y` | 290994 | `4b872e1cd30fd40679c000bf3e5efc15d9f1e4d7a003aed877cfe2c09381c45c` |
| PG-INDEX-TYPES | `PG-INDEX-TYPES-20261123T175401Z-9bwzmjkd` | 26162 | `174f2b0501e2f98edf2df8440a51a9de5c188526db9f0277d1e675e8d685df42` |
| PG-ISOLATION | `PG-ISOLATION-20261123T175402Z-2_17hssf` | 47604 | `1553516d656d3d557aa4c6fc0d7b93cb8c00cb5ea87352355701feb620999670` |
| PG-VACUUM | `PG-VACUUM-20261123T175402Z-lwwvgshl` | 67459 | `f8a8eca1e310b50426d903e4150a1c1a0d805ca08919454a99fdaeada258219a` |
| PG-CONSTRAINTS | `PG-CONSTRAINTS-20261123T175403Z-5w4qbo7f` | 46601 | `520904acbfd1aabb32798983b2a17aab0b70831d9a55ea4f55a76ac1f0449667` |

## Parser outputs

Eight files are under `data/local/parsed/<snapshot_id>.json`, using the
snapshot IDs above. The CLI writes JSON to stdout; saved outputs are ignored
by Git. Parser version: `postgresql-html-v1`. The eight HTML sources contain
504 blocks, including 48 headings; the original four account for 184 blocks.

| Source ID | Heading | Paragraph | Code | Table |
| --- | --- | --- | --- | --- |
| PG-EXPLAIN | 4 | 82 | 32 | 0 |
| PG-MULTI | 1 | 12 | 3 | 0 |
| PG-PARTIAL | 1 | 30 | 11 | 0 |
| PG-STATS | 2 | 5 | 0 | 1 |
| PG-INDEX-TYPES | 7 | 18 | 8 | 0 |
| PG-ISOLATION | 6 | 57 | 7 | 1 |
| PG-VACUUM | 17 | 78 | 6 | 0 |
| PG-CONSTRAINTS | 10 | 76 | 29 | 0 |

The second PG-STATS heading is `Note`, nested under its section's heading
path. This parser expects the pilot's explicitly closed DocBook HTML tags;
general web/PDF/Markdown and nested content tables are not supported.

### Expanded Atlas parser outputs

Run: `data/local/markdown/atlas-expanded-v1-hyrbftbg/`. Parser version:
`atlas-markdown-v1`. The six sources add 134 blocks, including 38 headings;
their raw copies, manifests and parsed records are beside each other.
Together with PostgreSQL, the selected scope has 638 blocks/552 non-heading
content blocks. Original Atlas v1/v2 controls are outside this expanded scope.

| Source ID | Snapshot directory within the run | Blocks |
| --- | --- | ---: |
| LOCAL-INVENTORY | `LOCAL-INVENTORY-fe15d4078bde0d46` | 22 |
| LOCAL-POLICY | `LOCAL-POLICY-cb95d1ffabe529d7` | 20 |
| LOCAL-QUERY-CATALOG | `LOCAL-QUERY-CATALOG-5040c4097f291207` | 36 |
| LOCAL-BACKUP | `LOCAL-BACKUP-680206816dba1b08` | 18 |
| LOCAL-MAINTENANCE | `LOCAL-MAINTENANCE-913bdddf1eb94c40` | 21 |
| LOCAL-ACCESS | `LOCAL-ACCESS-8206771d2a7ea5a3` | 17 |

## First steps when returning

Follow the reading order and resume checks in [HANDOFF](HANDOFF.md). Inspect
Git/service state before editing or running DB commands; dated successful
checks do not prove that local services are running in a new session.
