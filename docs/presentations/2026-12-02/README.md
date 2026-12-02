# Supervisor briefing - 2 December 2026

**Pipeline revised 3 December:** self-contained box explanations and distinct
blue Simple, teal Enhanced and purple Agentic lanes. PDF/PNG/SVG paths are unchanged.

Prepared for **16 minutes of oral explanation + 4 minutes of questions**, using
a short PDF and one runtime pipeline visual. Materials are English. The earlier
[23 November package](../2026-11-23/README.md) is preserved as historical evidence.

## Open for the presentation

- [Three-page briefing PDF](supervisor-brief.pdf) and [editable text](supervisor-brief.md).
- [Runtime pipeline PDF](runtime-pipeline.pdf), [PNG](runtime-pipeline.png) and
  [editable SVG](runtime-pipeline.svg): one diagram in three formats.
- [Timed speaking notes and optional Q&A](speaker-notes.md).

The diagram contains **question-time operations only**. It does not show corpus
preparation, datasets or evaluation metrics. It distinguishes today's explicit
workflow selection from the planned router. Simple and the current Enhanced
capability are working; Agentic and remaining capabilities are clearly planned.
Each box explains its own action, method and result, so the diagram can be
presented without consulting another file. Small step tags remain optional
navigation aids; the named boxes and colored arrows explain the flow themselves.

## Reading the pipeline

- **Blue** identifies Simple, **teal** Enhanced and **purple** Agentic. Their
  separate tinted lanes and matching arrows distinguish the workflows.
- **IMPLEMENTED**: implemented; the current Simple/Enhanced paths have live checks.
- **PLANNED**: not implemented. Dashed borders/arrows show proposed connections,
  using the corresponding workflow color. Status is written explicitly, not encoded by color alone.
- **OPEN**: an undecided method/budget, not a hidden implementation.
- **E4** is document-only: a rejected gate still reaches tool discovery.
- **E5-E7** offer up to three additional enabled tools, validate the whole batch,
  then execute once per tool. Currently only get_replica_lag is available additionally.
- **E9** checks documents plus actual tool results; rejection returns a fixed
  abstention. Literal quotes and citation membership do not prove entailment.
- Tracing spans implemented operations; router/Agentic spans are planned.

## Evidence behind the briefing

| Topic | Repository evidence |
| --- | --- |
| Current implementation and remaining work | [STATUS](../../STATUS.md), [HANDOFF](../../HANDOFF.md), [method](../../METHOD_DESIGN.md) |
| Eight selected official sources | [PostgreSQL manifest](../../../data/corpus/postgres_expanded_v1.json) |
| Six Atlas sources | [Atlas manifest](../../../data/corpus/synthetic/atlas-expanded-v1/sources.json), [inventory](../../../data/corpus/synthetic/atlas-expanded-v1/atlas_inventory.md) |
| Chunk boundaries and limits | [CHUNKING](../../CHUNKING.md), [token measurements](../../TOKEN_COUNTS.md) |
| Embedding model and vector storage | [Embedding setup](../../EMBEDDING_SETUP.md), [PostgreSQL setup](../../POSTGRES_SETUP.md) |
| 120 questions and six metrics | [Evaluation plan](../../EVALUATION_PLAN.md), [v1.8 dataset](../../../data/evaluation/dev/expanded_questions_v1_8.json) |
| Reference revision and matched rescoring | [Reference review](../../REFERENCE_REVIEW.md) |
| RRF + Qwen4B results and latency | [Qwen comparison](../../QWEN_RERANKER_COMPARISON.md#full-120-question-qwen4b-run) |
| LLM-only and changed-source controls | [LLM-only comparisons](../../LLM_ONLY_COMPARISON.md), [changed evidence](../../CHANGED_EVIDENCE_CHECK.md) |
| 32-question tool discovery diagnostic | [Tool retrieval](../../TOOL_RETRIEVAL.md) |
| Four live tool-enabled checks | [Enhanced guide](../../ENHANCED_TOOLS.md), [tracing](../../TRACING_PLAN.md) |
| Intended shared tool capabilities | [Tool catalog](../../TOOL_CATALOG.md) |

Key saved artifacts (local, Git-ignored):

- Mixed evidence: `outputs/answers/enhanced-tools-20261202T200843222560Z.json`.
- Tool-only: `outputs/answers/enhanced-tools-20261202T201803089713Z.json`.
- NULL/no-row: `outputs/answers/enhanced-tools-20261202T202337899288Z.json`
  and `outputs/answers/enhanced-tools-20261202T202435216278Z.json`.
- Independent read-back audits: `outputs/validation/enhanced-tools-live-20261202/`,
  `enhanced-tool-only-live-20261202/` and `enhanced-unavailable-live-20261202/`.

## Rebuild and verification

The renderers generate only files in this folder; they do not access a model,
network service or database. Rendering tools are authoring utilities, not runtime
dependencies of the RAG application.

```sh
uv run --offline --no-project --python 3.11 --with reportlab --with pypdf python docs/presentations/2026-12-02/render_brief.py
python3 docs/presentations/2026-12-02/render_pipeline.py
```

The first command needs cached reportlab/pypdf; omit `--offline` once if those
authoring packages are missing. The pipeline renderer uses the installed
`rsvg-convert` CLI.

## Verification

- The briefing has **three A4 pages**; the diagram has **one vector PDF page**.
- Revised pipeline PNG: **6600 x 5220**; SVG is parsed as XML and includes named components.
- Every final PDF page was rasterized and visually inspected for clipping,
  overlaps, table layout and readable labels. System Poppler was unavailable;
  the installed pypdfium2 renderer supplied the visual previews.
- Renderer Ruff `F`, local Markdown links and `git diff --check` passed.
- Corpus/dataset counts, the measured support table, Qwen timing and four live
  outcomes were verified against saved manifests/reports. Runtime code/config
  hashes remain unchanged. No new model, DB or API call was needed.
- Speaking notes target 16 minutes; the timed body is approximately 1,800 words,
  excluding optional Q&A. This is a planning estimate, not a rehearsed duration.

Initial content audit: `outputs/validation/supervisor-presentation-20261202/`.
Revised diagram audit/previews and prior-artifact backup:
`outputs/validation/runtime-pipeline-revision-20261203/`.
The three-page briefing PDF/text are unchanged; speaking-note navigation now
uses the named input/answer boxes. No runtime behavior or experiment changed.
Review the pipeline first, then the briefing and notes. The engineering next
increment remains the proposed schema-inspection contract/fixture/dev cases.
