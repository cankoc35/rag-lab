# Supervisor speaking notes

2 December 2026 | 16 minutes speaking + 4 minutes questions | All materials in English

Use supervisor-brief.pdf as the short reference and runtime-pipeline.pdf for the workflow walkthrough. The script includes pauses for pointing to boxes; rehearse once and trim optional examples if needed. The Q&A section is not part of the timed talk.

| Time | Topic | Material |
| --- | --- | --- |
| 00:00-01:00 | Purpose and research question | Brief page 1 |
| 01:00-03:00 | PostgreSQL corpus and Atlas | Brief page 1 |
| 03:00-05:00 | Snapshots, parsing, chunking | Brief page 1 |
| 05:00-06:00 | Embeddings and storage | Brief page 1 |
| 06:00-10:00 | Runtime pipeline and tracing | Pipeline; brief page 2 |
| 10:00-13:00 | Datasets and six metrics | Brief page 3 |
| 13:00-15:00 | Results and controls | Brief page 3 |
| 15:00-16:00 | Current boundary and next work | Brief page 3 |
| 16:00-20:00 | Supervisor questions | Optional answers below |

## 00:00-01:00 - Purpose

I am building a PostgreSQL assistant as the foundation for an Agentic RAG study. The working research question is when dynamic tool decisions justify their additional cost and latency. Later, I want to investigate whether a router can select a suitable workflow while keeping acceptable answer quality.

The intended comparison is Simple RAG, Enhanced RAG, Agentic RAG, and a routed policy. Today, Simple and the current Enhanced path work. Agentic control and the automatic router are still planned. The final research question and thesis evaluation protocol remain open.

I will first explain the data choices, then the working pipeline, and finally the evidence collected so far. I separate implementation checks from measured retrieval quality throughout.

## 01:00-03:00 - Why this corpus, and what is Atlas?

I selected eight official PostgreSQL 18 sources instead of downloading the whole website. They cover query plans, several index topics, replication statistics, transactions, vacuuming and constraints. These sources contain both explanatory text and structured material such as SQL and tables. They also support questions that require combining several facts.

However, PostgreSQL is well known. A model can answer some questions from prior knowledge. The early LLM-only comparison confirmed that this is a practical issue: useful answers were possible without my retrieval context. That prevents me from treating a correct PostgreSQL answer as proof that retrieval helped.

I therefore added Atlas, an authored fictional deployment. Six documents describe its inventory, operations, query/index catalog, backup, maintenance and access policies. For example, the inventory describes a 120-table, 10 GB scenario. That description is not a claim that I provisioned a real database with all those tables. Selected tool observations are stored separately as frozen test records.

Documents define policies; tools return recorded observations. The Atlas policy can specify a 5-second lag limit, while a selected observation reports 12 seconds. Knowing the rule and knowing the observation are different information needs. Every Atlas source and observation is labeled synthetic.

The active expanded corpus has fourteen sources and 151 chunks. Earlier Atlas versions remain available as separate controls. I do not claim that Atlas is proven absent from every possible model's pretraining.

## 03:00-05:00 - From documents to chunks

Before embedding, I preserve an exact HTML or Markdown snapshot. Source IDs and hashes identify the version used in a run. A parser extracts headings, paragraphs, SQL/code blocks and tables. These identifiers later connect an answer or evaluation reference back to its source.

I use a custom section-and-block chunker, with the embedding model's tokenizer for measuring size. A chunking LLM is not involved. Content stays within its heading path, because mixing unrelated subsections can make the evidence ambiguous.

The target is 512 tokens, with a hard application ceiling of 1024 tokens. That limit includes the heading, embedding prefix and special tokens, not just the visible paragraph. A larger intact SQL block can occupy its own chunk up to the ceiling.

SQL/code blocks and tables stay whole. An adjacent explanation is kept with its code or table when it fits. Oversized blocks raise a visible error instead of being silently truncated. I use no automatic overlap in this version, so the same content block is not duplicated across chunks.

The PostgreSQL material produces 113 active chunks and Atlas produces 38. The strategy fits the current corpus, but I have not demonstrated that it is the universally best chunking method.

## 05:00-06:00 - Embeddings and storage

Nomic Embed Text v1.5 creates the embeddings locally on CPU. I use normalized 768-dimensional vectors, with the model's document and query prefixes. All questions and sources are English.

PostgreSQL with pgvector stores and searches those vectors. Nomic is the embedding model; pgvector is the storage and similarity-search component. Chunk text and source metadata are stored alongside their identities, and tool cards have a separate table and collection.

Python uses parameterized raw SQL through Psycopg. Alembic manages raw-SQL migrations; there is no application ORM. Runs record model settings, prompt versions, source/data versions and code hashes so results remain inspectable.

## 06:00-10:00 - Walk through the runtime pipeline

Point to The user's question and Choose the workflow. A user supplies an English question. Today the CLI explicitly selects the workflow. The future automatic router is dashed because it is not built; rules, a classifier or an LLM are still possible methods. Blue identifies Simple, teal identifies Enhanced and purple identifies the planned Agentic path.

Point to the Simple lane. The baseline embeds the question, retrieves five chunks by cosine distance and makes one Luna answer call. Completed answers receive a citation-label check. Simple does not use hybrid search, reranking or sandbox tools.

Move through E1 to E4. Enhanced first retrieves twenty dense candidates and twenty English full-text candidates. RRF combines their ranks with equal weights and keeps twenty distinct candidates. It is a rank combination, not an average of raw cosine and text scores. Qwen3-Reranker-4B then scores each question and passage and retains five chunks.

The document gate checks the maximum score among those five against 0.95. A pass keeps all five; a rejection accepts zero documents. The score is not a calibrated probability that the final answer is correct. Crucially, document rejection does not stop the tool path.

Point to E5 and E6. A separate hybrid search retrieves up to three enabled tool cards. The document-search tool is excluded because it has already run once. Luna gets those candidate contracts and selects zero or more calls in one native function-selection pass. There are ten cards, but only two capabilities are enabled. After document search, the currently executable additional tool is get_replica_lag.

Point to E7 and E8. Python validates the complete call batch before running anything. Tool names and arguments must match the retrieved registered contracts. The selected DB state is bound by Python, and the tool executes read-only SQL. Current execution is sequential, once per selected tool. Accepted documents and actual results become labeled evidence sources.

Point to E9. Luna checks whether that combined evidence covers the question. Python verifies literal quoted source spans. Sufficient evidence permits an answer; partial or insufficient evidence produces a fixed abstention without a final-answer API call. Tool-only evidence is supported.

Point to Write a source-cited answer and Check the generated response. Luna generates with the appropriate versioned prompt. Python checks completion and citation-label membership. This verifies that cited labels exist; full semantic claim verification remains planned.

Point to the Agentic lane and tracing strip. Agentic will be able to observe results and decide its next action within limits. Enhanced currently makes one bounded selection without observation-driven replanning. One trace records a question, and spans record its operations, prompts, tool results, usage and timing. Router and Agentic instrumentation are still future work.

## 10:00-13:00 - What the evaluation measures

The document development set has 120 questions: 100 answerable and twenty unanswerable. The positive set contains fifty PostgreSQL, thirty Atlas and twenty combined questions. Gold data identifies supporting chunks and the facts required for an answer, and stays outside model inputs.

I evaluate retrieval at five, ten and twenty. Those numbers mean the first k retrieved chunks. They do not mean the number of questions. The six metrics are implemented in Python from the saved references and rankings, without asking an LLM to calculate them.

Use the six-row table and small example on page 3. Recall measures how much reference evidence was found. Precision measures the share of the k result positions that contain reference chunks. MRR tells us how early the first reference appears. nDCG considers the ordering of all reference hits relative to an ideal ranking.

MRR stands for Mean Reciprocal Rank; nDCG stands for normalized Discounted Cumulative Gain. The other two metrics address multi-fact support. Required-claim coverage measures how many required facts have annotated support, using any/all rules. Full support counts the questions where every required fact is supported. A good first hit alone does not guarantee a complete answer.

For example, with reference chunks A, B and C, a top five of X, A, Y, B, Z has recall two-thirds and precision two-fifths. Its first hit is at position two, so reciprocal rank is one-half. If the two required facts need A and C, only one of the two facts is covered and full support is false. Moving hits earlier improves the ranking-sensitive metrics.

Positive averages cover the 100 answerable questions. Negatives are kept separate because there is no positive reference set to retrieve. An unannotated passage may still be useful, so these are reference-based measurements. Reference version 1.8 improves annotations without changing the raw questions; the same saved rankings were rescored consistently.

Elapsed time and token usage are additional operational measurements. They are not included in the count of six retrieval quality metrics. Final answer-quality evaluation and a separate held-out set remain future work.

## 13:00-15:00 - What we learned

Point to the results table. Under the same current references, full required support at five is 83 out of 100 for dense retrieval, 65 for full-text and 82 for RRF. Hybrid search is not automatically best at every cutoff. At ten, RRF reaches 93 out of 100.

Reranking RRF's saved twenty candidates with Qwen4B increases full support at five from 82 to 92 out of 100. At ten it reaches 100. This is available annotated evidence, not LLM answer accuracy. Reranking reorders the same candidate set.

The tradeoff is speed: the 120-question 4B run averages 43.69 seconds of reranking per question, excluding retrieval and answer generation. A smaller 0.6B model was faster in a four-question probe but lost important support for one difficult case. I kept 4B for the school project and a short demo, while continuing to report timing.

For tool discovery, RRF found the complete required set in the first three cards for 28 of thirty tool-required cases. That diagnostic searched all ten descriptions, including planned tools; two no-tool questions are separate. It does not measure end-to-end selection or execution.

Finally, four real Enhanced checks passed trace read-back. Both mixed-evidence and tool-only runs returned the recorded twelve seconds. A NULL measurement produced partial evidence, and a missing record produced insufficient evidence. Both abstained without fabricating a number. A separate source-change pair also followed a policy change from five to eight seconds. These are targeted development checks, not a general accuracy estimate.

## 15:00-16:00 - Current boundary and next work

The current result is a working baseline and an Enhanced workflow with retrieval, reranking, one additional DB capability, evidence checks, citations and tracing. It supports answering from tool evidence alone and abstaining when numeric evidence is unavailable.

Next I propose defining the schema-inspection tool's contract, synthetic fixture and development cases, then adding the remaining useful capabilities. Dependent and concurrent calls are not implemented yet. After that, Agentic control and the router can be built on comparable tool access.

The main research work ahead is a fair comparison with a separate held-out protocol, semantic answer-quality judging, and cost/latency accounting. I am not yet claiming that Agentic RAG is better. I would especially like feedback on the research question, the intended task mix and what answer-quality evidence would make the comparison convincing.

## Optional Q&A - outside the timed talk

- **Why use PostgreSQL if the model knows it?** It is a realistic technical domain. LLM-only and synthetic/source-change controls help expose the prior-knowledge limitation; public-document answers alone do not prove retrieval helped.
- **Is Atlas a real customer database?** It is an authored synthetic scenario. Selected frozen observations are test records; they are not live production measurements or a fully provisioned 120-table deployment.
- **Why five chunks if ten improves support?** Five is the current implementation choice. Ten gives more annotated support in this development set, but answer quality, context size, cost and latency still need a controlled comparison before changing the policy.
- **Does a Qwen score of 0.95 mean 95% answer confidence?** No. It is a selected relevance cutoff. The separate sufficiency check assesses the combined evidence; source-quote checks establish attribution rather than semantic truth.
- **Did the project train these models?** Nomic and Qwen are pinned pretrained models used locally, and Luna is called through the API. The project implements the ingestion, retrieval, bounded workflow, tools, validation and evaluation around them; it does not train or fine-tune them.
- **Why is Enhanced not called Agentic if Luna selects tools?** In this project's operational definition, Enhanced uses one bounded selection pass. Agentic is planned to choose later actions after observing results. These labels are not universal literature definitions.
- **Are all ten tools available?** Ten cards are indexed; two capabilities are enabled. Runtime excludes completed document search, leaving one additional executable tool. The other eight are planned descriptions.
- **Do citations guarantee factual correctness?** The current validator checks label membership. It does not prove entailment or that every claim has a citation. Those are separate evaluation/validation tasks.
- **Why not show a live demo?** The saved audited examples fit the time budget. A live call can take longer because of local reranking and would be a new paid execution. No live demo is needed for this briefing.

## Evidence and source map

Use this folder's [README](README.md) for links to the corpus manifests, chunking rules, evaluation definitions, measured comparisons and live audits. Open saved reports rather than rerunning models to prepare the talk.
