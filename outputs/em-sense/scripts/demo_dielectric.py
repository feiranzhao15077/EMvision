# -*- coding: utf-8 -*-
"""介质圆柱 RCS 验证：FDTD vs Mie（eps_r=4）。"""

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
from src.mie_cylinder import mie_dielectric_cylinder_rcs
from src.constants import C0

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)


def main():
    radius, eps_r = 0.10, 4.0
    freqs = np.linspace(2.0e9, 4.0e9, 25)
    res = simulate_cylinder_rcs(
        radius=radius, freqs=tuple(float(f) for f in freqs),
        cells_per_lambda=30, nsteps=780,
        pec=False, eps_r=eps_r,
    )
    phi = res["phi_deg"]

    print("介质圆柱（eps_r=4）RCS 验证误差（dB，FDTD vs Mie）：")
    for f in (2.0e9, 3.0e9, 4.0e9):
        k0a = 2 * np.pi * f / C0 * radius
        err = np.abs(10 * np.log10(
            res["sigma_fdtd"][f]
            / mie_dielectric_cylinder_rcs(k0a, eps_r, phi, radius=radius)))
        print("  f=%.1f GHz: 平均 %.2f, 中位 %.2f, 最大 %.2f dB"
              % (f / 1e9, err.mean(), np.median(err), err.max()))

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2),
                             subplot_kw=dict(projection="polar"))
    for ax, f in zip(axes, (2.0e9, 3.0e9, 4.0e9)):
        k0a = 2 * np.pi * f / C0 * radius
        mie = mie_dielectric_cylinder_rcs(k0a, eps_r, phi, radius=radius)
        ph = np.deg2rad(phi)
        ax.plot(ph, 10 * np.log10(mie), color="k", lw=1.5, label="Mie 解析解")
        ax.plot(ph, 10 * np.log10(res["sigma_fdtd"][f]), color="#1f77b4",
                lw=1.0, ls="--", label="FDTD")
        ax.set_title("f=%.1f GHz" % (f / 1e9), pad=12)
        ax.set_theta_zero_location("E")
        ax.set_theta_direction(1)
        ax.legend(loc="lower center", fontsize=8)
    fig.suptitle("介质圆柱（εr=4）双站 RCS 验证（dB·m，TMz）", y=1.02)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig6_dielectric_rcs.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig6_dielectric_rcs.png")


if __name__ == "__main__":
    main()
