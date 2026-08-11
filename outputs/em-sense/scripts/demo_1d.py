# -*- coding: utf-8 -*-
"""1D FDTD 演示：CPML 吸收边界 + 介质分界面反射。"""

import os
import sys

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.fdtd1d import run_pml_absorption, run_dielectric_reflection

# 中文字体
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False


FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)


def main():
    # ---- 实验 1：CPML 吸收 ----
    r1 = run_pml_absorption()
    print(
        f"[PML] 峰值 {r1['peak']:.6e} -> 残差 {r1['residual']:.3e} "
        f"（衰减 {r1['attenuation_db']:.1f} dB）"
    )

    fig, axes = plt.subplots(1, 1, figsize=(9, 3.6))
    x = np.arange(r1["nx"]) * r1["ds"]
    axes.plot(x, r1["ez"], lw=1.2, color="#1f77b4")
    axes.axvspan(0, r1["pml"] * r1["ds"], color="gray", alpha=0.35, label="CPML")
    axes.axvspan((r1["nx"] - r1["pml"]) * r1["ds"], r1["nx"] * r1["ds"],
                 color="gray", alpha=0.35)
    axes.set_xlabel("x [m]")
    axes.set_ylabel("E_z")
    axes.set_title(
        f"1D FDTD CPML 吸收实验：脉冲进入吸收层后残差 {r1['residual']:.1e} "
        f"（{r1['attenuation_db']:.0f} dB）"
    )
    axes.legend()
    axes.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig1_pml_absorption.png"), dpi=150)
    plt.close(fig)

    # ---- 实验 2：介质分界面反射 ----
    r2 = run_dielectric_reflection()
    print(
        f"[介质] 实测 |R| = {r2['r_meas']:.4f}，Fresnel 理论 |R| = "
        f"{abs(r2['r_theory']):.4f}，相对误差 "
        f"{abs(r2['r_meas'] - abs(r2['r_theory'])) / abs(r2['r_theory']) * 100:.2f}%"
    )

    fig, axes = plt.subplots(2, 1, figsize=(9, 6.4))
    t = np.arange(r2["nsteps"]) * r2["dt"]
    axes[0].plot(t * 1e9, r2["probe_hist"], lw=1.0, color="#1f77b4")
    axes[0].axvline(r2["n_inc"] * r2["dt"] * 1e9, ls="--", color="green",
                    label="入射脉冲")
    axes[0].axvline(r2["n_ref"] * r2["dt"] * 1e9, ls="--", color="red",
                    label="反射脉冲")
    axes[0].set_xlabel("t [ns]")
    axes[0].set_ylabel("E_z(探针)")
    axes[0].set_title(
        f"介质半空间反射（εr={r2['eps_r']:.0f}）：实测 |R|={r2['r_meas']:.4f}，"
        f"理论 |R|={abs(r2['r_theory']):.4f}"
    )
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    x = np.arange(r2["nx"]) * r2["ds"]
    axes[1].plot(x, r2["ez"], lw=1.0, color="#1f77b4")
    axes[1].axvline(r2["interface_cell"] * r2["ds"], ls="--", color="red",
                    label="介质分界面")
    axes[1].axvspan(r2["interface_cell"] * r2["ds"], r2["nx"] * r2["ds"],
                    color="orange", alpha=0.18, label=f"εr={r2['eps_r']:.0f}")
    axes[1].set_xlabel("x [m]")
    axes[1].set_ylabel("E_z")
    axes[1].set_title("最终时刻全场快照（右侧为介质）")
    axes[1].legend()
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig2_dielectric_reflection.png"), dpi=150)
    plt.close(fig)

    print("1D 演示图片已保存至 figures/fig1_pml_absorption.png、fig2_dielectric_reflection.png")


if __name__ == "__main__":
    main()
