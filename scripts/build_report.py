#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sinh báo cáo DOCX, PDF (WeasyPrint), Markdown từ report_content.BLOCKS."""
from __future__ import annotations

import html
import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from weasyprint import HTML

from report_content import BLOCKS, DATE_TEXT, REPO_URL, SHORT_TITLE, SUBTITLE, TITLE

ROOT = Path(__file__).resolve().parent.parent
OUT_BASE = ROOT / "BAO_CAO_DO_AN_NETWORK_PIVOTING_LAP_TRINH_MANG"
DOCX_PATH = OUT_BASE.with_suffix(".docx")
PDF_PATH = OUT_BASE.with_suffix(".pdf")
MD_PATH = OUT_BASE.with_suffix(".md")

NAVY = RGBColor(0x12, 0x3B, 0x63)
BLUE = RGBColor(0x1F, 0x4E, 0x79)
TEAL = RGBColor(0x0E, 0x7C, 0x6C)
GRAY = RGBColor(0x5B, 0x65, 0x73)
INK = RGBColor(0x1F, 0x29, 0x37)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

BODY_FONT = "Times New Roman"
HEAD_FONT = "Arial"
CODE_FONT = "Consolas"


# ---------------------------------------------------------------- helpers chung
def collapse_pagebreaks(blocks):
    out = []
    for b in blocks:
        if b[0] == "pagebreak" and out and out[-1][0] == "pagebreak":
            continue
        out.append(b)
    return out


def inline_tokens(text: str):
    """Tách **bold** và `code` thành list (kind, text)."""
    parts = re.split(r"(\*\*.+?\*\*|`[^`]+`)", text)
    for p in parts:
        if not p:
            continue
        if p.startswith("**") and p.endswith("**") and len(p) > 4:
            yield ("bold", p[2:-2])
        elif p.startswith("`") and p.endswith("`") and len(p) > 2:
            yield ("code", p[1:-1])
        else:
            yield ("plain", p)


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def inline_html(text: str) -> str:
    out = []
    for kind, val in inline_tokens(text):
        if kind == "bold":
            out.append(f"<strong>{esc(val)}</strong>")
        elif kind == "code":
            out.append(f"<code>{esc(val)}</code>")
        else:
            out.append(esc(val))
    return "".join(out)


# ---------------------------------------------------------------- DOCX helpers
def set_run_font(run, name=BODY_FONT, size=12, bold=None, italic=None, color=None):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def shade(cell_or_par, fill):
    el = cell_or_par._tc if hasattr(cell_or_par, "_tc") else cell_or_par._p
    pr = el.get_or_add_tcPr() if hasattr(cell_or_par, "_tc") else el.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pr.append(shd)


def paragraph_border(paragraph, color="0E9F8A", side="left", size="18"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    b = OxmlElement(f"w:{side}")
    b.set(qn("w:val"), "single")
    b.set(qn("w:sz"), size)
    b.set(qn("w:space"), "6")
    b.set(qn("w:color"), color)
    pBdr.append(b)
    pPr.append(pBdr)


def add_field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar"); begin.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr
    sep = OxmlElement("w:fldChar"); sep.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t"); t.text = placeholder
    end = OxmlElement("w:fldChar"); end.set(qn("w:fldCharType"), "end")
    for el in (begin, it, sep, t, end):
        run._r.append(el)


def add_rich(paragraph, text, size=12, color=None, bold_all=False, italic=False, font=BODY_FONT):
    for kind, val in inline_tokens(text):
        run = paragraph.add_run(val)
        if kind == "bold" or bold_all:
            set_run_font(run, font, size, bold=True, italic=italic, color=color)
        elif kind == "code":
            set_run_font(run, CODE_FONT, size - 1.2, color=RGBColor(0x0B, 0x5C, 0x8A))
        else:
            set_run_font(run, font, size, bold=False, italic=italic, color=color)


def set_table_borders(table, color="B7C7DA", sz="6"):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), sz); e.set(qn("w:space"), "0"); e.set(qn("w:color"), color)
        borders.append(e)
    tblPr.append(borders)


def set_cell_margins(table, top=70, bottom=70, left=90, right=90):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for k, v in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{k}"); el.set(qn("w:w"), str(v)); el.set(qn("w:type"), "dxa"); mar.append(el)
    tblPr.append(mar)


def add_docx_table(doc, spec):
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(spec.get("caption", ""))
    set_run_font(r, HEAD_FONT, 9.5, bold=True, color=NAVY)

    headers = spec["headers"]
    rows = spec["rows"]
    widths = spec.get("widths") or [15.5 / len(headers)] * len(headers)
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.allow_autofit = False
    set_table_borders(table)
    set_cell_margins(table)
    hdr = table.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    tblHeader = OxmlElement("w:tblHeader"); tblHeader.set(qn("w:val"), "true"); trPr.append(tblHeader)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        cell.width = Cm(widths[i])
        shade(cell, "123B63")
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        add_rich(p, h, size=9.5, color=WHITE, bold_all=True, font=HEAD_FONT)
    for ri, row in enumerate(rows):
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].width = Cm(widths[i])
            if ri % 2 == 1:
                shade(cells[i], "F2F6FB")
            p = cells[i].paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            add_rich(p, val, size=9.3)
    # ensure column widths
    for i, w in enumerate(widths):
        table.columns[i].width = Cm(w)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)


def add_docx_figure(doc, spec):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(str(ROOT / spec["path"]), width=Cm(15.6))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(8)
    r = cap.add_run(spec.get("caption", ""))
    set_run_font(r, HEAD_FONT, 9.3, italic=True, color=GRAY)


def add_docx_code(doc, spec):
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(6)
    cap.paragraph_format.space_after = Pt(2)
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(spec.get("caption", ""))
    set_run_font(r, HEAD_FONT, 9.3, bold=True, color=TEAL)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.25)
    p.paragraph_format.right_indent = Cm(0.1)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_together = True
    shade(p, "F4F6F9")
    paragraph_border(p, color="9FB3C8", side="left", size="18")
    lines = spec["text"].splitlines()
    for i, line in enumerate(lines):
        run = p.add_run(line if line else " ")
        set_run_font(run, CODE_FONT, 8.1, color=INK)
        if i < len(lines) - 1:
            run.add_break()


def add_docx_callout(doc, spec):
    label, text = spec
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table, color="9ED8CB")
    set_cell_margins(table, top=110, bottom=110, left=160, right=160)
    cell = table.rows[0].cells[0]
    cell.width = Cm(15.5)
    shade(cell, "EEF9F6")
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.25
    r = p.add_run(label + ": ")
    set_run_font(r, HEAD_FONT, 10, bold=True, color=TEAL)
    add_rich(p, text, size=10.2)
    sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(2)


def add_toc_field(doc):
    p = doc.add_paragraph()
    add_field(p, 'TOC \\o "1-3" \\h \\z \\u', "Mục lục sẽ được cập nhật khi mở trong Word (Ctrl+A → F9).")
    note = doc.add_paragraph()
    r = note.add_run("Ghi chú: nếu mục lục chưa hiện số trang, bấm Ctrl+A rồi F9 (hoặc chuột phải → Update Field).")
    set_run_font(r, HEAD_FONT, 9, italic=True, color=GRAY)
    note.paragraph_format.space_before = Pt(4)


def configure_docx_styles(doc):
    st = doc.styles["Normal"]
    st.font.name = BODY_FONT
    st.font.size = Pt(12)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    pf = st.paragraph_format
    pf.line_spacing = 1.38
    pf.space_after = Pt(6)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size, color, before, after in (
        ("Heading 1", 16, NAVY, 0, 10),
        ("Heading 2", 13, BLUE, 12, 6),
        ("Heading 3", 12, TEAL, 8, 4),
    ):
        s = doc.styles[name]
        s.font.name = HEAD_FONT
        s.font.size = Pt(size)
        s.font.bold = True
        s.font.color.rgb = color
        s.element.rPr.rFonts.set(qn("w:eastAsia"), HEAD_FONT)
        s.paragraph_format.space_before = Pt(before)
        s.paragraph_format.space_after = Pt(after)
        s.paragraph_format.keep_with_next = True
        s.paragraph_format.line_spacing = 1.18


def build_docx(blocks):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
    sec.left_margin = Cm(2.6); sec.right_margin = Cm(2.2)
    sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.2)
    sec.different_first_page_header_footer = True

    # header / footer
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run(SHORT_TITLE)
    set_run_font(hr, HEAD_FONT, 8.5, italic=True, color=GRAY)
    paragraph_border(hp, color="B7C7DA", side="bottom", size="4")
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run("Trang ")
    set_run_font(fr, HEAD_FONT, 9, color=GRAY)
    add_field(fp, "PAGE", "1")
    fr2 = fp.add_run(" / ")
    set_run_font(fr2, HEAD_FONT, 9, color=GRAY)
    add_field(fp, "NUMPAGES", "1")

    configure_docx_styles(doc)
    doc.core_properties.title = TITLE
    doc.core_properties.subject = "Đồ án môn Lập trình mạng"
    doc.core_properties.author = "Sinh viên thực hiện"
    doc.core_properties.keywords = "network pivoting, lateral movement, HTTP tunnel, CONNECT, C2, multiplexing"
    # auto update fields when opening
    settings = doc.settings.element
    uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true"); settings.append(uf)

    # ---------------- COVER
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("TRƯỜNG ĐẠI HỌC [TÊN TRƯỜNG]"); set_run_font(r, HEAD_FONT, 12.5, bold=True, color=INK)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("KHOA [TÊN KHOA] — BỘ MÔN MẠNG MÁY TÍNH"); set_run_font(r, HEAD_FONT, 11.5, bold=True, color=INK)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("HỌC PHẦN: LẬP TRÌNH MẠNG"); set_run_font(r, HEAD_FONT, 11.5, bold=True, color=GRAY)

    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("BÁO CÁO ĐỒ ÁN CUỐI KỲ"); set_run_font(r, HEAD_FONT, 15, bold=True, color=TEAL)

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(20); p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.line_spacing = 1.28
    r = p.add_run(TITLE); set_run_font(r, HEAD_FONT, 19, bold=True, color=NAVY)

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(28)
    r = p.add_run(SUBTITLE); set_run_font(r, BODY_FONT, 12, italic=True, color=GRAY)

    info = [
        ("Sinh viên thực hiện", "[Họ và tên] — MSSV: [.........]"),
        ("Lớp", "[.........]"),
        ("Giảng viên hướng dẫn", "[.........]"),
        ("Mã nguồn tham chiếu", REPO_URL),
    ]
    table = doc.add_table(rows=0, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for k, v in info:
        cells = table.add_row().cells
        cells[0].width = Cm(4.6); cells[1].width = Cm(10.6)
        p0 = cells[0].paragraphs[0]; p0.paragraph_format.space_after = Pt(2)
        r0 = p0.add_run(k + ":"); set_run_font(r0, BODY_FONT, 11, bold=True, color=INK)
        p1 = cells[1].paragraphs[0]; p1.paragraph_format.space_after = Pt(2)
        r1 = p1.add_run(v); set_run_font(r1, BODY_FONT, 11, color=INK)
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(DATE_TEXT); set_run_font(r, BODY_FONT, 11.5, italic=True, color=INK)
    doc.add_page_break()

    # ---------------- BODY
    blocks = collapse_pagebreaks(blocks)
    for i, (kind, payload) in enumerate(blocks):
        if kind == "pagebreak":
            doc.add_page_break()
        elif kind == "h1":
            doc.add_heading(payload, level=1)
        elif kind == "h2":
            doc.add_heading(payload, level=2)
        elif kind == "h3":
            doc.add_heading(payload, level=3)
        elif kind == "p":
            p = doc.add_paragraph()
            add_rich(p, payload, size=12)
        elif kind == "bullet":
            for item in payload:
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.85)
                p.paragraph_format.first_line_indent = Cm(-0.38)
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.line_spacing = 1.28
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                rb = p.add_run("•  "); set_run_font(rb, BODY_FONT, 12, bold=True, color=TEAL)
                add_rich(p, item, size=12)
        elif kind == "numbered":
            for n, item in enumerate(payload, 1):
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.9)
                p.paragraph_format.first_line_indent = Cm(-0.5)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.line_spacing = 1.28
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                rn = p.add_run(f"{n}.  "); set_run_font(rn, BODY_FONT, 12, bold=True, color=NAVY)
                add_rich(p, item, size=12)
        elif kind == "refs":
            for n, item in enumerate(payload, 1):
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.85)
                p.paragraph_format.first_line_indent = Cm(-0.85)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.line_spacing = 1.2
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                rn = p.add_run(f"[{n}]  "); set_run_font(rn, BODY_FONT, 11, bold=True, color=NAVY)
                add_rich(p, item, size=11)
        elif kind == "table":
            add_docx_table(doc, payload)
        elif kind == "figure":
            add_docx_figure(doc, payload)
        elif kind == "code":
            add_docx_code(doc, payload)
        elif kind == "callout":
            add_docx_callout(doc, payload)
        elif kind == "toc":
            doc.add_heading("MỤC LỤC", level=1)
            add_toc_field(doc)
        elif kind == "lof":
            doc.add_heading("DANH MỤC HÌNH VẼ VÀ BẢNG BIỂU", level=1)
            p = doc.add_paragraph(); r = p.add_run("Hình vẽ"); set_run_font(r, HEAD_FONT, 12, bold=True, color=BLUE)
            figs = [(i, b[1].get("caption", "")) for i, b in enumerate(blocks) if b[0] == "figure"]
            for n, (_, cap) in enumerate(figs, 1):
                pp = doc.add_paragraph(); pp.paragraph_format.left_indent = Cm(0.4); pp.paragraph_format.space_after = Pt(2)
                rr = pp.add_run(f"{cap}"); set_run_font(rr, BODY_FONT, 11)
            p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(8)
            r = p.add_run("Bảng biểu"); set_run_font(r, HEAD_FONT, 12, bold=True, color=BLUE)
            tabs = [(i, b[1].get("caption", "")) for i, b in enumerate(blocks) if b[0] == "table"]
            for n, (_, cap) in enumerate(tabs, 1):
                pp = doc.add_paragraph(); pp.paragraph_format.left_indent = Cm(0.4); pp.paragraph_format.space_after = Pt(2)
                rr = pp.add_run(f"{cap}"); set_run_font(rr, BODY_FONT, 11)
            note = doc.add_paragraph()
            rn = note.add_run("Số trang tương ứng được hiển thị đầy đủ trong bản PDF; bản DOCX có thể cập nhật tự động sau khi mở bằng Word.")
            set_run_font(rn, HEAD_FONT, 9, italic=True, color=GRAY)

    doc.save(DOCX_PATH)
    print("DOCX:", DOCX_PATH)


# ---------------------------------------------------------------- PDF / HTML helpers
COVER_HTML = f"""
<section class="cover">
  <div class="cover-top">TRƯỜNG ĐẠI HỌC [TÊN TRƯỜNG]<br>
  KHOA [TÊN KHOA] — BỘ MÔN MẠNG MÁY TÍNH<br>
  <span class="course">HỌC PHẦN: LẬP TRÌNH MẠNG</span></div>
  <div class="cover-mid">
    <div class="kicker">BÁO CÁO ĐỒ ÁN CUỐI KỲ</div>
    <h1 class="cover-title">{esc(TITLE)}</h1>
    <div class="cover-sub">{esc(SUBTITLE)}</div>
  </div>
  <table class="cover-info">
    <tr><td class="k">Sinh viên thực hiện:</td><td>[Họ và tên] — MSSV: [.........]</td></tr>
    <tr><td class="k">Lớp:</td><td>[.........]</td></tr>
    <tr><td class="k">Giảng viên hướng dẫn:</td><td>[.........]</td></tr>
    <tr><td class="k">Mã nguồn tham chiếu:</td><td>{esc(REPO_URL)}</td></tr>
  </table>
  <div class="cover-bottom">{esc(DATE_TEXT)}</div>
</section>
"""

CSS = """
@page {
  size: A4;
  margin: 2.25cm 2.0cm 2.0cm 2.5cm;
  @top-right {
    content: "Network Pivoting qua đường hầm HTTP/HTTPS";
    font-family: "DejaVu Sans"; font-size: 7.8pt; color: #5B6573;
    border-bottom: 0.4pt solid #C9D5E4; padding-bottom: 3pt;
  }
  @bottom-center {
    content: counter(page) " / " counter(pages);
    font-family: "DejaVu Sans"; font-size: 8.2pt; color: #5B6573;
  }
}
@page:first {
  @top-right { content: none; border: none; }
  @bottom-center { content: none; }
}
* { box-sizing: border-box; }
html { font-family: "DejaVu Serif", serif; font-size: 10.2pt; color: #1F2937; }
body { margin: 0; line-height: 1.5; }
p { margin: 0 0 5.5pt 0; text-align: justify; orphans: 2; widows: 2; }
h1, h2, h3 { font-family: "DejaVu Sans", sans-serif; color: #123B63; line-height: 1.25; page-break-after: avoid; }
h1 { font-size: 16pt; margin: 2pt 0 9pt 0; padding-bottom: 4pt; border-bottom: 1.2pt solid #2D6CDF; }
h2 { font-size: 12.4pt; color: #1F4E79; margin: 12pt 0 5pt 0; }
h3 { font-size: 10.8pt; color: #0E7C6C; margin: 9pt 0 4pt 0; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8.4pt; color: #0B5C8A; background: #F1F5FA; padding: 0 1.5pt; border-radius: 2pt; }
strong { color: #102A43; }
ul, ol { margin: 2pt 0 7pt 0; padding-left: 16pt; }
li { margin-bottom: 3pt; text-align: justify; }
.pagebreak { break-after: page; height: 0; }
/* cover */
.cover { height: 25.2cm; position: relative; text-align: center; page-break-after: always; }
.cover-top { font-family: "DejaVu Sans"; font-size: 10.5pt; font-weight: bold; line-height: 1.55; padding-top: 0.7cm; }
.cover-top .course { color: #5B6573; font-size: 10pt; }
.cover-mid { margin-top: 2.2cm; }
.kicker { font-family: "DejaVu Sans"; font-size: 12pt; font-weight: bold; color: #0E9F8A; letter-spacing: 1.2pt; }
.cover-title { font-family: "DejaVu Sans"; font-size: 18.5pt; color: #123B63; line-height: 1.42; margin: 20pt 10pt 14pt 10pt; padding: 0; border: none; }
.cover-sub { font-style: italic; font-size: 10.5pt; color: #5B6573; margin: 0 22pt; line-height: 1.5; }
.cover-info { width: 82%; margin: 1.8cm auto 0 auto; border-collapse: collapse; font-size: 10.5pt; }
.cover-info td { padding: 5pt 3pt; text-align: left; vertical-align: top; }
.cover-info td.k { font-weight: bold; width: 36%; white-space: nowrap; }
.cover-bottom { position: absolute; bottom: 0.9cm; left: 0; right: 0; font-style: italic; font-size: 10.5pt; }
/* toc */
.toc-title, .lof-title { font-family: "DejaVu Sans"; font-size: 16pt; font-weight: bold; color: #123B63; padding-bottom: 4pt; border-bottom: 1.2pt solid #2D6CDF; margin: 0 0 10pt 0; }
.toc { font-family: "DejaVu Sans"; font-size: 9.6pt; line-height: 1.42; }
.toc div { margin: 0; }
.toc a { color: #1F2937; text-decoration: none; }
.toc a::after { content: leader('.') target-counter(attr(href), page); color: #5B6573; }
.toc .lvl1 { font-weight: bold; margin-top: 6pt; }
.toc .lvl2 { padding-left: 14pt; font-size: 9.1pt; }
.lof { font-family: "DejaVu Sans"; font-size: 9.4pt; line-height: 1.55; }
.lof h3 { font-family: "DejaVu Sans"; font-size: 11pt; color: #1F4E79; margin: 8pt 0 4pt 0; }
.lof a { color: #1F2937; text-decoration: none; display: block; }
.lof a::after { content: leader('.') target-counter(attr(href), page); color: #5B6573; }
/* figure/table */
figure { margin: 8pt 0 9pt 0; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 12.5cm; }
figcaption { font-family: "DejaVu Sans"; font-size: 8.5pt; font-style: italic; color: #5B6573; margin-top: 3pt; line-height: 1.35; text-align: center; }
.table-wrap { margin: 6pt 0 9pt 0; break-inside: avoid; }
.table-cap { font-family: "DejaVu Sans"; font-size: 8.8pt; font-weight: bold; color: #123B63; text-align: center; margin: 0 0 3pt 0; }
table.data { width: 100%; border-collapse: collapse; font-family: "DejaVu Sans"; font-size: 8.15pt; line-height: 1.35; margin: 0 auto; }
table.data th { background: #123B63; color: #FFFFFF; font-weight: bold; padding: 4pt 5pt; border: 0.5pt solid #9FB3C8; text-align: left; vertical-align: middle; }
table.data td { padding: 3.6pt 5pt; border: 0.5pt solid #C5D2E0; vertical-align: top; text-align: left; }
table.data tr:nth-child(even) td { background: #F2F6FB; }
table.data tr { break-inside: avoid; }
table.data code { font-size: 7.4pt; background: transparent; padding: 0; }
/* callout */
.callout { background: #EEF9F6; border-left: 3.5pt solid #0E9F8A; padding: 7pt 10pt; margin: 7pt 0 9pt 0; font-size: 9.6pt; line-height: 1.45; break-inside: avoid; }
.callout .cl-label { font-family: "DejaVu Sans"; font-weight: bold; color: #0E7C6C; }
/* code */
.code-block { margin: 6pt 0 9pt 0; break-inside: avoid; }
.code-cap { font-family: "DejaVu Sans"; font-size: 8.7pt; font-weight: bold; color: #0E7C6C; margin-bottom: 2pt; }
pre { font-family: "DejaVu Sans Mono", monospace; font-size: 7.35pt; line-height: 1.34; background: #F4F6F9; border-left: 2.5pt solid #9FB3C8; padding: 7pt 8pt; margin: 0; white-space: pre-wrap; word-wrap: break-word; color: #1F2937; }
.refs { font-size: 9.5pt; line-height: 1.45; }
.refs p { margin-bottom: 4pt; padding-left: 20pt; text-indent: -20pt; }
.small-note { font-family: "DejaVu Sans"; font-size: 8.5pt; color: #5B6573; font-style: italic; }
"""


def collect_ids(blocks):
    """Gán id cho heading, figure, table để làm TOC/LOF trong PDF."""
    headings, figs, tabs = [], [], []
    sec_n = fig_n = tab_n = 0
    for i, b in enumerate(blocks):
        if b[0] in ("h1", "h2"):
            text = b[1]
            if text in ("MỤC LỤC", "DANH MỤC HÌNH VẼ VÀ BẢNG BIỂU"):
                continue
            sec_n += 1
            hid = f"sec-{sec_n}"
            headings.append((b[0], text, hid, i))
        elif b[0] == "figure":
            fig_n += 1
            figs.append((b[1].get("caption", ""), f"fig-{fig_n}", i))
        elif b[0] == "table":
            tab_n += 1
            tabs.append((b[1].get("caption", ""), f"tab-{tab_n}", i))
    return headings, figs, tabs


def render_html_body(blocks, headings_by_index, figs_by_index, tabs_by_index):
    parts = []
    for i, (kind, payload) in enumerate(blocks):
        if kind == "pagebreak":
            if not parts or not parts[-1].endswith('class="pagebreak"></div>'):
                parts.append('<div class="pagebreak"></div>')
        elif kind in ("h1", "h2"):
            hid = headings_by_index.get(i, "")
            tag = "h1" if kind == "h1" else "h2"
            parts.append(f'<{tag} id="{hid}">{inline_html(payload)}</{tag}>')
        elif kind == "h3":
            parts.append(f"<h3>{inline_html(payload)}</h3>")
        elif kind == "p":
            parts.append(f"<p>{inline_html(payload)}</p>")
        elif kind == "bullet":
            items = "".join(f"<li>{inline_html(x)}</li>" for x in payload)
            parts.append(f"<ul>{items}</ul>")
        elif kind == "numbered":
            items = "".join(f"<li>{inline_html(x)}</li>" for x in payload)
            parts.append(f"<ol>{items}</ol>")
        elif kind == "refs":
            ps = "".join(f"<p>[{n}] {inline_html(x)}</p>" for n, x in enumerate(payload, 1))
            parts.append(f'<div class="refs">{ps}</div>')
        elif kind == "figure":
            fid = figs_by_index.get(i, f"fig-{i}")
            parts.append(f'<figure id="{fid}"><img src="{html.escape(payload["path"])}" alt=""><figcaption>{esc(payload.get("caption", ""))}</figcaption></figure>')
        elif kind == "table":
            tid = tabs_by_index.get(i, f"tab-{i}")
            hdr = "".join(f"<th>{inline_html(h)}</th>" for h in payload["headers"])
            widths = payload.get("widths") or [1] * len(payload["headers"])
            total = sum(widths)
            cols = "".join(f'<col style="width:{w / total * 100:.1f}%">' for w in widths)
            rows = []
            for row in payload["rows"]:
                rows.append("<tr>" + "".join(f"<td>{inline_html(c)}</td>" for c in row) + "</tr>")
            parts.append(f'<div class="table-wrap" id="{tid}"><div class="table-cap">{esc(payload.get("caption", ""))}</div>'
                         f'<table class="data"><colgroup>{cols}</colgroup><thead><tr>{hdr}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
        elif kind == "code":
            parts.append(f'<div class="code-block"><div class="code-cap">{esc(payload.get("caption", ""))}</div>'
                         f'<pre>{esc(payload["text"])}</pre></div>')
        elif kind == "callout":
            label, text = payload
            parts.append(f'<div class="callout"><span class="cl-label">{esc(label)}:</span> {inline_html(text)}</div>')
        elif kind == "toc":
            entries = []
            for lvl, text, hid, _ in headings_all:
                cls = "lvl1" if lvl == "h1" else "lvl2"
                entries.append(f'<div class="{cls}"><a href="#{hid}">{esc(text)}</a></div>')
            parts.append('<div class="toc-title">MỤC LỤC</div><div class="toc">' + "".join(entries) + "</div>")
        elif kind == "lof":
            f_items = "".join(f'<a href="#{fid}">{esc(cap)}</a>' for cap, fid, _ in figs_all)
            t_items = "".join(f'<a href="#{tid}">{esc(cap)}</a>' for cap, tid, _ in tabs_all)
            parts.append('<div class="lof-title">DANH MỤC HÌNH VẼ VÀ BẢNG BIỂU</div>'
                         f'<div class="lof"><h3>Hình vẽ</h3>{f_items}<h3>Bảng biểu</h3>{t_items}</div>')
    return "\n".join(parts)


def build_pdf(blocks):
    global headings_all, figs_all, tabs_all
    blocks = collapse_pagebreaks(blocks)
    # Bỏ qua phần TÓM TẮT/viết tắt trước TOC? vẫn đưa vào TOC bình thường
    headings_all, figs_all, tabs_all = collect_ids(blocks)
    headings_by_index = {i: hid for _, _, hid, i in headings_all}
    figs_by_index = {i: fid for _, fid, i in figs_all}
    tabs_by_index = {i: tid for _, tid, i in tabs_all}
    body = render_html_body(blocks, headings_by_index, figs_by_index, tabs_by_index)
    doc_html = f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><title>{esc(TITLE)}</title>
<meta name="author" content="Sinh viên thực hiện">
<style>{CSS}</style></head>
<body>{COVER_HTML}{body}</body></html>"""
    (ROOT / "report_assets" / "bao_cao.html").write_text(doc_html, encoding="utf-8")
    HTML(string=doc_html, base_url=str(ROOT)).write_pdf(str(PDF_PATH))
    print("PDF:", PDF_PATH)


# ---------------------------------------------------------------- Markdown
def build_md(blocks):
    lines = [f"# {TITLE}", "", f"*{SUBTITLE}*", "", f"- Học phần: Lập trình mạng", f"- Mã nguồn: {REPO_URL}", ""]
    for kind, payload in collapse_pagebreaks(blocks):
        if kind == "pagebreak":
            lines += ["---", ""]
        elif kind == "h1":
            lines += [f"# {payload}", ""]
        elif kind == "h2":
            lines += [f"## {payload}", ""]
        elif kind == "h3":
            lines += [f"### {payload}", ""]
        elif kind == "p":
            lines += [payload, ""]
        elif kind == "bullet":
            lines += [f"- {x}" for x in payload] + [""]
        elif kind == "numbered":
            lines += [f"{n}. {x}" for n, x in enumerate(payload, 1)] + [""]
        elif kind == "refs":
            lines += [f"{n}. {x}" for n, x in enumerate(payload, 1)] + [""]
        elif kind == "callout":
            lines += [f"> **{payload[0]}:** {payload[1]}", ""]
        elif kind == "code":
            lines += [f"*{payload.get('caption','')}*", "", "```" + payload.get("lang", ""), payload["text"], "```", ""]
        elif kind == "figure":
            lines += [f"![{payload.get('caption','')}]({payload['path']})", "", f"*{payload.get('caption','')}*", ""]
        elif kind == "table":
            hdr = payload["headers"]
            lines += [f"**{payload.get('caption','')}**", "", "| " + " | ".join(hdr) + " |", "| " + " | ".join(["---"] * len(hdr)) + " |"]
            for row in payload["rows"]:
                lines.append("| " + " | ".join(str(c).replace("|", "\\|") for c in row) + " |")
            lines.append("")
        elif kind in ("toc", "lof"):
            lines += ["> Mục lục / danh mục đầy đủ có trong bản DOCX và PDF.", ""]
    MD_PATH.write_text("\n".join(lines), encoding="utf-8")
    print("MD:", MD_PATH)


if __name__ == "__main__":
    build_docx(BLOCKS)
    build_pdf(BLOCKS)
    build_md(BLOCKS)
