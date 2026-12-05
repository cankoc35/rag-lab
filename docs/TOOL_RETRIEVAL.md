# Tool retrieval

**Updated:** 2026-12-04. [Tool-enabled Enhanced](ENHANCED_TOOLS.md) uses bounded
selection and validated execution. Catalog v1.4.0 supports replica lag,
schema inspection, index listing, recorded plans and backup runs after fixed
document search.

## Implemented path

Use [`retrieve_tools()`](../src/rag_workflow_lab/tool_retrieval.py) with a caller-owned
connection, loaded Nomic embedder, tool collection ID and raw question:

```python
from rag_workflow_lab.tool_retrieval import retrieve_tools

candidates = retrieve_tools(connection, embedder, tool_index_id, question)
```

1. Read uniform collection provenance and check the query/document embedding profile.
2. Embed the raw question once with the existing Nomic `search_query: ` prefix.
3. Read up to ten cards per component from `tool_embeddings`: cosine distance and
   English full-text OR matching over `card_text`, ranked with `ts_rank_cd`.
4. Apply equal-weight RRF (`k=60`), deduplicating by `tool_name`.
5. Return at most three cards with their versions/statuses, canonical input schemas,
   output fields, card text, component ranks/scores and RRF score.

The default filters `status='enabled'` **before ranking/limiting** in both SQL
queries. Catalog v1.4.0 has six enabled cards including fixed document search.
`include_planned=True` explicitly permits description-only diagnostics over all
ten cards. It does not make planned tools callable. `rank_tools()` retains full
component rankings for the diagnostic; `retrieve_tools()` is the capped API.
Queries are parameterized raw SQL in [store.py](../src/rag_workflow_lab/store.py).
The shared RRF helper defaults to document `chunk_id`; tool search supplies
`id_field="tool_name"`. Document retrieval behavior is preserved.

`exclude_tools` defaults to an empty tuple, preserving the original diagnostic.
Tool-enabled Enhanced excludes the completed `search_documents` call and any
capability whose state was omitted. Both SQL queries filter these names before
ranking and limiting. The standalone discovery diagnostic preserves its own scope.

No tool, Qwen reranker, Luna selector or answer model runs in this path. Out-of-scope
questions can still produce candidates; the integrated selector supports zero calls.
Missing-argument cases test discovery only, not executable argument correctness.

## First 32-question diagnostic

[Checker](../scripts/check_tool_retrieval.py), [commands](COMMANDS.md#check-tool-retrieval),
[references](../data/evaluation/dev/tool_retrieval_questions_v1.json) v1.1.0.
All ten cards were searched explicitly, including eight planned descriptions.
The exact stored metadata/float32 vectors were checked against the pinned artifact
before loading Nomic once. The DB transaction was repeatable-read/read-only;
model socket connections were blocked. Gold fields were used only after retrieval.

Thirty questions have required tools. Two out-of-scope questions have none and are
excluded from recall/full-set averages. Optional tools are unpenalized.
Recall@3 averages the fraction of required tools found per question. Full-set
coverage counts questions whose entire required tool set appears in the top three.

| Method | Required-tool Recall@3 | Full required set in top three |
| --- | ---: | ---: |
| Dense | 95.00% | 27/30 (90.00%) |
| Full-text | 90.56% | 26/30 (86.67%) |
| RRF | 96.67% | 28/30 (93.33%) |

RRF misses **T16/T17**: both require `search_documents`, which ranks fourth. T16's
schema tool ranks second; T17's index tool ranks first. All seven multi-tool cases
have complete top-three coverage. No question, card, cap or threshold was changed
after observing results. At this checkpoint document-search overlap was open.
The owner resolved it on 2 December: completed document search is workflow state,
excluded from additional-tool slots. These scores retain the original catalog
references and must not be relabeled as integrated-workflow performance.

These are small development discovery results, not held-out quality, successful
tool selection/execution or answer accuracy. The all-tools-present selector
comparison remains pending. The two no-tool questions still return candidates.
Runtime enabled-only filtering passed four saved-query-vector replays separately.

Model load/integrity check: 34.13 s. All 32 query/retrieval checks: 1.36 s total,
42.46 ms/question with the model loaded, covering all three methods together.
This is one local run, not a latency distribution or overall RAG response time.

Raw report: `outputs/tool_retrieval/tools-20261201T195352180824Z.json`.
Audit: `outputs/validation/tool-retrieval-20261201/verification.json`.
The audit independently verifies cosine distances, RRF ranks/scores and metrics;
all ten public-table fingerprints and eight protected input files are unchanged.
**372 offline tests, seventeen tool DB tests and Ruff `F` passed.** DB tests use
temporary tables and synthetic vectors. No new migration or dependency resolution.

## Next boundary

Bounded selection, argument validation, execution and mixed-evidence checks are
implemented and model-stub/real-SQL tested. The [prepared command](COMMANDS.md#tool-enabled-enhanced-rag)
now passes one real Luna check and independent trace read-back; see the
[result and next proposed check](ENHANCED_TOOLS.md#first-live-check--2026-12-02).
Preserve the original discovery report. Concurrency, dependent-call planning and
the remaining eight capabilities are not implemented.
