# -*- coding: utf-8 -*-
"""把 D:\\FDTD 下的论文 PDF 抽取为纯文本，供检索关键参数。

输出：outputs/em-sense/data/paper_text/<文件名>.txt（带页码标记）。
"""

import glob
import os

import pdfplumber

SRC_DIR = r"D:\FDTD"
OUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "paper_text",
)
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    pdfs = sorted(glob.glob(os.path.join(SRC_DIR, "*.pdf")))
    for pdf in pdfs:
        name = os.path.splitext(os.path.basename(pdf))[0]
        out = os.path.join(OUT_DIR, name + ".txt")
        if (os.path.exists(out)
                and os.path.getmtime(out) > os.path.getmtime(pdf)):
            print("跳过（已提取）: %s" % name)
            continue
        pages = []
        with pdfplumber.open(pdf) as doc:
            for i, page in enumerate(doc.pages, 1):
                text = page.extract_text() or ""
                pages.append("===== 第 %d 页 =====\n%s" % (i, text))
        with open(out, "w", encoding="utf-8") as fh:
            fh.write("\n\n".join(pages))
        chars = sum(len(p) for p in pages)
        print("%s: %d 页, %d 字符 -> %s" % (name, len(pages), chars, out))


if __name__ == "__main__":
    main()
