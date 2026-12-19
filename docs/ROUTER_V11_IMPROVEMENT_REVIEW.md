# Router V11 improvement review

**Date:** 2026-12-19. Development research and a read-only retrieval diagnostic.
The owner subsequently approved proposals 1–3. See [current status](STATUS.md)
for implementation and live diagnostic results.
See the [earlier routing literature review](RAG_ROUTER_LITERATURE_REVIEW.md).

## Current problem

At the research checkpoint, V11 retrieved ten dense candidates, reranked them with
`Qwen/Qwen3-Reranker-0.6B` and sent five full chunks to Luna. It assessed
question-derived requirements, selected Simple or Agentic, transferred the same
chunks to the selected workflow, and allowed one insufficient-evidence
Simple-to-Agentic fallback. Its hosted answer quality had yet to be measured.

The matched [V10 evaluation](ROUTER_V10_200_RESULTS.md) scored 162/200,
against Enhanced's 169/200 and Agentic's 181/200. V10 used 569 hosted
requests versus Agentic's 484, though its estimated API cost and median
latency were lower. Its [38 failures](ROUTER_V10_200_FAILURE_ANALYSIS.md)
included 20 answer omissions, nine document-coverage gaps, four factual
scope/date/calculation errors, three tool/evidence failures and two clear
frozen-record misroutes. All 27 incorrect Simple-route answers reported
sufficient evidence. Six succeeded in standalone Simple with identical
answer inputs. Routing, evidence quality and generation each need assessment.

## Local retrieval comparison

The revised 120-question [retrieval reference review](REFERENCE_REVIEW.md)
reports full annotated support on 83/100, 87/100 and 88/100 answerable
questions for dense at 5, 10 and 20. RRF achieves 82/100, 93/100 and 100/100.
Reranking cannot recover a chunk missing from its candidate pool.

A new read-only paired diagnostic uses six original document-coverage failures
from V10 and two retrieval controls with complete dense candidate support,
P07 and P27. It compares
dense top ten with equal-weight RRF top ten (20 candidates per component,
rank constant 60). Both rerank exactly ten candidates with the same pinned
0.6B model, retain five full chunks, and use the same 151-chunk index.
The version-1.8 annotations enter scoring only, after local inference.

| Question | Dense candidate coverage @10 | RRF candidate coverage @10 | Dense + 0.6B coverage @5 | RRF + 0.6B coverage @5 |
| --- | ---: | ---: | ---: | ---: |
| P37 | 2/3 | 3/3 | 2/3 | 3/3 |
| P38 | 2/3 | 3/3 | 2/3 | 3/3 |
| P57 | 1/2 | 2/2 | 1/2 | 2/2 |
| P58 | 1/2 | 1/2 | 1/2 | 1/2 |
| P77 | 1/2 | 1/2 | 1/2 | 1/2 |
| P122 | 2/3 | 3/3 | 2/3 | 3/3 |
| P07 | 2/2 | 2/2 | 2/2 | 2/2 |
| P27 | 3/3 | 3/3 | 3/3 | 3/3 |
| Full annotated support | 2/8 | 6/8 | 2/8 | 6/8 |
| Mean requirement coverage | 68.75% | 87.50% | 68.75% | 87.50% |

| Mean local time | Dense + 0.6B | RRF + 0.6B |
| --- | ---: | ---: |
| Retrieval | 0.046 s | 0.102 s |
| Reranking | 2.611 s | 2.864 s |
| Combined | 2.657 s | 2.966 s |

The hybrid measurement includes dense retrieval plus lexical search and
fusion; the dense lookup is shared for the paired diagnostic. Both rerankers
score their candidates separately. Model loading, answer generation and
hosted API requests are outside these timing measurements. This small
failure-enriched sample measures annotated evidence support, not final
answer accuracy or generalization. The older RRF@20 results establish
candidate-pool support for P58 and P77; their reranked top-five support at
that larger pool remains unmeasured.

Raw local scores, ranks, timings, index and configuration provenance:
`outputs/retrieval/router-v11-dense-rrf-probe-20261219T132144552277Z.json`.
No corpus, trace or previous result changed.

## Research and industry approaches

| Source | Mechanism | Relevance to V11 |
| --- | --- | --- |
| [Adaptive-RAG, NAACL 2024](https://aclanthology.org/2024.naacl-long.389/) | A trained question-complexity classifier chooses no, single-step or iterative retrieval. | Use the cheapest path that can obtain sufficient evidence. Complexity alone cannot distinguish documented and recorded Atlas facts. |
| [R2RAG, MMU-RAG competition report](https://arxiv.org/html/2602.20735) | Classifier selects a short retrieval path or an Agent; the Agent proposes further searches after evidence inspection. | Give Agentic concrete missing-information search hints and keep retrieved evidence across steps. |
| [RAGRouter-Bench, 2026 preprint](https://arxiv.org/abs/2602.00296) | Compares five retrieval paradigms on 7,727 queries, considering the corpus and answer model. | Evaluate observed answer success and resource consumption, including question/corpus interaction, rather than a single predefined routing label. |
| [MBA-RAG, COLING 2025](https://aclanthology.org/2025.coling-main.218/) | A bandit learns a retrieval strategy using correctness and retrieval-step cost as reward signals. | Learn a cost-sensitive policy from matched outcomes in a later experiment with separate development and evaluation sets. |
| [RouteDRAG, 2026 preprint](https://arxiv.org/html/2610.36444) | Learns both path selection and whether further Agent actions help. On DocBench, 75.86% accuracy versus 74.68% for uniform Agent, with 6.24 versus 7.46 answering calls per query. | Model the expected benefit of Agentic, not only its necessity. The reported call reduction is specific to the paper's document stack. |
| [Sufficient Context, ICLR 2025](https://arxiv.org/html/2411.06037) | Separately evaluates whether context is adequate and whether the reader uses it correctly. Its selective answering improves the proportion correct among answered cases by 2–10% in reported settings. | Audit evidence coverage separately from answer completeness. Model confidence and retrieved relevance alone are unreliable. |
| [Corrective RAG](https://arxiv.org/abs/2401.15884) and [ATR, EMNLP 2026](https://aclanthology.org/2026.emnlp-main.1589/) | Use evidence assessment to decide on a different retrieval action; ATR retains prior failed routes for subquestions over text and tables. | Keep the bounded fallback, preserve valid evidence and focus the next search on missing facts. |
| [Question Decomposition for RAG, ACL SRW 2025](https://aclanthology.org/2025.acl-srw.32/) | Retrieves complementary evidence for subquestions and reranks the merged candidates. | Have the existing Router request propose specific missing document queries, which Agentic can use at its discretion. |
| [RAGChecker](https://arxiv.org/abs/2408.08067) and [WorkSurface-Bench](https://arxiv.org/abs/2607.25765) | Separate claim-level retrieval and generation failures, or knowledge-source selection and answer quality. | Grade the final answer independently of routing. Diagnose partial coverage even when the selected workflow is appropriate. |
| [Learning to Route, WWW 2026](https://arxiv.org/html/2510.02388v2) | Routes between document, database, hybrid and direct paths; refines rules with observed feedback and optionally caches decisions. | Make the requested evidence type explicit. Route caching is a production-oriented latency option, separate from a fresh-question accuracy experiment. |

The earlier repository review contains the numerical comparisons and local
paper copies for Adaptive-RAG, R2RAG, RAGRouter-Bench and MBA-RAG. Additional
production and reference implementations suggest related patterns:

- [Azure AI Search hybrid ranking](https://learn.microsoft.com/en-us/azure/search/hybrid-search-ranking)
  combines lexical and vector ranks via RRF, then applies semantic ranking.
  Its [agentic retrieval](https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-overview)
  supports focused subqueries and returns references and activity metadata.
  The same search and provenance patterns fit the existing PostgreSQL stack.
- [Anthropic's agent architecture guide](https://www.anthropic.com/research/building-effective-agents)
  describes conditional routing and iterative evaluation when feedback is
  useful. Its [tool design guide](https://www.anthropic.com/research/writing-tools-for-agents)
  emphasizes explicit tool boundaries and useful returned context. Retain
  Agentic's full read-only menu, distinguish policy from records and make
  the remaining information needs explicit.
- [LangGraph's workflow patterns](https://docs.langchain.com/oss/python/langgraph/workflows-agents#routing)
  demonstrate typed routing decisions and conditional execution. Our Python
  structured-output dispatcher already follows this pattern.
- [Amazon Bedrock intelligent prompt routing](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-routing.html)
  selects a model using predicted relative answer quality and a configurable
  fallback. [RouteLLM](https://arxiv.org/abs/2406.18665) similarly learns a
  cost-quality model-selection policy. These are model routers; their
  calibration principle can be transferred to workflow routing in a separate
  experiment. [Aurelio's Semantic Router](https://docs.aurelio.ai/docs/semantic-router/v1/user-guide/features/calibration)
  similarly calibrates scores against labeled route examples. A local
  embedding-based route could reduce decision calls on predictable request
  types, but shared topical language between policy and measurement questions
  makes semantic similarity alone an inadequate evidence signal.

## Recommended improvements, in order

1. **Hybrid initial retrieval with the existing rerank budget.** Use RRF top
   ten instead of dense top ten, preserving the 0.6B reranker and five-chunk
   context. The local diagnostic supports this first candidate. Compare the
   two paths on unchanged questions. Keep the no-score-gate policy.
2. **Requirement-level source grounding and handoff.** In the existing
   routing call, identify the required information, whether it is a
   documented fact, question premise, or recorded observation, and which
   source labels support it. Represent missing or ambiguous support
   explicitly. Pass these assessments, including supported facts and gaps,
   to the selected workflow, instead of only the requirement strings.
   Source-label validation checks membership; Luna assesses semantic
   support. Keep hypothetical premises distinct from measured observations.
   Allow several chunks to jointly support a requirement.
3. **Targeted recovery of missing facts.** Let the same routing call propose
   a focused document-search query for an unresolved document requirement.
   Agentic may use or revise it, call other tools and use inherited evidence.
   A dependency remains an Agentic decision. Avoid automatically searching
   again for a missing recorded observation that needs a sandbox tool.
   A broader candidate pool can be considered for unresolved document
   needs. In this diagnostic P58 and P77 still lack full support at ten;
   the earlier RRF@20 lists contain all their annotated requirements.
   Measure whether the focused hints reduce repeated searches and improve
   dependent-tool/combined-document answers.
4. **Same-call Simple answer as a separate cost candidate.** When the Router
   concludes that all requirements are supported, let it return a complete
   cited answer and status in that same call. Check the usual response
   contract and source membership. A missing fact can still trigger Agentic
   once. Compare to the ordinary two-call routed Simple for correctness,
   abstention and cost. This may save one hosted call on a successful
   Simple route; a combined call could also produce worse answers.
5. **Evaluate conditional semantic review only after evidence improvements.**
   The prior negative evidence is substantial: V9's reviews consumed 42.4%
   of its API estimate in the 40-question run; V10 improved from 32 to 35
   correct there after simplifying review. If a separate verifier is still
   warranted, evaluate a narrow claim-support review on independently
   identified uncertain or contradictory evidence. Test false acceptance and
   false rejection against manual judgments before permitting rejection or
   escalation. See [SURE-RAG, 2026 preprint](https://arxiv.org/html/2605.03534)
   for an evidence-verification and selective-answering approach.
6. **Learn and calibrate a workflow policy later.** Fit a lightweight
   classifier or cost-sensitive predictor on labeled development outcomes
   using question and retrieved-evidence features. Compare predicted
   probability of a fully correct Simple answer against Agentic's expected
   added value and cost. Calibrate using separate questions and source/scenario
   families. Consider Enhanced as a third candidate: the current matched
   hindsight union is 185/200 for Simple and Agentic and 189/200 with Enhanced.
   These unions are upper bounds on selection of saved outcomes, not expected
   new-run accuracy. The existing 200 questions have informed development.
   A trained policy needs an independent evaluation set.

Possible pipeline after the first three proposals:

```mermaid
flowchart TD
    Q[User question] --> R[Dense + full-text RRF top 10]
    R --> K[Qwen 0.6B rerank to 5]
    K --> C[Luna: evidence requirements, supporting sources and gaps]
    C -->|All requirements supported| S[Simple answer]
    C -->|Missing evidence or recorded fact| A[Agentic with inherited evidence and search hints]
    S -->|Insufficient evidence| A
    S -->|Complete answer| V[Technical validation]
    A --> V
    V --> O[Final answer]
```

## Suggested experimental order

Use the same saved failure set and matched successful controls for a small
development run. Compare V11 with and without the hybrid candidate change
before bundling additional improvements. Assess each requirement's evidence
coverage and final answer, false-sufficient routing, fallbacks and additional
tool calls. Retain primary binary full correctness, abstention F1, median
and p95 end-to-end latency, hosted calls, API cost and route shares. Record
local retrieval/reranking time separately. Repeat a small number of cases that
previously varied under identical prompts to distinguish execution variation
from systematic effects. Freeze the chosen policy before a separate held-out
evaluation. No hosted experiment or workflow implementation was performed for
this review.
