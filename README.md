# RAG Workflow Lab

RAG Workflow Lab answers PostgreSQL questions using official documentation and
records from Atlas, a synthetic database sandbox. It can explain how PostgreSQL
works or use recorded data to answer operational questions, such as whether a
backup finished before its documented deadline.

The project compares three retrieval-augmented generation (RAG) workflows
and an adaptive router.

**Research question**

> What is the impact of adding an adaptive workflow router to a RAG system
> on answer accuracy, latency, and API cost?

## How it works

[![Evidence-aware Router: hybrid retrieval, reranking, Simple or Agentic dispatch, evidence-preserving fallback, and standalone Enhanced RAG.](docs/assets/rag-pipeline.svg)](docs/assets/rag-pipeline.svg)

### Workflow router

The latest evaluated Router (V11 Joint) starts with hybrid retrieval. It
merges dense and full-text search results with reciprocal rank fusion (RRF),
reranks ten candidates with `Qwen/Qwen3-Reranker-0.6B`, and keeps the five
highest-ranked complete chunks.

One `gpt-6-luna` request assesses the required facts, supporting sources,
and evidence gaps. It selects one of two workflows:

- **Simple** when the retrieved documents support the complete answer.
  The routing request also generates the cited answer.
- **Agentic** when a fact requires additional retrieval or a sandbox tool.
  Agentic receives the initial chunks and the Router's evidence assessment.

Python checks answer completion, JSON, and citation labels. If the Simple
answer reports insufficient evidence or remains technically invalid after
one repair, Agentic receives the available evidence for a single fallback.
The goal is to preserve answer accuracy while reducing model requests,
response time, and API cost. Simple, Enhanced, and Agentic can also run
independently as comparison workflows.

### Simple RAG

1. Embed the question and find the five most similar document chunks with pgvector.
2. Send the question and retrieved chunks to the model for a single answer.

### Enhanced RAG

1. Run semantic and full-text searches. Merge their rankings with reciprocal
   rank fusion (RRF).
2. Rerank the candidates locally. Use up to five chunks if the top score meets
   the 0.95 document threshold.
3. Shortlist up to three sandbox tools and let the model select up to three
   calls in one pass, including the same tool with different arguments.
   Generate an answer from accepted chunks and available tool results.

### Agentic RAG

1. Give the model access to document search and read-only sandbox tools.
2. Return each tool result to the model so it can decide what to do next. For
   example, it can identify a table from a recorded query plan and then look
   up that table's statistics.
3. Answer from the collected evidence within a budget of five model requests.

## Browser demo

Replay a benchmark question through Router, Simple, Enhanced, or Agentic.
Inspect each routing decision, retrieved chunk, tool call, and cited source.
Recorded mode uses saved traces and makes no API requests.
[Run the demo locally](ui/README.md).

[![Recorded browser demo for question N015. The Router selects Agentic, and the step details show the table statistics tool's input and output.](docs/assets/rag-demo.png)](docs/assets/rag-demo.png)

## Database and tracing

[![PostgreSQL ER diagram showing document retrieval, tracing, frozen sandbox state, tool embeddings, and migration metadata.](docs/assets/database-erd.svg)](docs/assets/database-erd.svg)

The ER diagram shows the persisted tables and selected columns. Lines mark
foreign keys. For example, `chunk_embeddings` links chunks to embedding
indexes, and a trace can own many spans. A child span's parent belongs to the
same trace. The frozen Atlas state tables supply evidence to read-only tools.

Tracing stores one **trace** per question attempt with the selected workflow,
final answer, and status. Each **span** records a step such as routing,
retrieval, reranking, model generation, or a tool call. Spans capture timing,
inputs, outputs, and model token usage when available. A routed attempt keeps
its initial workflow and any fallback under the same trace.

## Technology

- **Python** orchestrates retrieval, tool calls, and evaluation.
- **PostgreSQL and pgvector**, run locally with Docker Compose, store documents,
  sandbox records, traces, and embeddings. PostgreSQL provides keyword search
  and pgvector supports similarity search.
- **`nomic-ai/nomic-embed-text-v1.5`** creates embeddings locally.
  **`Qwen/Qwen3-Reranker-0.6B`** reranks document chunks in Router and Enhanced, and
  **`Qwen/Qwen3-Reranker-4B`** handles Agentic document search.
- **OpenAI `gpt-6-luna`** generates answers and makes routing and tool decisions.

## Evaluation

The [200-question benchmark](data/evaluation/workflow_comparison_200_v1.json)
covers PostgreSQL documentation, Atlas reference documents, and recorded
sandbox facts. Some questions need a single lookup. Others combine multiple
sources or use the output of one tool to call another. For questions with
insufficient evidence, the expected response explains what the available
sources cannot establish. Each case has a reference answer and scoring
requirements. Workflows receive the question text.

| Evidence required | Example from the benchmark |
| --- | --- |
| One document | What is the main difference between EXPLAIN and EXPLAIN ANALYZE? |
| Multiple documents | Which lag rule applies to the replica listed in the Atlas inventory? |
| One sandbox record | For the selected frozen observation of atlas-replica-01, what are its observation ID and timestamp in UTC? |
| Document and sandbox record | Use the selected frozen replay observation for atlas-replica-01. By how many seconds does it exceed the Atlas limit, and what follow-up does the policy require? |
| Dependent tool calls | Find the index used by the recorded Q-ATLAS-CUSTOMER-LOOKUP plan. Is that same index marked valid and is it marked unique in the scanned table's frozen index inventory? |
| Insufficient evidence | What is the approved replica lag limit for the Boreal environment? |

The evaluation runs the same questions through each fixed workflow and the
router. It measures answer correctness, abstention, latency, model requests,
token usage, and estimated API cost. Routed totals include the routing
request and any fallback.
[Router evaluation](docs/ROUTER_EVALUATION.md)

## Run locally

Start with the [database setup](docs/POSTGRES_SETUP.md) and
[model and indexing commands](docs/COMMANDS.md#corpus-preparation-and-embedding-tools).
The [command reference](docs/COMMANDS.md) includes examples for running each
workflow and reproducing an evaluation batch.
