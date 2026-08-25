# -*- coding: utf-8 -*-
"""构建论文版图包 paper_figures/（图1-图10，300 dpi）。

图1 由 README Mermaid 流程图转绘（matplotlib 矢量绘制）；
图2 = fig17+fig14 拼版；图9 = fig34+fig47+fig48 拼版；
其余为工程图 300 dpi 直取。fig47/48 依赖 openEMS 运行时，
未重渲染时沿用既有 150 dpi 资产（manifest 中如实标注）。
"""

import os
import shutil

import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

FIGDIR = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "paper_figures")
DPI = 300
os.makedirs(OUT, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False


def imshape(path):
    img = plt.imread(path)
    h, w = img.shape[0], img.shape[1]
    return w, h


def copy_fig(src, dst):
    shutil.copyfile(os.path.join(FIGDIR, src), os.path.join(OUT, dst))
    print("copy %s -> %s" % (src, dst))


def composite(srcs, dst, labels):
    imgs = [plt.imread(os.path.join(FIGDIR, s)) for s in srcs]
    total_w = sum(im.shape[1] for im in imgs)
    h = max(im.shape[0] for im in imgs)
    fig, axes = plt.subplots(1, len(srcs), figsize=(total_w / DPI, h / DPI))
    if len(srcs) == 1:
        axes = [axes]
    for ax, im, lab in zip(axes, imgs, labels):
        ax.imshow(im)
        ax.set_axis_off()
        if lab:
            ax.set_title(lab, fontsize=15, loc="left", pad=10)
    fig.tight_layout(pad=0.3)
    fig.savefig(os.path.join(OUT, dst), dpi=DPI, bbox_inches="tight",
                facecolor="white")
    plt.close(fig)
    print("composite %s -> %s" % ("+".join(srcs), dst))


def fig01_pipeline():
    stages = [
        ("①", "2D TMz FDTD 求解器", "Yee 网格 / CPML / TF-SF / NFFF"),
        ("②", "解析基准", "Mie / 贝塞尔 / Airy，误差 <1 dB"),
        ("③", "Drude 鞘套", "ADE + 分层 TMM，fp=0 真空退化"),
        ("④", "旋翼微多普勒", "叶片积分模型 + 三理论量验证"),
        ("⑤", "纯 NumPy 识别", "7 维可解释特征 + MLP/Softmax"),
        ("⑥", "机制归因", "SNR 匹配对照 + 双口径披露"),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 9.2))
    ax.set_xlim(0, 7.2)
    ax.set_ylim(0, 9.2)
    ax.axis("off")
    bx0, bx1, bh = 1.2, 6.0, 0.92
    ys = [7.85, 6.55, 5.25, 3.95, 2.65, 1.35]
    for (num, head, sub), y in zip(stages, ys):
        box = FancyBboxPatch((bx0, y), bx1 - bx0, bh,
                             boxstyle="round,pad=0.05",
                             fc="#eef4fb", ec="#2563eb", lw=1.4)
        ax.add_patch(box)
        ax.text(bx0 + 0.28, y + bh - 0.22, head, fontsize=13.5,
                fontweight="bold", va="center", color="#1e3a5f")
        ax.text(bx0 + 0.28, y + 0.24, sub, fontsize=9.8, va="center",
                color="#475569")
        ax.text(bx1 - 0.15, y + bh / 2, num, fontsize=11, va="center",
                ha="right", color="#2563eb")
    for y0, y1 in zip(ys[:-1], ys[1:]):
        ar = FancyArrowPatch((bx0 + (bx1 - bx0) / 2, y0 - 0.02),
                             (bx0 + (bx1 - bx0) / 2, y1 + bh + 0.02),
                             arrowstyle="-|>", mutation_scale=18,
                             lw=1.6, color="#2563eb")
        ax.add_patch(ar)
    boxv = FancyBboxPatch((1.2, 0.12), 4.8, 0.72,
                          boxstyle="round,pad=0.05",
                          fc="#f0fdf4", ec="#16a34a", lw=1.2, ls="--")
    ax.add_patch(boxv)
    ax.text(3.6, 0.48, "独立交叉验证：openEMS 全波求解器（PEC 球 / 壳球 / 四旋翼）",
            fontsize=9.2, va="center", ha="center", color="#14532d")
    arv = FancyArrowPatch((3.6, 0.84), (3.6, 1.28),
                          arrowstyle="-|>", mutation_scale=14,
                          lw=1.2, color="#16a34a", ls="--")
    ax.add_patch(arv)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "fig01_pipeline.png"), dpi=DPI,
                bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("drawn fig01_pipeline.png")


def build_manifest(entries):
    lines = [
        "# 论文版图包清单（paper_figures/，300 dpi）",
        "",
        "> 用途：期刊投稿图件。源图为 `figures/` 工程图（EMVISION_FIG_DPI=300",
        "> 重渲染）；拼版图由 build_paper_figures.py 组装；图注见论文初稿",
        "> 「图注」节。fig47/48 依赖 openEMS 运行时，当前沿用 150 dpi 资产，",
        "> 恢复运行时后以 300 dpi 重渲染替换。",
        "",
        "| 论文图号 | 文件 | 源图/来源 | 像素 (W×H) | dpi | 备注 |",
        "|---|---|---|---|---|---|",
    ]
    for num, fn, src, note in entries:
        w, h = imshape(os.path.join(OUT, fn))
        lines.append("| %s | %s | %s | %d×%d | 300 | %s |"
                     % (num, fn, src, w, h, note))
    with open(os.path.join(OUT, "manifest.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("manifest written")


def main():
    fig01_pipeline()
    composite(["fig17_sheath_rcs_heatmap.png", "fig14_plasma_slab_sweep.png"],
              "fig02_sheath_regions.png", ["(a)", "(b)"])
    copy_fig("fig18_real_case_71km.png", "fig03_real_case_71km.png")
    copy_fig("fig22_recognition_confusion.png", "fig04_recognition_baseline.png")
    copy_fig("fig27_recognition_vs_sheath.png", "fig05_recognition_degradation.png")
    copy_fig("fig39_layered_recognition.png", "fig06_dual_protocol.png")
    copy_fig("fig40_snr_matched_control.png", "fig07_snr_matched.png")
    copy_fig("fig33_hrrp_timevarying.png", "fig08_hrrp_vs_md.png")
    composite(["fig34_drone_plasma_shell.png",
               "fig47_openems_crosscheck.png",
               "fig48_openems_plasma_shell.png"],
              "fig09_shell_fullwave.png", ["(a)", "(b)", "(c)"])
    copy_fig("fig44_drone3d_recognition.png", "fig10_3d_recognition.png")
    entries = [
        ("图1", "fig01_pipeline.png", "README Mermaid 转绘", "矢量绘制"),
        ("图2", "fig02_sheath_regions.png", "fig17+fig14", "拼版 (a)(b)"),
        ("图3", "fig03_real_case_71km.png", "fig18", "—"),
        ("图4", "fig04_recognition_baseline.png", "fig22", "—"),
        ("图5", "fig05_recognition_degradation.png", "fig27", "—"),
        ("图6", "fig06_dual_protocol.png", "fig39", "—"),
        ("图7", "fig07_snr_matched.png", "fig40", "—"),
        ("图8", "fig08_hrrp_vs_md.png", "fig33", "—"),
        ("图9", "fig09_shell_fullwave.png", "fig34+fig47+fig48", "拼版 (a)(b)(c)；fig47/48 源 150 dpi"),
        ("图10", "fig10_3d_recognition.png", "fig44", "—"),
    ]
    build_manifest(entries)


if __name__ == "__main__":
    main()