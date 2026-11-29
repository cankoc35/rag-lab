# Replica-lag tool contract — v1

**Prepared:** 2026-11-29. Version `get_replica_lag_v1`. This increment defines
data and development references; the SQL table, migration, importer, callable,
trace wrapper and workflow integration are not implemented yet.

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

Fixture data is future DB input, outside the corpus/embedding manifest. Keep
thresholds, expected outcomes and answers out of imported observation records.
The existing 120-question document dataset and pinned source files are unchanged.

## Input and application-bound scope

```python
get_replica_lag(replica_id="atlas-replica-01")
```

Only `replica_id`, a nonempty string, is model-visible. Reject extra arguments.
The application binds a read-only connection and a valid selected `state_id`
from the fixture before exposing the callable. The model cannot select a DB,
state or SQL statement. Read by the exact `(state_id, replica_id)` pair; never
fall back to another state, replica or latest record. Fixture/import validation
must reject duplicate keys, invalid timestamps, and nonfinite/negative numbers.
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

Future runs must pin case/fixture versions and hashes, source/index scope,
tool version and code/model/prompt settings. Enhanced and Agentic must receive
the same permitted runtime setup and underlying observation state. Log actual
arguments/results under a tool span; do not expose expected answers or statuses.

## Next increment

Prepare the sandbox table migration and raw-SQL lookup/tool implementation,
with an explicit fixture import and offline/DB tests. Table naming and import
details remain implementation choices. Then adapt evidence checking, source
labels and final generation to consume both documents and tool observations
under a separately versioned workflow. The current document-only gate/checker
is unchanged; do not feed these cases into it as if it already accepts DB evidence.
