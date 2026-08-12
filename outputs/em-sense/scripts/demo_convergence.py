# -*- coding: utf-8 -*-
"""网格收敛性曲线（复核 I5，fig37）。

考察 RCS 中位误差随每波长格数（cells/λ）的变化：
  PEC 圆柱（3 GHz）与 Drude 等离子体圆柱（6 GHz，ωp=5 GHz, ν=2 GHz）
  均以 Mie 解析解为基准。
"""

import os
import sys

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_rcs, \
    mie_plasma_cylinder_rcs

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)


def _median_err_db(sigma_fdtd, mie, phi):
    err = np.abs(10 * np.log10(sigma_fdtd / mie))
    return float(np.median(err))


def _run_pec(cpl):
    f_peak = 4e9
    freqs = (2e9, 3e9, 4e9)
    radius = 0.10
    ds = C0 / (f_peak * cpl)
    r_cells = int(round(radius / ds))
    tf_margin = int(2.3 * cpl)          # 保持物理边距≈2.3λ（不随分辨率缩水）
    contour_margin = max(8, int(0.5 * cpl))
    nx = 2 * (12 + tf_margin + r_cells + contour_margin + 5)
    nsteps = int(3.0 * nx / 0.99) + 50
    res = simulate_cylinder_rcs(radius=radius, f_peak=f_peak, freqs=freqs,
                                cells_per_lambda=cpl, nsteps=nsteps,
                                tf_margin=tf_margin,
                                contour_margin=contour_margin,
                                source_offset=int(2.0 * cpl),
                                pec=True)
    phi = res["phi_deg"]
    errs = []
    for f in freqs:
        k0a = 2 * np.pi * f / C0 * radius
        mie = mie_pec_cylinder_rcs(k0a, phi, radius=radius)
        errs.append(_median_err_db(res["sigma_fdtd"][f], mie, phi))
    return float(np.mean(errs))


def _run_plasma(cpl):
    f_peak = 6e9
    freqs = (4e9, 6e9, 8e9)
    radius = 0.10
    omega_p = 2 * np.pi * 5e9
    nu = 2 * np.pi * 2e9
    ds = C0 / (f_peak * cpl)
    r_cells = int(round(radius / ds))
    tf_margin = int(2.3 * cpl)
    contour_margin = max(8, int(0.5 * cpl))
    nx = 2 * (12 + tf_margin + r_cells + contour_margin + 5)
    nsteps = int(3.0 * nx / 0.99) + 50
    res = simulate_cylinder_rcs(radius=radius, f_peak=f_peak, freqs=freqs,
                                cells_per_lambda=cpl, nsteps=nsteps,
                                tf_margin=tf_margin,
                                contour_margin=contour_margin,
                                source_offset=int(2.0 * cpl),
                                pec=False, plasma_omega_p=omega_p,
                                plasma_nu=nu)
    phi = res["phi_deg"]
    errs = []
    for f in freqs:
        k0a = 2 * np.pi * f / C0 * radius
        mie = mie_plasma_cylinder_rcs(k0a, 2 * np.pi * f, omega_p, nu,
                                      phi, radius=radius)
        errs.append(_median_err_db(res["sigma_fdtd"][f], mie, phi))
    return float(np.mean(errs))


def main():
    cpl_pec = (10, 15, 20, 30, 40, 60)
    err_pec = []
    for cpl in cpl_pec:
        e = _run_pec(cpl)
        err_pec.append(e)
        print("PEC cpl=%2d -> 中位误差 %.2f dB" % (cpl, e))

    cpl_pl = (15, 20, 30, 40, 50)
    err_pl = []
    for cpl in cpl_pl:
        e = _run_plasma(cpl)
        err_pl.append(e)
        print("等离子体 cpl=%2d -> 中位误差 %.2f dB" % (cpl, e))

    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    ax.semilogx(cpl_pec, err_pec, "o-", lw=1.6, color="#1f77b4",
                label="PEC 圆柱（3 GHz）")
    ax.semilogx(cpl_pl, err_pl, "s-", lw=1.6, color="#d62728",
                label="等离子体圆柱（6 GHz，ωp=5 GHz）")
    ax.set_xlabel("网格分辨率 (cells/λ)")
    ax.set_ylabel("RCS 平均中位误差 (dB)")
    ax.set_title("网格分辨率研究：阶梯近似误差平台 0.4~0.9 dB"
                 "（非单调，需共形边界改善）")
    ax.grid(alpha=0.3, which="both")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig37_convergence.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig37_convergence.png")


if __name__ == "__main__":
    main()
