from pathlib import Path
import re, shutil
from docx import Document
from docx.shared import Pt, Cm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'docs/论文初稿-EMVision-2026-08-24.md'
OUT = ROOT / 'docs/undergrad_sample'
FIG = ROOT / 'docs/figures/undergrad_sample'
OUT.mkdir(parents=True, exist_ok=True)

def section_text(md, heading):
    pat = re.compile(r'^' + re.escape(heading) + r'\s*$', re.M)
    m = pat.search(md)
    if not m: return ''
    start = m.end()
    nxt = re.search(r'^#{1,3}\s+', md[start:], re.M)
    return md[start:start+nxt.start() if nxt else None].strip()

def clean(s):
    s = re.sub(r'\*\*([^*]+)\*\*', r'\1', s)
    s = re.sub(r'`([^`]+)`', r'\1', s)
    s = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', s)
    s = s.replace('\\(', '').replace('\\)', '').replace('\\[','').replace('\\]','')
    s = s.replace('–','—')
    return s.strip()

def standalone_text(s):
    """Keep the sample PDF self-contained while preserving frozen claims."""
    s = s.replace('相邻工作', '相关工作')
    s = re.sub(r'\**历史基线移入补充材料。\**\s*n=6 八角点、Shapley 和条件交互完整表已移入 Supplementary Table S1–S3；正文只保留 n=20 主结果。',
               '原 n=6 结果仅作为历史诊断，不纳入本文主结论。', s)
    s = s.replace('原 n=6 数值仅保留在 Supplementary Table S1–S3 作为历史基线，不再作为主摘要或主结论依据。',
                  '原 n=6 结果仅作为历史诊断，不纳入本文主结论。')
    s = re.sub(r'分支边界和单位映射见 Supplementary S2–S3；.*?估计对象。',
               '', s, flags=re.S)
    if '本研究仍缺少具有明确物理来源的介质场景' in s:
        s = re.sub(r'本研究仍缺少具有明确物理来源的介质场景.*?不能用更多识别小数位、更多合成器参数或通过单元测试代替物理证据。',
                   '本研究尚缺少全波模型及实测回波的独立物理验证，这限制了结论强度和外推范围；后续工作将引入全波模型和实测回波，对当前解析合成条件下得到的协议敏感性结论进行独立物理验证。', s, flags=re.S)
    s = s.replace('这一证据链的有效范围是明确领域化的：', '上述证据链具有明确的适用边界：')
    return s.strip()

md = SRC.read_text(encoding='utf-8')
doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0); sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.5); sec.bottom_margin = Cm(2.5); sec.left_margin = Cm(2.5); sec.right_margin = Cm(2.5)
styles = doc.styles
styles['Normal'].font.name='宋体'; styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); styles['Normal'].font.size=Pt(10.5)
for name, size in [('Heading 1',14),('Heading 2',12)]:
    st=styles[name]; st.font.name='黑体'; st._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); st.font.size=Pt(size); st.font.color.rgb = RGBColor(0,0,0)
styles['Title'].font.name='黑体'; styles['Title']._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); styles['Title'].font.size=Pt(18); styles['Title'].font.color.rgb = RGBColor(0,0,0)
# Remove Word's built-in blue title rule and theme color.
title_ppr = styles['Title']._element.get_or_add_pPr()
for child in list(title_ppr):
    if child.tag == qn('w:pBdr'):
        title_ppr.remove(child)

def para(text='', style='Normal', align=None):
    p=doc.add_paragraph(style=style); p.paragraph_format.first_line_indent=Cm(0.74) if style=='Normal' else None
    p.paragraph_format.line_spacing=1.15
    run=p.add_run(clean(text)); run.font.name='Times New Roman'; run._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); run._element.rPr.rFonts.set(qn('w:ascii'),'Times New Roman'); run._element.rPr.rFonts.set(qn('w:hAnsi'),'Times New Roman')
    if align is not None: p.alignment=align
    return p
def heading(text, level=1): return doc.add_paragraph(text, style=f'Heading {level}')
def caption(text):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_before=Pt(2); p.paragraph_format.space_after=Pt(4)
    p.paragraph_format.keep_together = True
    r=p.add_run(text); r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(9)
def add_fig(path, caption_text, width=3.15):
    if path.exists():
        p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.keep_with_next = True; p.add_run().add_picture(str(path), width=Inches(width))
        caption(caption_text)
def table(rows, widths=None):
    t=doc.add_table(rows=1, cols=len(rows[0])); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for j,v in enumerate(rows[0]): t.rows[0].cells[j].text=str(v)
    for row in rows[1:]:
        cells=t.add_row().cells
        for j,v in enumerate(row): cells[j].text=str(v)
    for row in t.rows:
        for c in row.cells:
            c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in c.paragraphs:
                p.paragraph_format.space_after=Pt(0)
                for r in p.runs: r.font.name='宋体'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); r.font.size=Pt(9)
    return t

# Title and front matter (placeholders are intentional).
p=para('等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性','Title',WD_ALIGN_PARAGRAPH.CENTER); p.paragraph_format.first_line_indent=None
para('作者信息待补：姓名；单位；邮编',align=WD_ALIGN_PARAGRAPH.CENTER)
para('通信地址待补；E-mail 待补','Normal',WD_ALIGN_PARAGRAPH.CENTER)
para('中图分类号：待核对    文献标志码：A','Normal',WD_ALIGN_PARAGRAPH.CENTER)
para('摘  要：本文将等离子体层作为受控信道失配场景，研究固定合成测试域上的旋翼微多普勒识别。信道 C、生成器 G 和参数 P 三个二元因素构成 2×2×2 全因子训练域干预，并以 20 个外层种子配对复核。Macro-F1 由 v000 的 0.1864 增至 v111 的 0.9897，端点增益为 0.8033（95% CI：0.7729–0.8299），三阶交互 CGP 为 0.5925（95% CI：0.5260–0.6620）；v011 在 17/20 个种子中出现单类塌缩。结果显示域匹配效应具有路径依赖和条件非加性，结论限于当前解析生成器、七维特征、MLP 及固定协议。','Normal')
para('关键词：等离子体衰减；旋翼微多普勒；训练域匹配；全因子干预；路径敏感性','Normal')
para('Domain Matching and Path Sensitivity of Rotor Micro-Doppler Recognition under Plasma Attenuation','Title',WD_ALIGN_PARAGRAPH.CENTER)
para('Author information to be completed: name; affiliation; postal code','Normal',WD_ALIGN_PARAGRAPH.CENTER)
para('Abstract: This study treats a plasma layer as a controlled channel-mismatch case and examines how training-domain matching changes recognition performance on a fixed synthetic rotor micro-Doppler test domain. Channel matching (C), generator-family matching (G), and parameter-distribution matching (P) are defined as three binary factors in a 2×2×2 factorial intervention, with strict pairing across 20 outer simulation seeds. Macro-F1 increases from 0.1864 at v000 to 0.9897 at v111; the endpoint gain is 0.8033 (paired seed-block bootstrap 95% CI, 0.7729–0.8299), and the third-order interaction CGP is 0.5925 (95% CI, 0.5260–0.6620). The v011 corner shows single-class collapse in 17 of 20 seeds. These results indicate path dependence and conditional non-additivity under the present generator, seven-dimensional representation, MLP and fixed test protocol; they do not establish real-radar or dynamic-plasma performance.','Normal')
para('Keywords: plasma attenuation; rotor micro-Doppler; training-domain matching; factorial intervention; path sensitivity','Normal')

# Match the mature journal paper's layout: front matter full width, body in two columns.
body_section = doc.add_section(WD_SECTION.CONTINUOUS)
sect_pr = body_section._sectPr
cols = sect_pr.xpath('./w:cols')
if cols:
    cols[0].set(qn('w:num'), '2'); cols[0].set(qn('w:space'), '360')
else:
    cols = OxmlElement('w:cols'); cols.set(qn('w:num'), '2'); cols.set(qn('w:space'), '360'); sect_pr.append(cols)
body_section.header_distance = Cm(0.8)
header = body_section.header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.CENTER
hr = header.add_run('系统工程与电子技术    Systems Engineering and Electronics')
hr.font.name='Times New Roman'; hr._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); hr.font.size=Pt(8); hr.font.color.rgb = RGBColor(0,0,0)
# Add a restrained centered page number, matching the mature journal article.
footer = doc.sections[0].footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
fld_begin = footer.add_run()._r
fld_begin.append(OxmlElement('w:fldChar'))
fld_begin[-1].set(qn('w:fldCharType'), 'begin')
instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'), 'preserve'); instr.text = ' PAGE '
fld_begin.append(instr)
fld_end = OxmlElement('w:fldChar'); fld_end.set(qn('w:fldCharType'), 'end'); fld_begin.append(fld_end)

heading('0 引言',1)
intro = standalone_text(section_text(md,'## 0 引言'))
for block in re.split(r'\n\s*\n', intro):
    if block.strip() and not block.lstrip().startswith('#'): para(block)

heading('1 模型与方法',1)
heading('1.1 等离子体传递模型',2)
for block in re.split(r'\n\s*\n', section_text(md,'### 1.2 等离子体传递与旋翼回波')):
    if block.strip() and not block.startswith('|'):
        para(block)
        if 'y(t)' in block: break
heading('1.2 旋翼微多普勒回波',2)
para('旋翼回波 s(t) 由叶片积分模型生成[4]，随机化转速、叶长、姿态、距离和初相，类别为 2、3、4 叶。采样率为 200 kHz，观测时长为 0.05 s。点散射子瞬时频率、叶片闪烁频率和频谱梳状间隔构成三条内部一致性检查链。')
heading('1.3 特征与分类器',2)
para('提取七维特征：包络闪烁频率、正频侧谱宽、包络均值、包络标准差、峰度、谱熵和直流能量占比。标准化参数只由训练集估计。主分析采用单隐层 32 单元 MLP，学习率 0.08，批量 32；主二维实验训练 200 轮。')
para('复噪声实部和虚部相互独立，其标准差为 σn=√[Pref/(2·10^(SNRref/10))]，Pref=10⁻³ 为预先固定的模型幅度平方参考。该噪声协议只描述合成随机性，不代表硬件噪声标定。')

heading('2 C/G/P 全因子域匹配协议',1)
heading('2.1 固定测试域',2)
para('测试端固定为稀疏点散射生成器、fp=9.5 GHz 等离子体工况和联合参数外推域。训练端只改变 C、G、P 三个因素，测试样本不参与训练。')
heading('2.2 三因素八角点',2)
table([
    ['因素','0 水平','1 水平'],['C：信道匹配','源信道','匹配 fp=9.5 GHz 工况'],['G：生成器匹配','连续叶片生成器','稀疏点散射生成器'],['P：参数匹配','转速 60–100 Hz、叶长 0.05–0.10 m、俯仰角 30–70°','转速 105–120 Hz、叶长 0.105–0.120 m、俯仰角 75–90°']])
para('P 因素涉及转速、叶长和俯仰角的联合参数域；0 水平采用源域范围，1 水平采用联合外推范围。')
para('每个种子包含 v000、v100、v010、v110、v001、v101、v011、v111 八个角点。各角点共享类别、样本顺序、随机分位数、接收噪声和稀疏散射随机量，仅按冻结因素水平改变训练库。')
add_fig(FIG/'图1_研究问题与C-G-P全因子协议.png','图1  研究问题与 C/G/P 严格配对全因子协议。',3.15)
heading('2.3 六路径与交互统计',2)
para('三因素加入顺序共有六种：C→G→P、C→P→G、G→C→P、G→P→C、P→C→G、P→G→C。相邻角点差值为路径边际，六条路径顺序平均作为 Shapley 辅助摘要；条件二阶差分为 CG|P、CP|G、GP|C；三阶交互 CGP 为八角点交替差分。主分析使用 n=20 外层种子和 50 000 次配对种子块百分位 bootstrap。')
add_fig(FIG/'图2_信道回波特征识别链.png','图2  等离子体信道—旋翼回波—特征识别链。',3.15)

heading('3 结果与分析',1)
heading('3.1 训练协议与负对照',2)
for block in re.split(r'\n\s*\n', section_text(md,'### 3.1 负对照与训练协议敏感性（图2）')):
    if block.strip() and not block.startswith('|'): para(block)
add_fig(FIG/'图3_训练协议与负对照.png','图3  训练协议敏感性与负对照；误差线按对应实验协议定义。',3.15)
heading('3.2 八角点结果',2)
para('n=20 扩展复核得到八角点均值 v000/v100/v010/v110/v001/v101/v011/v111 = 0.1864/0.3769/0.2086/0.5853/0.2039/0.2232/0.1917/0.9897，端点总增益为 0.8033（paired seed-block bootstrap 95% CI：0.7729～0.8299）。')
table([['角点','C','G','P','Macro-F1 均值','bootstrap 95% CI'],['v000','0','0','0','0.1864','[0.1598, 0.2169]'],['v100','1','0','0','0.3769','[0.3394, 0.4116]'],['v010','0','1','0','0.2086','[0.1756, 0.2481]'],['v110','1','1','0','0.5853','[0.5392, 0.6355]'],['v001','0','0','1','0.2039','[0.1816, 0.2296]'],['v101','1','0','1','0.2232','[0.1847, 0.2695]'],['v011','0','1','1','0.1917','[0.1667, 0.2204]'],['v111','1','1','1','0.9897','[0.9866, 0.9927]']])
add_fig(FIG/'图4_n20八角点结果.png','图4  n=20 八角点 Macro-F1 及配对种子块 bootstrap 区间。',3.15)
heading('3.3 路径敏感性与交互',2)
para('六条加入路径的边际范围为 C/G/P=0.7787/0.7787/0.5581；Shapley 顺序平均为 0.3955/0.2956/0.1122，95% bootstrap 区间分别为 [0.3735,0.4170]/[0.2707,0.3205]/[0.0876,0.1390]。条件交互及三阶交互为 CG|P=0：0.1862 [0.1402,0.2374]，CG|P=1：0.7787 [0.7206,0.8335]，CP|G=0：−0.1713 [−0.2379,−0.1007]，CP|G=1：0.4212 [0.3587,0.4828]，GP|C=0：−0.0345 [−0.0907,0.0247]，GP|C=1：0.5581 [0.4919,0.6211]，CGP：0.5925 [0.5260,0.6620]。Shapley 仅用于压缩六路径信息，不据其数值大小建立 C>G>P 的机制或重要性排序。')
add_fig(FIG/'图5_六路径与条件交互_合并.png','图5  （a）六路径边际；（b）Shapley 顺序平均；（c）条件二阶及三阶交互。',3.15)
heading('3.4 v011 异常分析',2)
para('v011 在 20 个种子中有 17 个为 Macro-F1=0.1667，预测计数为 [150,0,0]；其余 3 个出现 0.3063～0.3513 的部分恢复。训练标签均衡，未检测到 NaN/Inf 或近零尺度特征，标准化参数仅由训练集估计。结果支持“高概率且种子依赖的塌缩候选”，但不支持将其解释为普遍确定性机制。')
add_fig(FIG/'图6_v011异常审计.png','图6  （a）种子级 Macro-F1；（b）预测类别计数；（c）代表性混淆矩阵。',3.15)

heading('4 讨论',1)
for block in re.split(r'\n\s*\n', standalone_text(section_text(md,'## 4 讨论'))):
    if block.strip() and not block.startswith('#'): para(block)

heading('5 结论',1)
for block in re.split(r'\n\s*\n', standalone_text(section_text(md,'## 5 结论'))):
    if block.strip() and not block.startswith('#'): para(block)

heading('作者简介',1)
para('作者简介待补：姓名、出生年份、身份、学位、主要研究方向和 E-mail。')
heading('参考文献',1)
refs = section_text(md,'## 参考文献')
for line in refs.splitlines():
    if re.match(r'^\[\d+\]', line.strip()): para(line.strip())

doc.core_properties.title='等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性'
doc.core_properties.subject='本科阶段科研论文样稿'
out_path = OUT/'等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性.docx'
doc.save(out_path)
print(out_path)
