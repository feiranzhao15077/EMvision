from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import re
import argparse

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description='Render a Markdown interview guide as Word.')
parser.add_argument('--input', default='docs/项目流程与复试问题详解-2026-09-02.md')
parser.add_argument('--output', default='docs/项目流程与复试问题详解-2026-09-02.docx')
args = parser.parse_args()
MD = ROOT / args.input
OUT = ROOT / args.output

doc = Document()
sec = doc.sections[0]
sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(2.0)
sec.left_margin = Cm(2.2); sec.right_margin = Cm(2.2)
styles = doc.styles
styles['Normal'].font.name = '等线'; styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), '等线'); styles['Normal'].font.size = Pt(10.5)
for name, size in [('Heading 1', 16), ('Heading 2', 13), ('Heading 3', 11.5)]:
    st = styles[name]; st.font.name = '黑体'; st._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体'); st.font.size = Pt(size)

def add_para(text='', style='Normal'):
    p = doc.add_paragraph(style=style)
    p.add_run(text)
    return p

def add_table(rows):
    if not rows: return
    cols = len(rows[0])
    t = doc.add_table(rows=1, cols=cols)
    t.style = 'Table Grid'
    for j, val in enumerate(rows[0]): t.rows[0].cells[j].text = val
    for row in rows[1:]:
        cells = t.add_row().cells
        for j, val in enumerate(row): cells[j].text = val

lines = MD.read_text(encoding='utf-8').splitlines()
i = 0
while i < len(lines):
    line = lines[i]
    if not line.strip(): i += 1; continue
    if line.startswith('```'):
        code=[]; i+=1
        while i < len(lines) and not lines[i].startswith('```'):
            code.append(lines[i]); i+=1
        if i < len(lines): i+=1
        p=add_para('\n'.join(code)); p.style='No Spacing';
        for r in p.runs: r.font.name='Consolas'; r.font.size=Pt(8)
        continue
    if line.startswith('# '):
        p=add_para(line[2:].strip(),'Title'); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; i+=1; continue
    if line.startswith('## '): add_para(line[3:].strip(),'Heading 1'); i+=1; continue
    if line.startswith('### '): add_para(line[4:].strip(),'Heading 2'); i+=1; continue
    if line.startswith('#### '): add_para(line[5:].strip(),'Heading 3'); i+=1; continue
    if line.startswith('|'):
        table=[]
        while i < len(lines) and lines[i].startswith('|'):
            vals=[x.strip() for x in lines[i].strip().strip('|').split('|')]
            if not all(set(v)<=set('-: ') for v in vals): table.append(vals)
            i+=1
        add_table(table); continue
    if line.startswith('- '):
        add_para(line[2:].strip(),'List Bullet'); i+=1; continue
    m=re.match(r'^(\d+)\.\s+(.*)$', line)
    if m:
        add_para(m.group(2),'List Number'); i+=1; continue
    if line.startswith('> '):
        p=add_para(line[2:].strip()); p.style='Intense Quote'; i+=1; continue
    add_para(line); i+=1

doc.core_properties.title = 'EMVision 项目流程与复试问题详解'
doc.core_properties.subject = '项目流程、技术原理、证据链与复试问答'
doc.core_properties.author = 'EMVision'
doc.save(OUT)
print(OUT)
