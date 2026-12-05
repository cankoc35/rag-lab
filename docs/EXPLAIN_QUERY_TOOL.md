# Recorded query plans

`explain_query_v1` reads a fixed PostgreSQL EXPLAIN JSON example for one
allowlisted query ID. The plans are authored synthetic deployment evidence,
stored outside the retrieval corpus with `plan_origin="authored"`.

## Input and result

The sole model argument is `query_id`, one of `Q-ATLAS-CUSTOMER-LOOKUP`,
`Q-ATLAS-DEVICE-RANGE` or `Q-ATLAS-UNBILLED`. The application binds a known
`state_id` and a read-only connection. Selection requires the query ID to occur
in the question or accepted document sources. Missing IDs leave the call list
empty. Arbitrary SQL is outside this contract.

The result preserves `state_id`, `query_id`, `status`, fixed `parameters`, the
complete `plan` array and `recorded_at`. A missing record returns `not_found`
with null parameters, plan and timestamp. Unknown states are configuration
errors. SQL errors propagate to the tool span.

The plan retains child `Plans`, index names, conditions, filters, sorts and
estimates. `Startup Cost` and `Total Cost` use planner cost units. `Plan Rows`
is an estimate. Recorded plans establish the chosen scan in that example.
The index listing separately establishes recorded index presence. Measured
execution time requires runtime evidence.

## Fixture and storage

The [fixture](../data/sandbox/query_plans_v1.json) version `1.0.0` contains
three states and four plans. `atlas-schema-v1-a` shares its deployment identity
with the existing schema and index fixtures.

| State | Records |
| --- | --- |
| `atlas-schema-v1-a` | Customer lookup uses Index Scan on `idx_atlas_orders_customer_created`. Device range uses Sort above Seq Scan. Unbilled orders use Sort above Seq Scan. |
| `atlas-plans-v1-b` | Customer lookup uses different fixed parameters and a Seq Scan. Device and unbilled plans are absent. |
| `atlas-plans-v1-empty` | No plans recorded. |

The authored `recorded_at` value identifies the fixed example. It carries no
production freshness claim. The fixture describes the selected queries only.

[Migration `0007`](../migrations/versions/0007_create_query_plan_states.py)
creates `query_plan_states` with one row per state, fixture provenance and a
JSONB map keyed by query ID. The [importer](../scripts/import_query_plans.py)
validates duplicate IDs, parameter keys, UTC timestamps, finite estimates and
nested nodes. Imports are transactional. Identical reimports are accepted and
conflicting states abort the whole batch.

## Enhanced integration

[Catalog v1.3.0](../data/tools/catalog_v1_3.json) enables five capabilities.
Enhanced v5 binds `--plan-state-id`, discovers up to three additional tools and
uses one selection request. Python validates and executes selected calls in
order. `answer_tools_v4` adds recorded-plan interpretation to the existing
schema/index rules. Trace spans preserve exact arguments, result, authored
origin, fixture hash, prompt and citation labels.

The [development cases](../data/evaluation/dev/query_plan_questions_v1.json)
are separate from the 120 document questions and original tool-discovery set.

| Case | Check |
| --- | --- |
| EQ01 | Index Scan, index name, estimated rows and cost. |
| EQ02 | Sort and the child Seq Scan for device events. |
| EQ03 | Documented partial index compared with a recorded Seq Scan. |
| EQ04 | Index listing and query plan used together. |
| EQ05 | The same query with different fixed parameters and state. |
| EQ06 | An allowlisted query with no plan in the selected state. |
| EQ07 | Missing query ID with zero tool calls. |
| EQ08 | Estimated planner cost and missing measured runtime. |
| EQ09 | Query ID outside the allowlist with zero tool calls. |

Expected calls and answers stay in evaluation. Unit and real-SQL tests cover
the fixture, migration, atomic import, state isolation, selection boundaries,
evidence assembly and temporary traces. The missing-input workflow returns the
fixed insufficient-evidence reply when there are no sources.

## Local verification

Migration `0007` is applied locally. All three states, four plans and their
fixture hash matched read-back. 402 unit and 77 PostgreSQL integration tests
passed, including all nine development cases with model stubs and actual SQL.
Local hybrid discovery with all enabled cards found the complete required set
at three for all seven tool-required cases. The other two cases require no
execution and are evaluated separately.

The embedding artifact is
`outputs/tool_embeddings/20261205T162711284653Z/tool_embeddings.json`. Its
imported collection ID is
`tools-382b89e459031fa4081c29a23c8678e8a248cd6a3799907e8e0a62cd4f38d906`.
Exact float32 vectors, input hashes, schemas and catalog hash matched read-back.

## Live verification — 2026-12-05

EQ04 asked whether the customer/created-at index exists and whether the recorded
customer lookup plan uses it. `gpt-6-luna` selected `list_table_indexes` and
`explain_query`, although schema inspection was also offered. It cited index
presence and key order from `[S6]` and the matching Index Scan from `[S7]`.
It labeled the plan authored and synthetic and reported the fixed parameters.
The answer meets the development reference.

Run `enhanced-tools-20261205T162809282876Z`, trace
`77ad6e3c-d7d8-4b75-abf7-dde1c2cf87ea`. All eleven spans completed. Two hosted
calls used 6,423 input and 231 output tokens. The question took 33.86 seconds
excluding model loading, including 26.96 seconds for reranking.

EQ08 asked whether total cost establishes measured milliseconds. Luna selected
only `explain_query`. It correctly identified Total Cost 42.7 as planner cost
units and reported that the plain recorded plan supplies no measured execution
time, citing `[S6]`. The answer meets the development reference.

Run `enhanced-tools-20261205T162932644599Z`, trace
`6014e682-d9af-4818-9cb7-643e9f6e0bd9`. All ten spans completed. Two hosted
calls used 5,058 input and 122 output tokens. The question took 30.83 seconds
excluding model loading, including 27.45 seconds for reranking.

Independent PostgreSQL read-back matched both reports, prompts, tool results,
fixture provenance and cited sources. Raw reports are under `outputs/answers/`.
Audit `outputs/validation/explain-query-20261205/verification.json` records both
report hashes and run summaries. These are two targeted development cases.

See the [run command](COMMANDS.md#recorded-query-plans-via-enhanced) and
[setup commands](COMMANDS.md#recorded-query-plan-storage).
