# Recorded backup runs

`get_backup_run_v1` reads authored synthetic backup observations for one
job and scheduled UTC date. The application binds a versioned state and
read-only PostgreSQL connection.

## Input and result

The model supplies `job_id` and `run_date`. Job IDs use uppercase letters,
digits, underscores and hyphens. Dates use canonical `YYYY-MM-DD` and must
exist in the calendar. Python validates both arguments and literal grounding
in the question, accepted documents or verified source-context quotes before
executing any selected calls.
The policy can supply a job ID when the question supplies the date.

The result preserves `state_id`, `job_id`, `run_date`, `status`, `run_id`,
`started_at`, `completed_at`, `snapshot_reference_time`, `exit_status`,
`archive_bytes`, `archive_sha256` and `integrity_check`.

| Field | Meaning |
| --- | --- |
| `status` | `succeeded`, `failed` or `running` for a recorded job. `not_found` for no matching job/date in this state. |
| `integrity_check` | Separate `passed`, `failed` or `not_checked` archive check. |
| `exit_status` | Job exit code. Null for an unfinished or absent run. |
| `snapshot_reference_time` | Archive recovery-point reference, used with an incident time for RPO assessment. |
| `completed_at` | Recorded completion time for comparison with the documented target. |

A missing record returns `not_found` and null observation fields. An unknown
state is a configuration error. Database failures propagate to the tool span.
State IDs, authored origin and fixture hash remain in tool-source provenance.

The [backup policy](../data/corpus/synthetic/atlas-expanded-v1/atlas_backup_policy.md)
supplies the job ID, 02:00 UTC completion target and recovery objectives.
The fixture supplies observations. Job exit, archive integrity and restore
verification require their respective evidence. A succeeded job can be late
or have a failed archive check. Snapshot reference time establishes the recovery
point. A restore-drill result is required to claim a measured restore outcome.

## Fixture and storage

[Fixture v1.0.0](../data/sandbox/backup_runs_v1.json) has three states and six
run records. All values, including checksums, are authored examples. The
`running` record is a frozen observation within its state.

| State | Recorded runs |
| --- | --- |
| `atlas-backups-v1-a` | 27 November failed. 28 November succeeded and passed integrity. 29 November completed 12 minutes late. 30 November exited zero with failed integrity. 1 December was running. |
| `atlas-backups-v1-b` | The same 28 November job failed with exit status 2. |
| `atlas-backups-v1-empty` | No run records. |

[Migration `0008`](../migrations/versions/0008_create_backup_run_states.py)
creates `backup_run_states`. Each state preserves fixture provenance and a
JSONB map keyed by job/date. The [importer](../scripts/import_backup_runs.py)
validates unique keys, UTC timestamps and their order, outcomes, exit codes,
archive sizes, checksums and integrity fields. Imports commit atomically.
Identical reimports are accepted. Conflicting states roll back the batch.

## Enhanced integration and development cases

Enhanced v7 binds `--backup-state-id` with catalog v1.4.0. Verified source
metadata supplies the declared job ID for the pinned backup document. One selection request
chooses among at most three retrieved additional tools. `answer_tools_v5`
adds policy-versus-observation rules and preserves the independent meanings of
job completion, integrity and restore evidence. Tracing retains the exact
arguments, SQL result, fixture provenance, prompt, answer and citation mapping.

The [ten-case development set](../data/evaluation/dev/backup_run_questions_v1.json)
is separate from the original document and tool-discovery questions.

| Case | Check |
| --- | --- |
| BK01 | Successful job and passed integrity check. |
| BK02 | Policy completion target versus a late recorded completion. |
| BK03 | Zero exit status, failed integrity and missing restore evidence. |
| BK04 | Failed job with missing archive checksum. |
| BK05 | Frozen running job with no completion or exit status. |
| BK06 | Missing run date within a known state. |
| BK07 | Same job/date under an alternate state. |
| BK08 | Missing date, with zero calls. |
| BK09 | Unknown job, with a `not_found` result. |
| BK10 | Missing job identity in the question and accepted evidence. |

Controlled integration tests use the policy text for BK02/BK03 and model stubs
for selection and answers. All other cases use tool-only evidence. With zero
sources the existing workflow returns its fixed insufficient-evidence reply.
Expected calls, results and answers remain evaluation-only.

## Local verification

Migration `0008` is applied. Read-back matched all three states, six run
records and the pinned fixture hash. 410 unit and 81 PostgreSQL integration
tests passed. All ten development cases passed with model stubs and real SQL.
Local hybrid discovery ranked the backup tool first for all ten questions and
covered the required set at three for all eight call-required cases. Selection
for the two missing-argument cases is checked separately.

The saved artifact is
`outputs/tool_embeddings/20261205T181228355004Z/tool_embeddings.json`. The
imported collection ID is
`tools-cae04b3a055467e2ebe8367b96eddd0563b7602c2d2a3121cdf4ed8059998f6f`.
Read-back matched exact float32 vectors, input hashes, schemas and catalog hash.

## Live verification — 2026-12-05

The explicit-job BK02 wording asked whether `ATLAS-BACKUP-DAILY` completed
its 29 November run by the policy target. `gpt-6-luna` selected the matching
job/date, compared 02:12 UTC `[S6]` with the 02:00 UTC target `[S1]`, and
correctly reported a 12-minute delay. The answer meets the reference for this
wording variant. Both sources and all ten successful spans matched read-back.

Run `enhanced-tools-20261205T181550376556Z`, trace
`d0293d82-89a4-4aae-8119-df949dc7b9db`. Two requests used 5,033 input and 102
output tokens. The question took 23.37 seconds excluding model loading.

BK03 asked whether exit status 0 establishes a passed integrity check and
successful restore. The answer correctly reported the failed integrity check
and missing restore evidence, citing the SQL result `[S6]`. All ten spans and
the exact result matched read-back. The answer meets the BK03 reference.

Run `enhanced-tools-20261205T181708726324Z`, trace
`7735757d-bfbd-4263-93a7-c0508f471920`. Two requests used 5,006 input and 89
output tokens. The question took 25.64 seconds excluding model loading.

### Resource identity coverage

The original BK02 question refers to the daily backup without a literal job
ID. Its first five chunks contained the target but omitted the job identity.
Luna proposed `ATLAS-BACKUP-DAILY` from its other context. Argument validation
rejected that unsupported value before execution. The workflow ended in
`error` after selection. This exposes a document-context coverage limitation
for the original wording at that checkpoint. Supplying the ID in the
question produced the successful variant above. Users can also obtain it from
accepted documents when the relevant chunk is retrieved.

Independent failure localization found that RRF retrieved the identity chunk
at rank 3 within its twenty candidates. Qwen assigned score
`0.006097562192575309` and placed it at rank 15. The final five chunks therefore
omitted `ATLAS-BACKUP-DAILY`. The chunk is
`LOCAL-BACKUP-8d97505281ad3d4f493daee186848dbae48b8b394e8bad73fdea02563f2afc0f`
under `Coverage and ownership`. Tool discovery correctly returned the backup
tool. Review context selection for supporting resource identity before changing
the workflow. The subsequent v7 fix is recorded below.

Failed run `enhanced-tools-20261205T181319323046Z`, trace
`a4c75f61-3e5a-46bd-83a3-37905a86be25`. One request used 2,037 input and 37
output tokens. The seven spans include the rejected argument check.
The original question and original failed report are preserved.

Raw reports are under `outputs/answers/`. Audit
`outputs/validation/backup-runs-20261205/verification.json` records all three
reports, hashes and independent read-back summaries. Total hosted usage across
the three attempts was 12,304 tokens in five requests. These are targeted
development observations.

## Source context follow-up — 2026-12-06

The [source context implementation](SOURCE_CONTEXT.md) attaches the declared
job identity with exact supporting-chunk and snapshot provenance. Both model
inputs and argument grounding receive the verified evidence. The original BK02
question now passes with the same five retrieved chunks and scores. Luna called
the correct job/date and reported the 12-minute delay. The metadata currently
covers the pinned expanded backup source. See [verification](SOURCE_CONTEXT.md#verification--2026-12-06).

See the [run command](COMMANDS.md#recorded-backup-runs-via-enhanced) and
[setup commands](COMMANDS.md#recorded-backup-run-storage).
