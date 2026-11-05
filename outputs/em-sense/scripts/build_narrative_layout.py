from pathlib import Path
import re
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'docs/paper/narrative_rewrite_v1.md'
OUT = ROOT / 'docs/undergrad_sample'
FIG = ROOT / 'docs/figures'
OUT.mkdir(parents=True, exist_ok=True)

OUT_DOCX = OUT / '等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性_叙事重构版.docx'

def strip_md(s):
    s = re.sub(r'^#+\s*', '', s)
    s = re.sub(r'^>\s*', '', s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'\1', s)
    s = re.sub(r'`([^`]+)`', r'\1', s)
    s = s.replace('\\[','').replace('\\]','').replace('\\(','').replace('\\)','')
    s = re.sub(r'\\mathrm\{([^{}]+)\}', r'\1', s)
    s = s.replace('\\quad', ' ').replace('\\times', '×').replace('\\sin', 'sin').replace('\\exp', 'exp')
    s = s.replace('\\pi', 'π').replace('\\omega', 'ω').replace('\\varepsilon', 'ε')
    s = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', r'(\1)/(\2)', s)
    s = s.replace('\\', '')
    s = s.replace('{', '').replace('}', '')
    return s.strip()

def set_run(r, east='宋体', size=10.5, bold=False):
    r.font.name = 'Times New Roman'
    r._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), east)
    r._element.get_or_add_rPr().rFonts.set(qn('w:ascii'), 'Times New Roman')
    r._element.get_or_add_rPr().rFonts.set(qn('w:hAnsi'), 'Times New Roman')
    r.font.size = Pt(size)
    r.bold = bold

def add_body(doc, text, indent=True):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(3)
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    set_run(p.add_run(strip_md(text)))
    return p

def add_heading(doc, text, level):
    p = doc.add_paragraph(style=f'Heading {min(level, 2)}')
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(8 if level == 2 else 5)
    p.paragraph_format.space_after = Pt(3)
    set_run(p.add_run(strip_md(text)), east='黑体', size=13 if level == 2 else 11.5, bold=True)
    return p

def add_caption(doc, text):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_together = True; p.paragraph_format.space_after = Pt(4)
    set_run(p.add_run(text), size=8.5)

def add_figure(doc, path, caption):
    if not path.exists(): return
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=Inches(3.15))
    add_caption(doc, caption)

def add_table(doc, lines):
    rows = []
    for ln in lines:
        cells = [strip_md(x.strip()) for x in ln.strip().strip('|').split('|')]
        if cells and not all(set(c) <= set('-: ') for c in cells): rows.append(cells)
    if not rows: return
    n = len(rows[0]); t = doc.add_table(rows=1, cols=n)
    t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, v in enumerate(rows[0]):
        t.rows[0].cells[j].text = v
    for row in rows[1:]:
        cells = t.add_row().cells
        for j in range(n): cells[j].text = row[j] if j < len(row) else ''
    for ri, row in enumerate(t.rows):
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if ri == 0 else WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs: set_run(r, size=8.2, bold=(ri == 0))

def add_page_field(p):
    run = p.add_run(); fld = run._r
    begin = OxmlElement('w:fldChar'); begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve'); instr.text = ' PAGE '
    end = OxmlElement('w:fldChar'); end.set(qn('w:fldCharType'), 'end')
    fld.append(begin); fld.append(instr); fld.append(end)

md = SRC.read_text(encoding='utf-8')
lines = md.splitlines()
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21); sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.2); sec.left_margin = Cm(2.2); sec.right_margin = Cm(2.2)
styles = doc.styles
styles['Normal'].font.name = '宋体'; styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体'); styles['Normal'].font.size = Pt(10.5)
for name, size in [('Heading 1', 13), ('Heading 2', 11.5)]:
    st = styles[name]; st.font.name = '黑体'; st._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体'); st.font.size = Pt(size); st.font.color.rgb = RGBColor(0,0,0)
title_style = styles['Title']
title_style.font.name = '黑体'; title_style._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体'); title_style.font.color.rgb = RGBColor(0,0,0)
title_style_ppr = title_style._element.get_or_add_pPr()
for child in list(title_style_ppr):
    if child.tag == qn('w:pBdr'):
        title_style_ppr.remove(child)

title = strip_md(lines[0])
p = doc.add_paragraph(style='Title'); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(5)
set_run(p.add_run(title), east='黑体', size=17, bold=True)
# Remove the built-in Word title border that can render as a blue rule.
ppr = p._p.get_or_add_pPr()
for child in list(ppr):
    if child.tag == qn('w:pBdr'):
        ppr.remove(child)
for text in ['本科阶段科研论文样稿', '作者信息待补：姓名；单位；邮编；通信地址；E-mail']:
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(2); set_run(p.add_run(text), size=9)

body_start = next(i for i,l in enumerate(lines) if l.startswith('## 0 引言'))
front = '\n'.join(lines[2:body_start]).strip()
for block in re.split(r'\n\s*\n', front):
    block = block.strip()
    if not block or block.startswith('>'): continue
    if block.startswith('**摘要：**') or block.startswith('**关键词：**'):
        add_body(doc, block, indent=False)

body = doc.add_section(WD_SECTION.CONTINUOUS)
body._sectPr.xpath('./w:cols')[0].set(qn('w:num'), '2')
body._sectPr.xpath('./w:cols')[0].set(qn('w:space'), '360')
header = body.header.paragraphs[0]; header.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_run(header.add_run('系统工程与电子技术    Systems Engineering and Electronics'), size=8)
footer = body.footer.paragraphs[0]; footer.alignment = WD_ALIGN_PARAGRAPH.CENTER; add_page_field(footer)

figmap = {
    '## 1 模型与方法': None,
    '### 1.4 C/G/P 全因子训练域干预': ('figures/undergrad_sample/图1_研究问题与C-G-P全因子协议.png', '图1  研究问题与 C/G/P 严格配对全因子协议。'),
    '## 2 验证范围与实现检查': ('figures/undergrad_sample/图2_信道回波特征识别链.png', '图2  等离子体信道—旋翼回波—特征识别链。'),
    '### 3.1 八角点性能：匹配组合决定固定测试域表现': ('figures/undergrad_sample/图4_n20八角点结果.png', '图3  n=20 八角点 Macro-F1 及配对种子块 bootstrap 区间。'),
    '### 3.2 路径敏感性与条件交互': ('figures/undergrad_sample/图5_六路径与条件交互_合并.png', '图4  （a）六路径边际；（b）Shapley 顺序平均；（c）条件二阶及三阶交互。'),
    '### 3.3 负对照与稳健性诊断': ('figures/undergrad_sample/图3_训练协议与负对照.png', '图5  训练协议敏感性与负对照；误差线按对应实验协议定义。'),
    '### 3.4 v011：高概率且种子依赖的塌缩候选': ('figures/undergrad_sample/图6_v011异常审计.png', '图6  （a）种子级 Macro-F1；（b）预测类别计数；（c）代表性混淆矩阵。'),
    '## 4 讨论': ('figures/submission/submission_F7_robustness.png', '图7  关键稳健性诊断；其余 FDTD、PO、HRRP、第三生成器和 CST 审计移入补充材料。'),
}

i = body_start
math_mode = False
table_buf = []
while i < len(lines):
    line = lines[i]
    if line.startswith('## 图表与参考文献说明') or line.startswith('## 代码与数据说明'):
        break
    if line.startswith('|'):
        table_buf.append(line); i += 1
        while i < len(lines) and lines[i].startswith('|'):
            table_buf.append(lines[i]); i += 1
        add_table(doc, table_buf); table_buf=[]; continue
    if line.startswith('## ') or line.startswith('### '):
        if line in figmap and figmap[line]:
            rel, cap = figmap[line]; add_figure(doc, ROOT / 'docs' / rel, cap)
        level = 2 if line.startswith('## ') else 3
        add_heading(doc, line[3:] if level == 2 else line[4:], level)
        i += 1; continue
    if line.startswith('\\['): math_mode = True; i += 1; continue
    if math_mode:
        if line.startswith('\\]'): math_mode = False
        i += 1; continue
    if not line.strip() or line.startswith('>') or line.startswith('# '): i += 1; continue
    if line.startswith('```'):
        i += 1
        while i < len(lines) and not lines[i].startswith('```'): i += 1
        i += 1; continue
    add_body(doc, line, indent=not line.startswith('**'))
    i += 1

doc.core_properties.title = title
doc.core_properties.subject = '本科阶段科研论文样稿，叙事重构版'
doc.save(OUT_DOCX)
print(OUT_DOCX)
