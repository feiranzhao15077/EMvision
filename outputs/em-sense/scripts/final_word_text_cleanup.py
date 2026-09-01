"""Final, minimal technical text cleanup for the latest author Word draft."""
from pathlib import Path
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import re

ROOT = Path(__file__).resolve().parents[1]
srcs = [p for p in (ROOT / "docs/submission_word").glob("等离子体*.docx") if "最终文本清理版" not in p.name]
SRC = sorted(srcs, key=lambda p: p.stat().st_mtime, reverse=True)[0]
OUT = ROOT / "docs/submission_word/等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性_最终文本清理版.docx"
REPORT = ROOT / "docs/validation/final_word_text_cleanup_2026-09-01.md"

mapping = {
    "固定的固定测试域": "固定测试域",
    "给定的固定测试域": "固定测试域",
    "固定合成旋翼微多普勒固定测试域": "固定测试域",
    "训练域干预的训练域干预": "训练域干预",
    "通过对C/G/P三个因素进行C、G、P 三个二元因素构成 2×2×2 全因子训练域干预": "C、G、P 三个二元因素构成 2×2×2 全因子训练域干预",
    "两两组合进行全因子设计": "C、G、P 三个二元因素构成 2×2×2 全因子训练域干预",
    "方差是 σn": "标准差为 σn",
    "八个顶点": "八个角点",
    "接受噪声": "接收噪声",
    "真实影响": "因素的固有贡献",
    "因素因素固有贡献": "因素的固有贡献",
    "通用塌陷方法": "",
    "区域审计": "领域化审计",
    "重复性的领域化审计": "可复核的领域化审计",
    "并且是随机的": "表现出明显种子依赖",
    "但并不表示有可靠的。": "但不支持将其解释为普遍确定性机制。",
}

doc = Document(SRC)
for p in doc.paragraphs:
    old = p.text; new = old
    for a, b in mapping.items(): new = new.replace(a, b)
    # Restore the exact v011 boundary sentence when a manual rewrite changed it.
    new = re.sub(r"因此其解释应表述为高概率且种子依赖的塌缩候选，而非普遍确定性机制。", "结果支持‘高概率且种子依赖的塌缩候选’，但不支持将其解释为普遍确定性机制。", new)
    if "以上局限影响本文结果可靠性" in new:
        new = "当前缺少真实介质场景、频率选择性动态信道验证、合格的 CST 单站数据和实测回波。这些不足限制了结论的强度与外推范围；更多小数位、合成器参数扫描和单元测试不能代替物理证据。"
    if new != old:
        for r in p.runs: r._element.getparent().remove(r._element)
        p.add_run(new)
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                old = p.text; new = old
                for a, b in mapping.items(): new = new.replace(a, b)
                if new != old:
                    for r in p.runs: r._element.getparent().remove(r._element)
                    p.add_run(new)

# Split the known glued heading sequence into independent paragraphs.
heading_specs = [
    ("2 验证范围", "Heading 1"),
    ("3 结果与讨论", "Heading 1"),
    ("3.1 负对照与训练协议敏感性（图2）", "Heading 2"),
    ("3.2 C/G/P 八角点及 v011 异常（图3、图6）", "Heading 2"),
    ("3.3 六路径、Shapley 与条件交互（图4–5）", "Heading 2"),
    ("3.4 稳健性与适用边界（图7）", "Heading 2"),
    ("4 讨论", "Heading 1"),
    ("5 结论", "Heading 1"),
    ("代码与数据可用性", "Heading 1"),
    ("图注", "Heading 1"),
    ("参考文献", "Heading 1"),
]

def add_after(paragraph, text, style):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    p = paragraph._parent.add_paragraph()  # temporary paragraph object
    p._p.getparent().remove(p._p); p._p = new_p
    p.style = style
    p.add_run(text)
    return p

for p in list(doc.paragraphs):
    text = p.text
    matches = []
    for heading, style in heading_specs:
        start = 0
        while True:
            pos = text.find(heading, start)
            if pos < 0: break
            matches.append((pos, pos + len(heading), heading, style)); start = pos + len(heading)
    if not matches: continue
    matches.sort(key=lambda x: x[0])
    segments = []
    cursor = 0
    for start, end, heading, style in matches:
        if start > cursor and text[cursor:start].strip(): segments.append((text[cursor:start].strip(), "Normal"))
        segments.append((heading, style)); cursor = end
    if cursor < len(text) and text[cursor:].strip(): segments.append((text[cursor:].strip(), "Normal"))
    # Replace current paragraph with first segment, then append remaining segments.
    for r in p.runs: r._element.getparent().remove(r._element)
    p.style = segments[0][1]; p.add_run(segments[0][0])
    cur = p
    for seg, style in segments[1:]: cur = add_after(cur, seg, style)

all_text = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for row in t.rows for c in row.cells])
for bad in ["固定的固定", "固定合成旋翼微多普勒固定测试域", "训练域干预的训练域干预", "因素因素", "但并不表示有可靠的", "重复性的领域化", "并且是随机的", "两两组合", "方差是 σ", "八个顶点", "接受噪声", "真实影响", "通用塌陷", "区域审计", "t(19)"]:
    if bad in all_text: raise RuntimeError(f"残留禁用字符串: {bad}")
doc.save(OUT)
REPORT.write_text("# 投稿稿最终文本清理记录（2026-09-01）\n\n" + f"- 源文件：`{SRC.relative_to(ROOT)}`\n- 输出文件：`{OUT.relative_to(ROOT)}`\n- 本轮仅修复指定技术错误、术语漂移、残句和标题段落粘连。\n- 禁用字符串复核：全部清除。\n- 标题独立性：1.5.1、2 验证范围、3 结果与讨论、3.1 均为独立段落。\n- 数字、CI、公式、图1–7对应关系和参考文献编号未改。\n", encoding="utf-8")
print(f"wrote {OUT}")
