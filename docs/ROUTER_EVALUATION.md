# Router v5 selection and error analysis

Evaluated on 2026-12-14 using the scored
`outputs/evaluation/evaluation-20261213T204224941202Z-agentic-recovered/`
working comparison. The four policies share the same 200 question IDs and
reference requirements. The direct Agentic comparison includes nine recovered
attempts. Each workflow produced one saved answer per question, and a single
editorial review scored it. The manifest provides evidence groups. Per-question
routing targets for the full set are still open.

## Route distribution and net benefit

| Question set | Simple | Enhanced | Agentic |
| --- | ---: | ---: | ---: |
| All 200 | 117 (58.5%) | 57 (28.5%) | 26 (13.0%) |
| Development 120 | 96 (80.0%) | 18 (15.0%) | 6 (5.0%) |
| Held-out 80 | 21 (26.25%) | 39 (48.75%) | 20 (25.0%) |
| Balanced diagnostic 30 | 15 (50.0%) | 5 (16.7%) | 10 (33.3%) |

| Evidence group | Questions | Sent to Simple | Sent to Enhanced | Sent to Agentic |
| --- | ---: | ---: | ---: | ---: |
| Single document | 87 | 83 | 3 | 1 |
| Multiple documents | 33 | 16 | 13 | 4 |
| Direct sandbox tool | 15 | 5 | 10 | 0 |
| Document and sandbox tool | 15 | 1 | 11 | 3 |
| Dependent steps | 15 | 0 | 1 | 14 |
| Insufficient evidence | 35 | 12 | 19 | 4 |

Measure success against a fixed-workflow baseline using answer quality,
end-to-end latency, and estimated API cost including the routing decision.
Route share shows how often the Router delegates to simpler workflows.
For example, routing 90 of 100 questions to Agentic leaves only ten chances
to save execution cost relative to always running Agentic. The savings on
those ten must cover all 100 routing decisions for the policy to reduce API
cost, and the resulting quality must meet the study's accepted margin.

| Question set | Routed workflow execution | Router decisions | Routed total | Always Agentic | Net savings with Router |
| --- | ---: | ---: | ---: | ---: | ---: |
| All 200 | $0.091541695 | $0.010926000 | $0.102467695 | $0.122475090 | $0.020007395 |
| Held-out 80 | $0.044154095 | $0.004432500 | $0.048586595 | $0.044608085 | −$0.003978510 |

On the complete set, Router v5 saved 16.3% in estimated API cost and returned
166 fully correct answers compared with 176 for Agentic. On the held-out set,
the chosen workflows saved $0.000453990 in execution. Router overhead raised
the total cost to 8.9% above Agentic. Full correctness was 63/80 for the
Router and 74/80 for Agentic. Their p95 latencies were 40.90 s and 59.38 s.

## Where routed answers lost points

Compare the Router's answer with the standalone attempt for its chosen
workflow, then check the other two standalone attempts. A successful
alternative identifies an observed opportunity, subject to variation between
model calls and the recorded recovery attempts.

| Chosen workflow | Incorrect | Standalone chosen workflow incorrect, alternative correct | Standalone chosen workflow correct | All standalone attempts incorrect |
| --- | ---: | ---: | ---: | ---: |
| Simple | 19/117 | 12 | 1 | 6 |
| Enhanced | 9/57 | 4 | 3 | 2 |
| Agentic | 6/26 | 0 | 1 | 5 |
| All | 34/200 | 16 | 5 | 13 |

Agentic alone succeeded among the three standalone attempts on five routed
failures. The Router chose Simple for `P74` and `N047`, and Enhanced for
`N049`, `N068`, and `N070`. This identifies observed answer failures.
Expected routes should also account for which evidence and tool calls the
question requires.

- **Frozen records sent to Simple.** In `N009`, `N028`, and `N047`, Simple
  withheld the requested sandbox facts. Enhanced answered the first two.
  Agentic answered all three. Across the 10 direct sandbox cases in the
  balanced diagnostic, the Router chose Simple for five.
- **Repeated tool needed after selecting Enhanced.** In `N068`, the caller
  needed statistics for two different tables. Enhanced executed the first
  statistics call and rejected the second call to the same tool. Agentic
  executed both calls and gave both rows and storage figures.
- **Evidence obtained, final answer wrong.** In `N049`, both routed and
  standalone Enhanced obtained the backup record. Both answered yes despite
  computing a three-minute miss. In `N070`, they used the snapshot reference
  time instead of the required completion time.
- **Dependent steps missed within Agentic.** The Router sent 14 of the 15
  dependent cases to Agentic. Five of those answers were incomplete. For
  `N034`, Agentic found the scanned table and its foreign key. Argument
  checks rejected the downstream statistics lookup. Direct Agentic also
  missed the page count.

## Enhanced and Agentic by evidence group

The numbers count fully correct answers from each standalone workflow.

| Evidence group | Questions | Simple | Enhanced | Agentic |
| --- | ---: | ---: | ---: | ---: |
| Single document | 87 | 75 | 77 | 76 |
| Multiple documents | 33 | 17 | 28 | 26 |
| Direct sandbox tool | 15 | 2 | 13 | 15 |
| Document and sandbox tool | 15 | 0 | 13 | 14 |
| Dependent steps | 15 | 0 | 6 | 11 |
| Insufficient evidence | 35 | 28 | 31 | 34 |

Seven answers succeeded with Enhanced and failed with Agentic. Fifteen
succeeded with Agentic and failed with Enhanced. On the 15 direct sandbox
questions, Agentic skipped document search in all saved attempts and had a
1.85 s median. Enhanced always searched and reranked documents and had a
57.84 s median. This group had a lower total estimated API cost with Agentic
($0.00370 versus $0.00844). The multiple-document group is a more promising
place to look for distinct value from Enhanced.

## Offline substitution for Enhanced routes

For each Router v5 decision that chose Enhanced, substitute that question's
saved standalone Agentic attempt and keep the recorded router decision cost
and duration. Reuse the original routed attempts for Simple and Agentic
decisions. This recombines observed answers and timings without a new model
run. It preserves all Simple choices, including misroutes, and includes the
recorded Agentic recoveries where applicable.

| Question set and policy | Fully correct | Estimated API cost | p95 latency |
| --- | ---: | ---: | ---: |
| All 200, Router v5 | 166/200 | $0.10247 | 39.61 s |
| All 200, Enhanced routes substituted | 171/200 | $0.09627 | 58.54 s |
| All 200, Always Agentic | 176/200 | $0.12248 | 80.81 s |
| Held-out 80, Router v5 | 63/80 | $0.04859 | 40.90 s |
| Held-out 80, Enhanced routes substituted | 66/80 | $0.04384 | 66.10 s |
| Held-out 80, Always Agentic | 74/80 | $0.04461 | 59.38 s |

This diagnostic supports testing a two-route policy on development questions.
The substitution recovers some correct answers and reduces estimated API
cost, while increasing p95 compared with Router v5. It leaves a held-out
quality gap of eight answers versus Always Agentic.

## Signals for a second routing decision

All 21 held-out attempts routed to Simple have status `ok` and outcome
`completed`, including the seven incorrect answers. The editorial judgments
identify five of those seven as semantic abstentions and two as substantive
answers. Standalone Agentic answered all seven correctly in the working copy.
This makes a structured insufficient-evidence signal worth testing, provided
the workflow emits it at runtime. The saved editorial labels describe what
the answers mean and must stay outside runtime inputs. An operational status
check alone would have missed all seven cases.

A proposed experiment compares a versioned one-shot Simple/Agentic prompt
against Router v5 and Always Agentic on development questions. A separate
variant allows one escalation to Agentic when Simple reports insufficient
evidence. Record the reason and sum the first attempt and escalation's costs
and timings. A broader verifier would need the question, candidate answer,
and evidence to assess unsupported claims.

## Interpreting calls and local runtime

The complete comparison traces contain 200 hosted requests for Simple,
391 for Enhanced, 508 for Agentic, and 520 for Router v5. Router v5 includes
200 separate routing requests. Total recorded tokens were 427,705, 1,151,802,
1,094,372, and 826,055, respectively. Estimated API cost applies the saved
rates to actual token buckets. Request count, token volume, and estimated
API cost describe different properties of each workflow.

Enhanced reranking consumed 10,402.45 s across the 200 attempts, about 96%
of its measured end-to-end time. Agentic uses the same local reranker when
it calls document search. Local execution contributes to response latency
and has no hosted token charge. Record component latency separately to show
which stage consumes time. Measure energy directly if reporting local dollar
cost.

In the saved Agentic records, 28 document-search spans across 26 questions
exceed their own attempt's end-to-end time by more than 0.1 s. For `P93`, the
stored tool span is 1,027.57 s and the attempt timer is 36.97 s. Keep Agentic
tool-time aggregates out of the thesis until reconciled. This issue concerns
database-derived span durations. The end-to-end timer, request counts, and
token-based estimates come from separate fields.

## Why the checklist Router trailed standalone Agentic

The [checklist run](STATUS.md#router-only-200-question-result--2026-12-16)
scored 167/200 versus 176/200 for saved standalone Agentic. Agentic answered
16 correctly that the Router missed. The Router answered seven correctly
that Agentic missed. The Agentic baseline includes nine recovery attempts,
and the two runs use different code snapshots.

| What happened on the 16 Agentic-only successes | Questions |
| --- | ---: |
| Simple or Enhanced reported sufficient evidence and ended the run | 8 |
| Simple escalated once to Enhanced | 5 |
| Agentic was already the final workflow | 3 |

- **Check coverage and correctness separately.** In N070, the backup record
  supplied its completion time (01:37 UTC) and snapshot reference time
  (01:01 UTC). The checklist selected the snapshot time for the age calculation.
  Its quote matched the record, so the answer passed the evidence check.
- **Match escalation to the evidence needed.** In N047, Simple classified
  missing frozen row estimates as a document gap. Enhanced looked up orders
  once and still lacked customers' statistics. In N068, a sandbox gap sent the
  question from Enhanced to Agentic, which retrieved both table records.
- **Account for the first attempt.** The Router ran 72 fallbacks. Thirty
  occurred on questions with no complete answer in the fixed evidence scope.
  The question labels were used in this review. At runtime, a repeat lookup
  can only be skipped when the workflow has checked the same entity, parameters
  and state and a second workflow would have the same evidence scope.

### Offline two-route comparison

The replay used the new Router's saved initial decisions. It kept Simple
decisions and mapped Enhanced or Agentic decisions to standalone Agentic.
It then selected the saved standalone answer for each question and added the
new Router's recorded routing requests, token costs and decision times.
No extra hosted calls were made.

| Policy | All questions | Development | Previously reserved split | API requests | Estimated API cost |
| --- | ---: | ---: | ---: | ---: | ---: |
| Checklist Router, live | 167/200 | 99/120 | 68/80 | 694 | $0.16014 recorded usage |
| Simple/Agentic replay | 168/200 | 101/120 | 67/80 | 561 | $0.09639 |
| Standalone Agentic, saved | 176/200 | 102/120 | 74/80 | 508 | $0.12248 |

The replay estimates savings while leaving an eight-answer gap to Agentic.
It combines separately timed attempts and does not measure a live two-route
policy. A next development experiment can select Simple for clear document
questions and send frozen observations and dependent lookups directly to
Agentic. Compare it against standalone Agentic and the current Router on
the same development cases before considering changes to the default.
