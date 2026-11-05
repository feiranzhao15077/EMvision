from pathlib import Path
import re
from docx import Document
from docx.shared import Pt, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.section import WD_SECTION_START
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'docs/paper/narrative_rewrite_final_polished.md'
REFSRC = ROOT / 'docs/论文初稿-EMVision-2026-08-24.md'
FIG = ROOT / 'docs/figures/undergrad_sample'
OUT = ROOT / 'docs/undergrad_sample'
OUT.mkdir(parents=True, exist_ok=True)
OUT_DOCX = OUT / '等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性_JSEE样式版_修正版.docx'

FIGS = {
  1: (FIG/'图1_研究问题与C-G-P全因子协议.png', '图1 研究问题与 C/G/P 严格配对全因子协议'),
  2: (FIG/'图2_信道回波特征识别链.png', '图2 等离子体信道—旋翼回波—特征表示—分类器识别链'),
  3: (FIG/'图3_训练协议与负对照.png', '图3 训练协议敏感性与负对照'),
  4: (FIG/'图4_n20八角点结果.png', '图4 n=20 八角点性能及不确定性'),
  5: (FIG/'图5_六路径与条件交互_合并.png', '图5 六条加入路径、Shapley 顺序平均与条件交互'),
  6: (FIG/'图6_v011异常审计.png', '图6 v011 种子级异常审计'),
  7: (ROOT/'docs/figures/submission/submission_F7_robustness.png', '图7 稳健性诊断（补充性证据）'),
}

def clean(s):
    s = re.sub(r'^#+\s*', '', s.strip())
    s = re.sub(r'\*\*([^*]+)\*\*', r'\1', s)
    s = re.sub(r'`([^`]+)`', r'\1', s)
    s = s.replace('\\[','').replace('\\]','').replace('\\(','').replace('\\)','')
    s = re.sub(r'\\mathrm\{([^{}]+)\}', r'\1', s)
    s = s.replace('\\quad',' ').replace('\\qquad',' ').replace('\\times','×').replace('\\sin','sin').replace('\\exp','exp')
    s = s.replace('\\pi','π').replace('\\omega','ω').replace('\\varepsilon','ε')
    s = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', r'(\1)/(\2)', s)
    s = re.sub(r'_\{([^{}]+)\}', r'_\1', s)
    s = re.sub(r'\^\{([^{}]+)\}', r'^\1', s)
    s = s.replace('~','').replace('\\cdot','·')
    s = s.replace('\\,',' ').replace('\\','').replace('{','').replace('}','')
    return s.strip()

def normalize_text(s):
    # Keep the frozen science unchanged while synchronizing figure numbering in this layout.
    s = s.replace('图3给出了八个角点', '图4给出了八个角点')
    s = s.replace('图4和图5分别展示六条路径的边际、Shapley 顺序平均和条件交互', '图5展示六条路径的边际、Shapley 顺序平均和条件交互')
    s = s.replace('图3给出了', '图4给出了')
    return s

def font(run, east='仿宋_GB2312', size=10.5, bold=False, italic=False):
    run.font.name = 'Times New Roman'; run.font.size = Pt(size); run.bold = bold; run.italic = italic
    rpr = run._element.get_or_add_rPr()
    for a in ('w:eastAsia','w:ascii','w:hAnsi'):
        rpr.rFonts.set(qn(a), east if a == 'w:eastAsia' else 'Times New Roman')

def setup_section(sec):
    sec.page_width = Cm(21); sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(2.0); sec.left_margin = Cm(2.2); sec.right_margin = Cm(2.2)
    sec.header_distance = Cm(0.8); sec.footer_distance = Cm(0.8)

def set_cols(sec, n=2):
    sectPr = sec._sectPr; cols = sectPr.find(qn('w:cols'))
    if cols is None: cols = OxmlElement('w:cols'); sectPr.append(cols)
    cols.set(qn('w:num'), str(n)); cols.set(qn('w:space'), '360')

def body(doc, text, indent=True):
    p = doc.add_paragraph(); p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY; p.paragraph_format.line_spacing = Pt(16); p.paragraph_format.space_after = Pt(2)
    if indent: p.paragraph_format.first_line_indent = Cm(0.42)
    font(p.add_run(clean(text))); return p

def heading(doc, text, level=1):
    p = doc.add_paragraph(); p.paragraph_format.keep_with_next = True; p.paragraph_format.space_before = Pt(7 if level==1 else 4); p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    font(p.add_run(clean(text)), east='黑体', size=11.5 if level==1 else 10.5, bold=True); return p

def caption(doc, text):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_together=True; p.paragraph_format.space_after=Pt(3); p.paragraph_format.line_spacing=1
    font(p.add_run(text), size=8.5); return p

def add_fig(doc, no):
    path, cap = FIGS[no]
    if not path.exists(): return
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_together=True; p.paragraph_format.keep_with_next=True
    width = {1:6.45, 2:6.45, 3:6.1, 4:6.25, 5:5.4, 6:6.25, 7:6.25}.get(no,6.0)
    p.add_run().add_picture(str(path), width=Inches(width))
    caption(doc, cap)

def add_wide_figure_page(doc, no):
    """Put one complete figure on a new single-column page, then resume the two-column body."""
    sec = doc.add_section(WD_SECTION_START.NEW_PAGE); setup_section(sec); set_cols(sec, 1)
    add_fig(doc, no)
    # Resume the two-column text below the figure when vertical space remains.
    sec2 = doc.add_section(WD_SECTION_START.CONTINUOUS); setup_section(sec2); set_cols(sec2, 2)

def add_eq(doc, text):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(3); p.paragraph_format.line_spacing=1
    r=p.add_run(clean(text)); font(r, east='Cambria Math', size=10.5); return p

def references():
    txt=REFSRC.read_text(encoding='utf-8')
    m=re.search(r'## 参考文献\s*\n(.*?)(?:\n## |\Z)', txt, re.S)
    if not m: return []
    return [x.strip() for x in m.group(1).splitlines() if re.match(r'^\s*\[\d+\]', x)]

def main():
    raw=SRC.read_text(encoding='utf-8'); lines=raw.splitlines(); doc=Document(); setup_section(doc.sections[0])
    styles=doc.styles; styles['Normal'].font.name='Times New Roman'; styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'),'仿宋_GB2312'); styles['Normal'].font.size=Pt(10.5)
    # header/footer
    h=doc.sections[0].header.paragraphs[0]; h.alignment=WD_ALIGN_PARAGRAPH.CENTER; font(h.add_run('系统工程与电子技术  |  Systems Engineering and Electronics'), size=8.5)
    f=doc.sections[0].footer.paragraphs[0]; f.alignment=WD_ALIGN_PARAGRAPH.CENTER; font(f.add_run('— '), size=8.5)
    fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE'); f._p.append(fld)
    font(f.add_run(' —'), size=8.5)
    # front matter
    title=clean(lines[0].replace('#','').strip()); p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after=Pt(7); font(p.add_run(title), east='黑体', size=16, bold=True)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; font(p.add_run('作者：__________    单位：__________'), size=10.5)
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; font(p.add_run('通信地址：____________________    E-mail：____________________'), size=9.5)
    # parse blocks
    i=1; in_body=False; pending_figs=set()
    while i < len(lines):
        ln=lines[i].strip()
        if not ln: i+=1; continue
        if ln.startswith('## 摘要'):
            heading(doc,'摘  要',1); i+=1
            while i<len(lines) and lines[i].strip() and not lines[i].startswith('##'):
                body(doc, lines[i], indent=False); i+=1
            continue
        if ln.startswith('**关键词'):
            p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(5); font(p.add_run(clean(ln)), size=9.5); i+=1; continue
        if ln.startswith('## Domain Matching'):
            heading(doc, clean(ln), 1); i+=1
            while i<len(lines) and lines[i].strip() and not lines[i].startswith('##'):
                body(doc, lines[i], indent=False); i+=1
            continue
        if ln.startswith('**Keywords'):
            p=doc.add_paragraph(); p.paragraph_format.space_after=Pt(6); font(p.add_run(clean(ln)), size=9.5); i+=1
            # start two-column body after bilingual abstract
            sec=doc.add_section(WD_SECTION_START.CONTINUOUS); setup_section(sec); set_cols(sec,2); in_body=True; continue
        if ln.startswith('## '):
            h = normalize_text(ln[3:]); heading(doc, h, 1); i+=1
            if h.startswith('2 ') and 1 not in pending_figs:
                add_wide_figure_page(doc, 1); pending_figs.add(1)
            continue
        if ln.startswith('### '):
            h = normalize_text(ln[4:]); heading(doc, h, 2); i+=1
            # Figure pages are anchored to section boundaries, so they never get clipped by columns.
            if h.startswith('1.3') and 2 not in pending_figs:
                add_wide_figure_page(doc, 2); pending_figs.add(2)
            if h.startswith('3.1') and 3 not in pending_figs:
                add_wide_figure_page(doc, 3); pending_figs.add(3)
            if h.startswith('3.2') and 4 not in pending_figs:
                add_wide_figure_page(doc, 4); pending_figs.add(4)
            if h.startswith('3.3') and 7 not in pending_figs:
                add_wide_figure_page(doc, 7); pending_figs.add(7)
            if h.startswith('3.4') and 6 not in pending_figs:
                add_wide_figure_page(doc, 6); pending_figs.add(6)
            continue
        if ln.startswith('\\['):
            eq=[]
            while i<len(lines) and not lines[i].strip().startswith('\\]'):
                eq.append(lines[i].strip()); i+=1
            i+=1; add_eq(doc,' '.join(eq)); continue
        # Place the protocol map after the paragraph that explicitly introduces it.
        text = normalize_text(ln)
        if text.startswith('为说明角点差异') and 5 not in pending_figs:
            body(doc, text); add_wide_figure_page(doc, 5); pending_figs.add(5); i+=1; continue
        body(doc, text); i+=1
    # Ensure all seven final figures exist even if a source heading changes in a later frozen draft.
    for no in range(1,8):
        if no not in pending_figs: add_wide_figure_page(doc, no)
    heading(doc,'参考文献',1)
    for ref in references():
        p=doc.add_paragraph(); p.paragraph_format.left_indent=Cm(0.2); p.paragraph_format.first_line_indent=Cm(-0.2); p.paragraph_format.line_spacing=1.0; p.paragraph_format.space_after=Pt(1); font(p.add_run(clean(ref)), size=8.5)
    doc.save(OUT_DOCX); print(OUT_DOCX)

if __name__=='__main__': main()
