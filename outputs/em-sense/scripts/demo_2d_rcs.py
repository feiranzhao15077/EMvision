# -*- coding: utf-8 -*-
"""2D FDTD 电磁散射演示：PEC 圆柱 RCS 验证（与 Mie 解析解对比）。"""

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
from src.mie_cylinder import mie_pec_cylinder_rcs
from src.constants import C0

# 中文字体
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False


FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)


def main():
    freqs = np.linspace(2.0e9, 4.0e9, 25)
    res = simulate_cylinder_rcs(
        radius=0.10,
        f_peak=3e9,
        freqs=tuple(float(f) for f in freqs),
        cells_per_lambda=20,
        pml=12,
        nsteps=520,
        snapshot_step=185,
    )
    info = res["info"]
    phi = res["phi_deg"]
    radius = info["radius"]

    print("仿真配置：")
    for k in ("ds", "dt", "nx", "radius", "nsteps"):
        print(f"  {k} = {info[k]}")
    print(f"  NFFF 轮廓残余场 = {info['contour_residual']:.2e}（应趋于 0）")

    # ---- 误差统计 ----
    print("\nRCS 验证误差（dB，FDTD vs Mie）：")
    stats = {}
    for f in (2.0e9, 3.0e9, 4.0e9):
        k0a = 2.0 * np.pi * f / C0 * radius
        mie = mie_pec_cylinder_rcs(k0a, phi, radius=radius)
        fdtd = res["sigma_fdtd"][f]
        err_db = 10.0 * np.log10(fdtd / mie)
        s = dict(
            mean=np.mean(np.abs(err_db)),
            median=np.median(np.abs(err_db)),
            max=np.max(np.abs(err_db)),
        )
        stats[f] = s
        print(
            f"  f={f/1e9:.1f} GHz (k0a={k0a:.2f}): "
            f"平均|误差|={s['mean']:.2f} dB, 中位|误差|={s['median']:.2f} dB, "
            f"最大|误差|={s['max']:.2f} dB"
        )

    # ---- 图 3：电场快照 ----
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    ez = res["ez_snap"].T
    vmax = float(np.max(np.abs(ez)))
    im = ax.imshow(ez, origin="lower", cmap="RdBu_r", vmin=-vmax, vmax=vmax,
                   extent=[0, info["nx"] * info["ds"], 0, info["ny"] * info["ds"]])
    ax.contour(res["pec_mask"].T, levels=[0.5], colors="k", linewidths=1.5,
               extent=[0, info["nx"] * info["ds"], 0, info["ny"] * info["ds"]])
    pml_m = info["pml"] * info["ds"]
    ax.axhline(pml_m, color="gray", ls="--", lw=0.8)
    ax.axvline(pml_m, color="gray", ls="--", lw=0.8)
    ax.axhline((info["ny"] - info["pml"]) * info["ds"], color="gray", ls="--", lw=0.8)
    ax.axvline((info["nx"] - info["pml"]) * info["ds"], color="gray", ls="--", lw=0.8)
    ax.set_title("Ez 快照（黑色圆为 PEC 圆柱）")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    fig.colorbar(im, ax=ax, shrink=0.85, label="E_z [V/m]")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig3_ez_snapshot.png"), dpi=150)
    plt.close(fig)

    # ---- 图 4：极坐标 RCS 对比 ----
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2), subplot_kw=dict(projection="polar"))
    for ax, f in zip(axes, (2.0e9, 3.0e9, 4.0e9)):
        k0a = 2.0 * np.pi * f / C0 * radius
        mie = mie_pec_cylinder_rcs(k0a, phi, radius=radius)
        fdtd = res["sigma_fdtd"][f]
        ph = np.deg2rad(phi)
        ax.plot(ph, 10 * np.log10(mie), color="k", lw=1.5, label="Mie 解析解")
        ax.plot(ph, 10 * np.log10(fdtd), color="#d62728", lw=1.0, ls="--",
                label="FDTD")
        ax.set_title(f"f={f/1e9:.1f} GHz (k0a={k0a:.2f})", pad=12)
        ax.set_theta_zero_location("E")
        ax.set_theta_direction(1)
        ax.legend(loc="lower center", fontsize=8)
    fig.suptitle("PEC 圆柱双站 RCS（dB·m，TMz）", y=1.02)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig4_rcs_polar.png"), dpi=150, bbox_inches="tight")
    plt.close(fig)

    # ---- 图 5：RCS 随频率变化（前向与背向） ----
    fig, ax = plt.subplots(figsize=(7, 4.4))
    for angle, name, color in [(0.0, "前向 0°", "#2ca02c"),
                               (180.0, "背向 180°", "#9467bd")]:
        idx = int(np.argmin(np.abs(phi - angle)))
        fdt = [10 * np.log10(res["sigma_fdtd"][f][idx]) for f in freqs]
        mie = [
            10 * np.log10(mie_pec_cylinder_rcs(2 * np.pi * f / C0 * radius, [angle],
                                               radius=radius)[0])
            for f in freqs
        ]
        ax.plot(freqs / 1e9, fdt, ls="--", lw=1.5, color=color, label=f"FDTD {name}")
        ax.plot(freqs / 1e9, mie, lw=1.0, color=color, marker="o", ms=3,
                label=f"Mie {name}")
    ax.set_xlabel("f [GHz]")
    ax.set_ylabel("RCS [dB·m]")
    ax.set_title("PEC 圆柱 RCS 频率响应（FDTD 单次宽带仿真 vs Mie）")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig5_rcs_freq.png"), dpi=150)
    plt.close(fig)

    print("\n2D 演示图片已保存至 figures/fig3_ez_snapshot.png、fig4_rcs_polar.png、fig5_rcs_freq.png")


if __name__ == "__main__":
    main()
