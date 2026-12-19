# RAG routing and tool use literature review

For the 19 December follow-up on Router V11, see the
[improvement review](ROUTER_V11_IMPROVEMENT_REVIEW.md), including its paired
dense-versus-RRF local retrieval diagnostic and proposed next steps.

Reviewed 2026-12-14. This focused review covers all ten papers in the
repository's adaptive RAG collection, relevant papers in its main collection,
and additional primary papers located online. The comparisons below identify
the decision being routed, the baseline, the measured outcome, and the tool
access in the reported experiment. The papers use different datasets, readers,
and judging methods, so their percentages describe their own experiments.

## Main findings

- **Routing sometimes improves both answer quality and efficiency.** Adaptive-RAG
  nearly matched GPT-3.5's always-multistep answer F1 in about 44% of the
  normalized time. RouteDRAG improved judged correctness and reduced answering
  calls against uniform Agent execution. ATR improved relaxed accuracy and
  reduced execution attempts against its forced-Hybrid baseline.
  [Adaptive-RAG, Table 1](https://aclanthology.org/2024.naacl-long.389.pdf) ·
  [RouteDRAG, Table 3](https://arxiv.org/html/2610.36444) ·
  [ATR, Figure 4](https://aclanthology.org/2026.emnlp-main.1589.pdf#page=9)
- **The fixed baseline can win.** In WorkSurface-Bench, ReAct with all three
  evidence surfaces beat the one-shot router on answer score across all four
  tested backbones. On the project's held-out split, Agentic also answered more
  questions correctly and had a lower estimated API cost than Router v5. The
  project router did reduce p95 latency.
  [WorkSurface-Bench, Table 4](https://arxiv.org/html/2607.25765) ·
  [Project router evaluation](ROUTER_EVALUATION.md)
- **Seven tools is a larger menu than the closest text-only workflow studies
  use.** Ferrazzi et al. give the agent one RAG tool. HotelQuEST has three
  search tools. Uniyal et al. define six document operations across their
  configurations. SchemaRouter evaluates a 19-tool inventory while choosing
  tools and fields inside a workflow. DynaRAG's API-backed benchmark
  provides 38 mock endpoints for selective fallback. Counts refer to different
  units, so the study notes specify what each number represents.
  [Ferrazzi et al.](https://aclanthology.org/2026.acl-industry.5/) ·
  [HotelQuEST](https://aclanthology.org/2026.eacl-industry.16/) ·
  [Uniyal et al.](https://aclanthology.org/2026.acl-industry.133/) ·
  [SchemaRouter](https://arxiv.org/html/2608.21375) ·
  [DynaRAG](https://arxiv.org/html/2603.18012v1)

## What this project routes

**Router v5** selects one of three whole-question workflows. **Simple** uses
document retrieval. **Enhanced** always runs document retrieval and exposes
up to three candidates drawn from six eligible sandbox functions for a
single tool-selection decision. **Agentic** can choose among seven enabled
functions: `search_documents`, `get_replica_lag`, `inspect_table_schema`,
`list_table_indexes`, `explain_query`, `get_backup_run`, and
`get_table_statistics`. The six sandbox functions expose distinct kinds
of frozen PostgreSQL operational evidence. Agentic can make up to three valid
tool calls in a turn and has a five-model-request budget. These are separate
counts: three workflow routes, seven enabled functions, and a per-question
call budget. [Tool catalog](TOOL_CATALOG.md) ·
[Agentic entry point](../scripts/run_agentic_rag.py) · [Method design](METHOD_DESIGN.md)

## Papers already in the repository

| Study | Decision and tool access | What the experiment found |
| --- | --- | --- |
| **Adaptive-RAG**, Jeong et al., NAACL 2024. [Paper](https://aclanthology.org/2024.naacl-long.389/) · [Local PDF](papers/adaptive-rag-papers/02-Adaptive-RAG-Question-Complexity.pdf) | A trained classifier selects no retrieval, single-step text retrieval, or iterative text retrieval. No separate sandbox-style functions are described. | Across six QA datasets, Table 1 reports GPT-3.5 answer F1 of **50.91 vs 50.87** for always-multistep and normalized time of **1.46 vs 3.33**, about 56% lower. Accuracy was **48.97% vs 49.70%**. With FLAN-T5-XL, routing gave up **1.91 F1 points** while reducing normalized time by about 59%. Table 3 reports actual route shares of **8.60% / 53.33% / 38.07%**. |
| **MBA-RAG**, Tang et al., COLING 2025. [Paper](https://aclanthology.org/2025.coling-main.218/) · [Local PDF](papers/adaptive-rag-papers/07-MBA-RAG-Bandit-Selection.pdf) | A contextual bandit learns to select no, single-step, or multi-step document retrieval. The reward accounts for correct answers and retrieval effort. | Table 1 reports **48.61 F1 and 1.80 mean steps** for DistilBERT MBA-RAG, versus **46.94 and 2.17** for the cited Adaptive-RAG baseline. Against Adaptive-RAG with the same DistilBERT classifier family, it improves on **43.80 F1** and uses more than **1.69 steps**. Step count is the efficiency measure in this comparison. |
| **R2RAG**, Ran et al., 2026 competition report. [Paper](https://arxiv.org/html/2602.20735) · [Local PDF](papers/adaptive-rag-papers/03-R2RAG-Simple-or-Agent.pdf) | Selects either single-pass Vanilla RAG or Vanilla Agent, which can reformulate and search again based on an evidence review. Both use the same ClueWeb22-A search interface. | Close precedent for a Simple-versus-Agent router. The authors report a winning competition submission. Their focus-group results support different strengths for the two branches. The report does not give a matched router-versus-always-Agent cost and quality comparison that isolates the routing decision. |
| **RAGRouter-Bench**, Wang et al., 2026 preprint. [Paper](https://arxiv.org/html/2602.00296) · [Local PDF](papers/adaptive-rag-papers/04-RAGRouter-Bench.pdf) | **7,727** queries over **21,460** documents. Five policies are LLM-only, Naive, Graph, Hybrid, and Iterative. The target depends on the question, corpus, and answering model. There is no shared operational function menu. | For DeepSeek-V3, Table 3 reports **43.69% judged-correct answers** for RouterDC (BERT), **39.32%** for the authors' best-fixed policy, **39.06%** for random, and **60.83%** for their hindsight oracle. The router's **45.97% routing-label accuracy** measures a different outcome. Their best-fixed policy uses the most frequent optimal label. Their per-paradigm resource analysis is separate from that answer comparison. |
| **When and How to Augment**, Chen et al., Findings of NAACL 2025. [Paper](https://aclanthology.org/2025.findings-naacl.200/) · [Local PDF](papers/adaptive-rag-papers/08-When-and-How-to-Augment.pdf) | Routes between a closed-book direct answer, chain-of-thought, query expansion with retrieval, and query rewriting with retrieval. Its search-backed strategies use Bing. | On HotpotQA, Table 3 reports routing at **50.90% accuracy and 4.60 s per correct answer**, fixed query rewrite at **44.60% and 9.92 s**, and direct answering at **31.75% and 2.74 s**. Time per correct answer divides total elapsed time by the number of correct answers. |
| **LLM-Independent Adaptive RAG**, Marina et al., EMNLP 2025. [Paper](https://aclanthology.org/2025.emnlp-main.439/) · [Local PDF](papers/adaptive-rag-papers/09-LLM-Independent-Adaptive-RAG.pdf) | Decides whether to retrieve using features such as question complexity, entity popularity, and question type. The reader still generates the answer. | For Natural Questions, Appendix Table 2 reports **0.0181 estimated PFLOPs per question** for the question-complexity feature versus **0.0216** for AdaptiveRAG, about 16% lower. The result measures estimated compute in this text QA setting. |
| **Is Agentic RAG worth it?**, Ferrazzi et al., ACL Industry 2026. [Paper](https://aclanthology.org/2026.acl-industry.5/) · [Local PDF](papers/adaptive-rag-papers/01-Agentic-vs-Enhanced-RAG.pdf) | Compares a fixed Enhanced pipeline with an agent that can repeat **one** document RAG tool. Intent detection inside a variant determines whether retrieval is relevant. There is no upstream cost-aware choice between the two variants. | Enhanced's explicit selection helps in noisy settings, while Agentic can benefit from intent assessment and reformulation. On FIQA with Qwen3-4B, Table 9 reports Enhanced at **35.5 s and 1,743 input tokens** versus Agentic at **38.6 s and 4,834 input tokens**. This ordering was observed for those stacks. Our fixed Enhanced stack includes an expensive local reranker and a distinct tool-selection stage. |
| **Budget-Constrained Agentic Search**, McCleary and Ghawaly, LREC 2026. [Paper](https://aclanthology.org/2026.lrec-1.808/) · [Local PDF](papers/adaptive-rag-papers/05-Budget-Constrained-Agentic-Search.pdf) | Compares fixed search budgets and planning strategies around a search capability. Counts of searches are calls, with no heterogeneous tool menu or learned workflow selector in this comparison. | With GPT-4.1-mini, Table 1 shows HotpotQA accuracy of **66.38% with one search** and **80.47% with an unlimited search budget** at the stated 16K token limit. On TriviaQA the corresponding results are **85.74% and 86.36%**. Additional search capacity had a far larger payoff on multi-hop HotpotQA. |
| **HotelQuEST**, Hadad et al., EACL Industry 2026. [Paper](https://aclanthology.org/2026.eacl-industry.16/) · [Local PDF](papers/adaptive-rag-papers/06-HotelQuEST-Agentic-Search.pdf) | Agent iterates over **three specialized search tools** for hotel descriptions, reviews, and external web search. BudgetOracle assigns a result to each query in hindsight. | On the full set, Table 2 reports an average rubric score of **4.23** for the **$1** oracle versus **4.22** for the Claude 3.7 Sonnet agent at **$96.03** total. Reported median latencies are **22.58 s** and **364 s**. This estimates potential savings from selective assignment using known outcomes. |
| **Agentic Context and Tools**, Uniyal et al., ACL Industry 2026. [Paper](https://aclanthology.org/2026.acl-industry.133/) · [Local PDF](papers/adaptive-rag-papers/10-Agentic-Context-Tool-Use.pdf) | Table 1 defines **six document tools** across configurations: search, read, preview, list, get chunks, and get outline. The latter two are specific to different context modes. There is no three-workflow router in the comparison. | Table 3 and §4 report **6–10%** accuracy for best RAG-only configurations versus **38–46%** for best RAG-plus-tools configurations across Word, Excel, and PowerPoint tasks. The report also identifies latency as a bottleneck. The best configurations can use different backbones, and each format is represented by 50 sampled questions. |

The main paper collection adds three useful distinctions. **Corrective RAG**
uses a retrieved-document evaluator to decide whether to refine local evidence,
search the web, or use both. **Self-RAG** learns when to retrieve and critique
evidence during generation. **CRAG** benchmarks 4,409 questions using retrieved
web evidence and offers 38 mock knowledge-graph API endpoints in its tool-enabled
tasks. These are precedents for evidence checking, adaptive retrieval, and
structured tool access. The first two control
evidence acquisition within a workflow. CRAG supplies evaluation tasks.
[Corrective RAG paper](https://arxiv.org/abs/2401.15884) ·
[Local Corrective RAG](papers/rag-papers/05-Corrective-RAG.pdf) ·
[Self-RAG paper](https://openreview.net/forum?id=hSyW5go0v8) ·
[Local Self-RAG](papers/rag-papers/04-Self-Reflective-RAG.pdf) ·
[CRAG paper](https://arxiv.org/abs/2406.04744) ·
[Local CRAG](papers/rag-papers/07-CRAG-Question-Benchmark.pdf)

For tool-catalog scale, **ToolLLM** collects **16,464 API endpoints** and
**ToolRet** benchmarks retrieval from a corpus of roughly **43,000 tools**.
They address candidate retrieval and function calling at a different scale.
Those catalog sizes do not indicate how many tools are exposed simultaneously
to a decision or how a whole-workflow router performs.
[ToolLLM paper](https://arxiv.org/abs/2307.16789) ·
[Local ToolLLM](papers/rag-papers/17-ToolLLM-Large-API-Retrieval.pdf) ·
[ToolRet paper](https://aclanthology.org/2025.findings-acl.1258/) ·
[Local ToolRet](papers/rag-papers/19-ToolRet-Retrieval-Benchmark.pdf)

## Additional primary papers found online

### Closest whole-workflow and source-selection comparisons

**RouteDRAG — multimodal document RAG, 2026 preprint.** A learned router
chooses among short paths and an iterative multimodal agent. Its legal action
set includes retrieval, graph expansion, structured lookup, visual inspection,
and termination. These are document-centered action categories.
Table 3 compares the learned policy with the same stack's uniform mature
Agent. On DocBench, accuracy was **75.86% vs 74.68%** and answering calls
were **6.24 vs 7.46 per query**, a **16.4% reduction**. The Router chose
Agent on **78.49%** of queries. On MMLongBench-Doc, accuracy was **53.80%
vs 52.52%**, calls fell **14.9%**, and Agent share was **80.02%**.
An efficiency-oriented threshold used Agent on just **11.52%** of
DocBench queries and achieved **74.05%** accuracy. This provides a direct
comparison for the project's question about a frequent Agent route. The
reported call reduction concerns answering calls. The paper separately reports
inference latency and token use. [RouteDRAG, Tables 3–4 and §6.5](https://arxiv.org/html/2610.36444)

**WorkSurface-Bench — enterprise evidence routing, 2026 preprint.** Evaluates
**1,151** tasks with three surfaces: document search, read-only DuckDB, and
graph traversal. **488** tasks require multiple surfaces. Each trajectory
receives separate route, evidence, answer, and compute-efficiency scores.
For Gemini-3.1-Pro in Table 4, the one-shot router scored **60.5** on the
answer measure and **39.6** on the efficiency measure. ReAct with all surfaces
scored **76.0** and **32.1**. ReAct also led on answer score with the other
three backbones. In Table 5, Gemini's gap is much larger on cross-surface
tasks (**40.4 vs 70.9**) than on table tasks (**87.4 vs 86.5**).
The efficiency metric is budget-normalized and provides no dollar estimate.
The benchmark is directly relevant to separating route choice from whether
the selected evidence was actually used. [WorkSurface-Bench, Tables 4–5 and §5](https://arxiv.org/html/2607.25765)

**Learning to Route — document/database routing, WWW 2026.** Bai et al.
route a question among **four source paths**: no retrieval, document
retrieval, database retrieval, and both. A rule-driven agent and cache
reduce repeated routing work. With LLaMA-3, their routed system gets
**21.2% accuracy vs 19.0%** for fixed Hybrid on TAT-QA and **28.8% vs
28.0%** on WikiQA. On FinQA it ties fixed DB at **4.0%**, with the cached
variant at **4.6%**. Table 1 evaluates routing decisions by selecting among
precomputed GPT-4.1-mini answers. The paper separately reports routing time
and per-query token trade-offs. [Paper, Table 1 and §5.3–5.6](https://arxiv.org/html/2510.02388v2) ·
[Publication record](https://www.nec-labs.com/blog/learning-to-route-a-rule-driven-agent-framework-for-hybrid-source-retrieval-augmented-generation/)

### Routing evidence or operations inside a workflow

**Every Answer Has Its Own Path (ATR), Kim et al., EMNLP 2026.** Routes
individual subquestions among **four evidence-access primitives**: text,
cells, SQL, and combined cells plus SQL. A trained student selects the
primitive, with verification and escalation on failures. Against the fixed
Hybrid configuration, Figure 4 reports **61.59% vs 49.51%** relaxed
accuracy and **1,544 vs 2,032** executed attempts, about 24% fewer. Its
study of route selection and downstream recovery is relevant to dependent
tool cases in our benchmark. An execution attempt is a different cost
measure from a complete request or an API charge.
[Paper, Figure 4 and Table 2](https://aclanthology.org/2026.emnlp-main.1589.pdf)

**SchemaRouter — scientific tool and field selection, 2026 preprint.**
The frozen test inventory has **19 tools with 166 fields** and **110**
questions. The router predicts intent and selects the tools and response
fields through a schema graph. Table 2 reports accuracy of **0.71** with
**227 retrieved-context tokens and 5.5 s** end to end. Prompt-all reports
**0.66, 207 tokens, and 15.1 s** and fetch-all reports **0.70, 2,066
tokens, and 4.9 s**. Answer-accuracy confidence intervals overlap. The
tested data are frozen fixtures, and answer quality is judged with the
same model used as reader. The measured advantage is shorter latency
than prompt-all and substantially less fetched context than fetch-all.
This is a concrete example of more than seven tools in a heterogeneous
RAG tool inventory. The routing unit is the tool and its fields.
[Paper, Table 2 and §8](https://arxiv.org/html/2608.21375)

**DynaRAG — selective API fallback, 2026 preprint.** First ranks retrieved
web pages and uses an evidence adequacy decision. When web evidence is
insufficient, it retrieves candidate API schemas and uses a function-calling
model for fallback. CRAG Task 2 offers **38 mock APIs**, from which DynaRAG
retrieves a shortlist and executes one selected fallback call. Table I
reports **41.00% accuracy and 22.09% hallucinations**, compared with **34.23%
and 43.09%** for Direct RAG. Missing answers rise from **22.68% to 36.91%**. The comparison
bundles reranking, evidence assessment, and fallback, so it measures the
full pipeline effect. [Paper, §III and Table I](https://arxiv.org/html/2603.18012v1)

**DeepSieve — source routing for multi-hop QA, Guo et al., Findings of
EACL 2026.** Decomposes a question into dependent subqueries and routes
them to local or global evidence. It can revise a route after a failed
lookup. Its main comparison simulates heterogeneous sources by partitioning
a corpus. On MuSiQue, 2Wiki, and HotpotQA, Table 1 gives **58.9 average
F1** for DeepSieve with Naive RAG and DeepSeek-V3, versus **51.8** for the
strongest non-DeepSieve average F1 shown for that reader. The architecture
discusses a range of information sources. The main result measures source
partitioning and iterative reasoning over text.
[Publication](https://aclanthology.org/2026.findings-eacl.160/) ·
[Paper, §3 and Table 1](https://arxiv.org/html/2507.22050)

**RouteRAG — learned text/graph selection during generation, Findings of
ACL 2026.** Uses reinforcement learning to decide when and how to retrieve
from passages and graphs. With a Qwen2.5-3B backbone, Table 1 reports
**55.7 average answer F1** versus **49.3** for Search-R1. Table 2 reports
**55.6 F1** for its own graph-only ablation. The strongest comparison
therefore concerns the complete learned pipeline. The two evidence
modalities are a different capability set from our sandbox tools.
[Paper, Tables 1–2](https://aclanthology.org/2026.findings-acl.1502.pdf)

**Lightweight Query Routing for Adaptive RAG, Bansal and Agarwal, 2026
preprint.** TF-IDF plus SVM reaches **93.2% accuracy** on question-type
labels. It simulates **28.1% token savings** against always using
IterativeRAG from an assumed mapping between types and retrieval depths.
It does not score the resulting answers. The majority-class baseline
simulates even larger savings by assigning all questions to the cheap
route, illustrating why a route-count or cost result needs an answer
check. [Paper, Table 2 and §5](https://arxiv.org/html/2604.03455)

## Implications for the project's evaluation

| Question set | Simple / Enhanced / Agentic selected by Router v5 | Fully correct, Router vs Always-Agentic | Estimated API cost, Router vs Always-Agentic | p95 latency, Router vs Always-Agentic |
| --- | --- | --- | --- | --- |
| All 200 | 117 / 57 / 26 | 166/200 vs 176/200 | $0.10247 vs $0.12248 | 39.61 s vs 80.81 s |
| Held-out 80 | 21 / 39 / 20 | 63/80 vs 74/80 | $0.04859 vs $0.04461 | 40.90 s vs 59.38 s |

The held-out router selected Agentic for just **25%** of questions, yet its
end-to-end estimated API cost was **8.9% higher** and correctness **13.75
percentage points lower** than Always-Agentic. The selected workflow
executions saved about **$0.00045** in total before the **$0.00443** spent
on routing decisions. Enhanced can also cost more than Agentic on this
stack. Agent share explains how often Agentic ran. Net benefit depends on
what the other routes cost, whether they answer correctly, and what every
routing decision costs. The 200-question figures are from a working
comparison with one editorial pass and nine Agentic replacements.
[Project evaluation](ROUTER_EVALUATION.md) · [Status and run caveats](STATUS.md)

Four evaluation practices follow from the strongest studies:

1. **Use both workload views.** Keep the full set and unchanged held-out
   split as the primary results. Use balanced evidence-group comparisons
   as a separate diagnostic and report route counts with each group's
   sample size. Adaptive-RAG and RouteDRAG show why the percentage routed
   to the expensive branch belongs next to correctness and cost.
2. **Define the minimum capable route separately from the observed cheapest
   correct result.** A single frozen-record lookup requires sandbox evidence
   even when the question sounds easy. A dependency or repeated instance of
   the same tool can require Agentic given the current Enhanced limits.
   Use reference evidence to label capability and matched outcomes to
   estimate what would happen at a given accuracy or cost budget. An oracle
   may use saved outcomes in hindsight and should be labeled accordingly.
3. **Measure net cost against every fixed policy.** Include router requests,
   actual calls, input/output tokens, estimated API cost, and end-to-end
   latency. Report model and tool timing where available. Workflows need to
   use a comparable configuration and evidence snapshot. This helps make
   route share interpretable when the cost ordering changes by question.
4. **Locate answer failures by stage.** A frozen-record question sent to
   Simple is a route-capability problem. A rejected second call to the same
   tool in Enhanced is an execution limit. A wrong conclusion after the
   correct backup record was returned is an answer-generation failure.
   WorkSurface-Bench's separate route, evidence, and answer scores are a
   close methodological precedent. [Paired cases](ROUTER_EVALUATION.md#where-routed-answers-lost-points) ·
   [WorkSurface-Bench, §5](https://arxiv.org/html/2607.25765)

The most defensible thesis focus is the measured trade-off between fixed
document retrieval, bounded tool-assisted retrieval, and iterative tool
control on the same PostgreSQL question set. The study can show when
routing pays for itself and where it fails, including a held-out result
where it saves tail latency while sacrificing quality and increasing API
cost. Related work already demonstrates adaptive routing, structured
sources, and larger tool inventories. [Earlier literature comparison](LITERATURE_GAPS.md) ·
[Evaluation plan](EVALUATION_PLAN.md)
