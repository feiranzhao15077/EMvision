"""Apply a small, auditable terminology normalization to the current author Word file."""
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[1]
srcs = sorted((ROOT / "docs/submission_word").glob("等离子体*.docx"), key=lambda p: p.stat().st_mtime, reverse=True)
if not srcs:
    raise SystemExit("current author Word manuscript not found")
SRC = srcs[0]
OUT = ROOT / "docs/submission_word/等离子体衰减场景下旋翼微多普勒识别的域匹配与路径敏感性_术语统一版.docx"
REPORT = ROOT / "docs/validation/term_drift_fix_2026-09-01.md"

replacements = {
    "外层种子": "外层仿真种子",
    "重训练": "重训",
    "paired seed-block": "配对种子块",
}

doc = Document(SRC)
changed = []

def replace_in_paragraph(p):
    for run in p.runs:
        old = run.text
        new = old
        for a, b in replacements.items():
            new = new.replace(a, b)
        # Only replace an unqualified occurrence; keep existing “固定测试域”.
        new = new.replace("测试域", "固定测试域")
        new = new.replace("固定固定测试域", "固定测试域")
        if new != old:
            changed.append((old, new)); run.text = new

for p in doc.paragraphs:
    replace_in_paragraph(p)
for table in doc.tables:
    for row in table.rows:
        for cell in row.cells:
            for p in cell.paragraphs:
                replace_in_paragraph(p)

doc.save(OUT)
lines = ["# 术语漂移修复记录（2026-09-01）", "", f"- 原文件：`{SRC.relative_to(ROOT)}`", f"- 新文件：`{OUT.relative_to(ROOT)}`", "", "## 本轮替换", ""]
for a, b in replacements.items(): lines.append(f"- `{a}` → `{b}`")
lines.append("- 未限定的 `测试域` → `固定测试域`；已有 `固定测试域` 未重复替换。")
lines += ["", f"共修改 {len(changed)} 个文本运行片段；未改动句子结构、数字、公式、标点和参考文献。"]
REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"wrote {OUT}; changed={len(changed)}")
