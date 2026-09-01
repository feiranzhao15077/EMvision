"""Compare terminology in the current author Word manuscript with the frozen Markdown."""
from pathlib import Path
import json, re
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
md = ROOT / "docs/论文初稿-EMVision-2026-08-24.md"
docs = sorted((ROOT / "docs/submission_word").glob("等离子体*.docx"), key=lambda p: p.stat().st_mtime, reverse=True)
if not docs:
    raise SystemExit("current Word manuscript not found")
word = docs[0]

def word_text(path):
    d = Document(path)
    parts = [p.text for p in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            parts.extend(c.text for c in row.cells)
    return "\n".join(parts)

texts = {"markdown": md.read_text(encoding="utf-8"), "word": word_text(word)}
terms = [
    "等离子体层", "等离子体鞘套", "等离子体衰减", "旋翼微多普勒", "微多普勒",
    "训练域", "测试域", "训练端", "测试端", "固定测试域", "固定测试端",
    "信道匹配", "生成器家族匹配", "参数分布匹配", "稀疏点散射生成器", "稀疏散射生成器",
    "连续生成器", "分段解析生成器", "Macro-F1", "Macro F1", "Shapley", "顺序平均", "归因",
    "交互", "非加性", "路径依赖", "路径敏感性", "载频", "等离子体频率", "fp", "f0", "fν",
    "外层仿真种子", "种子块 bootstrap", "paired seed-block", "Student-t", "固定模型", "重训模型",
    "FDTD", "PO", "Mie", "CST",
]
counts = {name: {term: text.count(term) for term in terms} for name, text in texts.items()}
variants = {
    "metric": ["Macro-F1", "Macro F1", "宏平均F1", "宏平均 F1"],
    "test_domain": ["固定测试域", "固定测试端", "测试域", "测试端"],
    "plasma": ["等离子体层", "等离子体鞘套", "等离子体衰减"],
    "attribution": ["归因", "性能分解", "路径审计", "路径敏感性"],
}
variant_counts = {group: {name: {v: text.count(v) for v in vals} for name, text in texts.items()} for group, vals in variants.items()}
out = ROOT / "docs/validation/term_drift_audit_2026-09-01.json"
out.write_text(json.dumps({"word": str(word.relative_to(ROOT)), "counts": counts, "variant_counts": variant_counts}, ensure_ascii=False, indent=2), encoding="utf-8")

report = ROOT / "docs/validation/term_drift_audit_2026-09-01.md"
lines = ["# 新文稿术语漂移审计（2026-09-01）", "", f"对照文件：`{word.relative_to(ROOT)}` 与冻结 Markdown 母稿。", "", "## 关键术语计数", "", "| 术语 | Markdown | Word | 差值 |", "|---|---:|---:|---:|"]
for term in terms:
    a, b = counts["markdown"][term], counts["word"][term]
    if a or b:
        lines.append(f"| {term} | {a} | {b} | {b-a:+d} |")
lines += ["", "## 审计结论", "", "- 本审计只比较文本术语，不修改任何文稿。", "- 计数差异允许来自图注、表格重排和 Word 转换产生的换行；出现同义词组同时非零时需要人工确认。", "- 重点检查 C/G/P 定义、固定测试域、fp/f0、Macro-F1、Shapley、交互、n=20 与 v011。"]
report.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"audited {word.name}")
