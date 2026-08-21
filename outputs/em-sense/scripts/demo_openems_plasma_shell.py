# -*- coding: utf-8 -*-
"""阶段 6 基准 2：openEMS 3D 全波复算 Drude 等离子体共形壳球（fig48）。

在 PEC 球（a=50 mm）外包 20 mm 共形等离子体壳（外径 70 mm），用
openEMS（独立全波 FDTD）计算 6 GHz 背向 RCS，扫电子密度 fp，并与：
  1. 裸 PEC 核（r=50 mm）——fp→0 透明极限；
  2. 外边界 PEC（r=70 mm）——fp≫f 不透明极限；
  3. 平板往返因子 |T(fp)|⁴ 近似（自研 src/fdtd_plasma 解析模型）；
对照，量化共形壳与平板近似的差异方向（3D 版 fig34），并验证
openEMS Drude 实现与项目等离子体模型（e^{-iωt} 约定）的物理一致性。

注意：EC-FDTD 的 Drude 材料需要缩小时间步（TimeStepFactor=0.2）保证
稳定（openEMS v0.0.35 默认 CFL 步长下高 fp 等离子体会数值发散）。

产出：figures/fig48_openems_plasma_shell.png
      data/openems_plasma_shell.json
"""

import argparse
import gc
import json
import os
import re
import sys
import tempfile

import numpy as np

# ---------------------------------------------------------------------------
# openEMS 环境（须在 import CSXCAD/openEMS 前设置 OPENEMS_INSTALL_PATH）
# ---------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(ROOT))
OPENEMS_DIR = os.path.join(REPO, "work", "tools", "openEMS", "openEMS")
if os.path.isdir(OPENEMS_DIR):
    os.environ["OPENEMS_INSTALL_PATH"] = OPENEMS_DIR
else:
    raise SystemExit("未找到 openEMS 目录：%s" % OPENEMS_DIR)

os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, ROOT)
from src.fdtd_plasma import plasma_eps_r, slab_t_r
from src.mie_coated import plasma_shell_sigma
from src.mie3d import backscatter_sigma
from src.constants import C0 as C0_PROJ

try:
    from CSXCAD import ContinuousStructure
    from openEMS import openEMS
    from openEMS.physical_constants import C0, Z0
    from openEMS.ports import UI_data
except ImportError as exc:
    raise SystemExit("openEMS/CSXCAD 导入失败：%s" % exc)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

UNIT = 1e-3
CORE_R = 50.0      # mm（PEC 核）
SHELL_R = 70.0     # mm（等离子体壳外径）
F0 = 6.0e9
F_START, F_STOP = 4.5e9, 7.5e9
NU_GHz = 2.4       # 与 71 km 工况一致
FP_LIST = (0.0, 4.0, 6.0, 9.5, 12.0)
TSF = 0.2          # Drude 稳定性需要的时间步缩小因子


def plasma_block(fp_ghz, new_id):
    """构造 <LorentzMaterial>（Drude，电项 ωp=fp，磁项关闭但 τ 非零）。"""
    tau = 1.0 / (2.0 * np.pi * NU_GHz * 1e9)
    return (
        '        <LorentzMaterial ID="%d" Name="plasma" Isotropy="1">\n'
        '            <FillColor R="41" G="35" B="190" a="123" />\n'
        '            <EdgeColor R="41" G="35" B="190" a="123" />\n'
        '            <Primitives>\n'
        '                <Sphere Priority="5" Radius="%.6e">\n'
        '                    <Center X="0.000000e+00" Y="0.000000e+00" '
        'Z="0.000000e+00" />\n'
        '                </Sphere>\n'
        '            </Primitives>\n'
        '            <Property Epsilon="1.000000e+00,1.000000e+00,'
        '1.000000e+00" Mue="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Kappa="0.000000e+00,0.000000e+00,0.000000e+00" '
        'Sigma="0.000000e+00,0.000000e+00,0.000000e+00" '
        'EpsilonPlasmaFrequency_1="%.6e" '
        'EpsilonRelaxTime_1="%.6e" '
        'EpsilonLorPoleFrequency_1="0.000000e+00" '
        'MuePlasmaFrequency_1="0.000000e+00" '
        'MueRelaxTime_1="%.6e" />\n'
        '            <Weight Epsilon="1.000000e+00,1.000000e+00,'
        '1.000000e+00" Mue="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Kappa="1.000000e+00,1.000000e+00,1.000000e+00" '
        'Sigma="1.000000e+00,1.000000e+00,1.000000e+00" />\n'
        '        </LorentzMaterial>\n'
    ) % (new_id, SHELL_R, fp_ghz * 1e9, tau, tau)


def run_shell_rcs(fp_ghz, sim_dir, res_per_lambda, tsf):
    """openEMS 3D：PEC 核 50 mm + 共形 Drude 壳 20 mm，6 GHz 背向 RCS。"""
    CSX = ContinuousStructure()
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(UNIT)
    half = 3.0 * SHELL_R
    mesh.SetLines("x", [-half, 0.0, half])
    mesh.SmoothMeshLines("x", C0 / F_STOP / UNIT / res_per_lambda)
    mesh.SetLines("y", mesh.GetLines("x"))
    mesh.SetLines("z", mesh.GetLines("x"))

    metal = CSX.AddMetal("core")
    metal.AddSphere(priority=10, center=[0.0, 0.0, 0.0], radius=CORE_R)
    pw = CSX.AddExcitation("plane_wave", exc_type=10,
                           exc_val=[0.0, 0.0, 1.0])
    pw.SetPropagationDir([1.0, 0.0, 0.0])
    pw.SetFrequency(F0)
    hw = 1.875 * SHELL_R
    pw.AddBox([-hw, -hw, -hw], [hw, hw, hw])

    FDTD = openEMS(EndCriteria=1e-5, TimeStepFactor=tsf)
    FDTD.SetGaussExcite(F0, 0.5 * (F_STOP - F_START))
    FDTD.SetBoundaryCond(["PML_8"] * 6)
    FDTD.SetCSX(CSX)

    xml_path = os.path.join(sim_dir, "csx_fp%g.xml" % fp_ghz)
    CSX.Write2XML(xml_path)
    txt = open(xml_path, encoding="utf-8").read()
    ids = [int(m) for m in re.findall(r' ID="(\d+)"', txt)]
    new_id = max(ids) + 1
    txt = txt.replace("        <Excitation",
                      plasma_block(fp_ghz, new_id) + "        <Excitation", 1)
    open(xml_path, "w", encoding="utf-8").write(txt)

    CSX2 = ContinuousStructure()
    CSX2.ReadFromXML(xml_path)
    FDTD.SetCSX(CSX2)
    # 关键：nf2ff 盒必须在 SetCSX(CSX2) 之后创建，避免析构时悬垂指针
    nf = FDTD.CreateNF2FFBox()
    FDTD.Run(sim_dir, cleanup=True)

    freqs = np.array([F0])
    ef = UI_data("et", sim_dir, freq=freqs)
    E_dir = np.array([0.0, 0.0, 1.0])
    Pin = (0.5 * np.linalg.norm(E_dir) ** 2 / Z0
           * np.abs(np.array(ef.ui_f_val[0])) ** 2)
    nres = nf.CalcNF2FF(sim_dir, freqs, 90.0, 180.0, outfile="back.h5")
    sigma = 4.0 * np.pi / Pin[0] * nres.P_rad[0][0][0]
    # 显式清理，防止旧 CSX 包装对象被 GC 回收时双重释放（openEMS pyd 缺陷）
    del nres, nf, CSX2, FDTD, CSX
    gc.collect()
    return float(sigma)


def flat_T4_curve(fp_grid_ghz):
    """平板往返因子 |T|⁴（自研解析模型，d=20 mm，6 GHz）。"""
    omega = 2.0 * np.pi * F0
    k0 = omega / C0_PROJ
    out = []
    for fp in fp_grid_ghz:
        er = plasma_eps_r(omega, 2.0 * np.pi * fp * 1e9,
                          2.0 * np.pi * NU_GHz * 1e9)
        n = np.sqrt(er)
        t, _ = slab_t_r(n, k0, 0.020)
        out.append(abs(t) ** 4)
    return np.array(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=20,
                    help="每波长网格数（默认 20）")
    ap.add_argument("--tsf", type=float, default=TSF,
                    help="时间步缩小因子（默认 0.2）")
    ap.add_argument("--fp", nargs="*", type=float, default=None,
                    help="电子密度列表（GHz），默认全部")
    ap.add_argument("--replot", action="store_true",
                    help="只根据 JSON 重画 fig48")
    args = ap.parse_args()

    cache_path = os.path.join(DATADIR, "openems_plasma_shell.json")
    if args.replot:
        with open(cache_path, encoding="utf-8") as fh:
            cache = json.load(fh)
        results = {k: dict(fp_ghz=float(k), rcs_db=v)
                   for k, v in cache["shell_rcs_db"].items()}
        plot_figure(cache, results)
        print("已重画 figures/fig48_openems_plasma_shell.png")
        return

    fp_list = tuple(args.fp) if args.fp else FP_LIST

    a_core = CORE_R * UNIT
    a_shell = SHELL_R * UNIT
    mie_bare = backscatter_sigma(2.0 * np.pi * a_core * F0 / C0_PROJ,
                                 radius=a_core)
    mie_opaque = backscatter_sigma(2.0 * np.pi * a_shell * F0 / C0_PROJ,
                                   radius=a_shell)
    fp_grid = np.linspace(0.0, 12.0, 241)
    t4 = flat_T4_curve(fp_grid)

    results = {}
    for fp in fp_list:
        sim_dir = os.path.join(tempfile.gettempdir(),
                               "EMVision_shell_fp%g" % fp)
        os.makedirs(sim_dir, exist_ok=True)
        print("== fp=%.1f GHz（res=%d, tsf=%.2f）==" % (fp, args.res,
                                                       args.tsf), flush=True)
        sigma = run_shell_rcs(fp, sim_dir, args.res, args.tsf)
        results[str(fp)] = dict(
            fp_ghz=fp, rcs_m2=sigma,
            rcs_db=10.0 * np.log10(max(sigma, 1e-300)),
            sigma_over_bare=mie_bare / sigma if sigma > 0 else None,
            sigma_over_opaque=mie_opaque / sigma if sigma > 0 else None,
        )
        print("   sigma=%.5f m^2  (bare=%.5f, opaque=%.5f)"
              % (sigma, mie_bare, mie_opaque), flush=True)

    cache = dict(
        f_inc_hz=F0, core_r_m=a_core, shell_outer_r_m=a_shell,
        shell_thickness_m=(SHELL_R - CORE_R) * UNIT,
        nu_ghz=NU_GHz, res_per_lambda=args.res, tsf=args.tsf,
        mie_bare_rcs_m2=mie_bare, mie_opaque_rcs_m2=mie_opaque,
        fp_grid_ghz=list(fp_grid), flat_T4=list(t4),
        analytic_rcs_db={k: 10.0 * np.log10(max(
            plasma_shell_sigma(F0, a_core, a_shell, float(k), NU_GHz),
            1e-300)) for k in results},
        analytic_curve_db=[10.0 * np.log10(max(
            plasma_shell_sigma(F0, a_core, a_shell, fp, NU_GHz), 1e-300))
            for fp in fp_grid],
        mesh_bias_db={k: results[k]["rcs_db"] - (
            10.0 * np.log10(max(
                plasma_shell_sigma(F0, a_core, a_shell, float(k), NU_GHz),
                1e-300))) for k in results},
        shell_rcs_m2={k: v["rcs_m2"] for k, v in results.items()},
        shell_rcs_db={k: v["rcs_db"] for k, v in results.items()},
        meta=dict(solver="openEMS v0.0.35-110",
                  drude_convention="openEMS e^{+jwt} ↔ 项目 e^{-iwt} 物理等价",
                  stability_note="TimeStepFactor=%.2f（EC-FDTD Drude 稳定）"
                                 % args.tsf,
                  mie="src/mie3d.py", t4="src/fdtd_plasma.slab_t_r",
                  coated_mie="src/mie_coated.py（PEC 核+壳解析解）"),
    )
    with open(cache_path, "w", encoding="utf-8") as fh:
        json.dump(cache, fh, ensure_ascii=False, indent=2)

    plot_figure(cache, results)
    print("已保存 figures/fig48_openems_plasma_shell.png")
    print("已缓存 data/openems_plasma_shell.json")


def plot_figure(cache, results):
    """由缓存数据绘图（fig48）。"""
    fp_grid = np.array(cache["fp_grid_ghz"])
    t4 = np.array(cache["flat_T4"])
    mie_bare = cache["mie_bare_rcs_m2"]
    mie_opaque = cache["mie_opaque_rcs_m2"]
    ana_curve = np.array(cache.get("analytic_curve_db", []))
    ana_db = cache.get("analytic_rcs_db", {})
    bias = cache.get("mesh_bias_db", {})
    # 以 openEMS 自身 fp=0（真空壳）为 T⁴ 基准，隔离网格阶梯偏差
    base_db = (results.get("0.0", {}).get("rcs_db")
               or 10.0 * np.log10(mie_bare))
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.6))
    ax = axes[0]
    ax.axhline(base_db, color="#1f77b4", ls="--", lw=1.2,
               label="裸 PEC 核（r=50 mm，openEMS fp=0）")
    ax.axhline(10.0 * np.log10(mie_opaque), color="#7f7f7f", ls="--",
               lw=1.2, label="外边界 PEC（r=70 mm，Mie）")
    ax.plot(fp_grid, base_db + 10.0 * np.log10(np.clip(t4, 1e-12, None)),
            color="#2ca02c", lw=1.4, alpha=0.85,
            label="平板 |T|⁴ 近似（20 mm）")
    if len(ana_curve) == len(fp_grid):
        ax.plot(fp_grid, ana_curve, color="#8c564b", lw=1.6, ls=":",
                label="解析涂层球 Mie（PEC 核+Drude 壳）")
    fpx = [results[k]["fp_ghz"] for k in results]
    sdb = [results[k]["rcs_db"] for k in results]
    ax.plot(fpx, sdb, "o-", ms=7, lw=1.8, color="#d62728",
            label="openEMS 共形壳全波")
    ax.set_xlabel("电子密度 fp (GHz)")
    ax.set_ylabel("背向 RCS (dB·m²)")
    ax.set_title("(a) 6 GHz 背向 RCS vs fp")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    for k in results:
        fp = results[k]["fp_ghz"]
        if fp <= 0:
            continue
        diff = bias.get(str(fp), np.nan)
        ax.plot([fp], [diff], "s", ms=8, color="#d62728")
    ax.axhspan(-0.5, 0.5, color="gray", alpha=0.12,
               label="±0.5 dB（解析精度带）")
    ax.axhline(-0.9, color="#1f77b4", ls="--", lw=1.0,
               label="fp=0 网格偏差参考（-0.9 dB）")
    ax.axhline(0.0, color="k", lw=0.8)
    ax.set_xlabel("电子密度 fp (GHz)")
    ax.set_ylabel("openEMS − 解析涂层球 Mie (dB)")
    ax.set_title("(b) 全波 vs 解析解（网格偏差）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    ax.set_xlim(0, 13)

    fig.suptitle("openEMS 3D 全波 vs 解析涂层球 Mie：Drude 共形壳球",
                 y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig48_openems_plasma_shell.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
