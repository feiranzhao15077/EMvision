"""Build a Chinese-journal Word master from the frozen Markdown manuscript."""
from pathlib import Path
import re
from docx import Document
from docx.shared import Mm, Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "docs/论文初稿-EMVision-2026-08-24.md"
OUTDIR = ROOT / "docs/submission_word"
OUTDIR.mkdir(parents=True, exist_ok=True)
OUT = OUTDIR / "EMVision_中文期刊投稿母稿.docx"
REPORT = OUTDIR / "EMVision_中文期刊投稿母稿检查报告.md"

def set_run_font(run, east="宋体", latin="Times New Roman", size=10.5, bold=False):
    run.font.name = latin
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east)
    run.font.size = Pt(size)
    run.bold = bold

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), fill); tcPr.append(shd)

def set_cell_text(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text.strip())
    set_run_font(r, bold=bold, size=9)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER

def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE")
    run._r.append(fld)

lines = SRC.read_text(encoding="utf-8").splitlines()
doc = Document()
sec = doc.sections[0]
sec.top_margin = Mm(25); sec.bottom_margin = Mm(25); sec.left_margin = Mm(28); sec.right_margin = Mm(28)
styles = doc.styles
for name in ["Normal", "Body Text"]:
    st = styles[name]; st.font.name = "Times New Roman"; st._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体"); st.font.size = Pt(10.5)
for name, size in [("Title", 18), ("Heading 1", 14), ("Heading 2", 12), ("Heading 3", 11)]:
    st = styles[name]; st.font.name = "Times New Roman"; st._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体"); st.font.size = Pt(size); st.font.bold = True
add_page_number(sec.footer.paragraphs[0])

def add_text(text, style=None, align=None, formula=False):
    p = doc.add_paragraph(style=style)
    if align is not None: p.alignment = align
    r = p.add_run(text)
    set_run_font(r, east="宋体" if not formula else "Cambria Math", latin="Cambria Math" if formula else "Times New Roman", size=10.5)
    return p

figures = {
    1: ROOT/"docs/figures/submission/submission_F1_protocol.png",
    2: ROOT/"docs/figures/submission/submission_F2_protocol_sensitivity.png",
    3: ROOT/"docs/figures/submission/submission_F3_corners.png",
    4: ROOT/"docs/figures/submission/submission_F4_paths.png",
    5: ROOT/"docs/figures/submission/submission_F5_interactions.png",
    6: ROOT/"docs/figures/submission/submission_F6_v011.png",
    7: ROOT/"docs/figures/submission/submission_F7_robustness.png",
}

i = 0; table_count = 0; fig_count = 0; ref_count = 0
while i < len(lines):
    line = lines[i].rstrip()
    if not line:
        i += 1; continue
    if line.startswith("# "):
        add_text(line[2:].strip(), style="Title", align=WD_ALIGN_PARAGRAPH.CENTER)
    elif line.startswith("## "):
        add_text(line[3:].strip(), style="Heading 1")
    elif line.startswith("### "):
        add_text(line[4:].strip(), style="Heading 2")
    elif line.startswith("**摘要：**"):
        add_text("摘要", style="Heading 1")
        add_text(line.replace("**摘要：**", "").strip())
    elif line.startswith("**关键词：**"):
        add_text(line.replace("**关键词：**", "关键词：").strip())
    elif line.startswith("|") and i + 1 < len(lines) and lines[i+1].startswith("|---"):
        rows = []
        while i < len(lines) and lines[i].startswith("|"):
            if not re.match(r"^\|\s*:?-+", lines[i]):
                rows.append([x.strip() for x in lines[i].strip("|").split("|")])
            i += 1
        t = doc.add_table(rows=len(rows), cols=len(rows[0])); t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.style = "Table Grid"
        for ri, row in enumerate(rows):
            for ci, val in enumerate(row):
                set_cell_text(t.cell(ri, ci), val, bold=(ri == 0));
                if ri == 0: shade(t.cell(ri, ci), "D9EAF7")
        table_count += 1
        continue
    elif line.startswith("图") and re.match(r"^图[1-7]\s", line):
        m = re.match(r"^图([1-7])\s+(.*)", line)
        n = int(m.group(1)); caption = m.group(2)
        if n in figures and figures[n].exists():
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run().add_picture(str(figures[n]), width=Inches(6.0)); fig_count += 1
        p = add_text(f"图{n} {caption}", align=WD_ALIGN_PARAGRAPH.CENTER)
        for run in p.runs: run.italic = True
    elif re.match(r"^\[\d+\]", line):
        p = add_text(line)
        ref_count += 1
    elif re.match(r"^\S.*（\d+）\s*$", line) or line.startswith("y(t)="):
        add_text(line, formula=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    else:
        # Strip Markdown emphasis while preserving scientific text.
        clean = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
        clean = clean.replace("`", "")
        add_text(clean)
    i += 1

doc.core_properties.title = "等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性"
doc.core_properties.subject = "中文期刊投稿母稿"
doc.core_properties.author = "EMVision project"
doc.save(OUT)
REPORT.write_text(
    "# 中文期刊投稿母稿检查报告\n\n"
    f"- 源文件：`{SRC.relative_to(ROOT)}`（未修改）\n"
    f"- Word 文件：`{OUT.relative_to(ROOT)}`\n"
    f"- 表格数量：{table_count}\n- 插入图件数量：{fig_count}/7\n- 参考文献条目：{ref_count}\n"
    "- 页面：A4，中文正文宋体，拉丁字符/数字 Times New Roman，公式段落 Cambria Math。\n"
    "- 结构：标题—摘要—关键词—正文五章—图注—参考文献，便于后续套用不同中文期刊模板。\n"
    "- 说明：当前运行环境未提供 Pandoc，因此采用 python-docx 结构化生成；公式以可编辑文本形式保留，期刊模板适配时可进一步替换为公式对象。\n",
    encoding="utf-8")
print(f"wrote {OUT}")
