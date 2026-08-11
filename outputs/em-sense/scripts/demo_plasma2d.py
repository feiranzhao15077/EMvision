# -*- coding: utf-8 -*-
"""2D 等离子体目标：圆柱验证 + 等离子体包覆 PEC 圆柱 RCS 应用展示。"""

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
from src.mie_cylinder import mie_plasma_cylinder_rcs
from src.constants import C0

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)


def main():
    radius = 0.10
    omega_p = 2 * np.pi * 5e9
    nu = 2 * np.pi * 2e9

    # ---- 图 8：等离子体圆柱 RCS 验证 ----
    freqs = np.linspace(4e9, 8e9, 17)
    res = simulate_cylinder_rcs(
        radius=radius, f_peak=6e9, freqs=tuple(float(f) for f in freqs),
        cells_per_lambda=30, nsteps=780, pec=False,
        plasma_omega_p=omega_p, plasma_nu=nu,
    )
    phi = res["phi_deg"]
    print("等离子体圆柱（ωp=2π×5GHz, ν=2π×2GHz）RCS 验证误差（dB）：")
    for f in (4.0e9, 6.0e9, 8.0e9):
        k0a = 2 * np.pi * f / C0 * radius
        err = np.abs(10 * np.log10(
            res["sigma_fdtd"][f]
            / mie_plasma_cylinder_rcs(k0a, 2 * np.pi * f, omega_p, nu,
                                      phi, radius=radius)))
        print("  f=%.0f GHz: 平均 %.2f, 中位 %.2f dB"
              % (f / 1e9, err.mean(), np.median(err)))

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2),
                             subplot_kw=dict(projection="polar"))
    for ax, f in zip(axes, (4.0e9, 6.0e9, 8.0e9)):
        k0a = 2 * np.pi * f / C0 * radius
        mie = mie_plasma_cylinder_rcs(k0a, 2 * np.pi * f, omega_p, nu,
                                      phi, radius=radius)
        ph = np.deg2rad(phi)
        ax.plot(ph, 10 * np.log10(mie), color="k", lw=1.5, label="Mie 解析解")
        ax.plot(ph, 10 * np.log10(res["sigma_fdtd"][f]), color="#1f77b4",
                lw=1.0, ls="--", label="FDTD")
        ax.set_title("f=%.0f GHz" % (f / 1e9), pad=12)
        ax.set_theta_zero_location("E")
        ax.set_theta_direction(1)
        ax.legend(loc="lower center", fontsize=8)
    fig.suptitle("等离子体圆柱双站 RCS 验证（dB·m，TMz）", y=1.02)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig8_plasma_cylinder_rcs.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig8_plasma_cylinder_rcs.png")

    # ---- 图 9：等离子体包覆 PEC 圆柱 RCS 随电子密度变化 ----
    f = 6.0e9
    omegas = [0.0, 2 * np.pi * 3e9, 2 * np.pi * 5e9,
              2 * np.pi * 9e9, 2 * np.pi * 14e9]
    fig, axes = plt.subplots(1, 5, figsize=(17, 3.6),
                             subplot_kw=dict(projection="polar"))
    for ax, wp in zip(axes, omegas):
        if wp == 0.0:
            r = simulate_cylinder_rcs(
                radius=radius, f_peak=6e9, freqs=(f,), cells_per_lambda=30,
                nsteps=780, pec=True)
            label = "无等离子体（裸 PEC）"
        else:
            r = simulate_cylinder_rcs(
                radius=radius, f_peak=6e9, freqs=(f,), cells_per_lambda=30,
                nsteps=780, pec=False,
                plasma_omega_p=wp, plasma_nu=nu,
                plasma_region="shell", plasma_core_radius=0.05)
            label = "fp=%.0f GHz" % (wp / (2 * np.pi) / 1e9)
        ph = np.deg2rad(phi)
        ax.plot(ph, 10 * np.log10(r["sigma_fdtd"][f]), lw=1.2)
        ax.set_title(label, pad=10, fontsize=9)
        ax.set_theta_zero_location("E")
        ax.set_theta_direction(1)
        ax.set_rlabel_position(60)
    fig.suptitle("等离子体包覆 PEC 圆柱（核半径 5 cm，鞘厚 5 cm）RCS @ 6 GHz",
                 y=1.06)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig9_plasma_sheath_rcs.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig9_plasma_sheath_rcs.png")


if __name__ == "__main__":
    main()
