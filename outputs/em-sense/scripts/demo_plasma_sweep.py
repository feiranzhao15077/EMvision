# -*- coding: utf-8 -*-
"""参数扫描：电子密度（fp）与碰撞频率（ν）对等离子体鞘套目标 RCS 的影响。

产出四张图：
  fig14_plasma_slab_sweep.png  1D 平板 T/R 扫频族（黑障频段）
  fig15_sheath_rcs_vs_fp.png   2D 鞘套包覆 PEC 圆柱：单站 RCS 随 fp 变化
  fig16_sheath_rcs_vs_nu.png   2D 鞘套包覆 PEC 圆柱：单站 RCS 随 ν 变化
  fig17_sheath_rcs_heatmap.png RCS(fp, ν) 热力图

物理背景：
  fp << f      -> 等离子体近透明，RCS 接近裸目标；
  fp ≈ f       -> 截止/吸收区，电磁波被鞘套屏蔽，RCS 凹陷；
  fp >> f      -> 鞘套呈类导体，散射面变为鞘套外表面，RCS 回升；
  ν 增大       -> 先增强吸收（RCS 下降），过大会使等离子体响应减弱（恢复透明）。
"""

import json
import os
import sys
import time

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.fdtd2d import simulate_cylinder_rcs
from src.fdtd_plasma import simulate_plasma_slab

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

F_INC = 6.0e9          # 入射频率（固定）
CORE_R = 0.05          # PEC 核半径
SHELL_R = 0.10         # 鞘套外半径
NSTEPS = 780
# 网格分辨率：fp=16 GHz 时鞘内趋肤深度约 3 mm，30 cells/λ 下仅 1.8 个网格/
# 趋肤深度，倏逝场欠采样导致数值爆掉（RCS 高达 900 dB）。45 cells/λ 下
# ≥2.7 网格/趋肤深度，稳定收敛。经验规则：色散/倏逝介质需 ≥2~3 网格/趋肤深度。
CPL = 45


def mono_rcs_db(res, f):
    """取背向（phi=180°，即 -x 方向）单站 RCS [dB·m]。"""
    phi = res["phi_deg"]
    i = int(np.argmin(np.abs(phi - 180.0)))
    return 10.0 * np.log10(res["sigma_fdtd"][f][i])


def run_sheath(fp_ghz, nu_ghz):
    """2D 鞘套包覆 PEC 圆柱单站 RCS（dB·m）。"""
    res = simulate_cylinder_rcs(
        radius=SHELL_R, f_peak=F_INC, freqs=(F_INC,),
        cells_per_lambda=CPL, nsteps=NSTEPS, pec=False,
        plasma_omega_p=2.0 * np.pi * fp_ghz * 1e9,
        plasma_nu=2.0 * np.pi * nu_ghz * 1e9,
        plasma_region="shell", plasma_core_radius=CORE_R,
    )
    return mono_rcs_db(res, F_INC)


def run_bare_pec():
    res = simulate_cylinder_rcs(
        radius=CORE_R, f_peak=F_INC, freqs=(F_INC,),
        cells_per_lambda=CPL, nsteps=NSTEPS, pec=True,
    )
    return mono_rcs_db(res, F_INC)


def fig14_slab_sweep():
    """1D Drude 平板 T/R 扫频族：复现黑障频段随 fp 移动。"""
    thickness = 0.02
    nu_ghz = 2.0
    freqs = np.linspace(2.0e9, 14.0e9, 121)
    fp_list = [3.0, 5.0, 8.0, 12.0]
    colors = ["#1f77b4", "#2ca02c", "#d62728", "#9467bd"]

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    for fp, c in zip(fp_list, colors):
        r = simulate_plasma_slab(
            2.0 * np.pi * fp * 1e9, 2.0 * np.pi * nu_ghz * 1e9,
            thickness, freqs,
        )
        axes[0].semilogy(
            freqs / 1e9, r["T_fdtd"], color=c, lw=1.6,
            label="fp=%.0f GHz" % fp)
        axes[1].semilogy(
            freqs / 1e9, r["R_fdtd"], color=c, lw=1.6,
            label="fp=%.0f GHz" % fp)
        axes[0].axvline(fp, color=c, ls=":", lw=0.8, alpha=0.5)
        axes[1].axvline(fp, color=c, ls=":", lw=0.8, alpha=0.5)
    axes[0].set_title("透射系数 T（对数）")
    axes[1].set_title("反射系数 R（对数）")
    axes[0].set_ylabel("透射系数 |T|（模值）")
    axes[1].set_ylabel("反射系数 |R|（模值）")
    for ax in axes:
        ax.set_xlabel("频率 f (GHz)")
        ax.set_ylim(1e-4, 1.2)
        ax.grid(True, which="both", alpha=0.3)
        ax.legend(fontsize=8)
    fig.suptitle(
        "Drude 等离子体平板（厚 20 mm，ν=2 GHz）：黑障频段随电子密度移动",
        y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig14_plasma_slab_sweep.png"), dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")),
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig14_plasma_slab_sweep.png")


def fig15_rcs_vs_fp(fp_ghz, nu_ghz, z):
    """单站 RCS 随 fp 变化（三条 ν 曲线 + 裸 PEC 参考线）。"""
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    for nu in (0.5, 2.0, 8.0):
        j = int(np.argmin(np.abs(nu_ghz - nu)))
        ax.plot(fp_ghz, z[:, j], "o-", lw=1.6,
                label="ν=%.1f GHz" % nu)
    ax.axhline(bare_db, color="k", ls="--", lw=1.4,
               label="裸 PEC 核（%.1f dB·m）" % bare_db)
    ax.axvline(F_INC / 1e9, color="r", ls=":", lw=1.2)
    ax.annotate("f=%.0f GHz（截止点）" % (F_INC / 1e9),
                xy=(F_INC / 1e9, ax.get_ylim()[1] * 0.9),
                xytext=(F_INC / 1e9 + 0.4, ax.get_ylim()[1] * 0.92),
                fontsize=8, color="r")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("单站 RCS (dB·m)")
    ax.set_title("鞘套包覆 PEC 圆柱（核 5 cm + 鞘 5 cm）RCS @ 6 GHz 随 fp 变化")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig15_sheath_rcs_vs_fp.png"), dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")),
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig15_sheath_rcs_vs_fp.png")


def fig16_rcs_vs_nu(fp_ghz, nu_ghz, z):
    """单站 RCS 随 ν 变化（三条 fp 曲线 + 裸 PEC 参考线）。"""
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    for fp in (4.0, 8.0, 16.0):
        i = int(np.argmin(np.abs(fp_ghz - fp)))
        ax.semilogx(nu_ghz, z[i], "o-", lw=1.6,
                    label="fp=%.0f GHz" % fp)
    ax.axhline(bare_db, color="k", ls="--", lw=1.4,
               label="裸 PEC 核（%.1f dB·m）" % bare_db)
    ax.set_xlabel("碰撞频率 ν (GHz)")
    ax.set_ylabel("单站 RCS (dB·m)")
    ax.set_title("鞘套包覆 PEC 圆柱（核 5 cm + 鞘 5 cm）RCS @ 6 GHz 随 ν 变化")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig16_sheath_rcs_vs_nu.png"), dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")),
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig16_sheath_rcs_vs_nu.png")


def fig17_heatmap(fp_ghz, nu_ghz, z):
    """RCS(fp, ν) 热力图（ν 用对数坐标）。"""
    fig, ax = plt.subplots(figsize=(8.0, 5.0))
    im = ax.imshow(
        z.T, origin="lower", aspect="auto",
        extent=[fp_ghz[0], fp_ghz[-1], nu_ghz[0], nu_ghz[-1]],
        cmap="viridis",
    )
    ax.set_yscale("log")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("碰撞频率 ν (GHz)")
    ax.set_title("单站 RCS (dB·m) @ 6 GHz：鞘套包覆 PEC 圆柱")
    ax.axvline(F_INC / 1e9, color="w", ls=":", lw=1.2)
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("单站 RCS (dB·m)")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig17_sheath_rcs_heatmap.png"), dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")),
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig17_sheath_rcs_heatmap.png")


def main():
    global bare_db
    print("== 1D 平板扫频 ==")
    fig14_slab_sweep()

    print("== 裸 PEC 参考（核半径 5 cm）==")
    bare_db = run_bare_pec()
    print("  裸 PEC 单站 RCS = %.2f dB·m" % bare_db)

    fp_ghz = np.array([2.0, 4.0, 6.0, 8.0, 12.0, 16.0])
    nu_ghz = np.array([0.2, 0.5, 1.0, 2.0, 4.0, 8.0])
    z = np.full((len(fp_ghz), len(nu_ghz)), np.nan)

    print("== 2D 鞘套参数扫描（%d 工况，每工况约 2.2 s）=="
          % (len(fp_ghz) * len(nu_ghz)))
    t_start = time.perf_counter()
    for i, fp in enumerate(fp_ghz):
        for j, nu in enumerate(nu_ghz):
            z[i, j] = run_sheath(fp, nu)
            print("  fp=%.0f GHz, ν=%.1f GHz -> %.2f dB·m (%.0f s)"
                  % (fp, nu, z[i, j], time.perf_counter() - t_start))

    # 保存数据
    np.savez(
        os.path.join(DATADIR, "sweep_plasma_results.npz"),
        fp_ghz=fp_ghz, nu_ghz=nu_ghz, rcs_db=z, bare_db=bare_db,
        f_inc=F_INC,
    )
    with open(os.path.join(DATADIR, "sweep_plasma_results.json"), "w",
              encoding="utf-8") as fh:
        json.dump({
            "f_inc_hz": F_INC,
            "core_radius_m": CORE_R,
            "shell_radius_m": SHELL_R,
            "bare_pec_rcs_db": float(bare_db),
            "fp_ghz": fp_ghz.tolist(),
            "nu_ghz": nu_ghz.tolist(),
            "rcs_db": z.tolist(),
        }, fh, ensure_ascii=False, indent=2)

    print("== 出图 ==")
    fig15_rcs_vs_fp(fp_ghz, nu_ghz, z)
    fig16_rcs_vs_nu(fp_ghz, nu_ghz, z)
    fig17_heatmap(fp_ghz, nu_ghz, z)

    print("== 关键结果 ==")
    print("裸 PEC: %.2f dB·m" % bare_db)
    i6 = int(np.argmin(np.abs(fp_ghz - 6.0)))
    j2 = int(np.argmin(np.abs(nu_ghz - 2.0)))
    i8 = int(np.argmin(np.abs(fp_ghz - 8.0)))
    i16 = int(np.argmin(np.abs(fp_ghz - 16.0)))
    j05 = int(np.argmin(np.abs(nu_ghz - 0.5)))
    j8 = int(np.argmin(np.abs(nu_ghz - 8.0)))
    print("fp=6 GHz, ν=2 GHz（截止区）: %.2f dB·m" % z[i6, j2])
    print("fp=16 GHz, ν=2 GHz（反射主导）: %.2f dB·m" % z[i16, j2])
    print("fp=8 GHz, ν=0.5 GHz: %.2f dB·m" % z[i8, j05])
    print("fp=8 GHz, ν=8 GHz: %.2f dB·m" % z[i8, j8])
    print("总耗时 %.0f s" % (time.perf_counter() - t_start))


if __name__ == "__main__":
    main()
