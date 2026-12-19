# Router V10 error analysis on 200 questions

**Date:** 2026-12-19. The scored recovered comparison is
`evaluation-20261218T233634083577Z`. V10 has 38 failed binary judgments.
All 152 traces (four workflows on these 38 questions) matched their saved
records in PostgreSQL. The local `v10_failure_trace_audit.json` preserves
the original model inputs, outputs, sources, tool arguments and validation
spans used here. No new inference or hosted requests were made. The saved
grades are unchanged.

## What caused the 38 failures?

The following editorial primary-cause classification assigns each failure
to one category. Some cases have secondary causes. Completeness means the
answer misses a requirement even though supporting information was available
or could be inferred from the supplied evidence.

| Primary failure | Simple initial route | Agentic initial route | Total |
| --- | ---: | ---: | ---: |
| Answer completeness / explicitness | 16 | 4 | 20 |
| Wrong scope, date, verdict or timestamp | 0 | 4 | 4 |
| Missing document coverage | 9 | 0 | 9 |
| Missing tool/policy evidence or recovery | 0 | 3 | 3 |
| Frozen-record question sent to Simple | 2 | 0 | 2 |
| Total | 27 | 11 | 38 |

All 38 passed `answer_status_validation`; none triggered `answer_review`.
The model reported `answered` on 34 failures and `insufficient_evidence` on
N040, N058, N059 and N079. Every failed Simple route reported `answered`, so
none escalated. Across all 200 routed attempts, only N005 and N032 escalated,
and there were zero answer-review requests. The status check validates the
output format and citation-label membership, leaving semantic coverage and
correctness to the model. No terminal technical or API failure remains.

The full-answer rubric is deliberately strict. Several questions ask for a
short explanation while their requirements also include qualifications or
related details (for example P23's concurrent-use restriction and P109's
archive/authorization responsibilities). Those omissions count as zeros even
when the main answer is correct. The same rule applies to all four arms.
Ten questions failed in every arm; 28 Router failures have at least one
successful fixed-workflow answer. A zero should therefore be interpreted
alongside the recorded failure reason.

## Why Enhanced scored higher

| Paired outcome | Questions |
| --- | ---: |
| Both correct | 151 |
| Enhanced correct, V10 incorrect | 18 |
| V10 correct, Enhanced incorrect | 11 |
| Both incorrect | 20 |

V10 initially selected Simple on 14 of the 18 Enhanced-only successes and
Agentic on four. Eight of those Simple failures omitted available detail;
four lacked a needed document detail (P37, P58, N024, N062); two required
frozen-record tools (N030, N054). The four Agentic cases were P19, P29, N026
and N059. Enhanced gained seven net correct answers overall (169 versus 162).
V10 has two route choices, Simple and Agentic. Enhanced is unavailable as
an initial choice under `router_v8`.

The hindsight union of standalone Simple and Agentic covers 185 questions;
including Enhanced increases that union to 189. The four uniquely successful
Enhanced cases among the fixed arms are P98, P118, N059 and N071. V10 already
answers N071 correctly. A three-route policy is therefore worth measuring,
alongside improving the evidence and generation behavior shared by the arms.

The Router's initial retrieval uses a dense top five and sends at most 700
characters per chunk to its decision model. Simple then receives the five full
chunks. In all 27 failed Simple routes, its answer request was identical to
standalone Simple's (question, full source text and order, instructions,
generator settings and response format). Standalone Simple succeeded on P09,
P27, P62, P64, P94 and P102, demonstrating output variability even with
identical inputs. Enhanced's RRF and reranking recover more specific chunks
in cases such as P37, N024 and N062. Tool access supplies the frozen facts for
N030 and N054. Merely changing the workflow choice cannot reliably repair
omissions when the required evidence is already in the answer prompt.

## Simple-route failure details (27)

The source labels below refer to the actual V10 answer input. Chunk IDs and
full text are available in the local trace audit. `S/E/A` reports the three
fixed-arm correctness grades in that order.

| ID | S/E/A | Principal cause | Recorded evidence and failure |
| --- | --- | --- | --- |
| P03 | 0/0/0 | Completeness | PG-PARTIAL S1 describes recognized implication; S2/S3 discuss planner usage choices. Answer omits that eligibility does not guarantee selection. |
| P09 | 1/0/1 | Completeness | LOCAL-INVENTORY S1 explicitly identifies the reporting role. V10 names the replica and rule but omits the role. |
| P23 | 0/0/0 | Completeness | PG-VACUUM S3 describes the ACCESS EXCLUSIVE restriction on concurrent use. V10 names the lock without that consequence. |
| P27 | 1/1/1 | Completeness | LOCAL-QUERY-CATALOG S2 supplies `recorded_at >= $2 AND recorded_at < $3`; V10 replaces the half-open interval with a generic timestamp range. |
| P37 | 0/1/1 | Document coverage | Dense results include the local inspection policy and a PG-EXPLAIN chunk about timing limits. Enhanced and Agentic retrieve PG-EXPLAIN chunk ending `dee895aaf` with actual row counts and runtime; V10 omits those measurements. |
| P38 | 0/0/1 | Document coverage | Dense results lack the first non-transaction-control statement boundary. Agentic retrieves PG-ISOLATION chunk ending `5a67cbe32` with that precise snapshot rule. |
| P57 | 0/0/1 | Document coverage | Dense results lack the fully free trailing-page and exclusive-lock exception. Agentic and Enhanced retrieve PG-VACUUM chunk ending `c0012d49d`; Agentic states the exception. |
| P58 | 0/1/1 | Document coverage | S2 contains the exact devices-to-customers FK, but the dense set lacks the PostgreSQL NO ACTION explanation. V10 omits exact relationship and constraint consequence. Agentic retrieved PG-CONSTRAINTS; Enhanced also used frozen schema evidence. |
| P62 | 1/1/1 | Completeness | PG-STATS S5 explicitly defines the sender-received notification interval. V10 explains milestones but omits the notification. |
| P64 | 1/1/1 | Completeness | PG-ISOLATION S1/S2 describe retrying serialization failures. V10 describes anomaly prevention and aborts but omits application retry. |
| P69 | 0/1/1 | Completeness | LOCAL-POLICY S1 excludes application correctness, durability and promotion safety from the lag criterion. V10 gives only the general health boundary. |
| P77 | 0/0/0 | Document coverage | S4 describes WAL processing collectively; the individual write and replay field definitions are absent. V10 calculates the correct lag verdict but fails to explain the different milestones. |
| P82 | 0/1/1 | Completeness | PG-EXPLAIN S1 explicitly states that the additional check increases cost slightly. V10 explains the filtered row counts and omits cost. |
| P94 | 1/1/1 | Completeness | PG-ISOLATION S2 includes ignored deleted rows and WHERE rechecking. V10 gives only the update branch. |
| P98 | 0/1/0 | Completeness | PG-VACUUM S3 describes forced vacuum for old unfrozen XIDs. V10 names wraparound protection but omits freezing as the mechanism. |
| P102 | 1/0/1 | Completeness | LOCAL-INVENTORY S1 says footprints include associated indexes and auxiliary storage. V10 gives correct table/size but omits that definition. |
| P105 | 0/0/0 | Completeness | LOCAL-POLICY S2 explicitly separates an inventory snapshot from the current deployment. V10 omits that boundary. |
| P109 | 0/0/0 | Completeness | LOCAL-BACKUP S1 contains the operator's archive/checksum duty and schema owner's authorization. All answers omit these requirements. |
| P114 | 0/0/1 | Completeness | LOCAL-ACCESS S1 describes archive supply and verification; V10 only states lack of overwrite authority and restore approvals. |
| P117 | 0/0/0 | Completeness | LOCAL-QUERY-CATALOG S4 says eligibility does not guarantee selection or speed. V10 omits the speed boundary. |
| P118 | 0/1/0 | Completeness | LOCAL-MAINTENANCE S1 states separate approval, agreed workload and measurement procedure. V10 omits those prerequisites despite giving the correct latency explanation. |
| P122 | 0/0/0 | Document coverage | S1 contains reporting-export profile and retry policy, both omitted. The dense set also lacks the detailed Serializable anomaly-monitoring explanation. |
| N024 | 0/1/1 | Document coverage | Dense set contains catalog constraints but no PostgreSQL automatic unique B-tree explanation. Enhanced and Agentic retrieve PG-CONSTRAINTS chunk ending `c1410474a`. |
| N030 | 0/1/1 | Wrong route | The declared predicate in S4 is `billed IS NOT TRUE`; the question asks for the frozen index, which has predicate `billed = false`. Both successful arms execute `list_table_indexes`. V10 executes no tool and gives the wrong inclusion result. |
| N045 | 0/0/1 | Document coverage | S2 contains the declared default delete behavior but no explicit NO ACTION definition. Agentic retrieves the PostgreSQL constraint explanation. |
| N054 | 0/1/1 | Wrong route | S1 contains the reference DDL and `external_code`, but no recorded constraint name. Both successful arms inspect the frozen schema; V10 never calls a tool and omits `customers_external_code_key`. |
| N062 | 0/1/1 | Document coverage | Dense results describe cost-based choices generally; Enhanced and Agentic retrieve PG-EXPLAIN chunk ending `a75d4777d`, which explicitly describes nonlinear costs and the toy-table example. |

## Agentic-route failure details (11)

| ID | S/E/A | Principal cause | Recorded evidence and failure |
| --- | --- | --- | --- |
| P19 | 1/1/1 | Wrong scope | V10 and standalone Agentic receive the same five search chunks in the same order. LOCAL-POLICY explicitly limits the five-second rule to Atlas; V10 leads with a numeric limit without withholding Boreal's value. |
| P21 | 0/0/1 | Completeness | `search_documents` returns PG-INDEX-TYPES with Hash and the equal operator. V10 omits the explicit `=` operator. |
| P29 | 1/1/0 | Completeness | Correct statistics tool returns estimated_rows=1,000,000. V10 supplies that estimate without expressly stating that the exact row count is unavailable, and reports `answered`. Enhanced states both. |
| P74 | 0/0/1 | Completeness | LOCAL-INVENTORY chunk ending `5cfe28902` explicitly excludes system catalogs and views. V10 also ran two unnecessary sandbox lookups, initially rejected and then recovered in the same turn. It omits the exclusion. |
| N026 | 0/1/1 | Wrong date | Correct `explain_query` result contains `2026-11-01T00:00:00`. V10 reproduces it then adds the contradictory “December 1” parenthesis. |
| N040 | 0/0/0 | Incomplete evidence | Correct recorded plan lacks isolation metadata. V10 properly abstains but obtains no local transaction-policy context and omits the required distinction. |
| N049 | 0/0/1 | Contradictory verdict | Tool completion 02:12 UTC and policy 15 minutes are correct. V10 computes 18 minutes and three minutes late but begins with Yes. Enhanced makes the same error; Agentic says No. |
| N058 | 0/0/0 | Completeness | Correct plan has no shared-buffer counters. V10 correctly withholds a hit rate but omits the explicit missing shared-read counter. |
| N059 | 0/1/0 | Failed tool recovery | Router previews contain `atlas_app.customers`. Direct Agentic receives only the question, then its schema and statistics calls for that table both fail the grounded-argument check. It stops without document search. Enhanced uses document context and the statistics tool. |
| N070 | 0/0/0 | Wrong timestamp | V10 retrieves both timestamp values and maintenance policy. It calculates age from 01:01 snapshot time (6 days 59 minutes), not run completion at 01:37 (6 days 23 minutes). It correctly reports failed integrity and fails the age explanation. Enhanced and Agentic likewise confuse the timestamps. |
| N079 | 0/0/1 | Incomplete evidence | V10 obtains the 80,000-row estimate. It proposes `explain_query(Q-ATLAS-UNBILLED)` with an ungrounded ID, receives rejection, and finalizes. Standalone Agentic instead calls `inspect_table_schema` for `atlas_app.orders` and obtains billed nullability. |

P74's two rejected calls were recovered immediately. N059's two and N079's
one remained rejected. No other failed V10 attempt had a rejected argument.
The N070 maintenance policy states the maximum record age but does not
explicitly identify the completion field; the separate RPO policy explicitly
uses snapshot reference time. This creates a field-selection ambiguity worth
tracking separately. The frozen rubric and corpus remain unchanged.

## Proposed repairs to compare

1. **Preserve evidence when Router selects Agentic directly.** The current
   router passes the initial dense results to Simple and passes them to Agentic
   only through a Simple fallback. Direct Agentic receives the raw question
   with an empty source list. Make the retrieved chunks available to direct
   Agentic as provisional evidence, with source identity and scope preserved.
   The agent can still request better chunks or sandbox records. N059 provides
   a directly observed reason to test this, including whether redundant
   document searches decrease.
2. **Route by evidence coverage and source type.** A request for frozen state
   requires the corresponding observation or explicit lookup. Use the routing
   call to identify question-derived requirements and missing evidence, without
   sending benchmark labels or expected answers. Test a conservative Simple
   decision and a three-route candidate that offers Enhanced for missing
   document evidence or bounded independent tools. Measure both cost and quality.
3. **Improve answer completeness and internal consistency.** In the answer
   generation call, require a check of every part of the user's question,
   required conditions, exact fields and contradictory verdicts. Where a
   semantic review is tested, keep it bounded and selective; measure its
   marginal benefit against the V9 unconditional review cost. Technical output
   validation remains separate. Avoid question-specific exceptions or literal
   quote requirements in runtime code.
4. **Improve Agentic feedback and scope interpretation.** Recover missing
   identifiers using available document evidence or a document lookup, preserve
   supplied hypothetical values, and distinguish exact observations from
   estimates. Field-specific timestamps need their correct policy meaning.

Start with the 38 failures plus matched successful controls, with all baseline
outputs unchanged. Measure semantic completeness, extra API calls, latency,
and route distribution before approving any new default. A 38-case repair
diagnostic is development evidence; it cannot establish general performance.

## Why the 40-question diagnostic and full benchmark differ

The same 40 question IDs appear in the full recovered run. The question
texts, V10 prompt hashes, document dataset hash and reranker settings match.
The previous standalone Agentic used controller V4 and the previous Simple
used plain answer generation. Their full-run replacements use V5 and the
V10 answer-status policy. Enhanced uses the same configured policy in both
comparisons. The saved binary judgments give:

| Workflow | Original 40-case run | New run, same 40 IDs | Remaining 160 IDs |
| --- | ---: | ---: | ---: |
| Simple | 20/40 | 19/40 | 101/160 |
| Enhanced | 29/40 | 29/40 | 140/160 |
| Agentic | 28/40 | 35/40 | 146/160 |
| Router V10 | 35/40 | 30/40 | 132/160 |

On the same 40 IDs, V10 again chooses Simple 15 times and Agentic 25 times.
P102 changes from Agentic to Simple and N023 changes in the opposite
direction. Seven previously correct Router answers lose a point (P09, P21,
P58, P69, P94, P102, P19); P84 and P115 gain one. Six of the seven losses
keep the same initial workflow. PostgreSQL trace read-back confirms that
the entire Simple model request input is identical across the two runs for
P09, P58, P69, P94 and P115. Four lose required details; P115 gains the
previously omitted filters. This demonstrates generation variability under
unchanged inputs. The new Agentic run gains seven correct answers on the same
IDs while using the revised controller and status policy; the individual
effects of policy and sampling have not been isolated.

The other 160 cases contain 75 single-document questions and 24
multi-document questions. V10 starts Simple on 84 of them and Agentic on 76.
The Router's overall initial Simple share rises from 37.5% to 49.5%. The
failure analysis shows why document-route completeness and evidence coverage
matter to the full-set result. A one-sample diagnostic cannot establish
stable relative workflow accuracy.
