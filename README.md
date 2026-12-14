# RAG Workflow Lab

A PostgreSQL documentation and sandbox-database assistant for an Agentic RAG
thesis. The working study compares Simple, Enhanced and Agentic RAG, then an
adaptive router. The final research question and protocol remain open.
The research prototype and evaluation focus on technical questions about
PostgreSQL and the Atlas sandbox.

Repository content is English; conversation with the owner may be Turkish.
For a new session, follow [AGENTS.md](AGENTS.md), then read
[context](docs/PROJECT_CONTEXT.md), [status](docs/STATUS.md),
[roadmap](docs/ROADMAP.md) and [handoff](docs/HANDOFF.md).
The handoff's **Resume snapshot** summarizes the latest stopping point before
its historical records.

For copyable terminal commands and their options, see the
[command reference](docs/COMMANDS.md).
The [current supervisor materials](docs/presentations/2026-12-02/README.md)
contain a three-page briefing, timed speaking notes and a runtime-only pipeline
with current/planned status, prepared for 16 minutes plus four minutes of questions.
The [November materials](docs/presentations/2026-11-23/README.md) remain historical.

## Current status

| Area | Implemented | Remaining |
| --- | --- | --- |
| Corpus | Fourteen expanded sources/151 chunks imported and embedded; earlier Atlas controls preserved | Sandbox fixtures |
| Embeddings / DB | 18 snapshots, 175 chunks; four document indexes/224 vectors and six 10-card tool collections | Optional extra fixtures |
| Retrieval | Dense/full-text/RRF and selected Qwen4B checked on 120 development questions; seven capabilities integrated in Enhanced | Broader answer evaluation |
| Evidence checks | 0.95 document gate, direct generation from assembled sources, and citation-label validation | Broader live evaluation |
| Tracing | Applied `0002`; the Router and selected RAG workflow share one trace | Broader reporting |
| Generation | Simple/Enhanced share versioned citation-label validation; prior live P07/P30/P19 results preserved | Semantic grounding and broader evaluation |
| Recovery | [Live Agentic check](docs/STATUS.md#live-agentic-recovery-recheck--2026-12-14) completed nine previously failed cases with the updated controller | Broader evaluation with the recovery policy |
| Router | [`router_v5`](docs/STATUS.md#router-v5-development-default--2026-12-12) routes by evidence dependencies and uses Simple when one document lookup can answer the question | Held-out evaluation and final protocol |
| Evaluation | [Scored 200-question working evaluation](docs/STATUS.md#scored-200-question-working-evaluation--2026-12-14) with aggregate and split metrics | Independent judgment review |

The [tool-enabled Enhanced path](docs/ENHANCED_TOOLS.md) applies **0.95 only to
documents**. Document search runs once and tool discovery continues even when
the document gate rejects all chunks. One Luna call selects tools and Python
checks candidate names and argument contracts. The answer model receives accepted
chunks and successful tool results, including when some calls fail. Empty sources
return a fixed reply. The separate sufficiency
call was removed from the runtime. Earlier live results and the [saved-ranking
evidence experiments](docs/COMMANDS.md#compare-evidence-policies-on-saved-rankings)
remain available.

The development defaults are [`tool_selection_v4`](src/rag_workflow_lab/prompts/tool_selection_v4.md)
for Enhanced and [`agentic_controller_v4`](src/rag_workflow_lab/prompts/agentic_controller_v4.md)
for Agentic. Enhanced uses examples to distinguish similar tool outputs. Agentic
checks evidence coverage before stopping and can recover from tool errors
within its five-request budget.

Simple and Enhanced now check completed answers with
[`citation_labels_v1`](src/rag_workflow_lab/validation.py). Unknown source labels
fail the workflow while preserving the raw answer; traced calls add an
`answer_citations` validation span. Missing citations are allowed by this check;
factual support and citation completeness remain separate evaluation tasks.

Enhanced now calls [`search_documents`](src/rag_workflow_lab/tools/retrieval.py)
through a query-only interface, with the index and models bound by the application.
Its hybrid/RRF/Qwen top-five retrieval is unchanged; the document gate stays outside
the tool. Python selects this document call in Enhanced. The Atlas Agentic
runner offers document search as one of seven tools that Luna can choose.
The current scope is **seven shared tools**. Three additional
[catalog proposals](docs/TOOL_CATALOG.md) remain optional; reaching ten is not
required. The final thesis protocol remains open.

The implemented extension uses **hybrid tool retrieval with at most three
additional candidates**, followed by one Luna selection/argument pass and Python execution.
Document context remains five chunks. Tool retrieval will be evaluated separately.
A [ten-card runtime catalog](data/tools/catalog_v1_5.json) has seven enabled
capabilities, including the fixed document search. The original catalog is
pinned by the 32 tool-retrieval references. The
[local embedding script](scripts/embed_tool_catalog.py) has produced ten pinned
Nomic 768-dimensional vectors per catalog version. Migration
[0004](migrations/versions/0004_create_tool_embeddings.py) stores versioned
collections in `tool_embeddings`. The
[importer](scripts/import_tool_embeddings.py) validates catalog/input/model
provenance and commits atomically; identical repeats preserve content.
[Import commands](docs/COMMANDS.md#import-tool-embeddings) are available.
[Tool hybrid retrieval](docs/TOOL_RETRIEVAL.md) now returns at most three
enabled candidates. The all-ten-card 32-question diagnostic finds the full
required set in the top three for 28/30 tool-required questions with RRF,
versus 27/30 dense and 26/30 full-text; two no-tool cases are separate.
These are development discovery scores. Bounded selection/execution is now
integrated with replica lag, schema inspection, index listing, recorded plans,
backup runs and table statistics. Concurrency and broader answer evaluation
remain pending. Three other tool descriptions are optional proposals.

The [replica-lag tool](docs/REPLICA_LAG_TOOL.md), raw-SQL importer and migration
`0003` are deployed locally. Five states/four observations are committed, and all
five read-only tool checks match their references. Corpus/tracing fingerprints
are unchanged. Enhanced integration now passes model-stub/real-SQL tests;
the document dataset is preserved.

Migration `0005` is applied locally. The [table-schema inspection tool](docs/TABLE_SCHEMA_TOOL.md)
reads verified metadata for three synthetic Atlas tables. Enhanced accepts a
schema state through `--schema-state-id`. [Example command](docs/COMMANDS.md#schema-inspection-via-enhanced)

Migration `0006` is applied locally. The [table-index fixture](docs/TABLE_INDEXES_TOOL.md)
is loaded and verified. Enhanced binds it with `--table-index-state-id`.
The [live IX04 check](docs/TABLE_INDEXES_TOOL.md#live-ix04-multi-tool-check--2026-12-05)
verified selection and citation of both table tools for one sandbox question.
The [live IX02 check](docs/TABLE_INDEXES_TOOL.md#live-ix02-document-and-tool-comparison--2026-12-05)
correctly distinguished documented and sandbox index definitions.
The [live IX03 check](docs/TABLE_INDEXES_TOOL.md#live-ix03-invalid-index-check--2026-12-05)
correctly reported an invalid index from tool evidence after document rejection.
[Example command](docs/COMMANDS.md#table-index-listing-via-enhanced)

Migration `0007` is applied locally. The [recorded-plan tool](docs/EXPLAIN_QUERY_TOOL.md)
reads authored synthetic EXPLAIN JSON examples through `--plan-state-id`.
Live checks verified an index/plan comparison and the interpretation of planner
cost units. [Example command](docs/COMMANDS.md#recorded-query-plans-via-enhanced)

Migration `0008` is applied locally. The [backup-run tool](docs/BACKUP_RUN_TOOL.md)
reads synthetic job/date observations through `--backup-state-id`.
Live checks verified lateness and integrity interpretation. [Source metadata](docs/SOURCE_CONTEXT.md)
supplies the pinned backup document's job identity to the selector and answer model.
The original question passed a matched live follow-up.
[Example command](docs/COMMANDS.md#recorded-backup-runs-via-enhanced)

Migration `0009` and the [table-statistics tool](docs/TABLE_STATISTICS_TOOL.md)
are deployed. Enhanced v8 binds `--statistics-state-id` to three synthetic
states/six records. Ten cases passed model-stub/real-SQL checks; a live two-tool
answer distinguished the 80000-row table estimate from 24 plan-output rows.
[Example command](docs/COMMANDS.md#recorded-table-statistics-via-enhanced)

The first dense diagnostic found annotated evidence in the top five for five
of six questions. P05 showed wording sensitivity; these are development
observations, not answer-quality or held-out results. See the
[diagnostic](data/evaluation/dev/README.md#p05-wording-diagnosis).

The first [paired development comparison](docs/LLM_ONLY_COMPARISON.md) found
four Simple and three LLM-only answers meeting recorded requirements. Simple
was more complete on P02/P04, LLM-only on P05; both were partial on P03.
This is one six-question check, not a held-out result.
The synthetic [Atlas inventory](data/corpus/synthetic/atlas_inventory.md) and
[operations policy](data/corpus/synthetic/atlas_operations_policy.md) are now
written with shared state `atlas-docs-v1`. Both were snapshotted and parsed offline.
Their 25 content blocks now form 12 local chunks, all below 512 tokens;
Atlas's two snapshots and 12 chunks are imported and embedded in a separate index.
Its [four-question subset](data/evaluation/dev/atlas_questions.json)
now has verified reference answers, answerability and pinned evidence.
The first Atlas retrieval check found all annotated positive evidence in the
top three. P19 returned Atlas policy text, which does not establish a Boreal
limit. The later [Atlas answer comparison](docs/LLM_ONLY_COMPARISON.md#atlas-source-specific-comparison--2026-11-18)
found two complete Simple answers and one partial P09 (the reporting role is
not explicit); LLM-only abstained on all three answerable questions. Both
abstained on P19 without assigning Boreal a numeric limit.
The [changed-evidence check](docs/CHANGED_EVIDENCE_CHECK.md) is now complete:
the same P08 question yields 5 seconds inclusive with Atlas v1 and 8 seconds
inclusive with separate v2 sources. Both cite the corresponding policy. This
is one source-sensitive development pair, not general accuracy evidence.
The first [full-text component](docs/FULL_TEXT_RETRIEVAL.md) is now implemented
and checked on the unchanged questions, with English OR matching. It improves
P05's annotated top-five coverage in this development check; no new answers
were generated. [Equal-weight RRF](docs/HYBRID_RETRIEVAL.md) is now implemented
with `k=60` and at most 20 candidates per method. P05 has 1/3 annotated records
at five and 2/3 at ten, trailing full-text alone at five. These are development
retrieval checks, not answer-quality results. The approved
[dataset expansion](docs/RETRIEVAL_DATASET_PLAN.md) allocates 50 PostgreSQL,
30 Atlas and 20 combined answerable questions, plus 20 unanswerable cases.
The source/topic matrix and four new PostgreSQL 18 snapshots are complete;
all eight HTML sources passed hash and in-memory parser checks. The six
[expanded Atlas documents](data/corpus/synthetic/atlas-expanded-v1/atlas_inventory.md#expanded-document-map)
and pinned manifest are now persistently snapshotted/parsed, preserving baseline
facts. The selected fourteen sources have 638 saved blocks. The
[chunking fit check](docs/CHUNKING.md#expanded-corpus-fit-assessment--2026-11-23)
produced 151 candidates with no overflow; both expanded chunk runs are now
saved, verified and imported. DB totals are 18 snapshots/175 chunks, including
24 preserved Atlas v1/v2 control chunks outside the expanded scope. The
[shared embedding index](docs/STATUS.md#expanded-shared-embedding-index--2026-11-23)
now contains all fourteen selected snapshots/151 normalized Nomic vectors.
The separate [expanded reference file](data/evaluation/dev/expanded_questions.json)
now binds the unchanged ten questions to this complete scope, including a new
corpus-wide P19 absence review. The original question files remain unchanged.
Cumulative [version 1.7.0](data/evaluation/dev/expanded_questions_v1_7.json)
completes all 120 development questions: 50 PostgreSQL-only, 30 Atlas-only,
20 combined and 20 unanswerable. P81–P130 complete every topic budget; the
seventy inherited records, source pins and prior files are preserved.
The diagnostic now measures unique annotated chunks and required-claim support
at 5/10/20, with negatives excluded from positive averages and unannotated
results retained for review. The agreed
[metric extension](docs/EVALUATION_PLAN.md#implemented-ranking-metrics--2026-11-25)
now adds Precision/MRR/nDCG at the same cutoffs. All six quality metrics are
implemented in `annotated-evidence-v2` / schema 4. The
[expanded comparison](docs/EXPANDED_RETRIEVAL_COMPARISON.md) completed on
2026-11-25: dense has full annotated support at five for 80/100 answerable
questions, full-text 60/100 and RRF 77/100. At twenty, RRF reaches 96/100.
Those original results are preserved. The
[reference review](docs/REFERENCE_REVIEW.md) now creates
[version 1.8.0](data/evaluation/dev/expanded_questions_v1_8.json): twelve
annotation corrections with identical raw questions/corpus. Rescoring the same
rankings gives full support at five of 83/65/82 and at twenty of 88/95/100 for
dense/full-text/RRF. These are revised-reference development scores; unannotated
passages remain unjudged. No Luna call or DB write occurred. The subsequent
Qwen4B evaluation and owner selection are recorded below.
The bounded document-plus-replica-lag Enhanced path is implemented; eight planned
tools, Agentic orchestration and the router were still pending at that checkpoint.
The [Qwen4B setup](docs/QWEN_RERANKER_SETUP.md) pins a separate runtime and verifies
all 2,400 saved candidate inputs without truncation. The 8.04-GB weights are now
local and the MPS/float16 smoke passed. A four-question/80-pair real-candidate
probe completed in 110.40 seconds of scoring. The subsequent
[paired 0.6B/4B comparison](docs/QWEN_RERANKER_COMPARISON.md) averages 5.95/27.90
seconds per question; 0.6B loses P05 top-five support. These targeted probes
are not general quality results.
The subsequent [full 120-question 4B run](docs/QWEN_RERANKER_COMPARISON.md#full-120-question-qwen4b-run)
is now verified: RRF top-five full support improves from 82/100 to 92/100,
and reranking averages 43.69 seconds per question (batch one). **The owner
selected Qwen3-Reranker-4B for the school project/demo**, accepting this wait
for one or two demo questions. The earlier 10-second limit is withdrawn;
latency remains a reported measurement. Full-set 0.6B testing is optional.
The live RRF top-20 → Qwen4B → top-5 retrieval function passed its first real
P05 check on 26 November: all twenty candidates, passages, reranked positions,
scores and reference metrics match the saved run exactly. Nomic and Qwen loaded
in one pinned environment; the DB connection was read-only.
The subsequent [evidence checks](docs/COMMANDS.md#compare-evidence-policies-on-saved-rankings)
add three independent modes on the same top five: unfiltered baseline, a
maximum-score 0.95 question gate, and a Luna sufficiency check with source
quotes. Only `sufficient` permits generation in the checker mode. The first
[three-question Luna sample](docs/EVIDENCE_CHECK_SAMPLE.md) returns two sufficient
and one insufficient decisions. A quote line-wrapping issue was fixed and the
same responses revalidated offline. The subsequent eight-negative follow-up
blocks every selected score-gate pass, with no validation errors. This is a
selected development diagnostic. The subsequent twelve sufficient-context
positives all receive `sufficient` from Luna; the original runtime allows ten,
with two quote-format errors. The subsequent
[source-span repair](docs/EVIDENCE_CHECK_SAMPLE.md#offline-quote-alignment-repair--2026-11-26)
revalidates all 23 recorded responses offline, resolves those two errors and
keeps all nine negative blocks. Raw model quotes remain unchanged; verified
literal source quotes are recorded separately. Enhanced now reuses the shared
context builder, `answer_v1` and generation client. Enhanced tracing now records
retrieval, reranking, evidence decisions and separate checker/answer calls.
The live Enhanced runner now verifies that path on three selected questions;
broader answer evaluation and the remaining tool capabilities remain pending.
Simple remains dense-only.
A [Qwen4B batch-four command](docs/COMMANDS.md#run-qwen4b-with-batch-size-four)
is also prepared; one P05 check preserved ranks but was slower than batch one.
See [STATUS](docs/STATUS.md).

## Working design

- **Simple:** one dense retrieval pass, then one answer call.
- **Enhanced:** dense + PostgreSQL full-text search, RRF merge/deduplication,
  reranking and the same answer setup. Relevant tools follow fixed Python steps.
- **Agentic:** the [Python controller](docs/AGENTIC_ARCHITECTURE_OPTIONS.md#bounded-python-controller)
  exposes the full registered tool set to the model and uses up to five model
  requests. It groups independent calls in one turn and uses earlier tool
  results for dependent calls and cited answers. The
  [Atlas runner](docs/COMMANDS.md#agentic-rag) offers all seven tools and prints
  token usage and timings.

Share corpus/chunks, dense embedding settings, generator/settings, answer
prompt and maximum context budget. Keep development and final-test sets
separate. Include LLM-only, changed-evidence and insufficient-evidence controls.

The proposed router comparison asks whether acceptable quality can be retained
at lower cost/latency than always using Agentic RAG. Relevant tool access,
router overhead and a predefined quality margin must be controlled. No novelty
or performance advantage is claimed. See the [method](docs/METHOD_DESIGN.md),
[evaluation draft](docs/EVALUATION_PLAN.md) and [literature review](docs/LITERATURE_GAPS.md).
The [papers](docs/papers/rag-papers/README.md) are background, not the retrieval corpus.

## Stack

Python 3.11+, PostgreSQL + pgvector in Docker, parameterized Psycopg SQL and
raw-SQL Alembic migrations. SQLAlchemy is migration infrastructure only.
Nomic Embed Text v1.5 runs locally; OpenAI `gpt-6-luna` is the initial generator
with reasoning `none` and a 1000-output-token limit. Qwen3-Reranker-4B is selected
for local reranking. Agentic orchestration will use Python and the existing
OpenAI SDK. Project-owned PostgreSQL tracing replaces MLflow.
Dependency pins are in [pyproject.toml](pyproject.toml) and script lockfiles.

## Run the scaffold

Run from the repository root. Ingestion checks use the standard library:

```sh
PYTHONPATH=src python3.11 -m rag_workflow_lab --help
PYTHONPATH=src python3.11 -m rag_workflow_lab check-config --config configs/pilot.toml
PYTHONPATH=src python3.11 -m rag_workflow_lab check-sources --config configs/pilot.toml
```

`check-config` validates TOML paths/settings; `check-sources` validates the
allowlist. Neither connects to a database/model nor downloads documents.
Download one selected source explicitly, then parse its saved snapshot offline:

```sh
PYTHONPATH=src python3.11 -m rag_workflow_lab download-source --source-id PG-EXPLAIN --timeout 30
PYTHONPATH=src python3.11 -m rag_workflow_lab parse-source --source-id PG-EXPLAIN --manifest data/local/snapshots/PG-EXPLAIN-20261102T173311Z-yhdhybna/manifest.json
```

Snapshot and parse the two explicitly allowlisted Atlas Markdown documents:

```sh
PYTHONPATH=src .venv/bin/python -m rag_workflow_lab ingest-markdown --sources-manifest data/corpus/synthetic/sources.json
```

This offline command verifies pinned source hashes and writes exact Markdown
copies, manifests and `parsed.json` in a new `data/local/markdown/` run folder.
It preserves headings, prose, tables, SQL and source-line anchors using the
existing block contract. It makes no model/DB calls. The HTML source manifest
and `parse-source` remain unchanged. To measure/chunk a
saved Atlas run, use the same chunk runner with explicit Markdown inputs:

```sh
PYTHONPATH=src uv run --offline --no-project --python 3.11 scripts/chunk_corpus.py \
  --sources-manifest data/corpus/synthetic/sources.json \
  --markdown-run data/local/markdown/atlas-docs-v1-ssme1pql
```

This saves new chunk JSON and per-content-block token counts under
`data/local/chunks/`. The import runner supports both HTML and explicit
Markdown inputs; use the Atlas command below to commit its saved records.

Each download preserves previous snapshots. The parser verifies source/hash
metadata and preserves headings, SQL and tables within the selected scope.
The pilot already has four pinned snapshots; fresh downloads may invalidate
its evidence references. Snapshot IDs/hashes are in [STATUS](docs/STATUS.md).

Chunk the saved snapshots with the cached tokenizer, or check one local
embedding pair after its explicit initial setup:

```sh
PYTHONPATH=src uv run --offline --no-project --python 3.11 scripts/chunk_corpus.py
PYTHONPATH=src HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 uv run --offline --locked --no-project --python 3.11 scripts/embedding_smoke.py
```

See [chunking](docs/CHUNKING.md), [token measurements](docs/TOKEN_COUNTS.md) and
[embedding setup](docs/EMBEDDING_SETUP.md) for contracts and first-time downloads.
New chunk runs and embedding reports preserve existing artifacts. Model files,
`data/local/`, `outputs/`, `.env` and `.venv` are Git-ignored.

### PostgreSQL and corpus

Copy `.env.example` to `.env` if needed and set a local password. Follow the
[database guide](docs/POSTGRES_SETUP.md) for dependency/migration setup. Python
reads process environment variables; `uv --env-file` loads `.env` explicitly.

```sh
docker compose config --quiet
docker compose up -d --wait postgres
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python -m rag_workflow_lab check-db
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python alembic current
```

`check-db` is read-only. The project DB and repository head are both `0009`,
verified on 2026-12-06.
See [migrations](migrations/README.md) and
[tracing](docs/TRACING_PLAN.md).
The current corpus and original PostgreSQL vectors are already imported. For a new DB, the
following commands **commit** their respective records:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_corpus.py
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/index_corpus.py
```

Import the two Atlas snapshots and 12 chunks (already committed locally):

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/import_corpus.py \
  --sources-manifest data/corpus/synthetic/sources.json \
  --markdown-run data/local/markdown/atlas-docs-v1-ssme1pql \
  --chunks-dir data/local/chunks/atlas-docs-v1-section-blocks-v1
```

Imports use one transaction; repeating identical inputs preserves records.
No migration was needed. For local snapshots, the legacy `downloaded_at`
column stores their `captured_at` acquisition time. Importing does not generate
embeddings. Index only Atlas v1's 12 chunks with exact snapshot selection
(already committed locally):

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/index_corpus.py \
  --snapshot-id LOCAL-INVENTORY-246a17e09e73d871 --snapshot-id LOCAL-POLICY-d7124ea3bb39455d
```

Without selection flags, the indexer selects all stored chunks. `--source-id`
includes every snapshot of that source; use `--snapshot-id` for one versioned
state. The flags are mutually exclusive and repeatable. Missing selections
fail before inference or writes, and the selection is recorded in index settings.
Existing indexes remain available; avoid unnecessary re-indexing.

The importer validates saved source/chunk provenance and preserves exact
embedding inputs. Identical records are accepted; conflicting IDs roll back
the transaction. Use `--chunks-dir PATH` to select another saved chunk run.
The indexer embeds the selected stored chunks with cached Nomic and records exact
inputs/model/runtime fingerprints. Both print JSON results without reading
gold data; the indexer also streams progress. Index identity includes code
hashes; an unnecessary rerun after a source change can create a new index identity.

### Retrieval diagnostic

Reuse the committed index:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --index-id nomic-d4a8ebdbce1253c45ea50734d984a14a6258d9f1e7a332fd56964011eb886447
```

This validates pinned references, loads Nomic once and obtains full ranks in a
read-only transaction. Unique annotated-chunk recall and claim coverage at
5/10/20, separate negative records and provenance go to
`outputs/retrieval/`; progress goes to stderr and the report path to stdout.
Schema-4 reports use `annotated-evidence-v2` and include Precision/MRR/nDCG;
unannotated candidates need manual
review and the measurements do not grade generated answers. Definitions are in
the [evaluation plan](docs/EVALUATION_PLAN.md#implemented-ranking-metrics--2026-11-25).
To check Atlas's four unchanged questions against its separate index:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --dataset data/evaluation/dev/atlas_questions.json \
  --index-id nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf
```

The selected index must match the dataset's complete pinned chunk/input scope.
P19 has no positive evidence, so hit scoring is N/A; retrieving similar Atlas
text does not answer its Boreal question. This check makes no generator call.
See the [Atlas results](data/evaluation/dev/README.md#atlas-retrieval-diagnostic--2026-11-18).

Add `--trace` for a separate autocommit writer and one trace/span per question;
without it no trace records are written. See [checker modes](docs/TRACING_PLAN.md#checker-modes).

For full-text diagnostics without a cached model, use the existing DB `.venv`:

```sh
PYTHONPATH=src uv run --offline --no-project --env-file .env --python .venv/bin/python python scripts/check_retrieval.py \
  --method full-text --index-id nomic-d4a8ebdbce1253c45ea50734d984a14a6258d9f1e7a332fd56964011eb886447
```

Dense remains the default; `--trace` supports dense only. The full-text path
uses the same exact dataset/index scope checks and saves `text_score` instead
of `distance`. See the [commands](docs/COMMANDS.md#full-text-only) for Atlas.

Use `--method hybrid` in the locked Nomic environment for RRF diagnostics:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/check_retrieval.py \
  --method hybrid --index-id nomic-d4a8ebdbce1253c45ea50734d984a14a6258d9f1e7a332fd56964011eb886447
```

This reads the same selected index, records both component ranks and
`rrf_score`, and makes no answer/API call or trace write. See
[hybrid commands](docs/COMMANDS.md#hybrid-rrf-only) for the separate Atlas states.

For application code, load the model once and pass a caller-owned connection:

```python
from rag_workflow_lab.retrieval import retrieve

matches = retrieve(connection, embedder, index_id, question, limit=5)
```

## Check the Luna API client

Set `OPENAI_API_KEY` in your existing Git-ignored `.env`. Generator settings
are in `configs/pilot.toml`; OpenAI SDK `3.51.0` is pinned in the optional
`generation` extra and the script's separate lockfile.

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/llm_smoke.py --call-api
```

Omit `--offline` once on a fresh machine to download locked dependencies.
The script requires `--call-api` and a key, then sends one fixed English
message with a 30-second timeout, zero retries, Standard processing and
`store=False`. Disabling response storage is not a zero-data-retention guarantee.
JSON output contains text, completion status, model/response IDs, usage,
settings, SDK version and elapsed time. Partial/empty replies return exit code
2; provider errors print only their type. This tests connectivity, not RAG
quality, and reads no corpus/dataset or DB. The first live call passed on
2026-11-17; usage and the local report path are in [STATUS](docs/STATUS.md).

## Run Enhanced RAG

With the expanded index, cached Nomic/Qwen4B, applied `0002` and API key:

```sh
PYTHONPATH=src:. uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_enhanced_rag.py \
  --index-id nomic-b2793fdf4ef7869c0589851fb5ee19da961118e251066311e0219f79d534c3d1 \
  --question-id P07 --call-api
```

Without tool/state flags, this is the document-only 0.95 gate → answer path on
expanded development v1.8. Repeat `--question-id` for a small batch; `--all`
selects all 120 questions and can make up to 120 hosted requests. Models load
once and all stages are traced. Progress appears during loading/reranking;
normal abstentions continue, while operational errors stop with a partial
report under `outputs/answers/`. Dataset/index compatibility is checked before
models or clients are loaded. See [options](docs/COMMANDS.md#enhanced-rag).
Use paired `--tool-index-id`/`--replica-state-id` for the implemented
[tool-enabled path](docs/COMMANDS.md#tool-enabled-enhanced-rag), including raw
`--question` input. The tool-enabled path makes up to two hosted requests per
question, one for tool selection and one for the answer. Broader answer
evaluation remains pending.

## Run Simple RAG

With the existing corpus/index, cached Nomic model, applied `0002` and API key:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_simple_rag.py \
  --index-id nomic-d4a8ebdbce1253c45ea50734d984a14a6258d9f1e7a332fd56964011eb886447 --question-id P04 --call-api
```

Replace `--question-id P04` with `--all` to run all questions in dataset order.
The default is the six-question PostgreSQL dataset. For Atlas's four questions:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_simple_rag.py \
  --dataset data/evaluation/dev/atlas_questions.json \
  --index-id nomic-b98238adf1e5b69036fc64a756e3171b7459ad8842e8c3ea280fe9a777ad8ddf --all --call-api
```

The index must match the selected dataset's complete pinned chunk/input scope;
wrong scope fails before model loading, trace writes or paid calls.
Select exactly one question mode; unknown IDs fail before
loading the model or opening DB/API clients. The former `simple_rag_smoke.py`
and its lockfile were renamed to `run_simple_rag.py` and its matching lockfile.

This **makes one paid request per question and writes traces**. `--offline` only prevents
dependency downloads; it does not block the API. On a fresh machine, omit it
once to install locked dependencies. The model is loaded once and DB/API
clients are reused. For each question, the runner retrieves five whole chunks
and labels them S1–S5. Only the raw question and
retrieved evidence enter Luna's input; gold stays outside generation.
`answer_v1.md` requests cited answers or insufficient-evidence responses.

Each question gets a `simple` trace with retrieval and LLM spans; completed,
nonempty answers also get an `answer_citations` validation span. Traces share
the batch `run_id`. The LLM span stores the exact
instructions/input, label-to-source map, response and reported usage. Unknown
cost remains NULL. Partial/empty answers and unknown source labels fail explicitly;
raw answers/usage stay preserved. The client uses the
same timeout/retry/settings policy as the connectivity smoke.
The schema-version-2 JSON report under `outputs/answers/` contains a `questions`
list with each answer, sources, usage, duration and trace ID. Reports do not
overwrite older runs; exact prompts are in PostgreSQL. `citation_validation`
records the checked/unknown labels or is null when skipped. An incomplete answer
or failed citation check is saved and makes the exit code 2. Provider/DB exceptions stop the
batch without retries; existing autocommitted traces remain inspectable, but
that interrupted batch has no final JSON report. No automatic grading is added.

The first P04 call passed a post-run editorial check on
2026-11-17. This single development check does not establish overall quality
or isolate prior knowledge. A later six-question batch completed with four
answers meeting recorded requirements and two partial answers (P03/P05),
based on post-run editorial review. See [development results](data/evaluation/dev/README.md#first-simple-answer-batch).
See [tracing](docs/TRACING_PLAN.md).

## Run the LLM-only control

Use the same questions and Luna settings, with an own-knowledge prompt and
no retrieved evidence. This **makes paid calls and writes traces**:

```sh
PYTHONPATH=src uv run --offline --locked --no-project --env-file .env --python 3.11 scripts/run_llm_only.py --all --call-api
```

Replace `--all` with `--question-id P01` to select one question. No index or
embedding model is needed; PostgreSQL is used only for logging. Each question
gets one `llm_only` trace and one LLM span, with no sources/tools/history.
The raw question is unchanged. `llm_only_v1` permits the model's prior knowledge
and labels the task PostgreSQL 18; no question-specific facts are added.
Simple's prompt is preserved. Reports go to `outputs/answers/llm-only-*.json`.
The first live control batch completed and was independently verified;
see the [paired comparison](docs/LLM_ONLY_COMPARISON.md).
See the [options and comparison notes](docs/COMMANDS.md#llm-only-control).

For the unchanged Atlas questions, add
`--dataset data/evaluation/dev/atlas_questions.json`. Only raw question text
enters generation; corpus files and evaluation gold are not used as context.
Both runners record the selected dataset path/hash. The first four-question
Atlas comparison completed; see the [results](docs/LLM_ONLY_COMPARISON.md#atlas-source-specific-comparison--2026-11-18).

## Verification

Default tests need no API, DB, model or local corpus:

```sh
PYTHONPATH=src python3.11 -m unittest discover -s tests/unit -v
```

Check pinned question evidence separately; this needs saved artifacts but no model:

```sh
python3.11 scripts/check_document_questions.py
python3.11 scripts/check_document_questions.py --dataset data/evaluation/dev/atlas_questions.json
```

The default remains the unchanged P01–P06 PostgreSQL baseline. The separate
Atlas subset contains P07–P09 and P19; its last case has no positive answer
evidence. The diagnostic and both answer runners support `--dataset`; omission
retains the PostgreSQL baseline. These reference checks make no model/DB calls.

DB tests are opt-in and use temporary tables/synthetic vectors. They require
the local DB and applied `0002`, and leave public records unchanged:

```sh
PYTHONPATH=src RAG_LAB_TEST_DB=1 uv run --offline --no-project --env-file .env --python .venv/bin/python python -m unittest discover -s tests/integration -v
```

Current test counts and verification limits are in [STATUS](docs/STATUS.md).
Paid calls and downloads remain explicit. Record sources, versions, failures,
latency and cost before claiming improvements; keep secrets and private traces
outside Git. The one-question Simple path is implemented; broader answer and
abstention behavior still need real development checks.
