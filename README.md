# RAG Workflow Lab

RAG Workflow Lab answers PostgreSQL questions using official documentation and
records from Atlas, a synthetic database sandbox. It can explain how PostgreSQL
works or use recorded data to answer operational questions, such as whether a
backup finished before its documented deadline.

The project compares three retrieval-augmented generation (RAG) workflows to
measure how different search and tool strategies affect answer quality,
response time, and API cost.

## How it works

![The router selects dense search, hybrid search with reranking and optional tools, or a loop that uses tool results to choose the next action. Each path leads to a final answer.](docs/assets/rag-pipeline.svg)

### Workflow router

The router uses one model call to read the question and choose Simple,
Enhanced, or Agentic RAG before retrieval starts. It looks for the least
expensive workflow that can gather the evidence needed to answer.
The goal is to reduce total model calls and API cost while preserving answer
accuracy.

Simple and Enhanced check source quotes for each requested fact during answer
generation. If evidence is insufficient, the router can run one fallback
workflow without another routing request.

### Simple RAG

1. Embed the question and find the five most similar document chunks with pgvector.
2. Send the question and retrieved chunks to the model for a single answer.

### Enhanced RAG

1. Run semantic and full-text searches and merge their rankings.
2. Rerank the candidates locally. Use up to five chunks if the top score meets
   the document threshold.
3. When sandbox tools are enabled, shortlist relevant tools and let the model
   select calls in one pass. Generate an answer from the accepted document
   chunks and any successful tool results.

### Agentic RAG

1. Give the model access to document search and read-only sandbox tools.
2. Return each tool result to the model so it can decide what to do next. For
   example, it can identify a table from a recorded query plan and then look
   up that table's statistics.
3. Answer from the evidence collected within a fixed request budget.

## Technology

- **Python** orchestrates retrieval, tool calls, and evaluation.
- **PostgreSQL and pgvector**, run locally with Docker Compose, store documents,
  sandbox records, traces, and embeddings. PostgreSQL provides keyword search
  and pgvector supports similarity search.
- **`nomic-ai/nomic-embed-text-v1.5`** creates embeddings locally.
  **`Qwen/Qwen3-Reranker-4B`** reranks document chunks locally.
- **OpenAI `gpt-6-luna`** generates answers and makes routing and tool decisions.

## Evaluation

The evaluation runs the same questions through each fixed workflow and the
router. It records answer correctness, when a workflow declines to answer,
latency, model calls, token usage, and estimated API cost. Routed runs include
the routing decision in their call count, cost, and latency.
[Router evaluation](docs/ROUTER_EVALUATION.md)

## Run locally

Start with the [database setup](docs/POSTGRES_SETUP.md) and
[model and indexing commands](docs/COMMANDS.md#corpus-preparation-and-embedding-tools).
The [command reference](docs/COMMANDS.md) includes examples for running each
workflow and reproducing an evaluation batch.
