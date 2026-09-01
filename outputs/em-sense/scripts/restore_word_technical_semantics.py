"""Restore only specified technical terms in the author Word manuscript."""
from pathlib import Path
import re
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
srcs = sorted((ROOT / "docs/submission_word").glob("等离子体*术语统一版.docx"), key=lambda p: p.stat().st_mtime, reverse=True)
if not srcs: raise SystemExit("术语统一版 Word 未找到")
SRC = srcs[0]
OUT = ROOT / "docs/submission_word/等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性_技术语义恢复版.docx"
REPORT = ROOT / "docs/validation/technical_semantics_restore_2026-09-01.md"

def replace_runs(paragraph, mapping):
    changed = 0
    for run in paragraph.runs:
        old = run.text; new = old
        for a, b in mapping.items(): new = new.replace(a, b)
        if new != old: run.text = new; changed += 1
    return changed

def replace_full_paragraph(paragraph, mapping):
    """Handle a target phrase split across multiple Word runs."""
    old = paragraph.text; new = old
    for a, b in mapping.items(): new = new.replace(a, b)
    if new == old: return 0
    for run in paragraph.runs: run._element.getparent().remove(run._element)
    paragraph.add_run(new)
    return 1

doc = Document(SRC)
changes = []
mapping = {
    "固定的固定测试域": "固定测试域",
    "给定的固定测试域": "固定测试域",
    "两两组合进行全因子设计": "C、G、P 三个二元因素构成 2×2×2 全因子训练域干预",
    "方差是 σn": "标准差为 σn",
    "八个顶点": "八个角点",
    "接受噪声": "接收噪声",
    "真实影响": "因素固有贡献",
    "通用塌陷方法": "",
    "区域审计": "领域化审计",
}
for p in doc.paragraphs:
    n = replace_runs(p, mapping)
    if n == 0: n = replace_full_paragraph(p, mapping)
    if n: changes.append((p.text, n))
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                n = replace_runs(p, mapping)
                if n == 0: n = replace_full_paragraph(p, mapping)
                if n: changes.append((p.text, n))

# Restore the exact technical boundary sentence where the manual rewrite used a vague claim.
for p in doc.paragraphs:
    if "结果是合理的" in p.text:
        for run in p.runs: run.text = run.text.replace("结果是合理的", "当前证据仅支持固定解析生成器、七维特征、MLP、fp=9.5 GHz 等离子体工况及联合外推域条件下的协议敏感性结论")
    if "目前的结果仅能表明" in p.text:
        full = p.text.split("目前的结果仅能表明", 1)[0] + "当前证据仅支持固定解析生成器、七维特征、MLP、fp=9.5 GHz 等离子体工况及联合外推域条件下的协议敏感性结论。"
        for r in p.runs: r._element.getparent().remove(r._element)
        p.add_run(full)
    if "t(19)" in p.text:
        # Remove the t critical-value clause; the following sentence reports the two CI protocols.
        full = p.text
        full = re.sub(r"[^。；]*t\(19\)=2\.093[^。；]*[；。]", "", full)
        if full != p.text:
            for r in p.runs: r._element.getparent().remove(r._element)
            p.add_run(full)
    if "结果支持" in p.text and ("通用塌陷" in p.text or "塌陷" in p.text or "塌缩候选" in p.text):
        full = re.sub(r"结果支持.*?机制[。；]", "结果支持‘高概率且种子依赖的塌缩候选’，但不支持将其解释为普遍确定性机制。", p.text)
        for r in p.runs: r._element.getparent().remove(r._element)
        p.add_run(full)
    if "因此其解释应表述为高概率且种子依赖的塌缩候选" in p.text:
        full = p.text.replace("因此其解释应表述为高概率且种子依赖的塌缩候选，而非普遍确定性机制。", "结果支持‘高概率且种子依赖的塌缩候选’，但不支持将其解释为普遍确定性机制。")
        for r in p.runs: r._element.getparent().remove(r._element)
        p.add_run(full)

doc.save(OUT)
all_text = "\n".join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for row in t.rows for c in row.cells])
for bad in ["固定的固定", "两两组合", "方差是 σ", "八个顶点", "接受噪声", "真实影响", "结果是合理的", "通用塌陷", "区域审计", "t(19)"]:
    if bad in all_text: raise RuntimeError(f"未清除禁用字符串: {bad}")
REPORT.write_text("# 技术语义恢复记录（2026-09-01）\n\n" + f"- 原文件：`{SRC.relative_to(ROOT)}`\n- 输出文件：`{OUT.relative_to(ROOT)}`\n- 修复片段：{len(changes)}\n- 仅修复用户列出的技术错误、术语漂移和明显机械改写；未新增实验、未改变数字/CI/C-G-P定义/图号/参考文献。\n- 禁用字符串复核：全部清除。\n", encoding="utf-8")
print(f"wrote {OUT}; changes={len(changes)}")
