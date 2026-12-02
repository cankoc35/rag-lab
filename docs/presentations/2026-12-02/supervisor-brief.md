# Source choices and preparation

**RAG Workflow Lab | Supervisor briefing | 2 December 2026**

## 1. Purpose and working research question

Build an evidence-backed PostgreSQL assistant, then compare Simple, Enhanced and Agentic RAG. The working question is: **when do dynamic tool decisions justify extra cost and latency, and can a router choose a suitable workflow?** Agentic control, the router and the final thesis protocol remain planned.

## 2. Why PostgreSQL documents and synthetic Atlas?

**PostgreSQL 18:** eight selected official sources cover EXPLAIN, multicolumn indexes, partial indexes, index types, replication statistics, transaction isolation, routine vacuuming and constraints. They provide authoritative technical text, SQL, tables and questions requiring several facts. The corpus is a selected scope, rather than the entire documentation site.

**Prior-knowledge control:** an LLM may already know PostgreSQL. Early LLM-only comparisons showed useful answers without retrieval, so public-document questions alone cannot establish retrieval's contribution.

**Atlas:** an authored, fictional deployment with six documents: inventory, operations, query/index catalog, backup, maintenance and access policies. Its stated 120-table, 10 GB inventory describes the scenario; frozen tool fixtures instantiate selected observations. Source-specific names and policies let us test supplied evidence. The scenario and observations are explicitly synthetic; prior-knowledge effects remain a limitation.

**Two evidence types:** documents define policy; separate frozen SQL records supply observations. For example, a documented 5-second lag limit and a recorded 12-second observation answer different questions. Missing observations remain missing.

## 3. Snapshot, parse, then chunk

- Preserve HTML/Markdown snapshots, source IDs and hashes so a run can be tied to an exact source version. Parsing extracts headings, paragraphs, SQL/code and tables.
- Use a custom **section/block-based chunker**, with the embedding model's tokenizer for counting. A separate LLM does not decide the chunk boundaries.
- Keep consecutive content within its heading path. Preserve whole SQL/code blocks and tables; pair an adjacent explanation with its code/table when it fits.
- Target **512 tokens**, with a **1024-token ceiling for the complete embedding input**, including prefix, headings and special tokens. Use no automatic overlap. Oversized blocks stop with a reported error; they are not silently cut.
- Keep source anchors, block positions and stable chunk IDs for citation and reference checks. These rules are a measured fit for this corpus, not an established optimum.

## 4. Embeddings, storage and reproducibility

The active expanded scope contains **14 sources and 151 chunks: 113 PostgreSQL + 38 Atlas**. Earlier controls remain separate; 175 chunks across the DB includes those controls. Nomic Embed Text v1.5 runs locally on CPU, producing normalized **768-dimensional** vectors with separate document/query prefixes. The system's corpus, questions and prompts are English.

PostgreSQL + pgvector stores chunk text, metadata and vectors; **Nomic creates the embeddings, pgvector stores/searches them**. Python uses parameterized Psycopg SQL and raw-SQL Alembic migrations, without an application ORM. Dataset/source versions, model settings, prompts, code hashes and tool state are recorded.

<!-- pagebreak -->

# From a question to an answer

**Use runtime-pipeline.pdf alongside this page. Labels E1-E9 identify the Enhanced steps.**

## 5. Simple RAG: the working baseline

Embed the question with Nomic, retrieve five chunks by pgvector cosine distance, label the sources, then make one Luna answer call. The baseline has no hybrid search, reranker or sandbox tool. Completed answers receive a citation-label check. Today the CLI explicitly selects the workflow; an automatic router is not implemented.

## 6. Enhanced RAG: bounded control with model-selected tools

1. **E1-E2: hybrid retrieval.** Dense top-20 and English full-text top-20 are combined by equal-weight Reciprocal Rank Fusion: sum of 1/(60 + rank). Deduplicate and keep the fused top-20. This combines ranks, not raw cosine and text scores.
2. **E3: reranking.** Local Qwen3-Reranker-4B on Apple MPS/float16 scores each question + heading + chunk and keeps the first five. It reorders candidates; it does not create or retrieve new evidence.
3. **E4: document gate.** If the maximum selected Qwen score is at least 0.95, retain all five chunks; otherwise accept zero documents. The cutoff applies only to documents and never stops additional tools. Qwen scores are relevance scores, not calibrated answer-confidence probabilities.
4. **E5-E6: discover and choose tools.** A separate tool-card index uses Nomic + full-text + RRF, offering up to three enabled candidates. Exclude the already-completed document search. One Luna native function-selection pass chooses zero to three distinct calls with grounded arguments.
5. **E7-E8: execute and assemble evidence.** Python validates all proposed calls before execution, then runs application-bound, read-only functions once per tool in selection order. Give accepted documents and actual tool results stable S-labels with provenance. There is no observation-driven replanning or concurrent executor yet.
6. **E9: joint sufficiency.** Luna assesses documents and tool results together. Python verifies its quoted source spans. Only a valid sufficient assessment permits answer generation; partial/insufficient evidence produces a fixed abstention without a final-answer API call.

## 7. Tool scope, generation and validation

There are **ten tool cards, two enabled capabilities and eight planned**. search_documents already runs once; the currently available additional tool is get_replica_lag. Python binds the selected synthetic state. The tool returns the recorded value, timestamp and available/unavailable/not_found status; Luna does not generate arbitrary SQL or choose the DB state.

Luna (gpt-6-luna, reasoning none, max 1000 output tokens) generates a concise source-cited answer using versioned prompts. Simple and tool-enabled Enhanced use different prompt versions. Completion/nonempty checks and citation-label membership are implemented; **semantic claim verification, citation completeness and repair policy remain open**. Quote attribution also does not prove entailment.

## 8. Tracing and the planned Agentic path

One question is a trace; operations are spans. PostgreSQL records prompts, source IDs/ranks/scores, tool candidates/arguments/results, model responses, usage, elapsed time and errors. This lets us inspect the actual path rather than infer tool use from an answer. Current tracing is verified; router/Agentic instrumentation is future work.

Agentic RAG is planned to choose actions after observing tool results, with iteration/time budgets still open. LangGraph is selected but not installed. It should share underlying tools and frozen data with Enhanced. The router's method (rules, classifier or LLM) is undecided. Next: define the schema-inspection tool contract/fixture, extend supported capabilities, then build Agentic and the router.

<!-- pagebreak -->

# Evaluation, evidence and next work

## 9. Development sets and six retrieval metrics

Document development set: **100 answerable (50 PostgreSQL, 30 Atlas, 20 combined) + 20 unanswerable**. Gold identifies supporting chunks and required claims. **k = 5, 10, 20 means the first k chunks.** Positive averages exclude the twenty negatives. Reference v1.8 refines annotations with unchanged questions/source scope.

| Metric | What it asks |
| --- | --- |
| Annotated-chunk Recall@k | How many distinct reference chunks were retrieved? |
| Required-claim coverage@k | How many required facts have annotated support, respecting any/all evidence rules? |
| All-requirements-supported rate@k | For how many answerable questions is every required fact supported? |
| Precision@k | How many of the k positions contain distinct reference chunks? |
| MRR@k | How early does the first reference chunk appear, averaged across questions? |
| nDCG@k | How good is the reference-hit ordering relative to an ideal ranking? |

**Example:** references A/B/C; top five X/A/Y/B/Z. Recall = 2/3, Precision = 2/5, reciprocal rank = 1/2. Facts needing A and C have 1/2 coverage and no full support. **Retrieval metrics are not answer accuracy; unannotated passages remain unjudged.**

## 10. What the measured results show

| Method, same v1.8 references | Full required support @5 | Full required support @10 |
| --- | --- | --- |
| Dense | 83/100 | 87/100 |
| Full-text | 65/100 | 85/100 |
| RRF | 82/100 | 93/100 |
| RRF + Qwen4B | 92/100 | 100/100 |

Qwen improves RRF's full support **82 -> 92**, at **43.69 s/question** mean reranking time over 120 questions, excluding retrieval/generation/load. A four-question 0.6B probe was faster but lost difficult-case support. 4B latency is accepted for the demo; time/tokens are tracked separately.

Tool discovery: **32 dev questions**; RRF finds the full required set in top three for **28/30** tool-required cases. Two no-tool cases are ungraded. Planned descriptions were included; this measures discovery, not execution/answer accuracy.

## 11. Controls, live checks and remaining work

LLM-only uses a separate own-knowledge prompt. Atlas checks test source-specific facts; one same-question pair followed a policy change **5 -> 8 seconds**. These small checks do not isolate a pure causal retrieval effect.

Four real Enhanced checks passed trace read-back: mixed evidence/tool-only both returned **12 seconds**; NULL/no-row gave partial/insufficient evidence and abstained without generation or an invented value. These are execution checks, not general accuracy.

**Next:** extend tool capabilities, build Agentic/router, and define semantic answer evaluation plus a held-out protocol. Compare quality, latency and cost fairly. Dependent/concurrent calls remain open. No Agentic advantage or novelty is claimed.
