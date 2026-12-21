# Terminal command reference

Copyable commands for the current implementation, updated on 2026-12-11.
Run them from the repository root. For initial setup, see
[PostgreSQL and Python dependencies](POSTGRES_SETUP.md),
[local embeddings](EMBEDDING_SETUP.md), [reranker setup](#prepare-and-smoke-test-qwen4b),
and the [answer model connectivity check](#luna-connectivity-check).

Jump to [ask the LLM directly](#ask-the-llm-directly), [Simple RAG](#simple-rag),
[Enhanced RAG](#enhanced-rag), [Agentic RAG](#agentic-rag),
[changed evidence](#changed-evidence-control),
[LLM-only](#llm-only-control), [retrieval](#retrieval-without-answer-generation),
[evidence checks](#compare-evidence-policies-on-saved-rankings),
[evaluation batch](#run-an-evaluation-batch), [evaluation replay](#replay-a-saved-evaluation),
[PostgreSQL](#postgresql-and-migrations), [tests](#tests-and-local-checks) or
[corpus preparation](#corpus-preparation-and-embedding-tools).

## Common setup

Run once in each terminal. `RAG_INDEX_ID` is a shell shortcut for the existing
pilot index; use another value only when selecting another stored index.

```sh
cd /Users/cankoc/Desktop/rag-workflow-lab
RAG_INDEX_ID='nomic-d4a8ebdbce1253c45ea50734d984a14a6258d9f1e7a332fd56964011eb886447'
```

Python reads environment variables; `uv --env-file .env` loads the ignored
local file explicitly. The commands below assume its DB settings and API key
are already configured. Retrieval commands also need the imported corpus and
cached model. LLM-only needs the tracked question JSON and DB tracing tables;
it does not need an embedding index or cached embedding model.

| Prefix / uv option | Meaning |
| --- | --- |
| `PYTHONPATH=src` | Make the local Python package importable. |
| `--offline` | Prevent dependency downloads by uv. Model/API requests can still use the network. |
| `--locked` | Require the script lockfile to match its dependencies. Used for scripts with committed locks. |
| `--no-project` | Use the selected script/environment instead of resolving project dependencies. |
| `--env-file .env` | Load local environment variables. |
| `--python 3.11` | Use Python 3.11 for a script's dependency environment. |
| `--python .venv/bin/python` | Use the existing project virtual environment. |

uv options go **before** the script; script options go **after** it. On a fresh
machine, omit `--offline` once to install dependencies. Chunking/token counting
use their uv script environments; `.venv` alone does not include their tokenizer.

## Ask the LLM directly

For a simple question and answer, copy the whole block into the terminal.
Change only the `question` line. It uses the existing `.venv` with the
`generation` dependencies and reads `OPENAI_API_KEY` from `.env`.
Each execution makes **one paid API request** using the generator settings
in `configs/pilot.toml` (currently Luna). It prints only the answer text.
No dataset, retrieval, embedding model or database is used; no project trace
or report is saved. This is a manual question, not an evaluation run.

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python - <<'PY'
from openai import OpenAI
from rag_workflow_lab.config import load_settings
from rag_workflow_lab.llm import generate_text

question = "What is a PostgreSQL index?"
settings = load_settings("configs/pilot.toml").generator
with OpenAI(base_url="https://api.openai.com/v1", timeout=30, max_retries=0) as client:
    result = generate_text(
        client, settings, prompt=question,
        instructions="Answer concisely in English. If you do not know, say so rather than guessing.",
    )
if result["status"] != "completed" or not result["answer"].strip():
    raise SystemExit("The model did not return a complete answer.")
print(result["answer"])
PY
```

`--offline` prevents dependency downloads; the API request still needs internet.
Each execution is independent and has no conversation history. Use the
[LLM-only control](#llm-only-control) for dataset questions with DB tracing.

## Simple RAG

Run one development question; change `P01` to another ID from P01–P06:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_simple_rag.py \
  --index-id "$RAG_INDEX_ID" --question-id P01 --call-api
```

Run all six development questions in dataset order:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_simple_rag.py \
  --index-id "$RAG_INDEX_ID" --all --call-api
```

| Script option | Required? | Meaning |
| --- | --- | --- |
| `--index-id ID` | Yes | Select the stored embedding index. |
| `--question-id P01` | Choose this or `--all` | Run one dataset question. |
| `--all` | Choose this or `--question-id` | Run every question in the selected dataset: six PostgreSQL or four Atlas. |
| `--dataset PATH` | Optional | Development question JSON; default: PostgreSQL P01–P06. |
| `--call-api` | Yes for execution | Allow one paid Luna call per question and DB trace writes. |
| `--help` | Optional | Print usage and exit without running the workflow. |

The runner loads Nomic once and uses dense top-five retrieval. Generator
settings are in [pilot.toml](../configs/pilot.toml). Tracing is always enabled
for this runner: each question has its own trace, linked by the batch run ID.
Raw results go to `outputs/answers/<run_id>.json`; exact prompts and step
records go to `traces` / `spans`. Completed answers also get an `answer_citations`
span. Unknown labels set `ok=false` and exit code 2 while preserving raw text;
membership checks allow no-citation text and do not grade factual support.

Run the four Atlas questions with their separate index:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_simple_rag.py \
  --dataset data/evaluation/dev/atlas_questions.json \
  --index-id nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf --all --call-api
```

Replace `--all` with `--question-id P07` for one Atlas question. The complete
pinned dataset scope must match the index before model loading, trace writes
or paid calls. Dataset path/hash and the scope-check code are recorded as provenance.

## Enhanced RAG

Requires applied `0002`, the existing expanded index, cached Nomic/Qwen0.6B and
an API key. The runner reads [pilot.toml](../configs/pilot.toml) and
[reranker_qwen06b.toml](../configs/reranker_qwen06b.toml) by default.
Use `--reranker 4b` to reproduce the larger-model Enhanced profile.
The runner downloads no model files.
Set the shared index once, then run one question:

```sh
RAG_EXPANDED_INDEX_ID=nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id "$RAG_EXPANDED_INDEX_ID" --question-id P07 --call-api
```

Repeat `--question-id` for a small batch without reloading the models:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id "$RAG_EXPANDED_INDEX_ID" \
  --question-id P07 --question-id P30 --question-id P19 --call-api
```

| Option | Meaning |
| --- | --- |
| `--index-id ID` | Required; must match the dataset's complete pinned source/chunk/input scope. |
| `--question-id ID` | Select an ID; repeat for a small batch in the stated order. Unknown/duplicate IDs fail before DB/model access. |
| `--question TEXT` | Ask one raw question instead of `--question-id`/`--all`; the dataset still pins document scope, not an expected answer. |
| `--all` | Use every question in dataset order, instead of `--question-id`; the default dataset has 120 questions. |
| `--dataset PATH` | Optional; defaults to expanded development v1.8. |
| `--reranker 0.6b\|4b` | Local Enhanced reranker; default 0.6b. |
| `--mode MODE` | Defaults to `threshold` (0.95). Use `baseline` for document-only generation without the gate. |
| `--tool-index-id ID` | Enable additional-tool discovery with at least one state flag. Requires `threshold`. |
| `--replica-state-id ID` | Bind the frozen observation state for `get_replica_lag`. Requires `--tool-index-id`. |
| `--schema-state-id ID` | Bind the frozen metadata state for `inspect_table_schema`. Requires a tool index with that card enabled. |
| `--call-api` | Required for execution; allows hosted requests and DB trace writes. |
| `--help` | Print usage without DB, model or API access. |

Without the paired tool/state flags, the document-only path is dense/full-text
→ RRF top 20 → Qwen4B top five → maximum
score gate at 0.95 → `answer_v1` and citation validation.
An empty accepted context returns a fixed message. Generation makes one hosted
request, so `--all` can make up to **120 hosted requests**, plus local reranking.
The earlier sufficiency modes are available in the [saved-ranking experiments](#compare-evidence-policies-on-saved-rankings).
`--offline` blocks dependency
downloads, not the API; all model loading uses cached files only.

Nomic/Qwen, reader, writer and API client are reused for the batch. The terminal
shows progress, final answers with citations, and abstention messages on stderr.
Stdout carries the JSON summary and report path. Trace
writes are always enabled for this runner. Normal abstentions continue; the
first operational error stops the batch, preserving earlier question records
and a sanitized failure record. An exception may have `trace_id=null`; inspect
DB traces using the report's `run_id` and question ID.

JSON goes to `outputs/answers/enhanced-<timestamp>.json`, with question outcomes,
context/sources, answer responses and usage, separate model-load times,
dataset/index/source pins, model-file/config/code/lock hashes and package versions.
The stdout summary separates `answered`, `abstained` and `error`; these describe
execution, not correctness. Completed answers now run `citation_labels_v1`:
unknown source labels create a failed `answer_citations` span, return
`outcome="error"` and stop this runner's batch. Raw output/usage stay preserved.
Skipped checks have `citation_validation=null`; absent citations are allowed.
No extra model call is added. The [trace map](TRACING_PLAN.md#enhanced-workflow--2026-11-26)
explains stages, timings and usage. Enhanced now invokes `search_documents_v1`
through fixed Python control; no new CLI flag is needed. Traces include the tool
arguments/result and retrieval/reranking children. The optional DB-tool workflow
is below; Agentic registration and semantic grounding remain separate work.

The P07/P30/P19 batch completed on 26 November: one cited answer, one checker
abstention and one gate abstention, with three hosted calls and exact trace
read-back. See [STATUS](STATUS.md#enhanced-runner-and-live-check--2026-11-26).

### Tool-enabled Enhanced RAG

Use `--tool-index-id` with at least one sandbox state flag. Replica-only runs
use `enhanced_tools_v2`. Supplying `--schema-state-id` uses `enhanced_tools_v3`.
Document search runs once and 0.95 applies only to its context. Rejected
documents do not prevent tool calls. Discovery excludes completed document
search and tools without a bound state before SQL limits. One
Luna selection pass chooses validated calls. Accepted documents and actual tool
results go directly to answer generation. Empty sources return a fixed message.
The bound states determine which additional tools are eligible. The current
catalog has seven enabled capabilities. `--statistics-state-id` selects
Enhanced v8. [Flow and verification](ENHANCED_TOOLS.md)

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1 \
  --tool-index-id tools-c7699f065b869e33014bec6d2e827d8e37ba362f8e007cac8b134f6c30c34be0 \
  --replica-state-id atlas-lag-v1-b \
  --question "What replay lag is recorded for atlas-replica-01?" \
  --call-api
```

State `atlas-lag-v1-b` is frozen synthetic data recording 12 seconds, not a live
production measurement. On 2 December, the previous workflow version ran this question with real Luna;
selection, actual SQL, sufficient assessment, cited answer and DB traces passed
[independent read-back](ENHANCED_TOOLS.md#first-live-check--2026-12-02). Rerunning can make
up to **two paid requests per question** in the current version and writes DB traces.
`--offline` prevents dependency downloads, not hosted requests.

Reports use `outputs/answers/enhanced-tools-<timestamp>.json` and preserve the
workflow version, document gate, candidates, native selector request/response,
actual tool results/provenance, mixed sources and generation.
Calls execute once per selected tool in selection order; concurrency and dependent
planning remain future work. Omit the tool index and all state flags for the
document-only path.

For the verified tool-only scenario, keep the same state/indexes and replace
the command's `--question` value with:

```text
Return the stored observation_id, observed_at and replay_lag_seconds for replica_id atlas-replica-01 in the selected frozen state.
```

The 2 December run kept the normal document search and 0.95 cutoff. Maximum
Qwen 0.665411 rejected all document context; real Luna then selected the lag
tool and answered from tool source S1 alone. No context was forcibly emptied.
[Result and audit](ENHANCED_TOOLS.md#live-tool-only-check--2026-12-02).
Rerunning still makes paid requests and writes new traces.

The same field-lookup question was also verified with
`--replica-state-id atlas-lag-v1-d` (NULL lag) and `atlas-lag-v1-e` (no row).
Those v1 runs abstained after the checker. In v2, returned NULL or missing-record
results reach the answer prompt, which instructs the model to report insufficient
evidence when necessary. Details of the earlier runs are in the
[NULL/no-row checks](ENHANCED_TOOLS.md#live-nullno-row-checks--2026-12-02).
These calls are already complete; rerun only for an explicit new paid check.

#### Schema inspection via Enhanced

Ask the deployed-column-type question using the local catalog v1.1.0 tool index:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1 \
  --tool-index-id tools-3470f8c9b505d0a46f359a3d780f24c307662c6a10c7e27de3fe80f0d31962c9 \
  --schema-state-id atlas-schema-v1-a \
  --question "Which data type is declared for the created_at column of atlas_app.orders in the sandbox schema?" \
  --call-api
```

Add `--replica-state-id atlas-lag-v1-b` to offer both additional tools. The
example makes up to two paid requests and writes DB traces. On a fresh DB, use
the [schema fixture](#table-schema-inspection) and [tool index](#import-the-schema-enabled-catalog)
setup. Use the collection ID returned by the importer if it differs locally.
The CLI checks that the selected index enables `inspect_table_schema` before
loading the models. The v1.0.0 index from the replica example has it planned.

#### Table index listing via Enhanced

Ask IX04 as a raw question with both table tools available. This command makes
up to two paid requests and writes DB traces.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1 \
  --tool-index-id tools-ae5ede788daec56d23ce1449c6f2363f763fa995bdb8d1ebb2d82bdacd1017ce \
  --schema-state-id atlas-schema-v1-a \
  --table-index-state-id atlas-schema-v1-a \
  --question "List the columns, constraints and indexes of atlas_app.customers as deployed in the sandbox database." \
  --call-api
```

For only index metadata, pass the index state and omit `--schema-state-id`.
On a fresh DB, first load the [schema fixture](#table-schema-inspection),
[index fixture](#table-index-listing) and [v1.2.0 collection](#import-the-index-enabled-catalog).
Use the `index_id` returned by the importer.

#### Recorded query plans via Enhanced

Ask EQ04 with the deployed v1.3.0 tool collection. This makes up to two paid
requests and records the selection, tool results, answer and citations.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1 \
  --tool-index-id tools-382b89e459031fa4081c29a23c8678e8a248cd6a3799907e8e0a62cd4f38d906 \
  --table-index-state-id atlas-schema-v1-a \
  --plan-state-id atlas-schema-v1-a \
  --question "Is there an index on atlas_app.orders covering customer_id and created_at, and does the recorded plan for Q-ATLAS-CUSTOMER-LOOKUP use it?" \
  --call-api
```

`--plan-state-id` binds authored synthetic plans and their fixed parameters.
For plan-only capability, omit `--table-index-state-id`. The other CLI options
remain available. Missing query IDs are handled by the existing selection rules.

#### Recorded backup runs via Enhanced

Compare a recorded backup completion with the documented target. This makes
up to two paid requests and writes traces.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1 \
  --tool-index-id tools-cae04b3a055467e2ebe8367b96eddd0563b7602c2d2a3121cdf4ed8059998f6f \
  --backup-state-id atlas-backups-v1-a \
  --question "Did the 2026-11-29 daily backup finish by the completion target in the Atlas backup policy?" \
  --call-api
```

`--backup-state-id` binds the synthetic backup records. Enhanced v7 supplies
the pinned backup source's declared job ID through verified source metadata.
The date comes from this question. See the [source-context verification](SOURCE_CONTEXT.md).

#### Recorded table statistics via Enhanced

Compare a whole-table row estimate with a query plan's output estimate. This
makes up to two paid requests and writes traces.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1 \
  --tool-index-id tools-0e44ca7c7454d12a61c4916dd91498090271845c859b7a45617af3350182a9f5 \
  --statistics-state-id atlas-schema-v1-a \
  --plan-state-id atlas-schema-v1-a \
  --question "For atlas_app.orders, what is the recorded whole-table row estimate, and how many output rows does the plan for Q-ATLAS-CUSTOMER-LOOKUP estimate?" \
  --call-api
```

`--statistics-state-id` binds the synthetic statistics. The model supplies only
`table_name`. To ask only for statistics, omit `--plan-state-id` and replace
the question with `What row estimate and total size are recorded for atlas_app.orders?`.
Other state flags can expose replica, schema, index and backup capabilities
from the same seven-tool catalog. See [contract and checks](TABLE_STATISTICS_TOOL.md).

## Agentic RAG

Run one English question against the frozen Atlas fixtures. The runner sends
all seven registered tools on each selection turn: `search_documents`,
`get_replica_lag`, `inspect_table_schema`, `list_table_indexes`, `explain_query`,
`get_backup_run` and `get_table_statistics`. The registry is fixed for the run.
The question and tool results guide the model's selection. The runner reads
sandbox data on one connection and writes trace spans on a separate connection.

The setup uses the shared expanded document index, the six loaded sandbox
fixtures and the tracing migration. `search_documents` uses the cached Nomic
embedding model and Qwen reranker. Model loading occurs on the first call to
that tool and is included in that call's trace duration.

Independent tools, with the table named in the question:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_agentic_rag.py \
  --question 'What columns and estimated row count does atlas_app.orders have?' \
  --call-api
```

Dependent tools, with the table identified by the first result:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_agentic_rag.py \
  --question 'What is the estimated row count of the table scanned by Q-ATLAS-CUSTOMER-LOOKUP?' \
  --call-api
```

`--call-api` authorizes up to five hosted model requests for Agentic and local
trace writes. Agentic has up to four tool decision turns. Its fifth model
request, if needed, is reserved for the final answer.
The JSON output includes the answer, trace ID, total elapsed seconds, model
request count and each model or tool span. Each span reports its elapsed seconds.
Model spans also include the provider's reported token usage when available.
See the [generic-prompt checks](STATUS.md#live-agentic-checks-with-generic-prompts--2026-12-10)
for observed tool selections and answer review. The runner uses
`agentic_controller_v4` and the generic final-answer prompt `answer_v1`. Rejected
arguments and execution failures appear as error feedback in the next decision
turn when the budget allows it.

## Changed-evidence control

Repeat the same P08 question against the separate Atlas states. Both runs are
already completed; rerunning makes **two paid calls** and adds new DB traces.
Each command retrieves only its selected index's chunks. v1 should answer
5 seconds inclusive; v2 should answer 8 seconds inclusive.

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_simple_rag.py \
  --dataset data/evaluation/dev/atlas_questions.json \
  --index-id nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf \
  --question-id P08 --call-api

PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_simple_rag.py \
  --dataset data/evaluation/dev/atlas_changed_evidence_v2.json \
  --index-id nomic-5710f4359df83e693a0d994cbf59c45d6ebe9b08695f0ff4d9f75ec062825a55 \
  --question-id P08 --call-api
```

See [CHANGED_EVIDENCE_CHECK](CHANGED_EVIDENCE_CHECK.md) for the comparison,
trace IDs, preparation artifacts and limitations. The model receives the same
raw question and prompt instructions; expected answers stay outside generation.

## LLM-only control

Run one unchanged question using Luna's own knowledge:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_llm_only.py --question-id P01 --call-api
```

Run all six questions for comparison with the existing Simple batch:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_llm_only.py --all --call-api
```

| Script option | Required? | Meaning |
| --- | --- | --- |
| `--question-id P01` | Choose this or `--all` | Select one unchanged development question. |
| `--all` | Choose this or `--question-id` | Select all questions in the chosen dataset. |
| `--dataset PATH` | Optional | Development question JSON; default: PostgreSQL P01–P06. |
| `--call-api` | Yes for execution | Allow one paid call and trace writes per question. |
| `--help` | Optional | Print usage without calling services. |

Generator settings match Simple: `gpt-6-luna`, reasoning `none`, maximum 1000
output tokens. The separate `llm_only_v1` prompt permits prior knowledge and
asks for concise English answers with uncertainty stated. It gives the task's
PostgreSQL 18 version label, without question-specific facts or answer hints.
Simple's evidence-only `answer_v1` prompt is unchanged.

Only the raw question enters `input`; no documents, gold, tools or prior
responses are supplied. There is no embedding/index lookup or corpus-file
validation. The database connection is solely an autocommit trace writer.
Each question has one `llm_only` trace and one LLM span with `sources: []`.
Reports use `outputs/answers/llm-only-<timestamp>.json`, with the same per-question
fields as Simple. Completion/error handling matches the Simple runner;
unknown cost stays NULL. Correct answers do not prove training-data membership.
The first live LLM-only batch completed; see the
[paired development comparison](LLM_ONLY_COMPARISON.md).

Run the same four Atlas questions without retrieval:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_llm_only.py \
  --dataset data/evaluation/dev/atlas_questions.json --all --call-api
```

Dataset selection still reads no corpus files and adds no source-specific
facts to the prompt. The first Atlas pair completed; see the
[comparison](LLM_ONLY_COMPARISON.md#atlas-source-specific-comparison--2026-11-18).

## Retrieval without answer generation

Check unique annotated-chunk recall and required-claim support at 5/10/20 with
local Nomic and read-only SQL. The default
dataset remains PostgreSQL P01–P06:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --index-id "$RAG_INDEX_ID"
```

| Script option | Required? | Meaning |
| --- | --- | --- |
| `--index-id ID` | Yes | Select the stored embedding index. |
| `--dataset PATH` | Optional | Development dataset JSON; defaults to PostgreSQL P01–P06. |
| `--method dense` / `full-text` / `hybrid` | Optional | Retrieval method; default: dense. Full-text needs no cached model; hybrid uses Nomic and RRF. |
| `--trace` | Optional, dense only | Also persist question/retrieval traces in PostgreSQL. |
| `--help` | Optional | Print usage and exit. |

Append `--trace` to a dense command to enable DB logging. Without it, the command
writes only a local report under `outputs/retrieval/`. Neither mode calls Luna.

For Atlas's P07–P09/P19 and its separate 12-vector index:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --dataset data/evaluation/dev/atlas_questions.json \
  --index-id nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf
```

The index must match the dataset's complete pinned snapshot/chunk/input scope;
wrong, incomplete or expanded index membership fails before model loading.
P19's positive evidence scoring is N/A; its returned Atlas context is retained
for inspection. No LLM answer or abstention is tested by this command.

### Expanded 120-question diagnostic

Use the current annotation version and its unchanged shared fourteen-source/151-chunk index:

```sh
RAG_EXPANDED_INDEX_ID=nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --dataset data/evaluation/dev/expanded_questions_v1_8.json \
  --index-id "$RAG_EXPANDED_INDEX_ID" --method dense
```

Replace `--method dense` with `--method full-text` or `--method hybrid` for the
other two methods, keeping the same dataset/index. Omit `--trace` for read-only
DB access. These runs do not call Luna; `--offline` controls dependency downloads.
The original version-1.7 runs completed on 2026-11-25; see their
[results and preserved report paths](EXPANDED_RETRIEVAL_COMPARISON.md).
Those saved rankings have already been rescored with version 1.8; the command
above starts a fresh retrieval run rather than reusing them.

Schema-4 reports use `annotated-evidence-v2`. Per question,
`evidence_chunk_recall_at_k` counts distinct annotated chunks and
`requirement_coverage_at_k` applies each required claim's `any`/`all` evidence
rule. The new `evidence_chunk_precision_at_k`, `reciprocal_rank_at_k` and
`ndcg_at_k` record the other three measures. `summary` averages per-question
values over the 100 answerable questions; `mean_reciprocal_rank_at_k` is MRR.
Precision divides by the fixed cutoff even with fewer returned results;
nDCG uses binary reference gains. Six summaries at three cutoffs give 18 scores.
The 20 unanswerable records have `null` positive coverage, with their missing-fact
reviews and returned rankings retained. Old evidence-ID fields remain inspectable.
`alternative_evidence_review` lists unannotated candidates as `not_reviewed`;
the script does not decide their semantic relevance or grade abstention.
See the [definitions](EVALUATION_PLAN.md#implemented-ranking-metrics--2026-11-25)
and [manual-review procedure](EVALUATION_PLAN.md#expanded-development-measurements--2026-11-24).

### Rescore saved rankings without retrieval

Use revised annotations with the original reports. These commands access saved
local files only; they need no DB, embedding model, `.env` or API:

```sh
PYTHONPATH=src .venv/bin/python -m scripts.rescore_retrieval \
  --dataset data/evaluation/dev/expanded_questions_v1_8.json \
  --report outputs/retrieval/dense-20261125T133729034758Z.json
PYTHONPATH=src .venv/bin/python -m scripts.rescore_retrieval \
  --dataset data/evaluation/dev/expanded_questions_v1_8.json \
  --report outputs/retrieval/full-text-20261125T133812795420Z.json
PYTHONPATH=src .venv/bin/python -m scripts.rescore_retrieval \
  --dataset data/evaluation/dev/expanded_questions_v1_8.json \
  --report outputs/retrieval/hybrid-20261125T133826756751Z.json
```

`--dataset` selects the revised annotations; `--report` selects a schema-4 raw
report whose dataset hash matches their pinned parent. All three commands were
verified on 2026-11-25. Each writes a new schema-1 annotation-rescore JSON under
`outputs/retrieval/`, preserving the raw report and reusing its rankings/query
hashes/timings. Measurements remain `annotated-evidence-v2`; no new timing was
measured. See [reference changes and scores](REFERENCE_REVIEW.md).

### Prepare and smoke-test Qwen4B

Download the pinned tokenizer/config only and check all saved RRF top-20 inputs:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/reranker_smoke.py --prepare
```

Download approximately 8 GB of original weights and score two fixed passages:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/reranker_smoke.py --download-model
```

Omit the flag once weights are local to repeat the smoke offline. `--prepare`
and `--download-model` are mutually exclusive explicit download modes;
`uv --offline` only controls package downloads. These commands use no DB,
`.env` or hosted API. Model settings are in `configs/reranker.toml`; reports
go to `outputs/reranking/`. Tokenizer preparation and the pretrained MPS/float16
two-passage smoke have passed; the weights are already local.
See [setup/results](QWEN_RERANKER_SETUP.md).

### Probe Qwen4B on saved RRF candidates

Rerank the same saved top-20 chunks for explicitly selected questions:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/reranker_probe.py \
  --question-id P05 --question-id P07 --question-id P27 --question-id P19
```

Run all 120 questions (including the four previously probed) in one new report:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/reranker_probe.py --all
```

This scores 2,400 pairs; the completed batch-one run took 87 minutes 23 seconds
of scoring, not a guaranteed future runtime. Repeat `--question-id ID` for a subset instead; it cannot be
combined with `--all`. The model loads once from local
files; progress appears after each batch (one pair by default). A new report under `outputs/reranking/`
preserves RRF ranks, reranker scores, timings and the existing metrics at 5/10/20
using development annotations 1.8.0. Reference answers never enter model inputs.
This command makes no downloads, DB/API calls, new retrieval or generated answers.

The separate live `retrieve_reranked()` function passed a real read-only P05
DB/model check on 26 November; see [STATUS](STATUS.md#live-reranked-retrieval-verified--2026-11-26).
The command above still uses saved candidates. Enhanced's Python
`answer_question()` connects accepted context to the shared answer prompt/client.
The [Enhanced terminal runner](#enhanced-rag) loads live models and always records
DB traces. In the Python API, pass a separate autocommit `writer` and the loaded
scorer's `reranker_settings`; omitting the writer preserves untraced behavior.
The saved-ranking commands below do not call this workflow.

### Compare evidence policies on saved rankings

These modes reuse the completed Qwen4B report and exactly the same
five whole chunks per question. They do not access the DB, load Nomic/Qwen,
rerun retrieval/reranking, or generate final answers. Local ignored report and
chunk files must already exist; a fresh clone does not contain them.

Run the two offline conditions on all 120 development questions:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/check_evidence.py --mode baseline --all
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/check_evidence.py --mode threshold --all
```

`baseline` permits any nonempty context without a sufficiency judgment.
`threshold` permits the original five chunks when their maximum Qwen score is
at least 0.95. It does not remove individual lower-scoring chunks. This cutoff
is a development comparison, not a calibrated answerability guarantee.

Explicitly allow one paid Luna sufficiency check, initially for P19:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_evidence.py \
  --mode sufficiency --question-id P19 --call-api
```

Use P07 for a straightforward positive or P05 for multi-evidence inspection.
Replace `--question-id ID` with `--all` only when intentionally allowing up to
120 paid checker calls in `sufficiency` mode. That mode checks every selected
question without a score gate. `uv --offline` does not block API calls.

The combined **`threshold_sufficiency`** mode first checks maximum Qwen score
against 0.95. Below the cutoff it returns `score_reject` without calling Luna;
a pass sends all five unchanged chunks to the existing sufficiency/quote checks.
A gate pass alone never permits generation. Independent modes remain available.

P19 is below the cutoff and can run fully offline without `.env`, an API key,
`--call-api` or an SDK client:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/check_evidence.py \
  --mode threshold_sufficiency --question-id P19
```

To allow a paid checker call for a passing question such as P07:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_evidence.py \
  --mode threshold_sufficiency --question-id P07 --call-api
```

Before starting a batch, the runner checks whether any selected question passes
the gate. If so, it requires `--call-api`, a key and generator settings. If all
questions fail the gate, it creates no client, even when `--call-api` is present.
Returned combined decisions record `gate` and `checker_called`; low scores keep
`checker_called=false` and no model response. Provider failures remain operational
errors and stop the batch. Use `--all` only when intentionally allowing checker
calls for every passing question (108 potential calls in the saved 120-question
set). The implemented path was verified offline; this increment made no paid calls.

The checker receives only the raw question, source identifiers/headings and
passage bodies, with `sufficiency_v1`; no scores or gold answers. It returns
`sufficient`, `partial` or `insufficient`, with source labels, exact quotes and
missing facts. Only `sufficient` allows generation. Python checks quotes against
their cited text using `source_span_v2`: literal/whitespace matching first,
then unique recovery for `**` markers and a model-capitalized first letter.
Other wording, numbers, punctuation, internal casing and source attribution
remain strict. `verified_evidence` records literal source substrings; the model
assessment and raw response remain unchanged. A matching quote does not prove
the model's semantic judgment. The [first three-question sample](EVIDENCE_CHECK_SAMPLE.md)
preserves the original reports and offline replay after the line-wrapping repair.
The subsequent [negative follow-up](EVIDENCE_CHECK_SAMPLE.md#gate-passing-hard-negatives--2026-11-26)
used P30, P39, P40, P79, P80, P126, P128 and P129, one `--question-id` per
invocation. These eight cases are already complete; no rerun is needed to resume.
The [twelve-positive follow-up](EVIDENCE_CHECK_SAMPLE.md#sufficient-context-positives--2026-11-26)
is also complete. P36/P122's recorded exit code 2 is a quote-format failure,
despite a completed `sufficient` model response. Preserve those failures;
the [versioned offline repair](EVIDENCE_CHECK_SAMPLE.md#offline-quote-alignment-repair--2026-11-26)
now resolves them using the same responses. No paid rerun is needed to resume.

Progress prints before each question. New JSON reports under `outputs/evidence/`
preserve contexts, decisions and provenance; checker mode also saves its exact
prompt, response, usage and latency. No DB traces are written yet. Operational
errors save a partial report, stop the batch and exit with code 2; normal
`partial`/`insufficient` decisions exit successfully. Override `--dataset` and
`--report` together only with a matching pinned dataset/report pair. See
[method and limits](EVALUATION_PLAN.md#evidence-policy-development-comparison--2026-11-26).

### Run Qwen4B with batch size four

Score the same four questions with four question/chunk pairs per forward pass:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/reranker_probe.py \
  --config configs/reranker.toml --batch-size 4 \
  --question-id P05 --question-id P07 --question-id P27 --question-id P19
```

For all 120 questions:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/reranker_probe.py \
  --config configs/reranker.toml --batch-size 4 --all
```

Twenty candidates require five forwards per question. `--batch-size` defaults
to 1 and must be positive; profiles, candidate selection and metrics are unchanged.
Inputs are left-padded with attention masks/position IDs and are never truncated.
Each chunk receives its own score. New probe reports use schema 2 and record
`batch_size`. Per-pair times are `null` for batched runs because individual pair
latency was not measured; question/total times remain actual observations.
Compare those times with the batch-size-one baseline; no linear speedup is assumed.

### Run the Qwen0.6B profile

Qwen0.6B is the Enhanced runtime default. Retrieval-only probes select its
separate pinned profile explicitly. Download its approximately 1.19-GB
weights and run the toy
smoke when setting up a fresh machine:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/reranker_smoke.py \
  --config configs/reranker_qwen06b.toml --download-model
```

Use `--prepare` instead of `--download-model` to check all 2,400 saved inputs
with its tokenizer. To rerank the same four comparison questions:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/reranker_probe.py \
  --config configs/reranker_qwen06b.toml \
  --question-id P05 --question-id P07 --question-id P27 --question-id P19
```

For the complete 120-question set:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --python 3.11 scripts/reranker_probe.py \
  --config configs/reranker_qwen06b.toml --all
```

Reports use the `qwen06b-` prefix. These runs use the same saved candidates,
sequential batch size one, full documents and existing metrics as the 4B probe.

### Full-text only

Search with PostgreSQL's English lexemes, OR matching and `ts_rank_cd`. This
uses the existing `.venv` DB dependency without loading Nomic or calling Luna.
It writes only a local `full-text-*.json` report; `--trace` is not supported.
Scores are `text_score` (higher first), distinct from dense cosine `distance`.

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/check_retrieval.py \
  --method full-text --index-id "$RAG_INDEX_ID"
```

For Atlas v1, use both its dataset and matching index:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/check_retrieval.py \
  --method full-text --dataset data/evaluation/dev/atlas_questions.json \
  --index-id nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf
```

For the v2 P08 variant:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/check_retrieval.py \
  --method full-text --dataset data/evaluation/dev/atlas_changed_evidence_v2.json \
  --index-id nomic-5710f4359df83e693a0d994cbf59c45d6ebe9b08695f0ff4d9f75ec062825a55
```

The same pinned reference/index-scope checks apply to both methods. Full-text
returns matching chunks only, so its ranking may be shorter than the index.
See [FULL_TEXT_RETRIEVAL](FULL_TEXT_RETRIEVAL.md) for the query-policy check,
dense comparison, raw report paths and limits. RRF/reranking are not run by
the full-text mode.

### Hybrid RRF only

Merge up to 20 dense and 20 full-text candidates with equal-weight RRF,
`k=60`, deduplicating by chunk ID. This needs cached Nomic, the pinned artifacts
and the DB. It saves a local `hybrid-*.json` diagnostic, with no answer call or
trace write; `--trace` supports dense only. The report contains component
ranks/scores and `rrf_score`, with annotated evidence hits at 5/10/20.

PostgreSQL P01–P06:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --method hybrid --index-id "$RAG_INDEX_ID"
```

Atlas v1 P07–P09/P19:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --method hybrid --dataset data/evaluation/dev/atlas_questions.json \
  --index-id nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf
```

Atlas v2 P08:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --method hybrid --dataset data/evaluation/dev/atlas_changed_evidence_v2.json \
  --index-id nomic-5710f4359df83e693a0d994cbf59c45d6ebe9b08695f0ff4d9f75ec062825a55
```

These are development defaults recorded in the report, not CLI tuning options
or final thesis budgets. The diagnostic returns the bounded union (at most
40 chunks), not the complete index ranking. See
[HYBRID_RETRIEVAL](HYBRID_RETRIEVAL.md) for the mixed P05 result and limitations.

## PostgreSQL and migrations

Start PostgreSQL in the background and wait until healthy:

```sh
docker compose up -d --wait postgres
```

Inspect running/stopped containers, recent logs, or stop PostgreSQL while
retaining its data volume:

```sh
docker compose ps --all
docker compose logs --tail 50 postgres
docker compose stop postgres
```

`-d` means background mode; `--wait` waits for health; `ps --all` includes
stopped containers. Append `--follow` to the logs command to stream new logs;
Ctrl+C ends log viewing.

Check DB connectivity, PostgreSQL version and pgvector with read-only SQL:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python -m rag_workflow_lab check-db
```

Inspect the applied revision and migration history:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic current
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic history
```

Append `--verbose` to either for more detail. Apply pending migrations
explicitly; this command **changes the database schema**:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade head
```

Append `--sql` to `upgrade head` to print the upgrade SQL without applying it.
Repository head and the local application DB are both `0009`. The separate
tool table holds six ten-card collections; the v1.0.0 diagnostic remains available.
See [migration notes](../migrations/README.md).

### Tool-embedding schema

Migration `0004` creates the separate `tool_embeddings` table. It is **applied**
locally and its table is verified. Preview just this revision without a
DB connection or real credentials:

```sh
POSTGRES_PASSWORD=offline-preview .venv/bin/alembic upgrade 0003:0004 --sql
POSTGRES_PASSWORD=offline-preview .venv/bin/alembic downgrade 0004:0003 --sql
```

The rollback drops only `tool_embeddings`. Saved previews are under
`outputs/validation/tool-embedding-schema-0004/`.
For a fresh setup, this command **applies the migration and changes the DB schema**:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0004
```

This creates an empty table; the separate saved-vector import below populates it.
Test only session-local temporary
tables, without applying the permanent migration:

```sh
PYTHONPATH=src:. RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -p test_tool_embedding_schema.py -v
```

### Import tool embeddings

Import a complete saved artifact; this command **commits DB records**:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_tool_embeddings.py \
  --artifact outputs/tool_embeddings/20261201T152133823698Z/tool_embeddings.json
```

`--artifact PATH` is required. `--catalog PATH` defaults to
`data/tools/catalog_v1.json`. The script validates the full artifact/catalog and
pinned embedding profile before connecting, then commits all rows in one
transaction. It uses saved vectors and needs only the existing DB dependencies.
No embedding model, hosted request, tool execution or migration is involved.
The collection ID is `tools-` plus the artifact SHA-256. Identical repeats
preserve content; conflicting rows or unexpected collection members abort
without overwriting. JSON output reports the collection ID, row count and hash.

All ten rows (two enabled/eight planned) are already imported and read-back
verified. Reimport is optional; no repeat is needed to resume. Hybrid retrieval
is implemented below. Test storage/import/retrieval using only temporary tables:

```sh
PYTHONPATH=src:. RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -p 'test_tool*.py' -v
```

#### Import the schema-enabled catalog

Generate and import the v1.1.0 collection for a fresh DB. Use a new output
directory if the example directory already exists.

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/embed_tool_catalog.py \
  --catalog data/tools/catalog_v1_1.json --output-dir outputs/tool_embeddings/schema-enabled
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_tool_embeddings.py \
  --catalog data/tools/catalog_v1_1.json --artifact outputs/tool_embeddings/schema-enabled/tool_embeddings.json
```

Use the returned `index_id` for `--schema-state-id` runs.

#### Import the index-enabled catalog

The v1.2.0 collection is already deployed locally. For a fresh setup, generate
and import it with a fresh output directory:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/embed_tool_catalog.py \
  --catalog data/tools/catalog_v1_2.json --output-dir outputs/tool_embeddings/index-enabled
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_tool_embeddings.py \
  --catalog data/tools/catalog_v1_2.json --artifact outputs/tool_embeddings/index-enabled/tool_embeddings.json
```

Use the returned `index_id` with `--table-index-state-id` runs.

#### Import the plan-enabled catalog

The v1.3.0 collection is deployed locally. For a fresh setup, generate and
import it with a fresh output directory:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/embed_tool_catalog.py \
  --catalog data/tools/catalog_v1_3.json --output-dir outputs/tool_embeddings/plan-enabled
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_tool_embeddings.py \
  --catalog data/tools/catalog_v1_3.json --artifact outputs/tool_embeddings/plan-enabled/tool_embeddings.json
```

Use the returned `index_id` for `--plan-state-id` runs.

#### Import the backup-enabled catalog

The v1.4.0 collection is deployed locally. For a fresh setup, generate and
import it using a fresh output directory:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/embed_tool_catalog.py \
  --catalog data/tools/catalog_v1_4.json --output-dir outputs/tool_embeddings/backup-enabled
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_tool_embeddings.py \
  --catalog data/tools/catalog_v1_4.json --artifact outputs/tool_embeddings/backup-enabled/tool_embeddings.json
```

Use the returned `index_id` for `--backup-state-id` runs.

#### Import the statistics-enabled catalog

The v1.5.0 collection has seven enabled and three optional planned cards.
It is deployed locally. For a fresh setup, use a fresh output directory:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/embed_tool_catalog.py \
  --catalog data/tools/catalog_v1_5.json --output-dir outputs/tool_embeddings/statistics-enabled
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_tool_embeddings.py \
  --catalog data/tools/catalog_v1_5.json --artifact outputs/tool_embeddings/statistics-enabled/tool_embeddings.json
```

Use the returned `index_id` for `--statistics-state-id` runs. Planned cards
cannot execute or appear in enabled-only runtime discovery.

### Check tool retrieval

Compare dense/full-text/RRF on the unchanged 32 development questions, explicitly
including all ten tool descriptions:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_tool_retrieval.py \
  --artifact outputs/tool_embeddings/20261201T152133823698Z/tool_embeddings.json \
  --include-planned
```

`--artifact PATH` is required and determines the already-imported collection ID.
`--catalog PATH` defaults to `data/tools/catalog_v1.json`; `--dataset PATH`
defaults to `data/evaluation/dev/tool_retrieval_questions_v1.json`.
Omit `--include-planned` for enabled-only scope; required tools outside that
scope are reported separately and excluded from recall averages. Planned cards
are never executed. Both modes cap final candidates at three distinct tools.

The checker validates exact stored metadata/vectors before loading cached Nomic
once. It uses a repeatable-read/read-only DB connection and blocks model socket
connections. No migration, DB writes, Qwen, hosted requests or tool execution.
Progress goes to stderr; a new JSON report under `outputs/tool_retrieval/`
contains query vectors, full component rankings, top-three candidates, per-case
metrics, source/runtime/code pins and timings. Gold is scored after retrieval.
The lockfile reuses the document checker's exact dependency resolution.

The first all-card run completed: 28/30 full required-set RRF hits at three,
versus 27/30 dense and 26/30 full-text; two no-tool cases are ungraded. See
[scope, misses and integration boundary](TOOL_RETRIEVAL.md).

### Replica-lag fixture

Preview the replica-lag migration SQL without changing the DB:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0002:0003 --sql
```

Revision `0003` creates the replica-lag tables. After that step,
explicitly import the synthetic fixture; this command **commits DB records**:

```sh
PYTHONPATH=src:. uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_replica_lag.py
```

Default: `data/sandbox/replica_lag_v1.json`. `--fixture PATH` selects an explicit
fixture. It validates before connecting, hashes exact input bytes and commits
five states/four observations in one transaction. Repeated identical input is
accepted; conflicting state metadata or measurements abort without overwriting.
The migration/import completed on 2026-11-29; all five permanent-table tool
checks match references. The import command remains available for fresh setups
or an identical repeat.

Run the new DB tests with session-local temporary tables (no permanent migration):

```sh
PYTHONPATH=src:. RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -p test_replica_lag_store.py -v
```

The [tool factory](REPLICA_LAG_TOOL.md#input-and-application-bound-scope) is a
Python API; the [tool-enabled Enhanced runner](#tool-enabled-enhanced-rag)
can now select and invoke it with a bound state.

## Table schema inspection

Preview revision `0005` without changing the DB:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0004:0005 --sql
```

Apply revision `0005`, then import the frozen fixture. These commands create the
storage table and commit metadata for three tables in one Atlas state:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0005
PYTHONPATH=src:. uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_table_schema.py
```

Revision `0005` and the fixture are verified on the local DB. The commands above
are still needed for fresh setups. Use `--fixture PATH` for a different versioned
fixture. An identical reimport is accepted. The [Enhanced example](#schema-inspection-via-enhanced)
binds that state with the v1.1.0 tool index. Run the PostgreSQL checks on temporary tables:

```sh
PYTHONPATH=src:. RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -p test_table_schema_store.py -v
```

## Table index listing

Preview revision `0006` or test the lookup with session-local temporary tables:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0005:0006 --sql
PYTHONPATH=src:. RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -p test_table_indexes_store.py -v
```

Revision `0006` and the frozen Atlas fixture are applied and verified locally.
For a fresh setup, these commands create `table_index_states` and import the
fixture. The Enhanced example uses an enabled card from catalog v1.2.0.

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0006
PYTHONPATH=src:. uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_table_indexes.py
```

## Recorded query plan storage

Migration `0007` and the authored plan fixture are applied locally. For a fresh
setup, create the storage table and import the fixture:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0007
PYTHONPATH=src:. uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_query_plans.py
```

Use `--fixture PATH` for another versioned fixture. Preview the migration or
run the PostgreSQL checks against session-local temporary tables:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0006:0007 --sql
PYTHONPATH=src:. RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -p test_query_plans_store.py -v
```

## Recorded table statistics storage

Migration `0009` and the three-state/six-record fixture are deployed locally.
For a fresh setup, these commands create storage and commit the records:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0009
PYTHONPATH=src:. uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_table_statistics.py
```

Use `--fixture PATH` for another versioned fixture. Preview just this migration
without changing the DB:

```sh
POSTGRES_PASSWORD=offline-preview .venv/bin/alembic upgrade 0008:0009 --sql
```

## Recorded backup run storage

Migration `0008` and the backup fixture are applied locally. For a fresh setup,
create the storage table and import the fixture:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0008
PYTHONPATH=src:. uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_backup_runs.py
```

Use `--fixture PATH` to select another versioned fixture. Preview this migration
or run its tests against temporary PostgreSQL tables:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic upgrade 0007:0008 --sql
PYTHONPATH=src:. RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -p test_backup_runs_store.py -v
```

## Luna connectivity check

Send one fixed English message with one paid request. This smoke test checks
the API connection without reading the corpus or writing DB traces:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/llm_smoke.py --call-api
```

Options: `--call-api` is required for execution; `--config PATH` selects a TOML
file (default `configs/pilot.toml`). Text, status and usage print to stdout.

## Run an evaluation batch

Run the same development question through Simple, Enhanced, Agentic, and
Router v5 with its default evidence checklist and one possible fallback.
The runner uses the pinned expanded document index, tool index, and frozen
Atlas states. This command sends hosted requests and writes DB traces.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/expanded_questions_v1_8.json \
  --question-id P01 --call-api
```

Repeat `--question-id` to select more questions. Omitting the option runs every
question in the supplied file. The runner also accepts a `cases` object keyed by
question ID for cases that use the same pinned state. Each model receives the
question text, and reference answers are kept for offline review.
The trace records the initial and final workflow. Prompt-only comparisons
retain their original single-workflow policy.

### Run the 200-question workflow comparison

The [combined manifest](../data/evaluation/workflow_comparison_200_v1.json)
contains 120 development and 80 held-out questions. Run from the repository
root on macOS with PostgreSQL active. The
[launcher](../scripts/run_evaluation_200.sh) sends paid API requests for 800
workflow attempts across Simple, Enhanced, Agentic, and Router v5.
Enhanced uses 0.6B and Agentic uses 4B in current runs.

```sh
mkdir -p outputs/evaluation
log=$(mktemp outputs/evaluation/workflow200-log.XXXXXXXX)
nohup caffeinate -i bash scripts/run_evaluation_200.sh --call-api >"$log" 2>&1 < /dev/null &
printf 'PID %s | Log %s\n' "$!" "$log"
```

Use `tail -f "$log"` to follow progress. Ctrl+C stops following the log.
The run continues in the background and stores `comparison.json`,
`runtime_summary.json`, and `judgments.json` under
`outputs/evaluation/evaluation-*/`. The final log line gives the exact
comparison path. For a foreground run, use
`bash scripts/run_evaluation_200.sh --call-api`.

Review the answers against the combined manifest and replay the saved judgments
as shown in the [30-question instructions](#run-the-30-question-development-batch-in-the-background).
The replay's `by_split` section reports runtime and, after grading, answer
quality for each split independently.

### Run all four current workflows on the 200-question set (Router V10)

From the repository root, with PostgreSQL active and `.env` configured:

```sh
mkdir -p outputs/evaluation
nohup caffeinate -i bash scripts/run_evaluation_200_v10.sh --call-api > outputs/evaluation/v10-full-$(date +%Y%m%d-%H%M%S).log 2>&1 < /dev/null &
```

Follow progress with:

```sh
tail -f "$(ls -t outputs/evaluation/v10-full-*.log | head -1)"
```

The [launcher](../scripts/run_evaluation_200_v10.sh) runs the same 200
questions through standalone Simple, Enhanced, Agentic, and Router V10
(800 attempts). Simple uses `answer_status_v1`. Standalone Agentic uses
`agentic_controller_v5` with the same answer-status and conditional repair
policy as routed Agentic. Enhanced uses `tool_selection_v5`, `answer_tools_v6`
and `Qwen/Qwen3-Reranker-0.6B`; Agentic document search uses
`Qwen/Qwen3-Reranker-4B`. The order rotates across questions.

The runner creates its own timestamped evaluation directory, checkpoints
each answer, and writes `runtime_summary.json` and `judgments.json`. After
the run, grade all four arms against the same requirements and replay the
judgments. Ctrl+C stops the log viewer while the background run continues.

### Recover the 91 failed V10 benchmark attempts

```sh
nohup caffeinate -i bash scripts/recover_evaluation_200_v10.sh --call-api > outputs/evaluation/v10-recovery-$(date +%Y%m%d-%H%M%S).log 2>&1 < /dev/null &
```

```sh
tail -f "$(ls -t outputs/evaluation/v10-recovery-*.log | head -1)"
```

The [recovery launcher](../scripts/recover_evaluation_200_v10.sh) reads
`evaluation-20261218T133017043069Z/comparison.json` and retries its 91 failed
policy/question pairs. It loads the same four policies and reranker settings,
checks the saved manifest, prompts, prices, and dependency versions, and
copies the 709 successful records into a new timestamped comparison. Each
retry is traced and checkpointed. The new comparison records the source
path and hash and the replaced trace IDs. Its runtime summary measures the
selected attempts; use the original records to report the failed-call overhead.
After an interrupted or unsuccessful recovery, pass the latest recovered
`comparison.json` as the optional second argument to retry the remaining errors.

### Run only the Router on the 200-question set

Use the current Router v5 with its default evidence checklist and one possible
direct Agentic fallback. The run creates one routed record per question. Each
record includes the workflow chosen by the Router and any fallback.
Enhanced uses 0.6B and Agentic uses 4B. Pass `--enhanced-reranker 4b` to
the shared Python evaluation runner for the earlier all-4B configuration.

```sh
bash scripts/run_router_200.sh --call-api
```

To run it in the background on macOS:

```sh
mkdir -p outputs/evaluation
nohup caffeinate -i bash scripts/run_router_200.sh --call-api > "outputs/evaluation/router200-$(date +%Y%m%d-%H%M%S).log" 2>&1 < /dev/null &
```

The runner prints each question ID and checkpoints `comparison.json` under a
new `outputs/evaluation/evaluation-*/` directory. The final log line gives the
exact path. The saved `judgments.json` and `runtime_summary.json` cover the
`routed` policy. Match the new results with the original 200-question records
by question ID and grade them against the same manifest.

### Run Enhanced with the 0.6B reranker on the 200-question set

Run from the repository root with PostgreSQL active and both the embedding
model and [0.6B reranker snapshot](#run-the-qwen06b-profile) cached locally.
This makes paid model requests for 200 standalone Enhanced attempts.

```sh
caffeinate -i bash scripts/run_enhanced_06b_200.sh --call-api
```

The benchmark uses `Qwen/Qwen3-Reranker-0.6B` with the existing document index,
RRF candidates, tool configuration, and 0.95 document gate. Compare its
answers with the saved Enhanced 4B baseline using the same references.
For a fresh standalone 4B baseline on the same code, use
`--enhanced-only 4b` with the shared runner.

### Compare Router v5 and v6 on the 200-question set

```sh
caffeinate -i bash scripts/run_router_v5_v6_200.sh --call-api
```

This makes paid model requests for 400 attempts. Both Router versions use
`answer_evidence_v2` and one possible direct Agentic fallback, with
`Qwen/Qwen3-Reranker-4B` for document reranking. The runner alternates
which version runs first for each question. Each version gets its own traces.

Run the two benchmarks sequentially so their local inference times are
measured without contention between the benchmarks. Both commands checkpoint
`comparison.json` after every attempt and print its path when complete.
Their `runtime_summary.json` files report model requests, estimated hosted
API cost, end-to-end latency, and reranking duration. Score the saved
answers in `judgments.json` against the shared manifest, then
[replay the evaluation](#replay-a-saved-evaluation) to compare correctness
and abstention. Local reranking time is a latency measure.

### Run Router v6 with Enhanced 0.6B on the 200-question set

Run from the repository root with PostgreSQL active and both rerankers cached.
The launcher makes paid API requests for 200 routed attempts. It uses Router
v6, the evidence checklist, and at most one direct Agentic fallback.
Enhanced uses 0.6B and Agentic uses 4B.

```sh
caffeinate -i bash scripts/run_router_v6_06b_200.sh --call-api
```

The runner checkpoints `comparison.json` under a new
`outputs/evaluation/evaluation-*/` directory. It also writes
`judgments.json` and `runtime_summary.json`. The policy key is
`router_v6_direct_fallback`. Grade the saved answers against the same
200-question manifest before comparing with the previous v6/4B run.

### Run evidence-aware Router v7

Router v7 runs one dense top-five document search before its routing request.
It sends five previews of up to 700 characters each to Luna and reuses the
whole retrieved chunks if it chooses Simple. Enhanced and Agentic keep their
normal document search and tool behavior. Enhanced uses 0.6B and Agentic uses
4B. The earlier evidence checklist and single direct Agentic fallback remain.

Run a selected development question first:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/workflow_comparison_200_v1.json \
  --compare-routers v7-evidence-aware --enhanced-reranker 0.6b --question-id P04 --call-api
```

For all 200 questions:

```sh
caffeinate -i bash scripts/run_router_v7_200.sh --call-api
```

Both commands write a new evaluation directory with policy key
`router_v7_evidence_aware`. Review the judgments and compare with v6/0.6B on
matching questions. The router's pre-retrieval span and request inputs are
stored under the same trace; total latency includes the extra search and API
cost includes the preview tokens.

### Run evidence-aware Router v8

V8 uses the same dense retrieval and bounded previews as v7. Its routing
response permits only Simple and Agentic. Simple reuses the full chunks and
may fall back directly to Agentic once. Agentic retains its 4B document
reranker. The evaluation uses the existing 200-question manifest and records
the `router_v8_evidence_aware` policy.

```sh
caffeinate -i bash scripts/run_router_v8_200.sh --call-api
```

Compare the saved answers, estimated API costs, latency, and fallback counts
with v7 and Always Agentic using the same rubric.

### Run reviewed Router v9

V9 uses the v8 two-route decision and the repaired v3 answer policy. It
performs one bounded answer review per answer attempt, computes supported
arithmetic and threshold comparisons in Python, and preserves accepted
evidence when falling back to Agentic. These additional API requests and
their costs appear in the evaluation traces.

Run the 29 previously identified failure questions first:

```sh
caffeinate -i bash scripts/run_router_v9_failures.sh --call-api
```

For the full 200-question development set:

```sh
caffeinate -i bash scripts/run_router_v9_200.sh --call-api
```

To exercise the same answer and fallback repairs with all three routes, use
`--compare-routers v7-repaired` with `scripts/run_evaluation.py` and the same
manifest. Use the saved rubric and compare the resulting cost and latency
with prior runs. Each mode creates new comparison, judgment and runtime files.

### Run the current four workflows on 40 diagnostic questions

```sh
caffeinate -i bash scripts/run_evaluation_40.sh --call-api
```

This selects the original 29 Router failure cases and 11 additional cases from
the 200-question manifest. It runs 160 attempts across standalone Simple,
Enhanced (0.6B reranker), Agentic (4B reranker), and reviewed Router V9 with the
latest reference and tool-validation repairs. The first workflow rotates for
each question. Each attempt is checkpointed in `comparison.json` under a new
`outputs/evaluation/evaluation-*/` directory. Review answers with the existing
requirements and fill `judgments.json` before calculating accuracy and
abstention metrics.

### Run Router V10 on the same 40 questions

```sh
caffeinate -i bash scripts/run_evaluation_40.sh --call-api --v10-only
```

This runs the `router_v10_conditional` arm only, with the latest status-driven
fallback and conditional answer repair. Compare its saved answer scores,
requests, review and fallback counts, latency, and API cost against the
completed four-arm 40-question run.

### Run Router V11 with initial evidence and coverage checks

```sh
PYTHONPATH=src:. caffeinate -i uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/workflow_comparison_200_v1.json \
  --compare-routers v11-coverage --question-id N059 --question-id N030 --question-id P94 --question-id P07 --call-api
```

The `v11-coverage` mode runs only Router V11. It retrieves ten fused candidates
from dense and full-text search using RRF, reranks them with
`Qwen/Qwen3-Reranker-0.6B` and uses the five highest-scoring full chunks for
source-grounded requirement coverage and the selected answer workflow. Its
answer policy is `answer_status_v2`. Repeat `--question-id` to select a
diagnostic subset, or omit all question selectors to run the 200 cases.
Compare its saved judgments and runtime against the matched question IDs
from the verified V10 comparison.

### Run all 200 questions with V11 joint routing and Simple answering

```sh
caffeinate -i bash scripts/run_router_v11_200.sh --call-api
```

The launcher runs only `router_v11_joint` using the unchanged 200-question
manifest. The Simple answer is produced by the routing request, with the
existing conditional repair and Agentic fallback. Outputs are saved under
`outputs/evaluation/`. The two-request `v11-coverage` policy remains selectable.

To run in the background:

```sh
mkdir -p outputs/evaluation
nohup caffeinate -i bash scripts/run_router_v11_200.sh --call-api > "outputs/evaluation/router-v11-$(date +%Y%m%d-%H%M%S).log" 2>&1 < /dev/null &
```

### Compare all four workflows with Luna reasoning set to low

```sh
caffeinate -i bash scripts/run_evaluation_200_low.sh --call-api
```

The launcher runs all 200 questions through Simple, Enhanced, Agentic and
Router V11 Joint (800 attempts). It sets `--reasoning-effort low` for all
hosted calls in this run. The pilot configuration keeps the original
`none` setting for baseline reproduction. Standalone Simple and Agentic
use the same answer-status policy as the earlier four-arm benchmark.
Enhanced and Router use `Qwen/Qwen3-Reranker-0.6B`; Agentic document search
uses `Qwen/Qwen3-Reranker-4B`. The existing output limits, tool budgets
and prompts apply. The comparison records the generator settings, per-call
token usage (including reported reasoning tokens), traces and runtime
metrics under `outputs/evaluation/`.

To run in the background:

```sh
mkdir -p outputs/evaluation
nohup caffeinate -i bash scripts/run_evaluation_200_low.sh --call-api > "outputs/evaluation/luna-low-$(date +%Y%m%d-%H%M%S).log" 2>&1 < /dev/null &
```

### Run only Router V11 Joint with Luna reasoning set to low

```sh
caffeinate -i bash scripts/run_router_v11_200_low.sh --call-api
```

Run the same 200 benchmark questions through Router V11 Joint. All Router
and downstream model requests use `gpt-6-luna` with reasoning effort
`low`. Compare the saved results with the three `none` Router runs.

### Compare all four workflows with Luna reasoning set to medium

```sh
caffeinate -i bash scripts/run_evaluation_200_medium.sh --call-api
```

Run the same 200 questions through all four policies as in the low
comparison (800 attempts). All hosted requests use `medium` reasoning
effort. Compare accuracy, abstention, reasoning tokens, request counts,
API cost, and latency with the saved low and none results. The previous
output limits and tool budgets apply.

### Run two additional full medium comparisons

```sh
caffeinate -i bash scripts/run_evaluation_200_medium_repeats.sh --call-api
```

Run the existing four-workflow medium launcher twice in sequence (1,600
additional attempts). Each repeat saves its own comparison, timing
and usage records. Together with the first completed full medium run,
this gives three matched 200-question comparisons for each workflow.
Grade the new responses and compute aggregate metrics from the three
full runs. Retain the separate two-policy medium repeat as additional
evidence.

### Repeat Router V11 and Always Agentic with Luna medium

```sh
caffeinate -i bash scripts/run_router_agentic_200_medium.sh --call-api
```

Run the same 200 benchmark questions through Always Agentic and Router V11
Joint (400 attempts). Use the previous medium generator settings, prompts,
tool budgets, document state and 4B Agentic / 0.6B Router reranker profiles.
Alternate which of the two policies runs first for each question. Save
the new comparison, runtime metrics and ungraded judgments in a separate
run directory under `outputs/evaluation/`.

### Compare Enhanced rerankers using fixed Router v6 choices

Use the 24 Enhanced choices from the completed v6 benchmark. Both arms
reuse those initial routes and run the evidence checklist with at most
one Agentic fallback. The 4B model supplies Agentic document retrieval in
both arms. Only Enhanced's reranker changes between the 48 live attempts.
Both local models load before the timed attempts.

```sh
PYTHONPATH=src:. caffeinate -i uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/workflow_comparison_200_v1.json \
  --compare-enhanced-rerankers outputs/evaluation/evaluation-20261216T181219530830Z/comparison.json \
  --call-api
```

The run records the previous Router trace IDs, decision times and token
usage in `fixed_routes`. Its new traces record a fixed initial choice and
the actual downstream requests. Report measured downstream cost and time.
Add the recorded decision overhead to each arm when estimating the
corresponding routed totals.

### Run the 20-question development batch in the background

Run this from the repository root on macOS with PostgreSQL running. The fixed
selection includes 8 PostgreSQL, 5 Atlas, 3 combined, and 4 insufficient-evidence
questions. It makes one attempt per question per policy (80 attempts) and
sends paid API requests.

```sh
mkdir -p outputs/evaluation
log=$(mktemp outputs/evaluation/pilot20-log.XXXXXXXX)
nohup caffeinate -i bash scripts/run_evaluation_20.sh --call-api >"$log" 2>&1 < /dev/null &
printf 'PID: %s\nLog: %s\n' "$!" "$log"
```

Use `tail -f "$log"` to monitor progress. The batch checkpoints completed
attempts to `outputs/evaluation/evaluation-*/comparison.json` and prints the
exact path on completion. Keep PostgreSQL running and the Mac awake. Keep the
same code and local services in place for the duration of the run.

The command prints the path to `comparison.json`. The file records each
attempt's raw answer, trace ID, tool calls, measured time, and per-model
token usage. Model loading time is saved separately from attempt timings. After
review, fill the corresponding `judgments.json` entries with `0` or `1` and run
the following from the repository root, using the recorded output directory.

```sh
RAG_EVAL_RUN_DIR='outputs/evaluation/<run-directory>'
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab.evaluation.runner \
  "$RAG_EVAL_RUN_DIR/comparison.json" --judgments "$RAG_EVAL_RUN_DIR/judgments.json"
```

### Run the 30-question development batch in the background

Run from the repository root on macOS with PostgreSQL running. The
[versioned manifest](../data/evaluation/dev/workflow_pilot30_v1.json) keeps
the original 20 questions first and adds 10. Simple, Enhanced, Agentic, and
the current Router each get all 30 questions (120 workflow attempts). The command
sends paid API requests and uses the locally cached retrieval models.

```sh
mkdir -p outputs/evaluation
log=$(mktemp outputs/evaluation/pilot30-log.XXXXXXXX)
nohup caffeinate -i bash scripts/run_evaluation_30.sh --call-api >"$log" 2>&1 < /dev/null &
printf 'PID: %s\nLog: %s\n' "$!" "$log"
```

Follow progress with `tail -f "$log"`. Press Ctrl+C to stop following the log
while the batch continues. The final log line prints the path to the
checkpointed `comparison.json`; `runtime_summary.json` in the same directory
contains latency (median and p95), trace errors, tool calls and failures,
model calls, tokens, estimated API cost, and Router choices and overhead.

Review every answer against its manifest requirements and fill the generated
`judgments.json`. For each attempt, record `full_correctness` as 1 or 0 and
`abstained` as true or false. A partial answer can correctly withhold the
requested fact. A failed attempt has score 0 and `abstained: false`. The runner
uses these separate judgments to report accuracy overall and by question
group, plus abstention precision, recall, and F1.

```sh
RAG_EVAL_RUN_DIR='outputs/evaluation/<run-directory>'
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab.evaluation.runner \
  "$RAG_EVAL_RUN_DIR/comparison.json" --judgments "$RAG_EVAL_RUN_DIR/judgments.json" \
  > "$RAG_EVAL_RUN_DIR/summary.json"
```

Use `--runtime-only` in place of `--judgments PATH` to rebuild the runtime report
from a completed comparison. See the [scoring protocol](EVALUATION_PLAN.md#30-question-workflow-development-comparison).

### Compare Router v2 and v3 on the development cases

Run the same nine [development cases](../data/evaluation/dev/router_v2_v3_dev_v1.json)
through both Router versions. Each choice executes its selected workflow and
gets its own trace. The runner alternates which version goes first and loads
the local models once. The command makes paid API requests.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/router_v2_v3_dev_v1.json --compare-routers --call-api
```

The runtime report gives target route matches, decision latency and end-to-end
latency. Review each final answer against the manifest requirements, then use
the same `--judgments` replay command to add answer correctness. Target routes
are development expectations and answer correctness accepts other successful
routes.

### Compare Router v2, v3, and v4

Run the same six [development cases](../data/evaluation/dev/router_v2_v3_v4_dev_v1.json)
through all three versions. The runner rotates their order so each version
runs first on two questions and executes the workflow selected by each Router
decision. This command makes paid API requests.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/router_v2_v3_v4_dev_v1.json \
  --compare-routers v2-v3-v4 --call-api
```

Review and replay the saved answers with the same `--judgments` command.

### Compare the narrower Enhanced rule with Router v3

Run [six development cases](../data/evaluation/dev/router_v3_v5_dev_v1.json)
with v3 and the v5 candidate. The two prompts differ in the document-only
boundary of the Enhanced rule. This command makes paid API requests.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/router_v3_v5_dev_v1.json \
  --compare-routers v3-v5 --call-api
```

Check route choices and end-to-end timing, then use the same `--judgments`
replay command to score the saved responses.

### Compare Router v5 and v6

Run [eight development questions](../data/evaluation/dev/router_v5_v6_dev_v1.json)
through both prompts. V6 keeps all three workflows and sends sandbox-only
questions to Agentic. Both versions use the same downstream workflows. The
runner alternates their order and makes paid API requests.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/router_v5_v6_dev_v1.json \
  --compare-routers v5-v6 --call-api
```

To focus on the Simple/Enhanced boundary, use
[`router_document_boundary_v1.json`](../data/evaluation/dev/router_document_boundary_v1.json)
with the same command. It contains four single-document and four cross-document
questions, with both prompts running first equally often in each group.

### Compare Router v5 with and without evidence fallback

Both policies use the same initial prompt. The fallback policy can try one more
workflow when the initial sources are insufficient. This historical comparison
keeps the Simple-to-Enhanced fallback for document gaps. The command makes paid API
requests. Start with RB03, where Simple previously missed a required hostname,
and two controls that Simple previously answered completely.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/router_document_boundary_v1.json \
  --compare-routers v5-fallback --question-id RB03 --question-id RB02 --question-id RB05 --call-api
```

Check `configuration.router.selected_workflow` and
`configuration.router.final_workflow` in the comparison. Calls, latency and
estimated cost include both attempts. Grade both answers against the same
requirements before comparing correctness.

### Compare the fallback status and evidence checklist

Both policies use Router v5 and allow one fallback. The checklist asks for
a source quote per requested fact in the existing answer request. The runner
uses the same documents and tools for both policies and makes paid API calls.
Both use the original Simple-to-Enhanced fallback for document gaps.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/router_document_boundary_v1.json \
  --compare-routers v5-checklist --question-id RB03 --question-id RB02 --question-id RB05 --call-api
```

The `answer_evidence_checklist` spans record the requested facts and whether
each quote was found in its cited source. Apply the same answer requirements to
both policies and use the trace to distinguish missed evidence from omissions
in the final answer.

### Compare Enhanced and Agentic as the Simple document fallback

Use `--compare-routers v5-direct-fallback` to run the same Router v5 prompt
and evidence checklist with the two fallback destinations. This command
makes paid API calls.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/router_document_boundary_v1.json \
  --compare-routers v5-direct-fallback --question-id RB03 --call-api
```

Check the initial workflow and missing-evidence type before attributing a
paired difference to the fallback destination.

### Compare the two-route Router with the current Router and Agentic

Use the same 30 development questions for the current Router v5, the
Simple/Agentic candidate, and standalone Agentic. Both Router policies use
the same evidence checklist and allow one direct Agentic fallback. The
runner rotates the first policy across questions. This command makes paid API
calls for 90 attempts.

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 \
  scripts/run_evaluation.py data/evaluation/dev/workflow_pilot30_v1.json \
  --compare-routers v5-simple-agentic --call-api
```

Grade the saved answers against the pilot manifest. Use the runtime summary
and recorded routes to compare calls, estimated cost, and latency.

For the 12-question follow-up, replace the manifest path with
`data/evaluation/dev/router_two_route_followup_v1.json` and keep the same
options. This makes paid API calls for 36 attempts. The follow-up includes
document-only, document-plus-tool, dependent-tool, and insufficient-evidence
questions. Score it separately from the 30-question pilot.

## Replay a saved evaluation

Rebuild a saved summary from a local comparison JSON with per-question
judgments and per-call usage. The command prints answer counts, timings, tokens,
and estimated API costs. It reads local files offline.

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab.evaluation.runner \
  outputs/answers/router-fixed-comparison-2026-12-10.Njx15D/comparison.json
```

## Tests and local checks

Run offline unit tests without API, database or model access:

```sh
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/unit -v
```

Check pinned question references against local artifacts; no model or DB:

```sh
.venv/bin/python scripts/check_document_questions.py
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/atlas_questions.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions_v1_1.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions_v1_2.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions_v1_3.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions_v1_4.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions_v1_5.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions_v1_6.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions_v1_7.json
.venv/bin/python scripts/check_document_questions.py --dataset data/evaluation/dev/expanded_questions_v1_8.json
```

`--dataset PATH` selects another question JSON file for this reference checker.
The checker validates references/integrity, not generated-answer quality.
The default file preserves P01–P06. The Atlas file contains P07–P09/P19,
including a corpus-scope unanswerable case with no positive answer chunk.
Simple/LLM-only runners also accept `--dataset`; Simple requires an index
matching that dataset's exact pinned scope. The completed
`expanded_questions_v1_8.json` contains the same 120 unique dev questions
(100 answerable/20 unanswerable), including new P81–P130. No preparation slots
remain. Version 1.8 changes twelve annotations only; version 1.7 preserves the
original completed file. Earlier `expanded_questions.json` and versions `1.1.0`
through `1.6.0` preserve the ten- through seventy-question files. All expanded versions pin the
same fourteen sources/151 chunks and require the shared index
`nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1`
for retrieval or Simple runs. Original PostgreSQL/Atlas files and defaults remain.
The negative-case check distinguishes absent entities from editorial reviews
of missing facts about documented entities; it does not automatically judge
semantic unanswerability or generated-answer quality.

Run opt-in integration tests against local PostgreSQL with applied `0002`:

```sh
PYTHONPATH=src RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -v
```

These DB tests write temporary tables/synthetic data and preserve public
records. `-v` gives verbose unittest output. To run one test file, add
`-p 'test_simple_runner.py'` to the unit-test command.

Check unused/undefined names and patch whitespace:

```sh
uvx --offline ruff check src scripts tests migrations --select F
git diff --check
```

The Ruff command assumes the tool is already cached locally.

## Corpus preparation and embedding tools

Snapshot and parse an explicitly selected Atlas Markdown state offline.
For the original two-document state:

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab ingest-markdown --sources-manifest data/corpus/synthetic/sources.json
```

The six expanded documents are authored and hash-pinned; this command creates
their persistent snapshots/parsed blocks as a separate new run:

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab ingest-markdown --sources-manifest data/corpus/synthetic/atlas-expanded-v1/sources.json
```

The saved expanded run is `data/local/markdown/atlas-expanded-v1-hyrbftbg/`
(six snapshots/134 blocks). Reuse it for chunking; invoking the command again
creates a separate new run. It preserves old states and makes no model or DB calls.

`--sources-manifest PATH` is required; `--config PATH` defaults to
`configs/pilot.toml`. The manifest pins source IDs, versions, state, filenames
and SHA-256 hashes. Only named `.md` files beside it are read. A changed file
fails hash verification; no directory scan includes other corpus or gold files.

Each run creates a new folder under `data/local/markdown/`, containing a
subfolder per snapshot with the raw Markdown, `manifest.json` and `parsed.json`.
The command prints paths and block counts. It uses no dependencies beyond the
standard library and makes no network, model or DB calls. No chunking runs.
The scoped reader supports ATX headings, paragraphs/lists, triple-backtick
fences and outer-pipe tables without escaped pipes; inline Markdown is retained.
Anchors such as `L31` identify one-based source lines.

`parse-source` defaults to the original HTML list; select all eight with
`--config configs/corpus_expansion.toml`. The chunk and import runners select
Markdown explicitly as shown below.

The current pilot corpus is already imported/indexed. The following commands
prepare artifacts or write corpus/index records; they are separate from
running questions against the existing index.

Check local configuration and the source allowlist:

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab check-config
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab check-sources
```

Both accept `--config PATH` (default `configs/pilot.toml`). They print JSON;
neither downloads documents nor connects to PostgreSQL.

Download a new HTML snapshot for one selected source (network access), or
parse the existing pinned PG-EXPLAIN snapshot offline (JSON to stdout):

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab download-source --source-id PG-EXPLAIN --timeout 30
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab parse-source --source-id PG-EXPLAIN --manifest data/local/snapshots/PG-EXPLAIN-20261102T173311Z-yhdhybna/manifest.json
```

Both accept `--config PATH`. `--source-id ID` is required; download accepts
`--timeout SECONDS` (default 30), while parsing requires `--manifest PATH`.
Downloads create new snapshot IDs; existing evaluation references stay pinned
to their recorded snapshots.

**PostgreSQL expansion snapshots**

The [expansion config](../configs/corpus_expansion.toml) selects eight sources;
the original config still selects four. Inspect the expanded list offline:

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab check-sources --config configs/corpus_expansion.toml
```

The four added pages are already captured; use this only to request a fresh
snapshot of one page:

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab download-source --config configs/corpus_expansion.toml --source-id PG-INDEX-TYPES --timeout 30
```

Other added IDs: `PG-ISOLATION`, `PG-VACUUM`, `PG-CONSTRAINTS`. Reuse the saved
[snapshot IDs/hashes](STATUS.md#saved-official-documentation-snapshots) for
reproducible work. This config contains no model settings; it is for source
acquisition/checks and `parse-source`. The saved pages are not yet chunked or
embedded. Original model/DB commands continue using `configs/pilot.toml`.

All eight HTML parser JSON files are already saved under `data/local/parsed/`.
To reparse one pinned expansion source offline and print its JSON to stdout:

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab parse-source --config configs/corpus_expansion.toml --source-id PG-INDEX-TYPES --manifest data/local/snapshots/PG-INDEX-TYPES-20261123T175401Z-9bwzmjkd/manifest.json
```

Chunk saved snapshots, or measure saved parser-block token counts:

```sh
PYTHONPATH=src uv run --offline --no-project --python 3.11 scripts/chunk_corpus.py
PYTHONPATH=src uv run --offline --no-project --python 3.11 scripts/measure_block_tokens.py
```

Measure and chunk the saved Atlas Markdown run with the same algorithm/tokenizer:

```sh
PYTHONPATH=src uv run --offline --no-project --python 3.11 scripts/chunk_corpus.py \
  --sources-manifest data/corpus/synthetic/sources.json \
  --markdown-run data/local/markdown/atlas-docs-v1-ssme1pql
```

Both Markdown arguments are needed; `--snapshots-dir` applies only to HTML mode.

The expanded runs are already saved (113 PostgreSQL and 38 Atlas chunks):

```sh
PYTHONPATH=src uv run --offline --no-project --python 3.11 scripts/chunk_corpus.py \
  --sources-manifest data/corpus/postgres_expanded_v1.json \
  --output-dir data/local/chunks/postgres-expanded-v1-section-blocks-v1

PYTHONPATH=src uv run --offline --no-project --python 3.11 scripts/chunk_corpus.py \
  --sources-manifest data/corpus/synthetic/atlas-expanded-v1/sources.json \
  --markdown-run data/local/markdown/atlas-expanded-v1-hyrbftbg \
  --output-dir data/local/chunks/atlas-expanded-v1-section-blocks-v1
```

These exact commands reject their now-existing output directories. Reuse the
saved runs; choose a new `--output-dir` only for an intentional repeat. No
embedding or DB write occurs during chunking.

The reader verifies pinned snapshot metadata/raw hashes, reparses the saved
copies and checks saved blocks before chunking. Each chunk JSON also records
`block_token_counts` for non-heading blocks: body counts exclude special tokens;
contextual counts include prefix, heading path and special tokens. Headings
are saved separately and used as chunk context. The original HTML defaults
remain unchanged. Neither command embeds text or writes to the database.

| Tool | Optional script arguments |
| --- | --- |
| `chunk_corpus.py` | `--sources-manifest PATH`: source allowlist; `--snapshots-dir PATH`: HTML snapshots; `--markdown-run PATH`: select saved Markdown inputs; `--tokenizer-dir PATH`: cached tokenizer; `--output-dir PATH`: new chunk directory. |
| `measure_block_tokens.py` | `--parsed-dir PATH`: parsed blocks; `--tokenizer-dir PATH`: tokenizer cache; `--download-tokenizer`: allow its download; `--output PATH`: new JSON report. |

Chunking uses the cached tokenizer and makes no downloads/model calls. Token
measurement needs its cached tokenizer unless the explicit download flag is
used. Defaults write new artifacts under `data/local/chunks/` and
`outputs/token-counts/` respectively; existing output paths are not overwritten.

Check one document/query embedding pair locally:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/embedding_smoke.py
```

Options: `--config PATH` (default pilot config), `--dataset PATH` (default
development questions), `--question-id ID` (default P04), `--download-model`
(explicitly allow model downloads), `--output-dir PATH` (new output directory).
Default reports are under `outputs/embeddings/`; no DB records are written.

### Embed the tool catalog locally

Embed all ten cards for the tool-retrieval diagnostic with cached Nomic:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/embed_tool_catalog.py
```

Options: `--catalog PATH` (default `data/tools/catalog_v1.json`), `--config PATH`
(default `configs/pilot.toml`) and `--output-dir PATH` (must be new). The script
checks all complete prefixed inputs against the token budget before inference,
loads the checksummed local model once and prints per-tool progress.

It saves `tool_embeddings.json` under a fresh `outputs/tool_embeddings/` run.
The artifact contains tool names/versions/statuses, exact card/input text, input
hashes, token counts, 768-dimensional vectors and model/runtime/code provenance.
Both enabled and planned cards are embedded as descriptions for diagnostics;
no tools are called. Network connections are blocked during model loading and
inference. No DB, query embedding, retrieval evaluation or Luna call runs.
The script reuses the embedding smoke's exact dependency lock.

### Import and index corpus artifacts

Import existing snapshot/chunk artifacts, then index stored chunks locally.
Both commands **commit DB records**:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_corpus.py
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/index_corpus.py
```

The importer accepts `--chunks-dir PATH` (default the existing
`pilot-section-blocks-v1` run). To import Atlas's two snapshots/12 chunks:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_corpus.py \
  --sources-manifest data/corpus/synthetic/sources.json \
  --markdown-run data/local/markdown/atlas-docs-v1-ssme1pql \
  --chunks-dir data/local/chunks/atlas-docs-v1-section-blocks-v1
```

`--markdown-run PATH` requires its separate `--sources-manifest PATH`; chunk
inputs are selected with `--chunks-dir PATH`. The default command retains the
HTML path. Markdown snapshot provenance/raw hashes, saved blocks, complete coverage, SQL/
table contents and rendered embedding inputs are checked before connecting.
One transaction commits snapshots and chunks together; repeated identical
imports preserve rows and conflicting existing IDs fail. The legacy
`source_snapshots.downloaded_at` stores `captured_at` for local Markdown.
No migration or embedding generation is performed by the importer.

Both expanded imports are committed (14 selected snapshots/151 chunks;
10 snapshots/102 chunks were new). With the DB running, these commands can
repeat either group while preserving identical existing records:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_corpus.py \
  --sources-manifest data/corpus/postgres_expanded_v1.json \
  --chunks-dir data/local/chunks/postgres-expanded-v1-section-blocks-v1

PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_corpus.py \
  --sources-manifest data/corpus/synthetic/atlas-expanded-v1/sources.json \
  --markdown-run data/local/markdown/atlas-expanded-v1-hyrbftbg \
  --chunks-dir data/local/chunks/atlas-expanded-v1-section-blocks-v1
```

The indexer accepts `--config PATH` (default pilot config) and repeatable
`--source-id ID` or `--snapshot-id ID`, mutually exclusive. With neither it
selects all stored chunks. Source IDs include all versions; snapshot IDs select
exact versions.

The expanded shared index is committed:
`nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1`.
These fourteen snapshots contain exactly 151 chunks. The command below was
used to generate its local Nomic vectors; reuse the saved index for questions.
An intentional repeat requires inference again and preserves identical rows:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/index_corpus.py \
  --snapshot-id PG-EXPLAIN-20261102T173311Z-yhdhybna \
  --snapshot-id PG-MULTI-20261105T191707Z-96nc6y0c \
  --snapshot-id PG-PARTIAL-20261105T191707Z-kmf7w4sp \
  --snapshot-id PG-STATS-20261105T191715Z-zm7b259y \
  --snapshot-id PG-INDEX-TYPES-20261123T175401Z-9bwzmjkd \
  --snapshot-id PG-ISOLATION-20261123T175402Z-2_17hssf \
  --snapshot-id PG-VACUUM-20261123T175402Z-lwwvgshl \
  --snapshot-id PG-CONSTRAINTS-20261123T175403Z-5w4qbo7f \
  --snapshot-id LOCAL-INVENTORY-fe15d4078bde0d46 \
  --snapshot-id LOCAL-POLICY-cb95d1ffabe529d7 \
  --snapshot-id LOCAL-QUERY-CATALOG-5040c4097f291207 \
  --snapshot-id LOCAL-BACKUP-680206816dba1b08 \
  --snapshot-id LOCAL-MAINTENANCE-913bdddf1eb94c40 \
  --snapshot-id LOCAL-ACCESS-8206771d2a7ea5a3
```

Exact snapshot selection excludes the original Atlas v1/v2 controls while
preserving their existing indexes. Prepare the expanded question dataset and
its scope references before using that new index with the question runners.

To embed only Atlas v1's 12 chunks (already committed locally):

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/index_corpus.py \
  --snapshot-id LOCAL-INVENTORY-246a17e09e73d871 --snapshot-id LOCAL-POLICY-d7124ea3bb39455d
```

For Atlas v2's separate 12 chunks (also committed locally):

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/index_corpus.py \
  --snapshot-id LOCAL-INVENTORY-45793a301230aad6 --snapshot-id LOCAL-POLICY-41c47f77f549370a
```

Every requested source or snapshot must have stored chunks; otherwise it fails
before inference/writes. Sorted unique selections are recorded in index settings.
See [STATUS](STATUS.md) for all four index IDs. Index identity includes code/runtime
provenance, so avoid unnecessary re-indexing after code changes. Select the
intended stored index explicitly when running questions afterward.
The diagnostic and both paid answer runners support explicit dataset selection.

## Finding command options

Every Python command above accepts `--help`. For example:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --python 3.11 scripts/run_simple_rag.py --help
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab download-source --help
```

Add or update this reference whenever a runnable command or its options change.
