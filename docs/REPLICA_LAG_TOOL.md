# Replica-lag tool contract — v1

**Updated:** 2026-12-02. Version `get_replica_lag_v1`. Migration `0003`, the
fixture importer, raw-SQL lookup and optionally traced callable are implemented.
The migration is applied and five states/four observations are committed in
the local DB (now at `0004`); all five read-only tool results match references.
[Tool-enabled Enhanced](ENHANCED_TOOLS.md) now integrates selection/execution and
joint sufficiency with model-stub/real-SQL tests and one verified live Luna run
(12 seconds, S6 citation). Broader live checks and Agentic integration remain pending.

## Purpose and sources

Read one replica's reported replay-lag observation from a selected frozen
sandbox state. All fixture values and timestamps are invented. They represent
alternative test states, not a time series or live PostgreSQL measurements.

- [Inventory](../data/corpus/synthetic/atlas-expanded-v1/atlas_inventory.md)
  identifies `atlas-replica-01`, following `atlas-primary-01` for reporting.
- [Policy](../data/corpus/synthetic/atlas-expanded-v1/atlas_operations_policy.md)
  defines the inclusive five-second limit and unknown-observation behavior.
- [Fixture](../data/sandbox/replica_lag_v1.json), version `1.0.0`, contains five
  explicit states and four observation records. State E intentionally has none.
- [Development cases](../data/evaluation/dev/replica_lag_questions_v1.json)
  pin the fixture and document hashes and contain evaluation-only expectations.

Fixture data is explicit DB input, outside the corpus/embedding manifest. Keep
thresholds, expected outcomes and answers out of imported observation records.
The existing 120-question document dataset and pinned source files are unchanged.

## Input and application-bound scope

```python
from rag_workflow_lab.tools.database import make_get_replica_lag

# The caller opens a read-only connection and selects the observation state.
get_replica_lag = make_get_replica_lag(connection, "atlas-lag-v1-a")
result = get_replica_lag(replica_id="atlas-replica-01")
```

Only `replica_id`, a nonempty string, is model-visible. Reject extra arguments.
The application binds a read-only connection and a valid selected `state_id`
from the fixture before exposing the callable. The model cannot select a DB,
state or SQL statement. Read by the exact `(state_id, replica_id)` pair; never
fall back to another state, replica or latest record. Fixture/import validation
rejects duplicate state/observation IDs or resource pairs, invalid/non-UTC
timestamps, extra fields (including gold), and nonfinite/negative numbers.
A numeric zero is valid; NULL and an absent row are distinct missing-data cases.

## Result

Return one JSON-serializable object with exactly these fields:

| Field | Meaning |
| --- | --- |
| `state_id` | Application-selected observation state |
| `replica_id` | Requested logical replica ID |
| `status` | `available`, `unavailable` or `not_found` |
| `observation_id` | Recorded evidence ID, or null when no row exists |
| `replay_lag_seconds` | Finite nonnegative number, or null |
| `observed_at` | Recorded UTC timestamp, or null when no row exists |

`available` means a row has a numeric measurement. `unavailable` means a row
exists but its measurement is NULL; retain its ID/time. `not_found` means no
row matches; return null ID/value/time. None of these statuses asserts that
the policy is satisfied or violated. Operational DB errors propagate as errors;
they must not be reported as ordinary missing data.

The tool supplies observations only. Retrieve the threshold from documents and
combine it with the matching observation later in the workflow. A criterion
result does not establish overall health, failover safety or a root cause.

## Five development cases

All five use the same question and replica. The application selects A–E from
the case's runtime setup; gold expectations never select tool branches.

| Case | State | Recorded seconds | Tool status | Expected criterion result |
| --- | --- | ---: | --- | --- |
| RL01 | A | 3 | `available` | `satisfied` |
| RL02 | B | 12 | `available` | `exceeded` |
| RL03 | C | 5 | `available` | `satisfied` |
| RL04 | D | NULL | `unavailable` | `unknown` |
| RL05 | E | No row | `not_found` | `unknown` |

These are five state-sensitive cases of one question template, not five
independent questions or held-out thesis evidence. Document evidence is pinned
at source/section level; selected chunks and actual tool calls must be recorded
when a runner is implemented. This separate case format is not supported by
the existing document-dataset validator or answer runners yet.

Workflow runs must pin case/fixture versions and hashes, source/index scope,
tool version and code/model/prompt settings. Enhanced and Agentic must receive
the same permitted runtime setup and underlying observation state. Log actual
arguments/results under a tool span; do not expose expected answers or statuses.

## Implementation and deployment boundary

| File | Responsibility |
| --- | --- |
| [0003](../migrations/versions/0003_create_replica_lag_tables.py) | `replica_lag_states` metadata plus `replica_lag_observations`; unique state/resource pairs, foreign key and finite-value constraints |
| [import_replica_lag.py](../scripts/import_replica_lag.py) | Validate JSON, hash exact bytes and explicitly import in one transaction |
| [store.py](../src/rag_workflow_lab/store.py) | Parameterized SQL, immutable import, known-state validation and exact observation lookup |
| [tools/database.py](../src/rag_workflow_lab/tools/database.py) | Query-only replica argument, read-only binding, `TOOL_DEFINITION` and optional tool span |

The two tables use the normal application schema; their `replica_lag_` prefix
separates this synthetic state from retrieval storage. Explicit state rows
preserve state E even with no measurements. Reimporting identical bytes is
accepted; conflicting state provenance or observation values abort the whole
transaction, without overwriting records.

Pass `writer` and `trace_id` to the factory for tracing: the writer must be
separate and autocommit; the caller owns the trace/resources. One
`tool:get_replica_lag` span records arguments, tool version, state/fixture
provenance and exact result. Missing data is a normal completed tool call.
Lookup errors are sanitized and propagated without retries; logging failures
abort. No LLM, embedding model or framework registration is involved.

**Preparation verification:** 337 offline unit tests, seven replica-lag DB tests and seven
existing tracing DB tests passed. New migration DDL/constraints, fixture imports
and tool calls were exercised only on session-local temporary tables. All five
reference outputs match, including NULL/no row and UTC serialization under a
different DB timezone. SQL injection-shaped replica text remains a parameter;
zero values, conflict rollback, repeated import and trace payloads are checked.
Upgrade/downgrade SQL previews are under
`outputs/validation/replica-lag-implementation-20261129/`.

**Deployment verification:** migration `0003` and fixture import are complete.
Five permanent-table calls match the reference outputs. Existing corpus/index/
trace content fingerprints and source/dataset/runtime hashes are unchanged.
Seven replica-lag DB tests passed again after deployment. No model calls or new
public traces were made. Audit:
`outputs/validation/replica-lag-deployment-20261129/verification.json`.

## Next increment

Define Enhanced's fixed document-plus-tool path: how to resolve the replica,
when to invoke the DB tool, and how to represent both evidence types for the
gate/checker. Then adapt evidence checking, source labels and final generation
to consume both documents and tool observations
under a separately versioned workflow. The current document-only gate/checker
is unchanged; do not feed these cases into it as if it already accepts DB evidence.
