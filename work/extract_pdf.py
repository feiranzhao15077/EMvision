# -*- coding: utf-8 -*-
import sys
from pypdf import PdfReader

p = r"C:\Users\15077\Documents\xwechat_files\wxid_cmk2d870pb7v22_ce35\temp\RWTemp\2026-08\554fa9f5085251771e8813ecfb681934\020物理学院硕士研究生招生导师一览表.pdf"
sys.stdout.reconfigure(encoding="utf-8")

r = PdfReader(p)
print("pages:", len(r.pages))
for i, page in enumerate(r.pages):
    t = page.extract_text() or ""
    print(f"===== PAGE {i+1} =====")
    print(t)
