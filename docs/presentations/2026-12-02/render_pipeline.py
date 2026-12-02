"""Render a self-contained runtime diagram with a distinct color per workflow."""

from html import escape
from pathlib import Path
import subprocess
import textwrap
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent
W, H = 4400, 3480
INK, MUTED = "#193047", "#465C6E"
SIMPLE = ("#245FC6", "#EAF2FF")
ENHANCED = ("#087D69", "#E9F7F1")
AGENTIC = ("#7742B3", "#F2ECFB")
SHARED = ("#344B63", "#F1F5F9")
AMBER = ("#A46714", "#FFF4DC")
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         '<title>How one question becomes an answer - RAG Workflow Lab, 3 December 2026</title>',
         '<desc>Self-contained runtime explanation. Blue: Simple, teal: Enhanced, purple: planned Agentic. '
         'Named actions explain meaning search, keyword search, rank fusion, reranking, document gating, '
         'tool selection/execution, joint evidence checking and final answer validation.</desc>',
         '<defs>']
for color, _ in (SIMPLE, ENHANCED, AGENTIC, SHARED, AMBER):
    parts.append(f'<marker id="arrow{color[1:]}" markerWidth="11" markerHeight="11" refX="9" refY="4" orient="auto">'
                 f'<path d="M0,0 L9,4 L0,8" fill="{color}"/></marker>')
parts.extend(['</defs>', f'<rect width="{W}" height="{H}" fill="#FCFDFE"/>'])


def rect(x, y, w, h, fill, stroke="none", dashed=False, radius=18, width=2.5):
    dash = ' stroke-dasharray="13 9"' if dashed else ""
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{width}"{dash}/>')


def text(x, y, value, size=30, color=INK, bold=False, anchor="start"):
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial,Helvetica,sans-serif" '
                 f'font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{escape(value)}</text>')


def paragraph(x, y, w, value, size=30, color=MUTED, bold=False):
    for line in textwrap.wrap(value, width=int(w / (size * .54)), break_long_words=False):
        text(x, y, line, size, color, bold)
        y += size + 9
    return y


def arrow(points, theme=SHARED, planned=False, label=None, label_at=None):
    color = theme[0]
    dash = ' stroke-dasharray="13 9"' if planned else ""
    parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="4"{dash} '
                 f'marker-end="url(#arrow{color[1:]})"/>')
    if label:
        text(*label_at, label, 25, color, True)


def card(x, y, w, h, tag, title, notes, theme=SHARED, planned=False, size=30):
    color, _ = theme
    rect(x, y, w, h, "#FFFFFF", color, planned)
    rect(x + 1, y + 18, 8, h - 36, color, radius=4)
    text(x + 26, y + 36, tag, 22, color, True)
    text(x + w - 26, y + 36, "PLANNED" if planned else "IMPLEMENTED", 20,
         color if planned else "#226D4D", True, "end")
    cursor = paragraph(x + 26, y + 88, w - 52, title, 37, INK, True) + 8
    for note in notes:
        cursor = paragraph(x + 26, cursor, w - 52, note, size)
        cursor += 6
    assert cursor - size - 15 <= y + h - 18, f"Text exceeds {tag}: needs {cursor-y:.0f}px, has {h}px."


def lane(y, h, number, title, subtitle, theme, status):
    color, fill = theme
    rect(640, y, 3000, h, fill, color, radius=23, width=3)
    rect(640, y, 3000, 100, color, radius=18)
    text(674, y + 44, f"{number} / {title}", 39, "#FFFFFF", True)
    text(674, y + 80, subtitle, 26, "#FFFFFF")
    text(3605, y + 44, status, 23, "#FFFFFF", True, "end")


text(60, 63, "RAG WORKFLOW LAB / REVISED 03 DEC 2026", 25, SHARED[0], True)
text(60, 137, "How one question becomes an answer", 63, INK, True)
text(60, 191, "Follow the colored arrows. Each box explains its own purpose, method and result.", 31, MUTED)
text(3200, 62, "BLUE = Simple   TEAL = Enhanced   PURPLE = Agentic", 24, INK, True)
text(3200, 105, "Solid border/arrow: implemented", 25, SHARED[0])
text(3200, 145, "Dashed border/arrow: planned; OPEN: undecided", 25, SHARED[0])

lane(260, 440, "01", "SIMPLE RAG", "Baseline: one meaning-based search, then a source-cited answer", SIMPLE, "WORKING")
lane(730, 1880, "02", "ENHANCED RAG", "Hybrid document search + reranking + one bounded tool-selection round", ENHANCED, "WORKING WITH CURRENT TOOLS")
lane(2690, 540, "03", "AGENTIC RAG", "Planned difference: observe tool results, then decide the next action", AGENTIC, "NOT BUILT")
rect(3720, 260, 640, 2400, SHARED[1], "#C9D6E0")
text(3750, 305, "ANSWER AND OUTPUT CHECKS", 29, SHARED[0], True)
text(3750, 344, "Used after the selected workflow", 26, MUTED)

# Current routing is solid. Future automatic routing remains separate and dashed.
arrow("310,680 310,785")
arrow("560,1000 600,1000 600,535 680,535", SIMPLE)
arrow("560,1000 600,1000 600,1165 680,1165", ENHANCED)
arrow("60,460 30,460 30,1550 60,1550", planned=True)
arrow("560,1550 620,1550 620,570 680,570", SIMPLE, True)
arrow("620,1550 620,1200 680,1200", ENHANCED, True)
arrow("620,1550 620,2975 680,2975", AGENTIC, True)

arrow("2070,535 2160,535", SIMPLE)
arrow("3600,535 3670,535 3670,600 3750,600", SIMPLE)

# A descriptive bracket explains the tool scope without requiring other documents.
rect(660, 852, 2260, 595, "#F7FCFA", "#73BBA6", radius=14)
text(687, 887, "DOCUMENT-SEARCH TOOL: search_documents(query)", 27, ENHANCED[0], True)
text(687, 925, "One call runs meaning search, keyword search, rank fusion and reranking; it returns up to five passages.", 28, MUTED)
arrow("1460,1165 1530,1165", ENHANCED)
arrow("2130,1165 2200,1165", ENHANCED)
arrow("2900,1165 2980,1165", ENHANCED)
arrow("3290,1415 3290,1530", ENHANCED,
      label="Continue even with no documents", label_at=(2975,1478))
arrow("2980,1780 2900,1780", ENHANCED)
arrow("2200,1780 2130,1780", ENHANCED)
arrow("1430,1780 1360,1780", ENHANCED)
arrow("1020,2030 1020,2150", ENHANCED)
arrow("3600,2250 3690,2250 3690,640 3750,640", ENHANCED)
arrow("3600,2420 3660,2420 3660,2380 3750,2380", AMBER)

arrow("4050,945 4050,1045")
arrow("4050,1695 4050,1810")
arrow("1360,2975 1430,2975", AGENTIC, True)
arrow("2130,2975 2200,2975", AGENTIC, True)
arrow("2900,2975 2980,2975", AGENTIC, True)
arrow("3290,3125 3290,3180 1020,3180 1020,3125", AGENTIC, True)
arrow("3600,2975 3700,2975 3700,680 3750,680", AGENTIC, True)

card(60, 300, 500, 380, "INPUT", "The user's question", [
    "An English question with the resource name, such as atlas-replica-01.",
    "Prepared reference answers stay outside the model input.",
])
card(60, 785, 500, 400, "TODAY", "Choose the workflow", [
    "Today the terminal command chooses Simple or Enhanced.",
    "The automatic router below is planned.",
])
card(60, 1300, 500, 500, "FUTURE ROUTER", "Automatic workflow selection", [
    "Planned: choose one of the three workflows from the user's question.",
    "Method OPEN: rules, classifier or LLM.",
    "Replaces today's manual selection.",
], planned=True)

card(680, 390, 1390, 290, "S1", "Find five passages by meaning", [
    "Local Nomic turns the question into a 768-number vector. pgvector compares stored vectors by cosine distance.",
    "Return the five closest document passages (chunks), without keyword fusion or reranking.",
], SIMPLE)
card(2160, 390, 1440, 290, "S2", "Prepare the question and its evidence", [
    "Keep each whole passage and its original source. Assign labels such as [S1] so the answer can cite them.",
    "Send this evidence and the question to the answer model. Simple makes no sandbox-tool call.",
], SIMPLE)

card(680, 960, 780, 455, "E1", "Search by meaning and keywords", [
    "Meaning: local Nomic embeds the question; pgvector cosine search returns up to twenty passages.",
    "Keywords: PostgreSQL English full-text search returns up to twenty passages matching query terms.",
    "Any query term may match; PostgreSQL ranks keyword hits using ts_rank_cd.",
], ENHANCED)
card(1530, 960, 600, 455, "E2", "Merge the two ranked lists", [
    "Reciprocal Rank Fusion (RRF) adds 1/(60 + rank) for each search list, with equal weights.",
    "Merge duplicate passage IDs and keep the best twenty candidates.",
    "Rank means list position; raw scores are not averaged.",
], ENHANCED)
card(2200, 960, 700, 455, "E3", "Put the most relevant passages first", [
    "Pretrained Qwen3-Reranker-4B scores the question together with each passage and heading.",
    "Local Apple MPS / float16; reorder twenty candidates and keep five.",
    "Reranking adds no new passages.",
], ENHANCED)
card(2980, 960, 620, 455, "E4", "Accept or reject document evidence", [
    "Best Qwen score >= 0.95: keep all five passages. Below 0.95: keep no document context.",
    "Tools are still searched and may answer without documents.",
    "This is a relevance threshold, not answer confidence.",
], ENHANCED)

card(2980, 1530, 620, 500, "E5", "Find useful tools for this question", [
    "Search tool descriptions separately: Nomic + keyword search + RRF.",
    "Offer up to three enabled tools. Document search is excluded because it already ran.",
    "Today: get_replica_lag only. Eight tools remain planned.",
], ENHANCED)
card(2200, 1530, 700, 500, "E6", "Luna decides which tools to call", [
    "One Luna request sees the question, accepted passages and each tool's description and required arguments.",
    "Choose zero to three distinct functions and supply their required arguments.",
    "Resource IDs must be in the question/passages. No second selection after results.",
], ENHANCED)
card(1430, 1530, 700, 500, "E7", "Check arguments, then run the tools", [
    "Python validates all requested names, argument types and resource IDs before any call runs.",
    "Run allowed functions once each, in order, through application-bound read-only SQL.",
    "The model supplies arguments, never arbitrary SQL or the selected DB state.",
], ENHANCED)
card(680, 1530, 680, 500, "E8", "Collect actual results and passages", [
    "Current extra tool: get_replica_lag reads a fixed synthetic test record: lag seconds, time and availability.",
    "Combine tool data and accepted passages. Labels [S1], [S2], etc. retain each source's origin.",
    "Tool-only answers are allowed. A NULL or missing value is never zero.",
], ENHANCED)

card(680, 2150, 2920, 370, "E9", "Is there enough evidence to answer the whole question?", [
    "A Luna checker reads accepted document passages and actual tool results together; it reports sufficient, partial or insufficient, with quotes and missing facts.",
    "Python checks that every quoted span exists in its cited source. This verifies attribution, not that the model's reasoning is factually correct.",
    "With no evidence at all, skip the checker and return the insufficient-evidence message. Tool-only evidence is allowed.",
    "Sufficient evidence goes to answer generation. Partial or insufficient evidence goes directly to the fixed reply, with no final-answer API call.",
    "Invalid checker output or unverifiable quotes stop with a recorded error.",
], ENHANCED)
text(3555, 2239, "SUFFICIENT", 22, ENHANCED[0], True, "end")
text(3555, 2477, "PARTIAL / INSUFFICIENT", 22, AMBER[0], True, "end")

card(3750, 390, 600, 555, "ANSWER", "Write a source-cited answer", [
    "Hosted gpt-6-luna reads the question and supplied evidence. The prompt requests a concise English answer with citations such as [S1].",
    "Prompt: answer_v1 for Simple; answer_tools_v1 for tool-enabled Enhanced.",
    "Reasoning: none. Maximum: 1000 output tokens.",
])
card(3750, 1045, 600, 650, "VALIDATION", "Check the generated response", [
    "Python checks for a completed, nonempty answer.",
    "Every cited label must exist in the supplied sources. Unknown labels cause an error.",
    "This does not verify factual correctness.",
])
rect(3776, 1500, 548, 165, "#FFF6E9", "#C19455", True, 12)
text(3795, 1534, "PLANNED / OPEN", 23, AMBER[0], True)
paragraph(3795, 1573, 510, "Next: verify claim support and citation coverage. Repair/retry policy OPEN.", 27)
card(3750, 1810, 600, 330, "RESPONSE", "Return the final response", [
    "Return the source-cited answer to the user.",
    "Simple may also report insufficient evidence. Failures remain logged errors.",
], size=29)
card(3750, 2190, 600, 430, "ENHANCED ABSTENTION", "Return insufficient evidence", [
    '"The supplied evidence is insufficient to answer this question."',
    "A fixed English reply: no final-answer API call. This is normal abstention.",
], AMBER, size=29)

card(680, 2825, 680, 300, "A1", "Decide the next action", [
    "A planned LLM controller uses the question and observed evidence to choose document search, another tool or an answer.",
], AGENTIC, True, 28)
card(1430, 2825, 700, 300, "A2", "Execute the selected tool", [
    "Use the same registered capabilities, permissions and frozen data as Enhanced. Detailed graph and call policy are not built.",
], AGENTIC, True, 28)
card(2200, 2825, 700, 300, "A3", "Read and retain the result", [
    "Add returned evidence to the agent state. Unlike the one-pass Enhanced selector, the next decision can use this result.",
], AGENTIC, True, 28)
card(2980, 2825, 620, 300, "A4", "Answer, continue or stop?", [
    "Enough evidence: prepare an answer. Otherwise choose another action or stop at a limit. Limits remain OPEN.",
], AGENTIC, True, 28)
text(2140, 3210, "PLANNED LOOP: new tool results can change the next action. LangGraph is selected but not installed; model and budgets remain open.", 25, AGENTIC[0], anchor="middle")

rect(60, 3280, 4300, 135, "#EAF0F5", "#C5D3DE", radius=18)
text(86, 3320, "TRACING / IMPLEMENTED FOR CURRENT PATHS", 29, SHARED[0], True)
text(86, 3360, "One question creates a trace. Each operation creates a span: exact prompts, source passages/ranks, tool choices/arguments/results, model replies, tokens, timing and errors are stored in PostgreSQL.", 28, MUTED)
text(86, 3396, "Tracing follows the whole working flow. Router and Agentic operations will need their own spans when implemented.", 25, MUTED)
text(60, 3462, "Color identifies the workflow; the IMPLEMENTED / PLANNED labels identify status. Source labels such as [S1] identify evidence, not the small diagram step tags.", 25, MUTED)

parts.append("</svg>")
svg = ROOT / "runtime-pipeline.svg"
svg.write_text("\n".join(parts) + "\n")
ET.parse(svg)
subprocess.run(["rsvg-convert", "--format=pdf", "--output", str(ROOT / "runtime-pipeline.pdf"), str(svg)], check=True)
subprocess.run(["rsvg-convert", "--width", "6600", "--output", str(ROOT / "runtime-pipeline.png"), str(svg)], check=True)
print("Created self-contained runtime pipeline: SVG, PDF and 6600 x 5220 PNG")
