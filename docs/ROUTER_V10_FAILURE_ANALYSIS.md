# Router V10 failure and Always Agentic comparison

**Date:** 2026-12-18. Scope: the completed 40-question diagnostic and its
matched standalone and V9 arms. Use the saved binary rubric judgments. This
analysis inspected 42 existing traces (V10, Always Agentic and V9 on 14
questions) and verified each against PostgreSQL. No new hosted call was made.

## Why V10 scored 0 on five questions

All five attempts completed successfully and passed the technical answer-status
check. There were no rejected tool arguments on these five V10 attempts.
Three answers omitted required details. Two contained a contradiction or used
insufficient/wrong evidence. These are failures under the complete-answer
rubric, not five operational errors.

| Question | V10 route | Correctness failure | Trace evidence and cause |
| --- | --- | --- | --- |
| P84 | Agentic | Correctly rejects automatic compensation by a later GiST column, but omits that conditions on any subset of columns are supported. | V10 and Always Agentic searched and received the same five chunks in the same order. The first `PG-MULTI` chunk includes the omitted subset statement. The model omitted an available fact. |
| P115 | Simple | Correctly rejects SELECT-list presence as predicate implication, but omits the actual `customer_id = $1` and `created_at >= $2` filters. | V10 and V9 received exactly the same five dense chunks. V10's S3 contains the query and S4 the partial-index predicate. V9's reviewed answer included the filters. This is answer completeness, not failed retrieval. |
| N049 | Agentic | Starts with Yes, then correctly calculates an 18-minute delay and a three-minute miss. The two verdicts conflict. | The backup tool returned completion at 02:12 UTC. The top searched policy chunk specifies 15 minutes. Both V10 and Always Agentic received these facts. V9's structured calculation produced the correct negative verdict. V10's technical check accepted the contradictory language. |
| N058 | Agentic | Correctly withholds a numerical buffer hit rate, but does not explicitly name both missing shared hit and read counters. | V10 and Always Agentic obtained the identical recorded plan, with no corresponding buffer counters. V9 explained the absence of both fields. This is a rubric-completeness failure; V10 did not invent a measurement. |
| N070 | Agentic | Uses snapshot reference time 01:01 instead of completion time 01:37 on Nov 30 to assess age at Dec 6 02:00. Correct age is six days and 23 minutes. The integrity check failed. | The backup record contained both timestamps and the failed check. V10 called only `get_backup_run`, did not retrieve the maintenance policy (24-hour limit), and finalized with `insufficient_evidence` after two Agentic model requests although calls remained. V9 retrieved the policy but also used the wrong field. |

V10's technical validation cannot detect these omissions or contradictions.
P84/P115/N058 are substantive partial-credit cases under a binary full-answer
rubric. N049 exposes the trade-off from removing mandatory deterministic
calculation formatting; the arithmetic is correct but the verbal verdict conflicts.
N070 requires both retrieval of the applicable rule and use of the correct
field from the record. The model did not exhaust its tool budget.

## Why V10 scored better than the matched Always Agentic arm

V10 scored 35/40 against Always Agentic's 28/40. Nine questions were correct
only in V10; two only in Always Agentic (P84 and N049). The advantage divides
into two parts. The 15 Simple routes yield four net additional correct answers.
The 25 Agentic routes yield three net additional correct answers. The latter
uses a revised controller and answer policy, so the entire seven-answer gain
cannot be attributed to the Router selection alone.

| V10 initial route | Questions | V10 correct | Always Agentic correct on same questions | V10 API cost | Always Agentic API cost | V10 median | Always Agentic median |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Simple | 15 | 14 | 10 | $0.006927 | $0.010627 | 2.13 s | 32.84 s |
| Agentic | 25 | 21 | 18 | $0.017177 | $0.013990 | 24.54 s | 3.08 s |
| All questions | 40 | 35 | 28 | $0.024104 | $0.024617 | 2.70 s | 25.03 s |

### Four gains on Simple routes

| Question | Always Agentic failure | V10 success mechanism |
| --- | --- | --- |
| P09 | Called `get_replica_lag` for `Atlas inventory` and `Atlas`; both returned `not_found`. It did not search documents. | Dense chunks identify the reporting replica and inclusive five-second policy. The question asks which rule applies, so Simple answers from the two documents. |
| P106 | Called the recorded plan tool only and omitted the inclusivity of the lower bound. | Dense chunks give the catalog SQL and inclusive parameter interpretation directly. |
| P120 | Retrieved general PostgreSQL behavior but missed the local maintenance-policy chunk; also proposed an unnecessary unsupported table-statistics call. | The dense result includes the local prohibition on inferring exact new cardinalities as well as PostgreSQL sampling. |
| N004 | Called lag tools despite the hypothetical four-second premise. After multiple searches and one rejected identifier, it obtained an actual 12-second observation and incorrectly substituted it for the question's four seconds. | Simple used the supplied hypothetical values and retrieved policy limits. It calculated the 135-minute restore, 15-minute miss and passing four-second lag. |

### Five gains on Agentic routes

| Question | Always Agentic failure | V10 observed behavior |
| --- | --- | --- |
| P68 | Queried the recorded plan; included the SQL predicate but did not explicitly name false and NULL as qualifying states. | Called both `explain_query` and `search_documents`; the catalog states false and NULL, and PostgreSQL explains emitted rows. |
| P102 | Proposed an unsupported statistics lookup, then obtained the same five document chunks as V10 in the same order. Its answer omitted associated indexes and auxiliary storage. | One document search and a complete answer that preserves the inventory's footprint definition. Both saw the required fact, so this is an output-completeness difference. |
| N031 | Obtained the successful backup and eight-minute age, but stopped without the maintenance rule and withheld the verdict. | Obtained the same tool result, searched the policy and applied the 24-hour limit. |
| N071 | Its index lookup was rejected before the table was grounded. It subsequently searched documents three times without retrying the necessary inventory call. | Proposed document search and index lookup together. After the search grounded `atlas_app.orders`, the V10 controller recovered the rejected call in the same turn. Its actual index record had `valid: false`, and policy supplied the measurement requirement. This is a demonstrated tool-revalidation benefit. |
| P19 | Called `get_replica_lag` with `Boreal` (not found). Then it read the same set of five chunks as V10 but discussed the Atlas limit and a missing observation rather than withholding the Boreal limit. | Searched for the environment policy and explicitly recognized the scope boundary. Its status was insufficient evidence. |

The inverse cases were P84 and N049. Both V10 and Always Agentic obtained the
needed evidence; Always Agentic's response included the omitted subset detail
and gave a consistent notification verdict respectively.

### Cost and latency mechanism

V10's 15 Simple routes used 30 model calls including routing, versus 37
Always Agentic calls for those IDs. V10 performed no sandbox or document-search
tool calls after its initial dense retrieval in this subset, while Always
Agentic performed 23 tools including 16 reranked document searches. On the
25 Agentic routes, V10 spent more API cost ($0.017177 versus $0.013990) and
made more model requests (91 versus 71, including Router decisions). Its median
latency for those questions was also higher because the baseline often gave
shorter tool sequences. Savings on Simple routes offset the extra cost on the
Agentic routes. Total Agentic document-search tool calls fell from 31 to 14.
V10 had 208,079 total model tokens versus 230,898 for Always Agentic, despite
121 versus 108 model requests. Its 40 routing requests cost $0.005295.

## Interpretation and next comparison

The observed routing benefit is four extra correct answers on Simple routes
and substantial savings for those questions. The revised V10 Agentic path
contributes three net extra answers on its assigned subset. The V10 path uses
`agentic_controller_v5`, preserved evidence and same-turn revalidation, and
model-reported answer status; the saved standalone Agentic used
`agentic_controller_v4` and ordinary answer generation. A matched test of
Always Agentic using V10's controller and answer-status policy would isolate
routing benefits from controller and generation differences. No new test has
been started. The diagnostic contains previous failures and one sample per
policy; the earlier standalone Agentic run scored 33/40 on these same IDs
under its saved grades. The full thesis conclusion needs matched evaluation
with the final policy and consistent scoring.

The detailed original answers are in
`outputs/evaluation/evaluation-20261218T124701797725Z/question_comparison.md`.
The read-only trace analysis and route-specific cost calculations are in
`outputs/evaluation/evaluation-20261218T124701797725Z/failure_localization.json`.
