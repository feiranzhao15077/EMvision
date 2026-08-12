# -*- coding: utf-8 -*-
"""一次性抽取 2026-08-12 新增的 9 篇论文 PDF → paper_text/。"""

import os

import pdfplumber

SRC_DIR = r"D:\FDTD"
OUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "paper_text",
)
os.makedirs(OUT_DIR, exist_ok=True)

NEW = [
    "动态等离子鞘套信道空时域特性与自适应编码研究_张琼杰",
    "基于迭代物理光学和等效边缘电流方法的S形进气道雷达散射截面研究_李岳锋",
    "等离子体包覆下典型目标电磁散射特性研究-张宝贤",
    "等离子体包覆目标电磁散射特性研究-张艳艳",
    "无人机动态RCS测量及数据统计分析-黄勇孙嗣良张鑫鹏(1)",
    "基于动态RCS的无人机航迹实时规划方法研究-丁晓东刘毅李为民",
    "基于无人机的雷达目标RCS标定方法研究-赵腾飞门涛郭伟娜郭璞王彭",
    "低速小型无人机气动特性和RCS计算分析-王瑶瑶",
    "基于RCS特性统计分布的编队无人机群目标运动状态识别_田鹤",
]


def main():
    for name in NEW:
        pdf = os.path.join(SRC_DIR, name + ".pdf")
        out = os.path.join(OUT_DIR, name + ".txt")
        if not os.path.exists(pdf):
            print("缺失: %s" % pdf)
            continue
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
        print("%s: %d 页, %d 字符" % (name, len(pages), chars))


if __name__ == "__main__":
    main()
