# -*- coding: utf-8 -*-
"""文献真实工况对照：董畅（2023）类 HTV-2 71 km 参数（fp=9.5 GHz, ν=2.4 GHz）。

用我们的 2D FDTD 鞘套模型在入射 6 GHz 下计算单站 RCS，并与参数扫描平台
（fig15 的 ν=2 GHz 曲线）叠加标注，验证"文献参数 → 我们的仿真"闭环。
输出：fig18_real_case_71km.png + data/real_case_71km.json（带缓存）。
2026-08-12 修订：新增同外径 10 cm PEC 基准与 5 cm 裸核基准，
把"几何增强"与"等离子体增强"分离；RCS 为 2D TMz 单位长度量（dB·m）。
"""

import json
import os
import sys

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.fdtd2d import simulate_cylinder_rcs

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
CACHE = os.path.join(DATADIR, "real_case_71km.json")

F = 6.0e9
CORE_R = 0.05
SHELL_R = 0.10
FP71, NU71 = 9.5, 2.4   # 董畅论文：类 HTV-2 在 71 km 的 fp/ν 峰值（GHz）


def mono_db(res):
    phi = res["phi_deg"]
    i = int(np.argmin(np.abs(phi - 180.0)))
    return 10.0 * np.log10(res["sigma_fdtd"][F][i])


def run_case():
    res = simulate_cylinder_rcs(
        radius=SHELL_R, f_peak=F, freqs=(F,), cells_per_lambda=45,
        nsteps=780, pec=False,
        plasma_omega_p=2.0 * np.pi * FP71 * 1e9,
        plasma_nu=2.0 * np.pi * NU71 * 1e9,
        plasma_region="shell", plasma_core_radius=CORE_R,
    )
    return mono_db(res)


def run_pec(radius):
    """同网格配置的 PEC 圆柱单站 RCS（2D 单位长度）。"""
    res = simulate_cylinder_rcs(
        radius=radius, f_peak=F, freqs=(F,), cells_per_lambda=45,
        nsteps=780, pec=True,
    )
    return mono_db(res)


def main():
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as fh:
            d = json.load(fh)
        rcs71 = d["rcs_db"]
        print("使用缓存 71km 工况 RCS = %.2f dB·m" % rcs71)
    else:
        rcs71 = run_case()
        d = {"fp_ghz": FP71, "nu_ghz": NU71, "f_inc_hz": F,
             "rcs_db": rcs71}
        with open(CACHE, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=2)
        print("71km 工况 RCS = %.2f dB·m（已缓存）" % rcs71)

    if "pec10_db" not in d:
        d["bare5_db"] = run_pec(CORE_R)
        d["pec10_db"] = run_pec(SHELL_R)
        d["geom_enhance_db"] = d["pec10_db"] - d["bare5_db"]
        d["plasma_enhance_db"] = rcs71 - d["pec10_db"]
        with open(CACHE, "w", encoding="utf-8") as fh:
            json.dump(d, fh, ensure_ascii=False, indent=2)
        print("已补算同外径基准并更新缓存")

    bare5 = float(d["bare5_db"])
    pec10 = float(d["pec10_db"])
    geom = float(d["geom_enhance_db"])
    plasma = float(d["plasma_enhance_db"])

    d = np.load(os.path.join(DATADIR, "sweep_plasma_results.npz"),
                allow_pickle=True)
    fp = d["fp_ghz"]
    z = d["rcs_db"]
    bare = float(d["bare_db"])
    j = int(np.argmin(np.abs(d["nu_ghz"] - NU71)))

    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    ax.plot(fp, z[:, j], "o-", lw=1.6, color="#1f77b4",
            label="扫描：ν=%.1f GHz" % d["nu_ghz"][j])
    ax.axhline(bare, color="k", ls="--", lw=1.3,
               label="裸 PEC 核（%.2f dB·m）" % bare)
    ax.axhline(pec10, color="#7f7f7f", ls="-.", lw=1.2,
               label="同外径 10 cm PEC（%.2f dB·m）" % pec10)
    ax.plot([FP71], [rcs71], "s", ms=9, color="#d62728", zorder=5)
    ax.annotate("文献 71 km 工况\nfp=9.5 GHz, ν=2.4 GHz\nRCS=%.2f dB·m" % rcs71,
                xy=(FP71, rcs71), xytext=(6.4, -1.2),
                arrowprops=dict(arrowstyle="->", color="#d62728"),
                fontsize=9, color="#d62728")
    ax.annotate("61 km：fp=2.6 THz（未仿真，按高 fp 平台外推）\n"
                "→ 反射主导平台（RCS 增强约 4~6 dB）",
                xy=(16.0, z[-1, j]), xytext=(9.0, -2.4),
                arrowprops=dict(arrowstyle="->", color="#2ca02c"),
                fontsize=9, color="#2ca02c")
    ax.axvline(F / 1e9, color="r", ls=":", lw=1.0)
    ax.text(F / 1e9 + 0.2, ax.get_ylim()[0] + 1.0, "f=6 GHz", fontsize=8,
            color="r")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("单站 RCS (dB·m)")
    ax.set_title("文献真实工况对照：类 HTV-2 71 km（f=6 GHz，2D TMz 单位长度 RCS）")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig18_real_case_71km.png"), dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")),
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig18_real_case_71km.png")
    print("结论：71 km 工况 RCS=%.2f dB·m，比 5 cm 裸核增强 %.2f dB；"
          "其中同外径几何增强 %.2f dB（10cm PEC vs 5cm PEC），"
          "等离子体净效应 %.2f dB"
          % (rcs71, rcs71 - bare, geom, plasma))


if __name__ == "__main__":
    main()
