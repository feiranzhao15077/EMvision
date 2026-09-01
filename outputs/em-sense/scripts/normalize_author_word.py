"""Normalize layout of an author-supplied Word manuscript without editing text."""
from pathlib import Path
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs/submission_word/author_source/EMVision_中文期刊投稿母稿1_原始归档.docx"
OUT = ROOT / "docs/submission_word/EMVision_中文期刊投稿母稿1_黑白统一版.docx"
REPORT = ROOT / "docs/submission_word/EMVision_中文期刊投稿母稿1_黑白统一版报告.md"

def all_text(doc):
    vals = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for row in t.rows:
            vals.extend(c.text for c in row.cells)
    return vals

def set_fonts(run, east="宋体", latin="Times New Roman", size=10.5, bold=False):
    run.font.name = latin
    run._element.get_or_add_rPr().rFonts.set(qn("w:ascii"), latin)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), latin)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east)
    run._element.rPr.rFonts.set(qn("w:cs"), latin)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    run.bold = bold

def set_cell_margins(cell, top=80, start=100, bottom=80, end=100):
    tc = cell._tc; tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in("w:tcMar")
    if tcMar is None:
        tcMar = OxmlElement("w:tcMar"); tcPr.append(tcMar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tcMar.find(qn(f"w:{m}"))
        if node is None: node = OxmlElement(f"w:{m}"); tcMar.append(node)
        node.set(qn("w:w"), str(v)); node.set(qn("w:type"), "dxa")

doc = Document(SRC)
before = all_text(doc)
sec = doc.sections[0]
sec.top_margin = Mm(25); sec.bottom_margin = Mm(25); sec.left_margin = Mm(28); sec.right_margin = Mm(28)

# Define journal-friendly base styles while preserving all paragraph text.
for name, size, east, bold in [
    ("Normal", 10.5, "宋体", False), ("Body Text", 10.5, "宋体", False),
    ("Title", 18, "黑体", True), ("Heading 1", 14, "黑体", True),
    ("Heading 2", 12, "黑体", True), ("Heading 3", 11, "黑体", True)]:
    if name not in doc.styles: continue
    st = doc.styles[name]; st.font.name = "Times New Roman"; st._element.rPr.rFonts.set(qn("w:eastAsia"), east); st.font.size = Pt(size); st.font.bold = bold

for p in doc.paragraphs:
    style = p.style.name if p.style else "Normal"
    if style == "Title":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(12)
    elif style.startswith("Heading"):
        p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(4)
    else:
        p.paragraph_format.first_line_indent = Mm(7.4) if p.text.strip() else None
        p.paragraph_format.line_spacing = 1.25; p.paragraph_format.space_after = Pt(4)
    if p.text.startswith("图") and len(p.text) > 2:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs: r.italic = True
    for r in p.runs:
        heading = style.startswith("Heading") or style == "Title"
        set_fonts(r, east="黑体" if heading else "宋体", size=18 if style == "Title" else (14 if style == "Heading 1" else (12 if style == "Heading 2" else 10.5)), bold=heading)

for table in doc.tables:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for ri, row in enumerate(table.rows):
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER; set_cell_margins(cell)
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ri == 0 else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
                for r in p.runs:
                    set_fonts(r, east="黑体" if ri == 0 else "宋体", size=9, bold=(ri == 0))
            if ri == 0:
                tcPr = cell._tc.get_or_add_tcPr(); shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "D9EAF7"); tcPr.append(shd)

after = all_text(doc)
if before != after:
    raise RuntimeError("Text content changed during formatting; aborting output")
doc.save(OUT)
REPORT.write_text(
    "# 作者 Word 稿排版报告\n\n"
    f"- 原始归档：`{SRC.relative_to(ROOT)}`\n"
    f"- 排版修正版：`{OUT.relative_to(ROOT)}`\n"
    "- 文字核验：段落与表格单元格文本逐项比对，未发生变化。\n"
    "- 已修正：中文/西文/数字字体、标题层级、段落缩进与行距、表格对齐和表头底色、图注居中、页边距。\n"
    "- 未修改：措辞、句子顺序、数字、公式内容、标点字符和参考文献文字。\n",
    encoding="utf-8")
print(f"wrote {OUT}")
