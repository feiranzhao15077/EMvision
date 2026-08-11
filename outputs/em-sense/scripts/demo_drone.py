# -*- coding: utf-8 -*-
"""四旋翼无人机 2D 电磁散射：几何渲染 + RCS + 偏航角扫描。"""

import os
import sys

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

from src.fdtd2d import simulate_cylinder_rcs
from src.target_geometry import DroneModel
from src.constants import C0

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)


def build_model():
    return DroneModel(body_half=0.045, body_round_r=0.025,
                      arm_len=0.10, arm_half_wid=0.008, rotor_r=0.060)


def render_geometry(model):
    """高分辨率渲染模型部件（fig10）。"""
    lim = model.max_radius * 1.08
    n = 700
    coords = np.linspace(-lim, lim, n)
    xx, yy = np.meshgrid(coords, coords)
    parts = model.sample_parts(xx, yy)
    cmap = ListedColormap(["#f2f2f2", "#1f77b4", "#2ca02c", "#ff7f0e"])
    fig, ax = plt.subplots(figsize=(7.2, 6.6))
    im = ax.imshow(parts, origin="lower", cmap=cmap, vmin=0, vmax=3,
                   extent=[-lim * 100, lim * 100, -lim * 100, lim * 100])
    ax.set_xlabel("x [cm]")
    ax.set_ylabel("y [cm]")
    ax.set_title("四旋翼无人机 2D 模型（顶视图，X 形构型）")
    cbar = fig.colorbar(im, ax=ax, ticks=[0.4, 1.2, 2.0, 2.8], shrink=0.85)
    cbar.ax.set_yticklabels(["空", "机身", "机臂", "旋翼"])
    ax.annotate("机身 %.0f×%.0f cm"
                % (model.body_half * 200, model.body_half * 200),
                xy=(0, 0), xytext=(-23, -32), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("旋翼半径 %.0f mm" % (model.rotor_r * 1000),
                xy=(14.5, 14.5), xytext=(20, 26), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("机臂", xy=(8, 8), xytext=(2, 22), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    fig.tight_layout()
    return fig


def main():
    model = build_model()
    print("无人机模型：机身 %.0f×%.0f cm，机臂 %.0f cm，旋翼半径 %.0f mm，"
          "最大半跨 %.1f cm"
          % (model.body_half * 200, model.body_half * 200,
             model.arm_len * 100, model.rotor_r * 1000,
             model.max_radius * 100))

    fig = render_geometry(model)
    fig.savefig(os.path.join(FIGDIR, "fig10_drone_model.png"), dpi=150)
    plt.close(fig)
    print("已保存 figures/fig10_drone_model.png")

    # ---- 主仿真：0° 偏航，多频率 RCS + 快照 ----
    freqs = np.linspace(4e9, 8e9, 17)
    res = simulate_cylinder_rcs(
        radius=model.max_radius, f_peak=6e9,
        freqs=tuple(float(f) for f in freqs),
        cells_per_lambda=30, nsteps=1000, contour_margin=12,
        target_geometry=model, target_yaw=0.0, snapshot_step=550,
    )
    phi = res["phi_deg"]

    # RCS 自洽性：模型关于 x 轴对称 → σ(φ)=σ(-φ)
    s6 = res["sigma_fdtd"][6e9]
    err_sym = np.abs(10 * np.log10(s6 / s6[::-1]))
    print("0° 偏航 RCS 对称性自检：平均 %.2f dB（空点除外）"
          % np.mean(err_sym[err_sym < 10]))

    # fig11：Ez 快照
    ez = res["ez_snap"].T
    info = res["info"]
    vmax = float(np.max(np.abs(ez)))
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    im = ax.imshow(ez, origin="lower", cmap="RdBu_r", vmin=-vmax, vmax=vmax,
                   extent=[0, info["nx"] * info["ds"] * 100,
                           0, info["ny"] * info["ds"] * 100])
    # 叠加模型轮廓
    lim = model.max_radius
    n = 400
    coords = np.linspace(-lim, lim, n)
    gx, gy = np.meshgrid(coords, coords)
    gmask = model.sample(gx, gy)
    ax.contour(gx * 100 + info["ic"] * info["ds"] * 100,
               gy * 100 + info["jc"] * info["ds"] * 100,
               gmask, levels=[0.5], colors="k", linewidths=1.5)
    ax.set_xlabel("x [cm]")
    ax.set_ylabel("y [cm]")
    ax.set_title("无人机散射场快照（Ez，黑色轮廓为无人机）")
    fig.colorbar(im, ax=ax, shrink=0.85, label="E_z")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig11_drone_snapshot.png"), dpi=150)
    plt.close(fig)
    print("已保存 figures/fig11_drone_snapshot.png")

    # fig12：RCS 方向图（4/6/8 GHz）
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2),
                             subplot_kw=dict(projection="polar"))
    for ax, f in zip(axes, (4.0e9, 6.0e9, 8.0e9)):
        ph = np.deg2rad(phi)
        ax.plot(ph, 10 * np.log10(res["sigma_fdtd"][f]), lw=1.3,
                color="#1f77b4")
        ax.set_title("f=%.0f GHz" % (f / 1e9), pad=12)
        ax.set_theta_zero_location("E")
        ax.set_theta_direction(1)
    fig.suptitle("无人机双站 RCS（dB·m，TMz，0° 偏航）", y=1.02)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig12_drone_rcs.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig12_drone_rcs.png")

    # fig13：单站 RCS 随偏航角变化（0-90°，利用 4 重对称）
    yaws = np.linspace(0, 90, 7)
    mono = []
    for yaw in yaws:
        r = simulate_cylinder_rcs(
            radius=model.max_radius, f_peak=6e9, freqs=(6e9,),
            cells_per_lambda=30, nsteps=1000, contour_margin=12,
            target_geometry=model, target_yaw=float(yaw),
        )
        s = r["sigma_fdtd"][6e9]
        idx = int(np.argmin(np.abs(phi - 180.0)))
        mono.append(10 * np.log10(s[idx]))
        print("  偏航 %.0f°: 单站 RCS = %.2f dB·m" % (yaw, mono[-1]))
    fig, ax = plt.subplots(figsize=(6.8, 4.4))
    ax.plot(yaws, mono, "o-", color="#d62728", lw=1.6)
    ax.set_xlabel("偏航角 [°]")
    ax.set_ylabel("单站 RCS [dB·m]")
    ax.set_title("无人机单站 RCS 随偏航角变化（6 GHz，0-90° 覆盖全姿态）")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig13_drone_mono_vs_yaw.png"), dpi=150)
    plt.close(fig)
    print("已保存 figures/fig13_drone_mono_vs_yaw.png")


if __name__ == "__main__":
    main()
