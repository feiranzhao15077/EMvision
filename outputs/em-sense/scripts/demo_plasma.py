# -*- coding: utf-8 -*-
"""Drude 等离子体平板：T/R 频率响应验证（FDTD vs 解析）。"""

import os
import sys

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.fdtd_plasma import simulate_plasma_slab

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)


def main():
    omega_p = 2 * np.pi * 5e9
    nu = 2 * np.pi * 1e9
    freqs = np.linspace(2e9, 11e9, 37)
    r = simulate_plasma_slab(
        omega_p=omega_p, nu=nu, thickness=0.02,
        freqs=freqs, nsteps=1800,
    )
    fp = omega_p / (2 * np.pi)

    err_t = np.abs(10 * np.log10(r["T_fdtd"] / r["T_an"]))
    err_r = np.abs(10 * np.log10(r["R_fdtd"] / r["R_an"]))
    print("等离子体平板验证（fp=%.1f GHz, 厚度=%.0f mm）："
          % (fp / 1e9, r["thickness"] * 1e3))
    print("  T 误差: 平均 %.2f, 中位 %.2f dB" % (err_t.mean(), np.median(err_t)))
    print("  R 误差: 平均 %.2f, 中位 %.2f dB" % (err_r.mean(), np.median(err_r)))

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    ax = axes[0]
    ax.plot(r["freqs"] / 1e9, r["T_an"], color="k", lw=2, label="T 解析")
    ax.plot(r["freqs"] / 1e9, r["T_fdtd"], "o", ms=3.5, color="#1f77b4",
            label="T FDTD")
    ax.plot(r["freqs"] / 1e9, r["R_an"], color="k", lw=2, ls=":", label="R 解析")
    ax.plot(r["freqs"] / 1e9, r["R_fdtd"], "s", ms=3.5, color="#d62728",
            label="R FDTD")
    ax.axvline(fp / 1e9, color="gray", ls="--", lw=1)
    ax.text(fp / 1e9 + 0.15, 0.85, "等离子体频率 fp", fontsize=9, color="gray")
    ax.set_xlabel("频率 f [GHz]")
    ax.set_ylabel("T / R")
    ax.set_title("平板透射/反射系数（FDTD vs 解析 Airy 公式）")
    ax.legend()
    ax.grid(alpha=0.3)

    ax = axes[1]
    x = np.arange(r["nx"]) * r["ds"] * 1e2
    ax.plot(x, r["snap_vacuum"], color="gray", lw=1, label="无等离子体")
    ax.plot(x, r["snap_plasma"], color="#1f77b4", lw=1.2, label="有等离子体")
    x0 = r["x_start"] * r["ds"] * 1e2
    ax.axvspan(x0, x0 + r["n_slab"] * r["ds"] * 1e2, color="orange",
               alpha=0.25, label="等离子体层")
    ax.set_xlabel("x [cm]")
    ax.set_ylabel("E_z")
    ax.set_title("场快照：入射波被等离子体部分反射/透射")
    ax.legend()
    ax.grid(alpha=0.3)

    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig7_plasma_slab.png"), dpi=150)
    plt.close(fig)
    print("已保存 figures/fig7_plasma_slab.png")


if __name__ == "__main__":
    main()
