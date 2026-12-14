# RAG Workflow Lab

RAG Workflow Lab answers PostgreSQL questions using official documentation and
records from Atlas, a synthetic database sandbox. It can explain how PostgreSQL
works or use recorded data to answer operational questions, such as whether a
backup finished before its documented deadline.

The project compares three retrieval-augmented generation (RAG) workflows to
measure how different search and tool strategies affect answer quality,
response time, and API cost.

## How it works

```mermaid
flowchart LR
    question["User Question"] --> router["Router"]
    router --> simple["Simple RAG"]
    router --> enhanced["Enhanced RAG"]
    router --> agentic["Agentic RAG"]
    simple --> dense["Dense Search"] --> answer["Answer"]
    enhanced --> hybrid["Hybrid Search"] --> rerank["Reranking"] --> answer
    agentic --> tools["Tool Loop"] --> answer
```

The router reads the question and selects one workflow before retrieval starts.
Each workflow can also run on its own for comparison.

### Simple RAG

1. Embed the question and find the five most similar document chunks with pgvector.
2. Send the question and retrieved chunks to the model for a single answer.

### Enhanced RAG

1. Run semantic and full-text searches and merge their rankings.
2. Rerank the candidates locally and keep up to five chunks.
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
latency, token usage, and estimated API cost. Router runs include the cost and
latency of the routing decision. [Router evaluation](docs/ROUTER_EVALUATION.md)

## Run locally

Start with the [database setup](docs/POSTGRES_SETUP.md) and
[model and indexing commands](docs/COMMANDS.md#corpus-preparation-and-embedding-tools).
The [command reference](docs/COMMANDS.md) includes examples for running each
workflow and reproducing an evaluation batch.
