"""Render the three-page Markdown briefing; no RAG services are accessed."""

from html import escape
from pathlib import Path
import re

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parent
INK, TEAL, MUTED = "#183344", "#087F75", "#526574"
WIDTH = A4[0] - 84
styles = {
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=23, leading=27, textColor=colors.HexColor(INK), spaceAfter=13),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12, leading=15, textColor=colors.HexColor(TEAL), spaceBefore=8, spaceAfter=5, keepWithNext=True),
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=10.2, leading=13.5, textColor=colors.HexColor(INK), spaceAfter=6),
    "list": ParagraphStyle("list", fontName="Helvetica", fontSize=10.2, leading=13.5, leftIndent=14, bulletIndent=0, textColor=colors.HexColor(INK), spaceAfter=5),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=9.2, leading=12.1, textColor=colors.HexColor(INK)),
    "head": ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=9.2, leading=12.1, textColor=colors.white),
}


def formatted(value):
    value = escape(value)
    value = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", value)
    return re.sub(r"`(.+?)`", r"<font name='Helvetica-Oblique'>\1</font>", value)


def furniture(canvas, document):
    canvas.setTitle("RAG Workflow Lab - supervisor briefing - 2 December 2026")
    canvas.setAuthor("RAG Workflow Lab")
    canvas.setFillColor(colors.HexColor(TEAL))
    canvas.setFont("Helvetica-Bold", 8)
    canvas.drawString(42, A4[1] - 24, "RAG WORKFLOW LAB  /  SUPERVISOR UPDATE")
    canvas.setFillColor(colors.HexColor(MUTED))
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(A4[0] - 42, A4[1] - 24, "02 DEC 2026")
    canvas.setStrokeColor(colors.HexColor("#D7E2E7"))
    canvas.line(42, 33, A4[0] - 42, 33)
    canvas.drawString(42, 20, "Development evidence | 16-minute explanation + 4-minute discussion")
    canvas.drawRightString(A4[0] - 42, 20, f"{document.page} / 3")


lines = (ROOT / "supervisor-brief.md").read_text().splitlines()
story, index = [], 0
while index < len(lines):
    line = lines[index].strip()
    if not line:
        index += 1
        continue
    if line == "<!-- pagebreak -->":
        story.append(PageBreak())
    elif line.startswith("# "):
        story.append(Paragraph(formatted(line[2:]), styles["h1"]))
    elif line.startswith("## "):
        story.append(Paragraph(formatted(line[3:]), styles["h2"]))
    elif line.startswith("|"):
        rows = []
        while index < len(lines) and lines[index].startswith("|"):
            cells = [item.strip() for item in lines[index].strip("|").split("|")]
            if not all(re.fullmatch(r":?-+:?", item) for item in cells):
                rows.append([Paragraph(formatted(item), styles["head" if not rows else "cell"]) for item in cells])
            index += 1
        widths = [WIDTH * .39, WIDTH * .61] if len(rows[0]) == 2 else [WIDTH * .48, WIDTH * .26, WIDTH * .26]
        table = Table(rows, colWidths=widths, repeatRows=1, hAlign=TA_LEFT)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(INK)),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#F0F6F7"), colors.white]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LINEBELOW", (0, 0), (-1, 0), .6, colors.HexColor(TEAL)),
        ]))
        story.extend([table, Spacer(1, 8)])
        continue
    elif line.startswith("- ") or re.match(r"^\d+\. ", line):
        bullet, text = ("-", line[2:]) if line.startswith("- ") else line.split(" ", 1)
        story.append(Paragraph(formatted(text), styles["list"], bulletText=bullet))
    else:
        paragraph = [line]
        while index + 1 < len(lines) and lines[index + 1].strip() and not lines[index + 1].startswith(("#", "|", "- ", "<!--")):
            index += 1
            paragraph.append(lines[index].strip())
        story.append(Paragraph(formatted(" ".join(paragraph)), styles["body"]))
    index += 1

output = ROOT / "supervisor-brief.pdf"
SimpleDocTemplate(str(output), pagesize=A4, leftMargin=42, rightMargin=42, topMargin=46, bottomMargin=44).build(
    story, onFirstPage=furniture, onLaterPages=furniture,
)
pages = len(PdfReader(output).pages)
assert pages == 3, f"Expected three pages, got {pages}; shorten the content before delivery."
print(f"Created {output.name}: {pages} pages")
