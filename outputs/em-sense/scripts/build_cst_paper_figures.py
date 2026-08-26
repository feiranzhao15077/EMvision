# -*- coding: utf-8 -*-
"""构建论文版图 11-13（CST 全波交叉验证，300 dpi，期刊版）。

图 11：CST 多频点（6/8/10.01/12/14 GHz，Eθ，θ=90°）单站 RCS vs PO
图 12：双极化（Eφ）与俯仰 60° 抽查
图 13：CST 全波四旋翼 RCS 序列接入 3D 识别

数据源（provenance）：
  docs/validation/cst_multi_freq_crosscheck.json
  docs/validation/cst_stage2_crosscheck.json
  docs/validation/cst_3d_recognition.json
输出：paper_figures/fig11_cst_multifreq.png 等（300 dpi，RGB）
"""

import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

import matplotlib
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(ROOT, "paper_figures")
DPI = 300
os.makedirs(OUT, exist_ok=True)

YAW = np.arange(0, 360, 10)
FP = (0.0, 8.0, 9.5, 12.0, 14.0)
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
MARKERS = ["o", "s", "^", "D", "v"]


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    print("saved", path)


def fig11_cst_multifreq():
    data = json.load(open(os.path.join(
        ROOT, "docs", "validation", "cst_multi_freq_crosscheck.json"),
        encoding="utf-8"))
    freqs = [6.0, 8.0, 10.01, 12.0, 14.0]
    po = {c["freq_ghz"]: np.array(c["db"]) for c in data["po_freqs"]}

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.1),
                             layout="constrained")
    for i, f in enumerate(freqs):
        cst = np.array(data["cst"][str(f)]["monostatic_dBsm"])
        p = po[f]
        conv = [c for c in data["comparison"]
                if abs(c["freq_ghz"] - f) < 1e-9][0]["convention"]
        p_use = p if conv == "same" else p[::-1]
        axes[0].plot(YAW, cst, marker=MARKERS[i], ms=4, lw=1.3,
                     color=COLORS[i], label="CST %s GHz" % f)
        axes[0].plot(YAW, p_use, ls="--", lw=1.0, color=COLORS[i],
                     alpha=0.75, label="PO %s GHz" % f)
        axes[1].plot(YAW, np.abs(cst - p_use), marker=MARKERS[i],
                     ms=3, lw=1.0, color=COLORS[i],
                     label="%s GHz" % f)
    axes[0].set_xlabel("偏航角 (deg)")
    axes[0].set_ylabel("单站 RCS (dBsm)")
    axes[0].set_title("(a) Eθ，θ=90°", fontsize=10)
    axes[0].grid(alpha=0.3)
    axes[0].legend(fontsize=6.5, ncol=2, framealpha=0.9)
    axes[1].axhline(1.0, color="#555555", lw=1.0, ls=":",
                    label="1 dB 参考")
    axes[1].set_xlabel("偏航角 (deg)")
    axes[1].set_ylabel("|PO−CST| (dB)")
    axes[1].set_title("(b) 绝对差", fontsize=10)
    axes[1].grid(alpha=0.3)
    axes[1].legend(fontsize=6.5, ncol=2, framealpha=0.9)
    fig.suptitle("CST IE(MLFMM) 与同几何一阶 PO：多频点单站 RCS",
                 fontsize=11, y=1.0)
    save(fig, "fig11_cst_multifreq.png")


def fig12_cst_pol_elev():
    data = json.load(open(os.path.join(
        ROOT, "docs", "validation", "cst_stage2_crosscheck.json"),
        encoding="utf-8"))
    cases = data["cases"]
    ephi = [c for c in cases if c["polarization"] == "Ephi"]
    th60 = [c for c in cases if c["polarization"] == "th60"]

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.1),
                             layout="constrained")
    for i, c in enumerate(ephi):
        axes[0].plot(YAW, c["cst_mono"], marker=MARKERS[i], ms=4, lw=1.3,
                     color=COLORS[i], label="CST Eφ %s GHz" % c["freq_ghz"])
        axes[0].plot(YAW, c["po_db"], ls="--", lw=1.0, color=COLORS[i],
                     alpha=0.75, label="PO Eφ %s GHz" % c["freq_ghz"])
    axes[0].set_xlabel("偏航角 (deg)")
    axes[0].set_ylabel("单站 RCS (dBsm)")
    axes[0].set_title("(a) Eφ 水平极化（θ=90°）", fontsize=10)
    axes[0].grid(alpha=0.3)
    axes[0].legend(fontsize=6.5, ncol=2, framealpha=0.9)
    for i, c in enumerate(th60):
        axes[1].plot(YAW, c["cst_mono"], marker=MARKERS[i], ms=4, lw=1.3,
                     color=COLORS[i],
                     label="CST th60 %s GHz" % c["freq_ghz"])
        axes[1].plot(YAW, c["po_db"], ls="--", lw=1.0, color=COLORS[i],
                     alpha=0.75, label="PO th60 %s GHz" % c["freq_ghz"])
    axes[1].set_xlabel("偏航角 (deg)")
    axes[1].set_ylabel("单站 RCS (dBsm)")
    axes[1].set_title("(b) 俯仰 60°（θ_obs=120°）", fontsize=10)
    axes[1].grid(alpha=0.3)
    axes[1].legend(fontsize=6.5, framealpha=0.9)
    fig.suptitle("CST 全波 vs PO：双极化与俯仰抽查", fontsize=11, y=1.0)
    save(fig, "fig12_cst_pol_elev.png")


def fig13_cst_recognition():
    data = json.load(open(os.path.join(
        ROOT, "docs", "validation", "cst_3d_recognition.json"),
        encoding="utf-8"))
    poq = np.array(data["clean_sequences_db"]["po_quad"])
    cstq = np.array(data["clean_sequences_db"]["cst_quad"])
    po_acc = data["control_po_quad"]["accuracy_mean"]
    po_std = data["control_po_quad"]["accuracy_std"]
    cs_acc = data["cst_quad"]["accuracy_mean"]
    cs_std = data["cst_quad"]["accuracy_std"]

    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.1),
                             layout="constrained")
    axes[0].plot(YAW, poq, marker="o", ms=4, lw=1.3, color="#888888",
                 label="四旋翼 PO（对照）")
    axes[0].plot(YAW, cstq, marker="s", ms=4, lw=1.3, color="#d62728",
                 label="四旋翼 CST MLFMM")
    axes[0].set_xlabel("偏航角 (deg)")
    axes[0].set_ylabel("RCS (dBsm)")
    axes[0].set_title("(a) 四旋翼干净序列（10 GHz，Eθ）", fontsize=10)
    axes[0].grid(alpha=0.3)
    axes[0].legend(fontsize=7.5, framealpha=0.9)
    axes[1].errorbar(FP, [100 * m for m in po_acc],
                     yerr=[100 * s for s in po_std], marker="o", ms=4,
                     lw=1.3, capsize=3, color="#888888",
                     label="四旋翼 PO（对照）")
    axes[1].errorbar(FP, [100 * m for m in cs_acc],
                     yerr=[100 * s for s in cs_std], marker="s", ms=4,
                     lw=1.3, capsize=3, color="#d62728",
                     label="四旋翼 CST 全波")
    axes[1].axhline(100.0 / 3, color="k", ls="--", lw=1.0,
                    label="随机 33%")
    axes[1].set_xlabel("等离子体频率 fp (GHz)")
    axes[1].set_ylabel("识别率 (%)")
    axes[1].set_ylim(0, 105)
    axes[1].set_title("(b) 识别率 vs fp（n=6，mean±SD）", fontsize=10)
    axes[1].grid(alpha=0.3)
    axes[1].legend(fontsize=7.5, framealpha=0.9)
    fig.suptitle("CST 全波 RCS 序列接入 3D 识别（对照 PO）",
                 fontsize=11, y=1.0)
    save(fig, "fig13_cst_recognition.png")


if __name__ == "__main__":
    fig11_cst_multifreq()
    fig12_cst_pol_elev()
    fig13_cst_recognition()
    print("ALL DONE")
