from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/undergrad_sample'
doc=Document(); s=doc.sections[0]; s.page_width=Cm(21.0); s.page_height=Cm(29.7); s.top_margin=Cm(1.5); s.bottom_margin=Cm(1.5); s.left_margin=Cm(1.8); s.right_margin=Cm(1.8)
for name,size in [('Normal',10.5),('Heading 1',13)]:
    st=doc.styles[name]; st.font.name='宋体'; st._element.rPr.rFonts.set(qn('w:eastAsia'),'宋体'); st.font.size=Pt(size)
st=doc.styles['Title']; st.font.name='黑体'; st._element.rPr.rFonts.set(qn('w:eastAsia'),'黑体'); st.font.size=Pt(18)
def p(t,style='Normal',align=None):
    x=doc.add_paragraph(style=style); x.add_run(t); x.paragraph_format.line_spacing=1.05
    if style=='Normal': x.paragraph_format.first_line_indent=Cm(.74)
    if align is not None: x.alignment=align
    return x
p('本科科研工作简介：电磁慧眼（EMVision）','Title',WD_ALIGN_PARAGRAPH.CENTER)
p('姓名：__________　单位：__________　方向：计算电磁学 / 雷达目标识别',align=WD_ALIGN_PARAGRAPH.CENTER)
p('一、研究主题','Heading 1')
p('围绕“等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性”，建立从电磁散射建模、等离子体信道、旋翼回波生成到机器学习识别的可复核合成研究链路。项目重点不是追求单一最高识别率，而是回答不同训练域匹配组合如何改变固定测试域性能。')
p('二、技术路线','Heading 1')
p('首先实现二维 TMz FDTD，并用 Mie 级数和 Airy/传递矩阵解析结果做实现锚定；随后采用 Drude 色散模型和 ADE/传递系数构造等离子体信道，生成包含 2、3、4 叶旋翼微多普勒结构的回波。再提取闪烁频率、谱宽、包络统计量、峰度、谱熵和直流占比等七维特征，用单隐层 MLP 完成基线分类。最后固定稀疏点散射、fp=9.5 GHz 和联合外推参数测试域，将信道 C、生成器 G、参数分布 P 设为三个二元训练因素，形成 2×2×2 八角点、六条加入路径和交互审计。')
p('三、核心结果','Heading 1')
p('n=20 严格配对分析中，v000 到 v111 的端点总增益为 0.8033（95% bootstrap CI：0.7729～0.8299），三阶交互 CGP 为 0.5925（95% CI：0.5260～0.6620）。v011 在 20 个种子中有 17 个出现 Macro-F1=0.1667 的单类塌缩，说明该异常是高概率且种子依赖的塌缩候选。六条路径的边际差异表明，单一路径增量不能直接解释为因素的固有贡献；Shapley 仅作为顺序平均摘要。')
p('四、个人能力与工程习惯','Heading 1')
p('能够独立阅读 Maxwell 方程、色散介质模型和散射解析解，编写 NumPy 数值程序，设计训练/测试划分和随机种子协议，并用单元测试、解析锚点、负对照、bootstrap 区间和固定校验和检查结果。发现 PO、噪声协议和 CST 几何口径不足时，主动修正实现、重算并撤回不合格强结论。')
p('五、研究边界与下一步','Heading 1')
p('当前证据属于固定解析生成器、七维特征、MLP 和合成测试域条件下的协议敏感性，不等同于真实雷达或真实等离子体性能。下一步将优先补充真实介质来源、频率选择性动态信道、合格的单站全波数据和实测回波，再评估结论的物理外推范围。')
p('项目材料：代码、数据、图件和验证记录均在项目仓库中按固定提交管理；本简介用于联系导师时快速说明本科阶段科研训练内容。')
doc.save(OUT/'本科科研工作简介.docx')
print(OUT/'本科科研工作简介.docx')
