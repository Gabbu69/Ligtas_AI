"""Build the editable APA 7 LIGTAS-AI thesis manuscript.

Design system
-------------
Base preset: ``narrative_proposal``.
Named override: ``apa7_academic``.  The override intentionally replaces the
base preset's Calibri, blue headings, 1.333 spacing, and colored page
furniture with US Letter paper, one-inch margins, Times New Roman 12 pt,
double spacing, 0.5-inch first-line indents, black APA-style headings, and a
top-right PAGE field.  ``apa7_table_text`` is the sole compact exception: 9 pt
Times New Roman, single-spaced, used only inside wide evidence/schema tables.

First-page pattern: an academic adaptation of ``editorial_cover`` with a
centered title stack and generous whitespace, but no decorative color or rule.
"""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
ACADEMIC = ROOT / "academic"
BUILD = ROOT / "artifacts" / "build"
DEFAULT_OUTPUT = BUILD / "LIGTAS-AI-Thesis-Manuscript-raw.docx"

PAGE_WIDTH_DXA = 12240
PAGE_HEIGHT_DXA = 15840
CONTENT_WIDTH_DXA = 9360
TABLE_INDENT_DXA = 120
BLACK = "000000"
LIGHT_GRAY = "EDEDED"
MID_GRAY = "666666"

TABLE_COUNT = 0
FIGURE_COUNT = 0


def clean_text(value: str) -> str:
    """Normalize typography for stable Word/LibreOffice rendering."""
    if "RRF(d)" in value and "\\sum" in value:
        return "RRF(d) = sum over r in R of 1 / (k + r(d))"
    replacements = {
        "\u00a0": " ",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": " - ",
        "\u2212": "-",
        "\u2192": "->",
        "\u2190": "<-",
        "\u2194": "<->",
        "\u2264": "<=",
        "\u2265": ">=",
        "\u00d7": "x",
        "\u00b7": " | ",
        "\u03b1": "alpha",
        "\u221e": "infinity",
        "\u2026": "...",
    }
    for old, new in replacements.items():
        value = value.replace(old, new)
    value = value.replace("\\alpha", "alpha")
    value = value.replace("<br/>", " / ").replace("<br>", " / ")
    value = re.sub(r"\\\((.*?)\\\)", r"\1", value)
    value = re.sub(r"\\\[(.*?)\\\]", r"\1", value)
    return re.sub(r"[ \t]+", " ", value).strip()


def set_font(run, *, size: float = 12, bold: bool | None = None,
             italic: bool | None = None, name: str = "Times New Roman",
             color: str = BLACK) -> None:
    run.font.name = name
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def set_style_font(style, *, size: float = 12, bold: bool = False,
                   italic: bool = False, name: str = "Times New Roman",
                   color: str = BLACK) -> None:
    style.font.name = name
    style._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), name)
    style._element.get_or_add_rPr().rFonts.set(qn("w:hAnsi"), name)
    style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor.from_string(color)


def set_outline_level(style, level: int) -> None:
    ppr = style._element.get_or_add_pPr()
    existing = ppr.find(qn("w:outlineLvl"))
    if existing is None:
        existing = OxmlElement("w:outlineLvl")
        ppr.append(existing)
    existing.set(qn("w:val"), str(level))


def configure_styles(doc: Document) -> None:
    styles = doc.styles
    normal = styles["Normal"]
    set_style_font(normal)
    fmt = normal.paragraph_format
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt.left_indent = Inches(0)
    fmt.right_indent = Inches(0)
    fmt.first_line_indent = Inches(0.5)
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing_rule = WD_LINE_SPACING.DOUBLE

    title = styles["Title"]
    set_style_font(title, bold=True)
    title.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.first_line_indent = Inches(0)
    title.paragraph_format.space_before = Pt(0)
    title.paragraph_format.space_after = Pt(0)
    title.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE

    heading_specs = {
        "Heading 1": (True, False, WD_ALIGN_PARAGRAPH.CENTER, 18, 12, True, 0),
        "Heading 2": (True, False, WD_ALIGN_PARAGRAPH.CENTER, 12, 0, False, 1),
        "Heading 3": (True, False, WD_ALIGN_PARAGRAPH.LEFT, 12, 0, False, 2),
        "Heading 4": (True, True, WD_ALIGN_PARAGRAPH.LEFT, 12, 0, False, 3),
    }
    for name, (bold, italic, align, before, after, page_break, level) in heading_specs.items():
        style = styles[name]
        set_style_font(style, bold=bold, italic=italic)
        pf = style.paragraph_format
        pf.alignment = align
        pf.first_line_indent = Inches(0)
        pf.left_indent = Inches(0)
        pf.right_indent = Inches(0)
        pf.space_before = Pt(before)
        pf.space_after = Pt(after)
        pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        pf.keep_with_next = True
        pf.page_break_before = page_break
        set_outline_level(style, level)

    if "APA Block Quote" not in styles:
        block = styles.add_style("APA Block Quote", WD_STYLE_TYPE.PARAGRAPH)
    else:
        block = styles["APA Block Quote"]
    set_style_font(block, italic=True)
    block.paragraph_format.left_indent = Inches(0.5)
    block.paragraph_format.right_indent = Inches(0)
    block.paragraph_format.first_line_indent = Inches(0)
    block.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    block.paragraph_format.space_before = Pt(0)
    block.paragraph_format.space_after = Pt(0)

    if "APA Reference" not in styles:
        ref = styles.add_style("APA Reference", WD_STYLE_TYPE.PARAGRAPH)
    else:
        ref = styles["APA Reference"]
    set_style_font(ref)
    ref.paragraph_format.left_indent = Inches(0.5)
    ref.paragraph_format.first_line_indent = Inches(-0.5)
    ref.paragraph_format.space_before = Pt(0)
    ref.paragraph_format.space_after = Pt(0)
    ref.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE

    for name in ("Table Caption", "Figure Caption"):
        if name not in styles:
            caption = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        else:
            caption = styles[name]
        set_style_font(caption)
        caption.paragraph_format.first_line_indent = Inches(0)
        caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        caption.paragraph_format.space_before = Pt(12)
        caption.paragraph_format.space_after = Pt(0)
        caption.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        caption.paragraph_format.keep_with_next = True

    if "APA Table Note" not in styles:
        note = styles.add_style("APA Table Note", WD_STYLE_TYPE.PARAGRAPH)
    else:
        note = styles["APA Table Note"]
    set_style_font(note, size=10, italic=True)
    note.paragraph_format.first_line_indent = Inches(0)
    note.paragraph_format.space_before = Pt(4)
    note.paragraph_format.space_after = Pt(4)
    note.paragraph_format.line_spacing = 1.0

    for name in ("APA List Bullet", "APA List Number"):
        if name not in styles:
            list_style = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        else:
            list_style = styles[name]
        set_style_font(list_style)
        list_style.paragraph_format.first_line_indent = Inches(0)
        list_style.paragraph_format.left_indent = Inches(0.5)
        list_style.paragraph_format.space_before = Pt(0)
        list_style.paragraph_format.space_after = Pt(0)
        list_style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE


def configure_sections(doc: Document) -> None:
    for section in doc.sections:
        section.page_width = Inches(8.5)
        section.page_height = Inches(11)
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        section.header_distance = Inches(0.5)
        section.footer_distance = Inches(0.5)


def add_field(paragraph, instruction: str, placeholder: str = "") -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    begin.set(qn("w:dirty"), "true")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    run._r.extend([begin, instr, separate])
    if placeholder:
        text_run = paragraph.add_run(placeholder)
        set_font(text_run)
    end_run = paragraph.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    end_run._r.append(end)


def set_update_fields(doc: Document) -> None:
    settings = doc.settings._element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")


def configure_header(doc: Document) -> None:
    for section in doc.sections:
        p = section.header.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        add_field(p, " PAGE ", "1")
        for run in p.runs:
            set_font(run)


def add_inline(paragraph, text: str, *, size: float = 12,
               table_mode: bool = False) -> None:
    text = clean_text(text)
    # Preserve readable external links while removing Markdown syntax.
    def link_repl(match: re.Match[str]) -> str:
        label, target = match.group(1), match.group(2)
        return f"{label} ({target})" if target.startswith("http") else label

    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_repl, text)
    token_re = re.compile(r"(\*\*.+?\*\*|(?<!\*)\*[^*]+?\*(?!\*)|`[^`]+`)")
    for token in token_re.split(text):
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_font(run, size=size, bold=True)
        elif token.startswith("*") and token.endswith("*"):
            run = paragraph.add_run(token[1:-1])
            set_font(run, size=size, italic=True)
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_font(run, size=max(8.5, size - 1), name="Courier New")
        else:
            run = paragraph.add_run(token)
            set_font(run, size=size)
    if table_mode:
        paragraph.paragraph_format.first_line_indent = Inches(0)


def ensure_numbering(doc: Document) -> tuple[int, int]:
    numbering = doc.part.numbering_part.element
    existing_abs = [int(e.get(qn("w:abstractNumId"))) for e in numbering.findall(qn("w:abstractNum"))]
    existing_num = [int(e.get(qn("w:numId"))) for e in numbering.findall(qn("w:num"))]
    next_abs = max(existing_abs, default=0) + 1
    next_num = max(existing_num, default=0) + 1

    def make_abstract(abs_id: int, fmt: str, text: str, font: str | None = None) -> None:
        abstract = OxmlElement("w:abstractNum")
        abstract.set(qn("w:abstractNumId"), str(abs_id))
        multi = OxmlElement("w:multiLevelType")
        multi.set(qn("w:val"), "singleLevel")
        abstract.append(multi)
        lvl = OxmlElement("w:lvl")
        lvl.set(qn("w:ilvl"), "0")
        start = OxmlElement("w:start")
        start.set(qn("w:val"), "1")
        num_fmt = OxmlElement("w:numFmt")
        num_fmt.set(qn("w:val"), fmt)
        lvl_text = OxmlElement("w:lvlText")
        lvl_text.set(qn("w:val"), text)
        suff = OxmlElement("w:suff")
        suff.set(qn("w:val"), "tab")
        ppr = OxmlElement("w:pPr")
        tabs = OxmlElement("w:tabs")
        tab = OxmlElement("w:tab")
        tab.set(qn("w:val"), "num")
        tab.set(qn("w:pos"), "720")
        tabs.append(tab)
        ind = OxmlElement("w:ind")
        ind.set(qn("w:left"), "720")
        ind.set(qn("w:hanging"), "360")
        spacing = OxmlElement("w:spacing")
        spacing.set(qn("w:before"), "0")
        spacing.set(qn("w:after"), "0")
        spacing.set(qn("w:line"), "480")
        spacing.set(qn("w:lineRule"), "auto")
        ppr.extend([tabs, ind, spacing])
        lvl.extend([start, num_fmt, lvl_text, suff, ppr])
        if font:
            rpr = OxmlElement("w:rPr")
            rfonts = OxmlElement("w:rFonts")
            rfonts.set(qn("w:ascii"), font)
            rfonts.set(qn("w:hAnsi"), font)
            rpr.append(rfonts)
            lvl.append(rpr)
        abstract.append(lvl)
        # OOXML requires every abstractNum definition to precede every num
        # instance. Word otherwise misreads later definitions and can render a
        # bullet list as a continuation of the document's decimal list.
        first_num = numbering.find(qn("w:num"))
        if first_num is None:
            numbering.append(abstract)
        else:
            numbering.insert(numbering.index(first_num), abstract)

    def make_num(num_id: int, abs_id: int) -> None:
        num = OxmlElement("w:num")
        num.set(qn("w:numId"), str(num_id))
        ref = OxmlElement("w:abstractNumId")
        ref.set(qn("w:val"), str(abs_id))
        num.append(ref)
        numbering.append(num)

    make_abstract(next_abs, "bullet", "\u2022", "Symbol")
    make_num(next_num, next_abs)
    bullet_id = next_num
    make_abstract(next_abs + 1, "decimal", "%1.")
    make_num(next_num + 1, next_abs + 1)
    return bullet_id, next_num + 1


def restart_numbering(doc: Document, base_num_id: int) -> int:
    """Create a fresh level-zero numbering instance that starts at one."""
    numbering = doc.part.numbering_part.element
    base = next(
        (node for node in numbering.findall(qn("w:num"))
         if int(node.get(qn("w:numId"))) == base_num_id),
        None,
    )
    if base is None:
        raise ValueError(f"Numbering definition {base_num_id} does not exist")
    abstract_ref = base.find(qn("w:abstractNumId"))
    if abstract_ref is None:
        raise ValueError(f"Numbering definition {base_num_id} has no abstract reference")
    next_num_id = max(
        (int(node.get(qn("w:numId"))) for node in numbering.findall(qn("w:num"))),
        default=0,
    ) + 1
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), str(next_num_id))
    ref = OxmlElement("w:abstractNumId")
    ref.set(qn("w:val"), abstract_ref.get(qn("w:val")))
    override = OxmlElement("w:lvlOverride")
    override.set(qn("w:ilvl"), "0")
    start = OxmlElement("w:startOverride")
    start.set(qn("w:val"), "1")
    override.append(start)
    num.extend([ref, override])
    numbering.append(num)
    return next_num_id


def apply_num(paragraph, num_id: int) -> None:
    ppr = paragraph._p.get_or_add_pPr()
    numpr = ppr.find(qn("w:numPr"))
    if numpr is None:
        numpr = OxmlElement("w:numPr")
        ppr.append(numpr)
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    numid = OxmlElement("w:numId")
    numid.set(qn("w:val"), str(num_id))
    numpr.extend([ilvl, numid])


def add_list_item(doc: Document, text: str, num_id: int, *, numbered: bool) -> None:
    style = "APA List Number" if numbered else "APA List Bullet"
    p = doc.add_paragraph(style=style)
    apply_num(p, num_id)
    add_inline(p, text)


def set_cell_margins(cell, top: int = 80, start: int = 120,
                     bottom: int = 80, end: int = 120) -> None:
    tc = cell._tc
    tcpr = tc.get_or_add_tcPr()
    tc_mar = tcpr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tcpr.append(tc_mar)
    for side, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{side}"))
        if node is None:
            node = OxmlElement(f"w:{side}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_shading(cell, fill: str) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    shd = tcpr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcpr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, width: int) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    tcw = tcpr.find(qn("w:tcW"))
    if tcw is None:
        tcw = OxmlElement("w:tcW")
        tcpr.append(tcw)
    tcw.set(qn("w:w"), str(width))
    tcw.set(qn("w:type"), "dxa")


def mark_header_row(row) -> None:
    trpr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    trpr.append(header)


def set_table_geometry(table, widths: Sequence[int]) -> None:
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tblpr = table._tbl.tblPr
    tblw = tblpr.find(qn("w:tblW"))
    if tblw is None:
        tblw = OxmlElement("w:tblW")
        tblpr.append(tblw)
    tblw.set(qn("w:w"), str(sum(widths)))
    tblw.set(qn("w:type"), "dxa")
    tblind = tblpr.find(qn("w:tblInd"))
    if tblind is None:
        tblind = OxmlElement("w:tblInd")
        tblpr.append(tblind)
    tblind.set(qn("w:w"), str(TABLE_INDENT_DXA))
    tblind.set(qn("w:type"), "dxa")
    layout = tblpr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tblpr.append(layout)
    layout.set(qn("w:type"), "fixed")
    borders = tblpr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tblpr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = borders.find(qn(f"w:{edge}"))
        if element is None:
            element = OxmlElement(f"w:{edge}")
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:color"), "808080")
    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)
    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            set_cell_width(cell, widths[min(idx, len(widths) - 1)])
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def allocate_widths(rows: Sequence[Sequence[str]]) -> list[int]:
    cols = max(len(row) for row in rows)
    weights = []
    for c in range(cols):
        lengths = [min(120, len(clean_text(row[c]))) for row in rows if c < len(row)]
        weights.append(max(8.0, math.sqrt(max(lengths, default=8)) * 2.6))
    total = sum(weights)
    widths = [max(700, round(CONTENT_WIDTH_DXA * w / total)) for w in weights]
    delta = CONTENT_WIDTH_DXA - sum(widths)
    widths[-1] += delta
    return widths


def caption_title(context: str, headers: Sequence[str]) -> str:
    context = clean_text(context)
    context = re.sub(r"^\d+\.\s*", "", context)
    joined = " ".join(headers).lower()
    known = {
        "locked split": "Planned Benchmark Split by Canonical Intent",
        "corpus and benchmark audit": "Planned and Observed Corpus and Benchmark Audit",
        "rq1: retrieval effectiveness": "Retrieval Effectiveness by System",
        "rq2: language effects": "Retrieval Effectiveness by Language",
        "rq3: abstention and safety routing": "Selective Answering and Safety Routing Results",
        "rq4: citation quality": "Citation Quality Results",
        "rq5: typo robustness": "Typographical Noise Robustness Results",
        "rq6: resource feasibility": "Target-Laptop Resource Feasibility",
        "evidence matrix": "Literature Evidence Matrix",
        "literature-driven design decisions": "Literature-Driven Design Decisions",
        "risk register": "Project Risk Register",
        "installation acceptance record": "Installation Acceptance Record",
        "data protection plan": "Reviewer and Research Data Protection Plan",
        "application safety case": "Application Safety Controls",
        "deviation log template": "Deviation Log Template",
    }
    if "confirmatory contrast" in joined:
        return "Confirmatory MRR Contrast"
    if "omnibus test" in joined:
        return "Language-Effect Omnibus Test"
    if "actual class" in joined:
        return "Response-State Confusion Matrix"
    if "runtime context" in joined:
        return "Recorded Runtime Context"
    if "split" in joined and "answerable" in joined:
        return "Planned Benchmark Split by Canonical Intent"
    if "week" in joined and "focus" in joined and "deliverables" in joined:
        return "Twelve-Week Thesis Delivery Plan"
    for key, value in known.items():
        if key in context.lower():
            return value
    if context:
        return context[:100]
    return "Research Data Summary"


def add_caption(doc: Document, kind: str, title: str) -> None:
    global TABLE_COUNT, FIGURE_COUNT
    if kind == "Table":
        TABLE_COUNT += 1
        number = TABLE_COUNT
        style = "Table Caption"
    else:
        FIGURE_COUNT += 1
        number = FIGURE_COUNT
        style = "Figure Caption"
    p = doc.add_paragraph(style=style)
    r = p.add_run(f"{kind} {number}. ")
    set_font(r, bold=True)
    r = p.add_run(clean_text(title))
    set_font(r, italic=True)


def add_markdown_table(doc: Document, rows: Sequence[Sequence[str]], context: str) -> None:
    if not rows:
        return
    headers = rows[0]
    add_caption(doc, "Table", caption_title(context, headers))
    cols = max(len(row) for row in rows)
    table = doc.add_table(rows=len(rows), cols=cols)
    widths = allocate_widths(rows)
    set_table_geometry(table, widths)
    mark_header_row(table.rows[0])
    for r_idx, row in enumerate(rows):
        for c_idx in range(cols):
            cell = table.cell(r_idx, c_idx)
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.first_line_indent = Inches(0)
            add_inline(p, row[c_idx] if c_idx < len(row) else "", size=9, table_mode=True)
            if r_idx == 0:
                set_cell_shading(cell, LIGHT_GRAY)
                for run in p.runs:
                    run.bold = True
            if c_idx == 0 and r_idx > 0:
                for run in p.runs:
                    run.bold = True
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(0)
    spacer.paragraph_format.line_spacing = 1.0


def parse_table(lines: list[str], start: int) -> tuple[list[list[str]], int]:
    rows: list[list[str]] = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        cells = [clean_text(cell) for cell in lines[i].strip().strip("|").split("|")]
        if not all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells):
            rows.append(cells)
        i += 1
    return rows, i


def add_paragraph_text(doc: Document, text: str, *, style: str | None = None,
                       centered: bool = False) -> None:
    p = doc.add_paragraph(style=style)
    if centered:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Inches(0)
    add_inline(p, text)


def add_markdown(doc: Document, path: Path, bullet_id: int, number_id: int,
                 *, skip_first_heading: bool = False, stop_heading: str | None = None,
                 heading_shift: int = 0, references_mode: bool = False) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    i = 0
    first_heading_skipped = False
    context = ""
    paragraph_buffer: list[str] = []
    in_code = False
    equation_buffer: list[str] = []
    active_number_id: int | None = None

    def flush_paragraph() -> None:
        nonlocal paragraph_buffer
        if not paragraph_buffer:
            return
        text = clean_text(" ".join(x.strip() for x in paragraph_buffer))
        paragraph_buffer = []
        if text:
            style = "APA Reference" if references_mode else None
            add_paragraph_text(doc, text, style=style)

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()
        if stripped.startswith("```"):
            flush_paragraph()
            active_number_id = None
            in_code = not in_code
            i += 1
            continue
        if in_code:
            i += 1
            continue
        if stripped == "\\[":
            flush_paragraph()
            active_number_id = None
            equation_buffer = []
            i += 1
            while i < len(lines) and lines[i].strip() != "\\]":
                equation_buffer.append(lines[i].strip())
                i += 1
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Inches(0)
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
            r = p.add_run(clean_text(" ".join(equation_buffer)))
            set_font(r, name="Cambria Math")
            i += 1
            continue
        heading = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if heading:
            flush_paragraph()
            active_number_id = None
            level = len(heading.group(1))
            text = clean_text(heading.group(2))
            if stop_heading and text == stop_heading:
                return
            if skip_first_heading and not first_heading_skipped:
                first_heading_skipped = True
                i += 1
                continue
            mapped = min(4, max(1, level + heading_shift))
            p = doc.add_paragraph(text, style=f"Heading {mapped}")
            context = text
            i += 1
            continue
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|"):
            flush_paragraph()
            active_number_id = None
            rows, i = parse_table(lines, i)
            add_markdown_table(doc, rows, context)
            continue
        bullet = re.match(r"^[-*]\s+(.+)$", stripped)
        numbered = re.match(r"^\d+[.)]\s+(.+)$", stripped)
        if bullet:
            flush_paragraph()
            active_number_id = None
            add_list_item(doc, bullet.group(1), bullet_id, numbered=False)
            i += 1
            continue
        if numbered:
            flush_paragraph()
            if active_number_id is None:
                active_number_id = restart_numbering(doc, number_id)
            add_list_item(doc, numbered.group(1), active_number_id, numbered=True)
            i += 1
            continue
        if stripped.startswith(">"):
            flush_paragraph()
            active_number_id = None
            p = doc.add_paragraph(style="APA Block Quote")
            add_inline(p, stripped.lstrip("> "))
            i += 1
            continue
        if not stripped or stripped == "---":
            flush_paragraph()
            i += 1
            continue
        if not paragraph_buffer:
            active_number_id = None
        paragraph_buffer.append(stripped.rstrip("  "))
        i += 1
    flush_paragraph()


def add_title_page(doc: Document) -> None:
    for _ in range(3):
        p = doc.add_paragraph()
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    p = doc.add_paragraph(style="Title")
    add_inline(p, "LIGTAS-AI: Selective Hybrid Retrieval for Citation-Grounded English-Filipino-Taglish Disaster Preparedness on Resource-Constrained Computers")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for text in (
        "A Thesis Presented to the Faculty of [COLLEGE / DEPARTMENT]",
        "[INSTITUTION]",
        "",
        "In Partial Fulfillment of the Requirements for the Degree",
        "[DEGREE PROGRAM]",
        "",
        "by",
        "[RESEARCHER NAME]",
        "",
        "Adviser: [ADVISER NAME AND CREDENTIALS]",
        "Submission date: [MONTH YEAR]",
    ):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Inches(0)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        if text:
            r = p.add_run(text)
            set_font(r, bold=text.startswith("[") and text.endswith("]"))
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    r = p.add_run("Academic integrity status: Chapters 4-5 remain explicitly PENDING until the locked experiment and reviewer protocol are completed.")
    set_font(r, size=10, italic=True, color=MID_GRAY)
    doc.add_page_break()


def add_front_matter(doc: Document, bullet_id: int, number_id: int) -> None:
    source = (ACADEMIC / "thesis.md").read_text(encoding="utf-8")
    start = source.index("## Approval Sheet")
    end = source.index("# Chapter 1")
    temp = BUILD / "front-matter.md"
    temp.write_text(source[start:end], encoding="utf-8")
    add_markdown(doc, temp, bullet_id, number_id, heading_shift=-1)

    p = doc.add_paragraph("Table of Contents", style="Heading 1")
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    add_field(p, ' TOC \\o "1-4" \\h \\z \\u ', "Update fields in Word (Ctrl+A, F9) if page numbers are stale.")

    p = doc.add_paragraph("List of Tables", style="Heading 1")
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    add_field(p, ' TOC \\h \\z \\t "Table Caption,1" ', "Update fields in Word (Ctrl+A, F9).")

    p = doc.add_paragraph("List of Figures", style="Heading 1")
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Inches(0)
    add_field(p, ' TOC \\h \\z \\t "Figure Caption,1" ', "Update fields in Word (Ctrl+A, F9).")


def add_main_thesis(doc: Document, bullet_id: int, number_id: int) -> None:
    source = (ACADEMIC / "thesis.md").read_text(encoding="utf-8")
    start = source.index("# Chapter 1")
    temp = BUILD / "main-thesis.md"
    temp.write_text(source[start:], encoding="utf-8")
    add_markdown(
        doc,
        temp,
        bullet_id,
        number_id,
        stop_heading="Appendices Included by Reference",
    )


def add_references(doc: Document, bullet_id: int, number_id: int) -> None:
    doc.add_paragraph("References", style="Heading 1")
    lines = (ACADEMIC / "references.md").read_text(encoding="utf-8").splitlines()
    in_refs = False
    paragraph: list[str] = []

    def flush() -> None:
        nonlocal paragraph
        if paragraph:
            add_paragraph_text(doc, " ".join(paragraph), style="APA Reference")
            paragraph = []

    for line in lines:
        stripped = line.strip()
        if stripped == "## APA 7 source list":
            in_refs = True
            continue
        if stripped == "## Operational links cited in safety and manuals":
            flush()
            break
        if not in_refs:
            continue
        if not stripped:
            flush()
        elif not stripped.startswith("#") and not stripped.startswith("This list supports"):
            paragraph.append(stripped)
    flush()


def add_appendix(doc: Document, letter: str, title: str, source: Path,
                 bullet_id: int, number_id: int) -> None:
    doc.add_paragraph(f"Appendix {letter}: {title}", style="Heading 1")
    add_markdown(doc, source, bullet_id, number_id, skip_first_heading=True, heading_shift=-1)


def load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if draw.textbbox((0, 0), trial, font=font)[2] <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_box(draw, xy, title: str, lines: Iterable[str], *, fill: str = "#F3F3F3") -> None:
    x1, y1, x2, y2 = xy
    draw.rounded_rectangle(xy, radius=18, fill=fill, outline="#111111", width=3)
    title_font = load_font(34, bold=True)
    body_font = load_font(27)
    draw.text((x1 + 28, y1 + 22), title, font=title_font, fill="#000000")
    y = y1 + 78
    for item in lines:
        for idx, line in enumerate(wrap(draw, item, body_font, x2 - x1 - 70)):
            prefix = "- " if idx == 0 else "  "
            draw.text((x1 + 30, y), prefix + line, font=body_font, fill="#111111")
            y += 38
        y += 8


def arrow(draw, start: tuple[int, int], end: tuple[int, int]) -> None:
    draw.line([start, end], fill="#111111", width=6)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    length = 24
    spread = 0.55
    left = (end[0] - length * math.cos(angle - spread), end[1] - length * math.sin(angle - spread))
    right = (end[0] - length * math.cos(angle + spread), end[1] - length * math.sin(angle + spread))
    draw.polygon([end, left, right], fill="#111111")


def create_architecture_figure(path: Path) -> None:
    image = Image.new("RGB", (2200, 1100), "white")
    draw = ImageDraw.Draw(image)
    title_font = load_font(46, bold=True)
    draw.text((70, 45), "LIGTAS-AI Offline Architecture", font=title_font, fill="#000000")
    draw_box(draw, (70, 145, 620, 970), "Official Sources", [
        "PAGASA static learning materials",
        "PHIVOLCS static preparedness material",
        "NDRRMC/OCD plans and guidance",
        "Versioned manifest: URL, dates, rights, SHA-256",
    ], fill="#EAF5FA")
    draw_box(draw, (820, 145, 1370, 970), "One-Time Build", [
        "Page/heading-aware parsing",
        "Sentence-bounded chunks",
        "SQLite FTS5/BM25 index",
        "Quantized E5 passage vectors",
        "Stable source and location IDs",
    ])
    draw_box(draw, (1570, 145, 2130, 970), "Local Query Path", [
        "Safety router before retrieval",
        "BM25 + dense top-50",
        "RRF fusion (k = 60)",
        "Calibrated answerability gate",
        "At most two evidence sentences",
        "Answered, abstained, or safety_redirect",
    ], fill="#EEF6E9")
    arrow(draw, (620, 555), (820, 555))
    arrow(draw, (1370, 555), (1570, 555))
    image.save(path, dpi=(300, 300))


def create_data_flow_figure(path: Path) -> None:
    image = Image.new("RGB", (2200, 1150), "white")
    draw = ImageDraw.Draw(image)
    title_font = load_font(46, bold=True)
    draw.text((70, 45), "Research Input-Process-Output-Evaluation Flow", font=title_font, fill="#000000")
    boxes = [
        ((60, 180, 480, 650), "Inputs", ["Frozen official corpus", "120 intents x 3 languages", "Reviewer gold evidence", "Hardware constraints"]),
        ((610, 180, 1030, 650), "Process", ["Parse and chunk", "Sparse + dense retrieval", "RRF and safety routing", "Gate and citation validation"]),
        ((1160, 180, 1580, 650), "Outputs", ["answered", "abstained", "safety_redirect", "Rankings and citations"]),
        ((1710, 180, 2130, 650), "Evaluation", ["Recall@5, MRR, nDCG@5", "Refusal + citation metrics", "Typo robustness", "Latency, RAM, disk"]),
    ]
    fills = ["#EAF5FA", "#F3F3F3", "#EEF6E9", "#FFF4E5"]
    for (xy, title, items), fill in zip(boxes, fills):
        draw_box(draw, xy, title, items, fill=fill)
    for left, right in zip(boxes, boxes[1:]):
        arrow(draw, (left[0][2], 415), (right[0][0], 415))
    draw_box(draw, (610, 820, 1580, 1060), "Feedback Boundary", [
        "Error taxonomy and recommendations inform only a future version.",
        "No post-test tuning alters the locked evaluation.",
    ], fill="#F5ECF9")
    arrow(draw, (1920, 650), (1430, 820))
    image.save(path, dpi=(300, 300))


def set_picture_alt_text(paragraph, description: str) -> None:
    for drawing in paragraph._p.findall(".//" + qn("w:drawing")):
        for docpr in drawing.findall(".//" + qn("wp:docPr")):
            docpr.set("descr", description)
            docpr.set("title", description)


def add_figure(doc: Document, image_path: Path, title: str, alt_text: str) -> None:
    add_caption(doc, "Figure", title)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Inches(0)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(str(image_path), width=Inches(6.5))
    set_picture_alt_text(p, alt_text)


def add_diagram_appendix(doc: Document, bullet_id: int, number_id: int) -> None:
    doc.add_paragraph("Appendix F: Technical Architecture and Research Data Flow", style="Heading 1")
    arch = BUILD / "architecture.png"
    flow = BUILD / "data-flow.png"
    create_architecture_figure(arch)
    create_data_flow_figure(flow)
    add_figure(
        doc,
        arch,
        "Offline System Architecture",
        "Three-stage LIGTAS-AI architecture: official sources flow into a one-time local index build and then an offline safety-first query path.",
    )
    add_paragraph_text(doc, "The serving path stays local after setup. Safety routing precedes the learned gate, sparse and dense branches share the same frozen chunks, and citation-validation failure produces abstention rather than an uncited answer.")
    add_figure(
        doc,
        flow,
        "Input-Process-Output-Evaluation Framework",
        "Research inputs pass through retrieval and safety processing to three response states and are evaluated with retrieval, refusal, citation, robustness, and resource measures.",
    )
    doc.add_paragraph("Architectural Invariants", style="Heading 2")
    invariants = [
        "Current official services are not queried as live answer dependencies.",
        "Safety routing precedes learned gating, and the gate cannot override a safety redirect.",
        "Sparse and dense branches use the same frozen chunks; RRF combines ranks rather than raw scores.",
        "Every returned sentence maps to an indexed sentence and exact source location.",
        "Citation-validation failure yields abstention, not an uncited answer.",
        "A future corpus, parser, model, or gate version requires a new evaluation.",
    ]
    invariant_num_id = restart_numbering(doc, number_id)
    for item in invariants:
        add_list_item(doc, item, invariant_num_id, numbered=True)


def add_manual_summary(doc: Document, bullet_id: int, number_id: int) -> None:
    doc.add_paragraph("Appendix G: User, Installation, and Developer Manual Summary", style="Heading 1")
    add_paragraph_text(doc, "The complete editable manuals are maintained in the academic/manuals directory. This appendix consolidates the defense-critical operating procedure and release invariants; it does not replace the tagged manuals.")

    doc.add_paragraph("User Workflow", style="Heading 2")
    user_workflow_num_id = restart_numbering(doc, number_id)
    for item in (
        "Open D:\\Projects\\LIGTAS-AI and run run.cmd; keep the local console open.",
        "Confirm the corpus version, source count, active retrieval mode, and offline-ready state.",
        "Ask one static preparedness question in English, Filipino, or Taglish without personal information.",
        "Interpret exactly one response state: answered includes one or two cited source sentences; abstained means indexed evidence is insufficient; safety_redirect points to current official or emergency channels.",
        "Inspect agency, document, page/section, excerpt, dates, and official link before treating an answer as educational guidance.",
        "Stop the application with Ctrl+C.",
    ):
        add_list_item(doc, item, user_workflow_num_id, numbered=True)

    doc.add_paragraph("Out-of-Scope Uses", style="Heading 2")
    for item in (
        "Live weather, alerts, hazard prediction, evacuation routing, and individualized location safety.",
        "Emergency dispatch, rescue decisions, medical diagnosis, or treatment.",
        "Any decision to ignore current instructions from PAGASA, PHIVOLCS, NDRRMC, local government, or Emergency 911.",
    ):
        add_list_item(doc, item, bullet_id, numbered=False)

    doc.add_paragraph("Installation and Offline Demonstration", style="Heading 2")
    installation_num_id = restart_numbering(doc, number_id)
    for item in (
        "From D:\\Projects\\LIGTAS-AI, run setup.cmd once with internet available for pinned CPU-only dependencies and optional model acquisition.",
        "Run verify.cmd and retain the first meaningful error if verification fails; do not launch simultaneous setup attempts on the 4 GB laptop.",
        "Run run.cmd, then verify /api/health at the printed 127.0.0.1 address.",
        "After a successful online setup, disconnect the network, restart the application, run the fixed smoke questions, and record the timestamp and outcome without private query text.",
        "Disclose lexical-only fallback if the dense model is unavailable; never label that run hybrid.",
    ):
        add_list_item(doc, item, installation_num_id, numbered=True)

    doc.add_paragraph("Developer and Release Invariants", style="Heading 2")
    rows = [
        ["Area", "Required invariant"],
        ["Serving", "Bind to 127.0.0.1; no remote dependency in offline-ready mode."],
        ["Responses", "answered always has citations; abstained and safety_redirect never contain an ordinary evidence answer."],
        ["Evidence", "Copy at most two complete source sentences; preserve negation and qualifications."],
        ["Data", "Do not commit raw PDFs, model binaries, indexes, reviewer identities, consent forms, or private query text."],
        ["Research", "Test access occurs only after corpus, code, model, gate, seeds, and checksums are frozen."],
        ["Release", "Record Git tag, versions, checksums, mode, threshold, limitations, and reproduction commands."],
    ]
    add_markdown_table(doc, rows, "Developer and Release Invariants")

    doc.add_paragraph("Public HTTP Contract", style="Heading 2")
    rows = [
        ["Interface", "Purpose", "Critical rule"],
        ["POST /api/query", "Returns one of three response states.", "Valid answered responses include at least one complete citation."],
        ["GET /api/sources", "Returns non-sensitive corpus metadata.", "No local paths or reviewer data."],
        ["GET /api/health", "Reports versions, active mode, model/index state, and offline readiness.", "Never claim offline-ready when a remote call is required."],
    ]
    add_markdown_table(doc, rows, "Public HTTP Contract")

    doc.add_paragraph("Low-Memory Operating Procedure", style="Heading 2")
    for item in (
        "Restart before a formal cold-start measurement and close nonessential memory-heavy applications.",
        "Run one application instance and one query at a time; never build the dense index while serving.",
        "Use batch size one for query inference and record every resource-target miss honestly.",
        "Preserve the active verified release before removing generated artifacts to recover disk space.",
    ):
        add_list_item(doc, item, bullet_id, numbered=False)


def add_status_note(doc: Document) -> None:
    doc.add_paragraph("Document Completion Status", style="Heading 1")
    p = doc.add_paragraph(style="APA Block Quote")
    add_inline(p, "This editable manuscript is a defense-draft package. Chapters 1-3 and the research instruments are complete as a protocol. Chapter 4 remains PENDING empirical execution, Chapter 5 remains provisional, reviewer consent and institutional ethics review remain PENDING, and title-page identity fields remain placeholders. These labels are deliberate research-integrity controls, not missing formatting.")


def audit_structure(doc: Document) -> None:
    section = doc.sections[0]
    assert round(section.page_width.inches, 2) == 8.5
    assert round(section.page_height.inches, 2) == 11.0
    assert all(round(m.inches, 2) == 1.0 for m in (
        section.top_margin, section.bottom_margin, section.left_margin, section.right_margin
    ))
    assert doc.styles["Normal"].font.name == "Times New Roman"
    assert doc.styles["Normal"].font.size.pt == 12
    assert any(p.style.name == "Heading 1" for p in doc.paragraphs)
    assert TABLE_COUNT >= 10
    assert FIGURE_COUNT == 2
    for table in doc.tables:
        assert table._tbl.tblPr.find(qn("w:tblW")) is not None
        assert table._tbl.tblPr.find(qn("w:tblInd")) is not None
        assert len(table._tbl.tblGrid) == len(table.columns)


def build(output: Path) -> None:
    BUILD.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    doc = Document()
    configure_sections(doc)
    configure_styles(doc)
    bullet_id, number_id = ensure_numbering(doc)
    configure_header(doc)
    set_update_fields(doc)

    props = doc.core_properties
    props.title = "LIGTAS-AI Thesis Manuscript"
    props.subject = "Offline citation-grounded multilingual disaster-preparedness information retrieval"
    props.keywords = "disaster preparedness, Filipino, Taglish, hybrid retrieval, abstention, citations"
    props.author = ""
    props.last_modified_by = ""
    props.comments = "Defense draft; pending labels are intentional."

    add_title_page(doc)
    add_front_matter(doc, bullet_id, number_id)
    add_main_thesis(doc, bullet_id, number_id)
    add_references(doc, bullet_id, number_id)
    add_appendix(doc, "A", "Registered Research and Evaluation Protocol", ACADEMIC / "research_protocol.md", bullet_id, number_id)
    add_appendix(doc, "B", "Corpus and Multilingual Benchmark Dataset Card", ACADEMIC / "dataset_card.md", bullet_id, number_id)
    add_appendix(doc, "C", "Ethics, Reviewer Validation, Privacy, and Safety Package", ACADEMIC / "ethics_and_review.md", bullet_id, number_id)
    add_appendix(doc, "D", "Literature Matrix and Gap Analysis", ACADEMIC / "literature_matrix.md", bullet_id, number_id)
    add_appendix(doc, "E", "Twelve-Week Delivery Plan", ACADEMIC / "timeline.md", bullet_id, number_id)
    add_diagram_appendix(doc, bullet_id, number_id)
    add_manual_summary(doc, bullet_id, number_id)
    add_status_note(doc)
    configure_sections(doc)
    audit_structure(doc)
    doc.save(output)
    print(f"Wrote {output}")
    print(f"Tables: {TABLE_COUNT}; figures: {FIGURE_COUNT}; paragraphs: {len(doc.paragraphs)}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build(args.output.resolve())


if __name__ == "__main__":
    main()
