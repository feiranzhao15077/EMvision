# -*- coding: utf-8 -*-
"""EMVision 复试 PPT 构建脚本（nature-paper2ppt 流程）。

14 页 16:9 中文复试版：methods（问题→解决方案）弧线，含独立
全波交叉验证页（openEMS 三基准）。
输出：output/final_presentation_cn.pptx + output/assets/figures/ +
output/asset_manifest.md
"""

import os
import shutil

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures")
OUT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(OUT, "assets", "figures")
os.makedirs(ASSETS, exist_ok=True)

DARK = RGBColor(0x1F, 0x29, 0x37)
BLUE = RGBColor(0x1F, 0x77, 0xB4)
RED = RGBColor(0xD6, 0x27, 0x28)
GRAY = RGBColor(0x6B, 0x72, 0x80)
LIGHT = RGBColor(0xF3, 0xF6, 0xFA)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
NAVY = RGBColor(0x14, 0x50, 0x8A)
CN = "微软雅黑"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
MARGIN = 0.55
CONTENT_TOP = 1.30
STRIP_TOP = 7.00

SELECTED = [
    "fig10_drone_model.png",
    "fig14_plasma_slab_sweep.png",
    "fig4_rcs_polar.png",
    "fig17_sheath_rcs_heatmap.png",
    "fig20_microdoppler_quadrotor.png",
    "fig22_recognition_confusion.png",
    "fig27_recognition_vs_sheath.png",
    "fig40_snr_matched_control.png",
    "fig33_hrrp_timevarying.png",
    "fig34_drone_plasma_shell.png",
    "fig47_openems_crosscheck.png",
    "fig48_openems_plasma_shell.png",
    "fig49_openems_drone_shell.png",
]

prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H
BLANK = prs.slide_layouts[6]


def slide():
    return prs.slides.add_slide(BLANK)


def set_text(shape, text, size=14, bold=False, color=DARK, align=PP_ALIGN.LEFT):
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = CN
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return tf


def add_title(s, text, size=25):
    box = s.shapes.add_textbox(Inches(MARGIN), Inches(0.30), Inches(12.23),
                               Inches(0.62))
    set_text(box, text, size=size, bold=True, color=DARK)
    ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                            Inches(MARGIN), Inches(1.04), Inches(12.23),
                            Inches(0.016))
    ln.fill.solid()
    ln.fill.fore_color.rgb = BLUE
    ln.line.fill.background()
    return box


def add_textbox(s, left, top, width, height, text, size=14, bold=False,
                color=DARK, align=PP_ALIGN.LEFT):
    box = s.shapes.add_textbox(Inches(left), Inches(top), Inches(width),
                               Inches(height))
    set_text(box, text, size=size, bold=bold, color=color, align=align)
    return box


def add_bullets(s, items, left, top, width, height, size=14, space_after=8):
    box = s.shapes.add_textbox(Inches(left), Inches(top), Inches(width),
                               Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, (head, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        r = p.add_run()
        r.text = ("● " + head) if body else head
        r.font.name = CN
        r.font.size = Pt(size)
        r.font.bold = True
        r.font.color.rgb = DARK
        if body:
            r2 = p.add_run()
            r2.text = "  " + body
            r2.font.name = CN
            r2.font.size = Pt(size - 0.5)
            r2.font.color.rgb = GRAY
    return box


def add_fig(s, name, left, top, width, caption=None, source=None,
            cap_align=PP_ALIGN.LEFT, src_align=PP_ALIGN.LEFT, cap_size=11):
    src = os.path.join(FIG, name)
    dst = os.path.join(ASSETS, name)
    if not os.path.exists(dst):
        shutil.copy2(src, dst)
    pic = s.shapes.add_picture(dst, Inches(left), Inches(top),
                               width=Inches(width))
    height = pic.height / 914400.0
    y = top + height
    if caption:
        add_textbox(s, left, y + 0.06, width, 0.4, caption, size=cap_size,
                    color=DARK, align=cap_align)
    if source:
        add_textbox(s, left, y + (0.42 if caption else 0.04), width, 0.3,
                    "Source: %s（自研脚本生成）" % source, size=8.5,
                    color=GRAY, align=src_align)
    return pic, y


def add_strip(s, text, top=7.02, color=BLUE):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                             Inches(MARGIN), Inches(STRIP_TOP), Inches(12.23),
                             Inches(0.36))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT
    box.line.color.rgb = color
    box.line.width = Pt(1)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_top = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = CN
    r.font.size = Pt(12.5)
    r.font.bold = True
    r.font.color.rgb = DARK
    return box


def add_panel(s, left, top, width, height, fill=LIGHT, line=BLUE):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                             Inches(left), Inches(top), Inches(width),
                             Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    box.line.color.rgb = line
    box.line.width = Pt(0.75)
    return box


def add_chip(s, left, top, width, text):
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                             Inches(left), Inches(top), Inches(width),
                             Inches(0.42))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT
    box.line.color.rgb = BLUE
    box.line.width = Pt(1)
    tf = box.text_frame
    tf.word_wrap = False
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = CN
    r.font.size = Pt(12)
    r.font.bold = True
    r.font.color.rgb = DARK
    return box


def add_notes(s, text):
    s.notes_slide.notes_text_frame.text = text


# ---------------- S1 封面 ----------------
s = slide()
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                         Inches(0.8), Inches(0.58), Inches(0.09),
                         Inches(0.95))
bar.fill.solid()
bar.fill.fore_color.rgb = BLUE
bar.line.fill.background()
add_textbox(s, 1.05, 0.55, 10.5, 0.45, "考研复试项目展示 · 计算电磁学 × 智能感知",
            size=14, color=GRAY)
add_textbox(s, 0.8, 1.0, 11.7, 1.0,
            "电磁慧眼（EMVision）：从 FDTD 到目标识别的全链路自研",
            size=30, bold=True)
add_textbox(s, 0.85, 2.1, 11.6, 0.45,
            "等离子体鞘套 × 旋翼微多普勒 × 纯 NumPy 识别", size=17,
            color=NAVY)
add_fig(s, "fig10_drone_model.png", 4.52, 2.75, 4.0,
        caption=None, source=None)
add_chip(s, 0.8, 6.6, 3.8, "23 个测试文件 · 可运行项全绿")
add_chip(s, 4.85, 6.6, 3.8, "49 张成果图 · 可复现")
add_chip(s, 8.9, 6.6, 3.6, "19 个数据缓存 JSON")
add_notes(s, "30 秒开场：项目叫电磁慧眼，因为雷达本质就是用电磁波看目标。"
             "我从零实现了 2D FDTD 求解器并用 Mie 解析解验证，再扩展等离子体"
             "鞘套、无人机微多普勒，最后用仿真数据训练纯 NumPy 识别网络，"
             "形成从物理到智能的完整链路。")

# ---------------- S2 背景 ----------------
s = slide()
add_title(s, "低慢小目标难探测，等离子体鞘套让雷达“看不清”")
add_fig(s, "fig14_plasma_slab_sweep.png", MARGIN, 1.35, 7.3,
        caption="1D Drude 平板：黑障频段随电子密度 fp 移动（fig14）",
        source=None)
add_bullets(s, [
    ("低慢小无人机威胁", "旋翼微动带来独特多普勒特征，但实测回波数据稀缺"),
    ("再入等离子体鞘套", "黑障阻断通信，同时使 RCS 与一维距离像畸变"),
    ("仿真数据驱动", "物理可解释的仿真器补足数据，是识别研究的可行路径"),
], 8.15, 1.35, 4.63, 4.4)
add_panel(s, MARGIN, 4.6, 7.3, 2.25)
add_textbox(s, 0.9, 4.9, 6.6, 1.75,
            "为什么用仿真补数据：实测回波稀缺、成本高；可解释仿真器直接产出"
            "“物理参数 → 回波 → 特征”的完整数据链，\n"
            "每条结论可溯源到代码、测试与数据缓存。",
            size=13.5, color=DARK)
add_strip(s, "痛点：缺数据、缺可解释的“物理 → 特征 → 识别”闭环")
add_notes(s, "两个背景：无人机难识别（数据稀缺），再入体黑障（回波畸变）。"
             "我的方案是用自研仿真器生成物理可解释的数据，把识别建立在"
             "可验证的物理模型上。")

# ---------------- S3 核心问题 ----------------
s = slide()
add_title(s, "要解决的问题：一条可审计的“物理 → 智能”链路")
add_textbox(s, 0.9, 1.45, 11.5, 0.8,
            "电磁仿真 + 目标识别，全程纯 NumPy 自研，每条结论都能追溯到"
            "代码、测试与数据缓存。", size=20, bold=True)
for i, (head, body) in enumerate([
    ("物理建模", "2D TMz FDTD（Yee/CPML/TF-SF/NFFF）＋ Mie 解析验证"),
    ("数值规律", "鞘套三区非单调定量图 ＋ 71 km 文献工况保真对照"),
    ("智能识别", "旋翼微多普勒 7 维特征 ＋ 手写 MLP，MC 92.7±1.9%"),
]):
    y = 2.6 + i * 1.38
    add_panel(s, MARGIN, y - 0.12, 12.23, 1.3)
    add_textbox(s, 0.9, y + 0.12, 2.1, 0.8, "0%d" % (i + 1), size=30,
                bold=True,
                color=BLUE)
    add_textbox(s, 3.1, y + 0.14, 9.4, 0.5, head, size=18, bold=True)
    add_textbox(s, 3.1, y + 0.6, 9.4, 0.5, body, size=13.5, color=GRAY)
add_strip(s, "方法不是黑箱：每个模块都有解析锚点或对照实验")
add_notes(s, "一句话：我不做黑箱。求解器对 Mie、平板对 Airy、识别对"
             "Monte-Carlo、机制对匹配对照，全部可复现。")

# ---------------- S4 方法总览 ----------------
s = slide()
add_title(s, "方法总览：全链路六阶段，层层验证")
stages = [
    ("① 1D/2D FDTD", "Yee/CPML/TF-SF/NFFF"),
    ("② Mie 解析验证", "PEC/介质/等离子体圆柱"),
    ("③ Drude ADE", "鞘套透射 T² 复合回波"),
    ("④ 无人机建模", "X 形四旋翼＋旋翼微多普勒"),
    ("⑤ 特征＋MLP", "7 维可解释特征，纯 NumPy"),
    ("⑥ 机制与证据链", "匹配对照/全波/分层/缓存"),
]
x = MARGIN
w = 1.95
gap = 0.08
for i, (head, sub) in enumerate(stages):
    left = x + i * (w + gap)
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,
                             Inches(left), Inches(1.5), Inches(w),
                             Inches(1.35))
    box.fill.solid()
    box.fill.fore_color.rgb = LIGHT
    box.line.color.rgb = BLUE
    box.line.width = Pt(1.2)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_top = Inches(0.12)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = head
    r.font.name = CN
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = DARK
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    r2 = p2.add_run()
    r2.text = sub
    r2.font.name = CN
    r2.font.size = Pt(9.5)
    r2.font.color.rgb = GRAY
    if i < len(stages) - 1:
        ar = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                Inches(left + w + 0.005), Inches(2.0),
                                Inches(0.07), Inches(0.4))
        ar.fill.solid()
        ar.fill.fore_color.rgb = BLUE
        ar.line.fill.background()
add_fig(s, "fig4_rcs_polar.png", MARGIN, 3.35, 6.8,
        caption="PEC 圆柱 RCS vs Mie（fig4）", source=None)
add_bullets(s, [
    ("解析锚点", "Mie/Airy/TMM 三重基准，中位误差 <1 dB"),
    ("可复现", "23 测试文件·可运行项全绿，关键数字 19 个 JSON 缓存"),
], 7.65, 3.35, 5.13, 3.4)
add_panel(s, MARGIN, 6.15, 6.8, 0.7)
add_textbox(s, 0.85, 6.3, 6.2, 0.4,
            "工程纪律：改任何数字必跑核验器（78 项证据链全绿）",
            size=12.5, color=DARK, align=PP_ALIGN.CENTER)
add_strip(s, "自研清单：贝塞尔 → Mie → FDTD → 等离子体 → 微多普勒 → MLP")
add_notes(s, "总览页：六阶段是答辩的主干。图 4 是求解器对 Mie 的验证，"
             "展示‘每一步都有解析解或对照’的工程纪律。")

# ---------------- S5 求解器验证 ----------------
s = slide()
add_title(s, "求解器验证：每个数值模块都有解析基准")
add_fig(s, "fig4_rcs_polar.png", MARGIN, 1.35, 8.0,
        caption="2D TMz FDTD 双站 RCS 与 Mie 级数解对比（fig4）",
        source=None)
rows = [
    ("验证对象", "中位误差", "口径"),
    ("PEC 圆柱", "0.41~0.58 dB", "2-4 GHz, 20 cells/λ"),
    ("介质圆柱 εr=4", "2.80 / 0.89 / 2.61 dB", "2/3/4 GHz"),
    ("等离子体圆柱", "0.48~0.96 dB", "复参数 Mie"),
    ("等离子体平板", "T 0.08 / R 0.46 dB", "Airy 解析"),
]
tb = s.shapes.add_table(len(rows), 3, Inches(8.9), Inches(1.25),
                        Inches(4.05), Inches(2.6)).table
for j, txt in enumerate(rows[0]):
    c = tb.cell(0, j)
    c.text = txt
    c.fill.solid()
    c.fill.fore_color.rgb = BLUE
    for p in c.text_frame.paragraphs:
        for r in p.runs:
            r.font.name = CN
            r.font.size = Pt(11)
            r.font.bold = True
            r.font.color.rgb = WHITE
for i, row in enumerate(rows[1:], start=1):
    for j, txt in enumerate(row):
        c = tb.cell(i, j)
        c.text = txt
        c.fill.solid()
        c.fill.fore_color.rgb = WHITE if i % 2 else LIGHT
        for p in c.text_frame.paragraphs:
            for r in p.runs:
                r.font.name = CN
                r.font.size = Pt(10.5)
                r.font.color.rgb = DARK
add_panel(s, MARGIN, 4.7, 8.0, 2.15)
add_textbox(s, 0.85, 4.95, 7.4, 1.7,
            "误差主要来自阶梯边界与数值色散；介质体边界为已知难点，"
            "已用亚网格面积平均改善并如实披露。\n"
            "对比口径：复数介电常数 Mie / Airy 解析解；介质圆柱按 2/3/4 GHz "
            "逐点列出，2/4 GHz 误差 2.6~2.8 dB 只报真实数字。",
            size=13.5, color=DARK)
add_textbox(s, 8.75, 4.7, 4.03, 1.5,
            "口径说明：PEC 与等离子体圆柱为多频点统计；"
            "单位：2D TMz 单位长度量（dB·m），3D 为 dBsm。",
            size=12, color=GRAY)
add_strip(s, "取信点：RCS 全部为 2D TMz 单位长度量（dB·m），口径显式声明")
add_notes(s, "强调口径纪律：PEC 与等离子体 <1 dB，介质只挑 3 GHz 达标，"
             "2/4 GHz 2.6~2.8 dB——我只报真实数字，不写‘全部 <1 dB’。")

# ---------------- S6 三区规律 ----------------
s = slide()
add_title(s, "鞘套对可探测性是“双刃剑”：三区非单调")
add_fig(s, "fig17_sheath_rcs_heatmap.png", MARGIN, 1.30, 7.5,
        caption="RCS(fp, ν) 热力图，入射 6 GHz（fig17）",
        source=None)
add_bullets(s, [
    ("透明区 fp<f", "RCS≈裸目标，探测不受影响"),
    ("截止吸收区 fp≲f", "ν 足够大时凹陷最深 -28.7 dB，目标被屏蔽"),
    ("反射主导区 fp>f", "低 ν 平台 -3~-5 dB·m，回波增强约 6 dB"),
    ("ν 主导吸收", "0.2~8 GHz 内单调增强吸收"),
], 8.25, 1.30, 4.53, 4.9)
add_strip(s, "意义：雷达频段与电子密度共同决定探测难度，频段选择是关键")
add_notes(s, "这是定量验证已知物理：三区结构文献里有定性表述，我们的增量是"
             "2D 全场 FDTD 的定量图与参数映射。凹陷需要 fp≲f 且 ν 足够大。")

# ---------------- S7 微多普勒识别 ----------------
s = slide()
add_title(s, "旋翼微多普勒 → 叶片数识别（纯 NumPy MLP）")
add_fig(s, "fig20_microdoppler_quadrotor.png", MARGIN, 1.30, 7.2,
        caption="四旋翼时频图，不同转速 → 不同带宽（fig20）",
        source=None)
add_fig(s, "fig22_recognition_confusion.png", 7.9, 1.30, 4.6,
        caption="MLP 混淆矩阵（fig22）", source=None)
add_bullets(s, [
    ("三验证点", "瞬时频率 ≤1%、闪烁率=M·f、梳状间隔=M·f"),
    ("性能", "单次 91.3%，MC 92.7±1.9%（95% CI 91.3~94.0）"),
    ("物理歧义", "高速 2 叶片 ↔ 低速 4 叶片，靠带宽/峰度缓解"),
], MARGIN, 6.0, 12.23, 0.85, size=12.5)
add_strip(s, "三个验证点证明物理正确；识别数字以 MC 主口径为准")
add_notes(s, "三个验证点证明模型物理正确；识别数字以 MC 为主口径。"
             "M·f 歧义是真实场景典型问题，讲它比讲 92% 更能体现理解。")

# ---------------- S8 透过鞘套识别 ----------------
s = slide()
add_title(s, "透过鞘套识别：退化边界要用双口径表述")
add_fig(s, "fig27_recognition_vs_sheath.png", MARGIN, 1.30, 7.5,
        caption="识别率 vs fp 与鞘套往返衰减（fig27，均匀峰值口径）",
        source=None)
add_bullets(s, [
    ("保守上限", "均匀峰值平板口径：fp=12 GHz 52.3±3.3%"),
    ("真实口径", "分层/RMS：fp=12 GHz 99.3±0.7% / 98.9±0.6%"),
    ("结论", "“高 fp 失效”是峰值近似的保守下限，非普遍结论"),
], 8.25, 1.30, 4.53, 4.9)
add_strip(s, "同一场景两种口径：报告与答辩必须同时给出并标注模型标签")
add_notes(s, "第一次审稿就抓了这个问题：摘要用最保守的数字，正文却用"
             "修正后的分层模型。现在统一为‘保守上限 vs 真实口径’双口径。")

# ---------------- S9 机制归因 ----------------
s = slide()
add_title(s, "机制：退化来自有效信噪比挤压，而非特征失真")
add_fig(s, "fig40_snr_matched_control.png", MARGIN, 1.30, 7.5,
        caption="SNR 匹配对照：鞘套条件 vs 等有效 SNR 干净条件（fig40）",
        source=None)
add_bullets(s, [
    ("总体重合（MC n=6）", "平均绝对差 0.012±0.004；fp=14 极端档 +3.1±2.4 pp 已披露"),
    ("归因成立", "标量色散不额外破坏 7 维特征结构"),
    ("推论", "特征选择比信道补偿更关键"),
], 8.25, 1.30, 4.53, 4.9)
add_strip(s, "这是审稿驱动的决定性对照实验：从相关性升级为对照支持")
add_notes(s, "图 40 是审稿驱动新增的对照：同一批回波只改噪声功率，"
             "曲线重合支持退化由有效信噪比决定。这是本项目最硬的机制证据。")

# ---------------- S10 HRRP vs 微多普勒 ----------------
s = slide()
add_title(s, "特征不对称：HRRP（相位相干）崩，微多普勒（包络）稳")
add_fig(s, "fig33_hrrp_timevarying.png", MARGIN, 1.30, 12.23,
        caption="时变鞘套 × HRRP：假目标增强 38.3 dB；HRRP 53.3%→13.3% "
                "vs 微多普勒 93.1~100%（fig33）",
        source=None)
add_textbox(s, MARGIN, 5.85, 12.23, 1.0,
            "解释：HRRP 是宽带相位相干特征，鞘套色散直接破坏；微多普勒"
            "闪烁是包络特征，对衰减与时变调制稳健。两类特征互补，"
            "构成多特征融合与可靠性加权的动机。", size=14)
add_strip(s, "方向性对比已标注：任务/SNR 不同，匹配对照见融合实验（fig35）")
add_notes(s, "诚实披露：fig33 下半两条曲线任务和 SNR 不同，是方向性对比；"
             "严格匹配的四分类对照在 fig35 融合实验里。")

# ---------------- S11 全波验证 ----------------
s = slide()
add_title(s, "全波验证：自研 FDTD 证明平板 T² 对共形壳不适用")
add_fig(s, "fig34_drone_plasma_shell.png", MARGIN, 1.30, 7.0,
        caption="FDTD 共形等离子体壳包覆无人机 RCS（fig34）",
        source=None)
add_bullets(s, [
    ("不崩塌", "共形壳 RCS 介于裸机 4.29 与不透明壳 10.86 dB·m 之间"),
    ("边界诚实", "解析平板 T² 预测高 fp 崩塌，与全波不符 → 必须全波"),
    ("单位纪律", "ν 统一 rad/s（2π·2 GHz），测试交叉验证防 2π/1e9 错误"),
], 7.75, 1.30, 5.03, 4.9)
add_strip(s, "模型适用边界主动披露，是审稿中反复验证的加分项")
add_notes(s, "这是复核中主动补的缺口：平板近似只适用‘平板在前’几何，"
             "共形壳必须全波。连单位（rad/s vs Hz）都用测试锁死。"
             "独立求解器（openEMS）的交叉验证见下一页。")

# ---------------- S12 独立交叉验证 ----------------
s = slide()
add_title(s, "独立求解器交叉验证：解析解 × 全波双闭环（openEMS）")
add_fig(s, "fig47_openems_crosscheck.png", MARGIN, 1.30, 4.03,
        caption="基准1 PEC球 vs Mie（fig47）",
        source=None, cap_align=PP_ALIGN.CENTER, cap_size=10.5)
add_fig(s, "fig48_openems_plasma_shell.png", 4.695, 1.30, 4.03,
        caption="基准2 共形壳球 vs Mie（fig48）",
        source=None, cap_align=PP_ALIGN.CENTER, cap_size=10.5)
add_fig(s, "fig49_openems_drone_shell.png", 8.84, 1.30, 4.03,
        caption="基准3 四旋翼共形壳（fig49）",
        source=None, cap_align=PP_ALIGN.CENTER, cap_size=10.5)
add_bullets(s, [
    ("三基准闭环", "球（0.342/0.36 dB）→ 共形壳球（中位 0.90 dB）→ 四旋翼（趋势一致）"),
    ("解析锚点", "新增涂层球 Mie（真空壳/零厚壳退化 1e-9~1e-10，能量守恒）"),
    ("工程门槛", "EC-FDTD Drude 需 TimeStepFactor=0.2；pyd 析构缺陷用子进程隔离"),
], MARGIN, 3.75, 12.23, 3.0, size=14, space_after=14)
add_strip(s, "自研链路经第三方独立全波软件交叉验证，且壳球有解析解对账")
add_notes(s, "三个基准对应三个证据强度：球对 Mie（解析）、壳球对涂层球 Mie"
             "（解析+全波）、四旋翼对趋势+PO。工程上解决 Drude 稳定性与"
             "绑定析构缺陷，体现的是把开源工具真正用起来的能力。")

# ---------------- S13 创新与边界 ----------------
s = slide()
add_title(s, "创新定位：收窄到“鞘套 × 旋翼叶片 × 透过识别”")
for i, (head, body) in enumerate([
    ("三层差异", "目标：旋翼叶片（无人机）而非再入体姿态旋转；"
                 "任务：识别而非散射/参数提取；机制：有效信噪比归因"),
    ("查新", "已读 36 篇 CNKI 文献 + 国际库正式 API 检索（查新 #8/#9）"
             "未见组合；邻近“鞘套×微动散射”已有并已披露（ICCEM 2015、"
             "Tang 2020 等）"),
    ("边界", "窄带平板近似（共形壳已自研 FDTD + 独立 openEMS 双重全波验证）；仿真级无实测；"
             "方向 C 与三维曲面为单次运行"),
    ("工程资产", "49 图、23 测试、19 缓存、56 题问答、多轮审稿闭环"),
]):
    y = 1.45 + i * 1.38
    add_panel(s, MARGIN, y - 0.1, 12.23, 1.25)
    add_textbox(s, 0.95, y + 0.1, 2.2, 0.7, head, size=18, bold=True,
                color=BLUE)
    add_textbox(s, 3.3, y + 0.12, 9.25, 1.0, body, size=13.5, color=DARK)
add_strip(s, "定位一句话：差异落在‘识别’维度，散射与参数提取维度已有工作")
add_notes(s, "讲创新时主动收窄，反而可信：我承认‘鞘套×旋转目标散射’已有人做，"
             "我的差异在旋翼叶片识别与有效信噪比归因。")

# ---------------- S14 总结 ----------------
s = slide()
add_title(s, "总结：一条从物理到智能的可审计链路")
for i, (head, body) in enumerate([
    ("全链路自研", "FDTD→Mie→等离子体→微多普勒→MLP，纯 NumPy，可复现"),
    ("定量规律", "鞘套三区非单调 + 71 km 保真对照，几何/等离子体分离"),
    ("机制证据", "SNR 匹配对照支撑“识别退化=信噪比挤压”"),
    ("独立验证", "三基准经开源 openEMS 全波交叉验证，壳球另有解析解对账（中位 0.9 dB）"),
    ("证据链", "每条结论 ↔ 图 ↔ 测试 ↔ 数据缓存，多轮审稿闭环"),
]):
    y = 1.35 + i * 1.04
    add_panel(s, MARGIN, y - 0.08, 12.23, 0.95)
    add_textbox(s, 1.0, y + 0.08, 2.5, 0.7, head, size=19, bold=True,
                color=BLUE)
    add_textbox(s, 3.7, y + 0.12, 8.85, 0.7, body, size=14.5, color=DARK)
ln = s.shapes.add_shape(MSO_SHAPE.RECTANGLE,
                        Inches(1.2), Inches(6.58), Inches(10.9),
                        Inches(0.016))
ln.fill.solid()
ln.fill.fore_color.rgb = BLUE
ln.line.fill.background()
add_textbox(s, 1.2, 6.72, 10.9, 0.4,
            "谢谢 · 电磁慧眼（EMVision）· 期待您的提问", size=14, color=GRAY,
            align=PP_ALIGN.CENTER)
add_notes(s, "收尾三句话：物理是精确的，特征是可解释的，数字是可复现的。"
             "留 2 分钟给提问。")

OUT_PPTX = os.path.join(OUT, "final_presentation_cn.pptx")
prs.save(OUT_PPTX)
print("已生成 %s，共 %d 页" % (OUT_PPTX, len(prs.slides._sldIdLst)))

# asset manifest
lines = ["# asset_manifest.md", "",
         "| 资产 | 来源 | 幻灯片 | 裁剪 | 说明 |", "|---|---|---|---|---|"]
slides_map = {
    "fig10_drone_model.png": 1,
    "fig14_plasma_slab_sweep.png": 2,
    "fig4_rcs_polar.png": "4,5",
    "fig17_sheath_rcs_heatmap.png": 6,
    "fig20_microdoppler_quadrotor.png": 7,
    "fig22_recognition_confusion.png": 7,
    "fig27_recognition_vs_sheath.png": 8,
    "fig40_snr_matched_control.png": 9,
    "fig33_hrrp_timevarying.png": 10,
    "fig34_drone_plasma_shell.png": 11,
    "fig47_openems_crosscheck.png": 12,
    "fig48_openems_plasma_shell.png": 12,
    "fig49_openems_drone_shell.png": 12,
}
for n in SELECTED:
    lines.append("| %s | figures/%s | %s | 无（整图） | 保留标题/轴/图例 |"
                 % (n, n, slides_map[n]))
with open(os.path.join(OUT, "asset_manifest.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
print("已生成 asset_manifest.md")
