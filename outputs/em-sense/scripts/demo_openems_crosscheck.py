# -*- coding: utf-8 -*-
"""阶段 6 交叉验证：openEMS 全波 FDTD vs 自研 Mie 精确解（fig47）。

用独立开源全波求解器 openEMS 复算 PEC 球背向 RCS，与自研
src/mie3d.py 的 Mie 级数解逐频点对账，为 3D 散射链路
（PO 面片法）提供"独立求解器交叉验证"证据，并关闭
docs/validation/3D全波交叉验证-免费路线.md 的基准 1。

依赖：Python 3.11 + openEMS 0.0.33 绑定（cp311 wheel）+ CSXCAD 0.6.2，
安装见 docs/validation/openEMS安装指南.md。

预设：
  tutorial  （默认）   a=0.2 m，0.1~1.0 GHz 十点，ka∈[0.42,4.19]，
                      网格 λ/20，单元约 5e5（分钟级，先跑通全链路）；
  benchmark            a=0.05 m，9.5/10/10.5 GHz 三点，ka≈10 区间，
                      网格 λ/20，单元约 1.4e7（较慢，验证高频点）。

产出：figures/fig47_openems_crosscheck.png + data/openems_crosscheck.json
"""

import argparse
import json
import os
import sys
import tempfile

import numpy as np

# ---------------------------------------------------------------------------
# openEMS 环境：必须在 import CSXCAD/openEMS 之前设置 OPENEMS_INSTALL_PATH
# ---------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # em-sense
REPO = os.path.dirname(os.path.dirname(ROOT))                        # 仓库根
OPENEMS_DIR = os.path.join(REPO, "work", "tools", "openEMS", "openEMS")
if os.path.isdir(OPENEMS_DIR):
    os.environ["OPENEMS_INSTALL_PATH"] = OPENEMS_DIR
else:
    raise SystemExit(
        "未找到 openEMS 目录：%s\n请先按 openEMS安装指南.md 解压发布包。"
        % OPENEMS_DIR)

os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, ROOT)
from src.mie3d import backscatter_sigma

try:
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    from openEMS.physical_constants import C0, Z0
    from openEMS.ports import UI_data
except ImportError as exc:
    raise SystemExit(
        "openEMS/CSXCAD 导入失败：%s\n"
        "请确认已安装两个 wheel 并在运行前设置\n"
        "$env:OPENEMS_INSTALL_PATH = %r" % (exc, OPENEMS_DIR))

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

PRESETS = {
    # a_m: 球半径 [m]；f_start/f_stop: 高斯激励 3 dB 带宽边界；
    # freqs: nf2ff 提取频点（必须在带宽内）；sim/pw: 网格盒尺寸 [mm]。
    "tutorial": dict(
        a_m=0.2,
        f_start=50e6, f_stop=1000e6, f0=500e6,
        freqs=np.linspace(100e6, 1000e6, 10),
        sim_mm=1200.0, pw_mm=750.0,
        note="openEMS 官方 RCS_Sphere 教程同尺度（a=0.2 m，0.1~1 GHz）",
    ),
    "benchmark": dict(
        a_m=0.05,
        f_start=8e9, f_stop=12e9, f0=10e9,
        freqs=np.linspace(9.0e9, 11.0e9, 9),
        sim_mm=300.0, pw_mm=187.5,
        note="项目基准：a=0.05 m，9~11 GHz 九点（ka≈9.4~11.5）",
    ),
}


def run_openems(preset, res_per_lambda, sim_dir):
    """运行一次 openEMS PEC 球背向 RCS 仿真，返回 (freqs, sigma_m2)。"""
    p = PRESETS[preset]
    unit = 1e-3  # mm
    a = p["a_m"]
    inc_angle = 0.0
    k_dir = [np.cos(np.deg2rad(inc_angle)), np.sin(np.deg2rad(inc_angle)), 0]
    E_dir = np.array([0.0, 0.0, 1.0])

    FDTD = openEMS(EndCriteria=1e-5)
    FDTD.SetGaussExcite(p["f0"], 0.5 * (p["f_stop"] - p["f_start"]))
    FDTD.SetBoundaryCond(["PML_8"] * 6)

    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(unit)
    half = p["sim_mm"] / 2.0
    mesh.SetLines("x", [-half, 0.0, half])
    mesh.SmoothMeshLines("x", C0 / p["f_stop"] / unit / res_per_lambda)
    mesh.SetLines("y", mesh.GetLines("x"))
    mesh.SetLines("z", mesh.GetLines("x"))

    sphere = CSX.AddMetal("sphere")
    sphere.AddSphere(priority=10, center=[0.0, 0.0, 0.0],
                     radius=a / unit)

    pw = CSX.AddExcitation("plane_wave", exc_type=10, exc_val=E_dir)
    pw.SetPropagationDir(k_dir)
    pw.SetFrequency(p["f0"])
    hw = p["pw_mm"] / 2.0
    pw.AddBox([-hw, -hw, -hw], [hw, hw, hw])

    nf2ff = FDTD.CreateNF2FFBox()
    FDTD.Run(sim_dir, cleanup=True)

    freqs = np.atleast_1d(np.asarray(p["freqs"], dtype=float))
    ef = UI_data("et", sim_dir, freq=freqs)
    Pin = (0.5 * np.linalg.norm(E_dir) ** 2 / Z0
           * np.abs(np.array(ef.ui_f_val[0])) ** 2)
    nf2ff_res = nf2ff.CalcNF2FF(sim_dir, freqs, 90.0, 180.0 + inc_angle,
                                outfile="back_nf2ff.h5")
    sigma = np.array(
        [4.0 * np.pi / Pin[fn] * nf2ff_res.P_rad[fn][0][0]
         for fn in range(len(freqs))])
    return freqs, sigma


def analyze(freqs, sigma_m2, a_m, preset, res_per_lambda, note):
    ka = 2.0 * np.pi * freqs * a_m / C0
    mie = np.array([backscatter_sigma(k, radius=a_m) for k in ka])
    pi_a2 = np.pi * a_m ** 2
    err_db = 10.0 * np.log10(np.maximum(sigma_m2, 1e-300)
                             / np.maximum(mie, 1e-300))
    abs_db = np.abs(err_db)
    rows = [dict(freq_hz=f, ka=k, mie_sigma_over_pia2=m / pi_a2,
                 openems_sigma_over_pia2=s / pi_a2, err_db=e)
            for f, k, m, s, e in zip(freqs, ka, mie, sigma_m2, err_db)]
    median_abs_db = float(np.median(abs_db))
    return dict(
        preset=preset, a_m=a_m, res_per_lambda=res_per_lambda,
        note=note, median_abs_db=median_abs_db,
        max_abs_db=float(np.max(abs_db)), points=rows,
        acceptance="median |Δ|<0.5 dB",
        passed=bool(median_abs_db < 0.5),
    )


def plot_figure(all_results):
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.6))
    ax = axes[0]
    kas = []
    for preset, res in all_results.items():
        pts = res["points"]
        kas += [p["ka"] for p in pts]
    colors = {"tutorial": "#d62728", "benchmark": "#2ca02c"}
    markers = {"tutorial": "o", "benchmark": "s"}
    if kas:
        ka_lo, ka_hi = min(kas), max(kas)
        span = max(ka_hi - ka_lo, 0.5)
        ka_curve = np.linspace(max(0.1, ka_lo - 0.25 * span),
                               ka_hi + 0.25 * span, 500)
        a_ref = all_results[next(iter(all_results))]["a_m"]
        mie_curve = np.array(
            [backscatter_sigma(k, radius=a_ref) / (np.pi * a_ref ** 2)
             for k in ka_curve])
        ax.plot(ka_curve, mie_curve, lw=1.6, color="#1f77b4",
                label="Mie 精确解")
        for preset, res in all_results.items():
            base = preset.split("_r")[0]
            pts = res["points"]
            ax.plot([p["ka"] for p in pts],
                    [p["openems_sigma_over_pia2"] for p in pts],
                    markers[base] + "-", ms=5, lw=1.4,
                    color=colors.get(base, "#ff7f0e"),
                    label="openEMS %s (λ/%d)" % (base, res["res_per_lambda"]))
    ax.set_xlabel("ka")
    ax.set_ylabel("σ/πa²")
    ax.set_title("(a) PEC 球背向 RCS：openEMS 全波 vs Mie")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    for preset, res in all_results.items():
        base = preset.split("_r")[0]
        pts = res["points"]
        ax.plot([p["ka"] for p in pts], [p["err_db"] for p in pts],
                markers[base] + "-", ms=5, lw=1.4,
                color=colors.get(base, "#ff7f0e"))
    ax.axhspan(-0.5, 0.5, color="gray", alpha=0.18)
    ax.axhline(0.0, color="k", lw=0.8)
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    handles = [Line2D([0], [0], color=c, marker=m, ls="-",
                      label="openEMS %s" % b)
               for b, c, m in zip(("tutorial", "benchmark"),
                                  ("#d62728", "#2ca02c"), ("o", "s"))]
    handles.append(Patch(facecolor="gray", alpha=0.18,
                         label="±0.5 dB 验收带"))
    ax.legend(handles=handles, fontsize=8)
    ax.set_xlabel("ka")
    ax.set_ylabel("10·lg(σ_openEMS/σ_Mie) [dB]")
    ax.set_title("(b) 相对 Mie 的误差（±0.5 dB 验收带）")
    ax.grid(alpha=0.3)

    fig.suptitle("独立求解器交叉验证：openEMS FDTD vs 自研 Mie 级数解",
                 y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig47_openems_crosscheck.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", choices=list(PRESETS), default="tutorial")
    ap.add_argument("--res", type=int, default=20,
                    help="每波长网格数（默认 20 = λ/20）")
    ap.add_argument("--replot", action="store_true",
                    help="只根据 data/openems_crosscheck.json 重画 fig47")
    args = ap.parse_args()

    cache = os.path.join(DATADIR, "openems_crosscheck.json")
    if args.replot:
        if not os.path.exists(cache):
            raise SystemExit("缺少 %s，先跑一次仿真生成缓存" % cache)
        with open(cache, encoding="utf-8") as fh:
            all_results = json.load(fh).get("presets", {})
        plot_figure(all_results)
        print("已重画 figures/fig47_openems_crosscheck.png")
        return

    preset = args.preset
    p = PRESETS[preset]
    sim_dir = os.path.join(tempfile.gettempdir(),
                           "EMVision_openEMS_%s" % preset)
    os.makedirs(sim_dir, exist_ok=True)
    freqs, sigma = run_openems(preset, args.res, sim_dir)

    res = analyze(freqs, sigma, p["a_m"], preset, args.res, p["note"])
    print("\n%s 预设结果（a=%.3f m，lambda/%d 网格）" % (preset, p["a_m"], args.res))
    print("%10s %8s %12s %14s %10s" %
          ("freq/GHz", "ka", "Mie/pia2", "openEMS/pia2", "err/dB"))
    for pt in res["points"]:
        print("%10.3f %8.3f %12.4f %14.4f %+10.3f" %
              (pt["freq_hz"] / 1e9, pt["ka"], pt["mie_sigma_over_pia2"],
               pt["openems_sigma_over_pia2"], pt["err_db"]))
    print("中位 |err| = %.3f dB；验收：< 0.5 dB -> %s"
          % (res["median_abs_db"], "PASS" if res["passed"] else "FAIL"))

    all_results = {}
    if os.path.exists(cache):
        with open(cache, encoding="utf-8") as fh:
            all_results = json.load(fh).get("presets", {})
    key = "%s_r%d" % (preset, args.res)
    all_results[key] = res
    all_results = dict(sorted(all_results.items()))
    with open(cache, "w", encoding="utf-8") as fh:
        json.dump({"presets": all_results,
                   "meta": dict(solver="openEMS",
                                engine=OPENEMS_DIR,
                                mie="src/mie3d.py")},
                  fh, ensure_ascii=False, indent=2)
    plot_figure(all_results)
    print("已保存 figures/fig47_openems_crosscheck.png")
    print("已缓存 data/openems_crosscheck.json")


if __name__ == "__main__":
    main()
