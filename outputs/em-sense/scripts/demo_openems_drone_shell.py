# -*- coding: utf-8 -*-
"""阶段 6 基准 3：openEMS 3D 全波复算四旋翼共形等离子体壳（fig49）。

用 openEMS 图元重建与 src/target3d.py 相同的四旋翼构型（机身盒 + 4 条
45° 机臂 + 4 电机盒 + 4 旋翼盘），PEC 核 + 共形 Drude 壳（膨胀 30 mm，
与 2D fig34 同 shell_m/nu），6 GHz 鼻向背向 RCS 扫 fp。

口径与对照：
  - 2D FDTD fig34（data/drone_plasma_shell.json，ν=2.0 GHz）归一化趋势；
  - 3D PO（src/po3d.py，同构型同频率）作为 fp=0 的独立参考；
  - 透明（≈裸机）→ 吸收谷（fp≈f）→ 不透明（≈外边界 PEC）三区。

计算控制：6 GHz、λ/12 网格、y=0 对称面 PMC（几何对称），
TimeStepFactor=0.2（Drude 稳定）、EndCriteria=1e-4（-40 dB，
与全域对照差 ≤1.2 dB，见验证文档）。fp 关键点 0/9.5/12 GHz。

产出：figures/fig49_openems_drone_shell.png
      data/openems_drone_shell.json
"""

import argparse
import gc
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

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
from src.po3d import po_backscatter_sigma
from src.target3d import quadrotor_mesh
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

F0 = 6.0e9
F_START, F_STOP = 5.0e9, 7.0e9
NU_GHz = 2.0            # 与 2D fig34 一致
SHELL_M = 0.030          # 共形壳膨胀厚度（与 fig34 一致）
FP_LIST = (0.0, 9.5, 12.0)
TSF = 0.2
ENDCRIT = 1e-4

# 四旋翼构型（与 src/target3d.quadrotor_mesh 一致）
BODY_HALF = (0.08, 0.08, 0.035)
BODY_Z = 0.015
ARM_L, ARM_W, ARM_Z, ARM_T = 0.16, 0.022, 0.012, 0.022
ARM_CTR = 0.11
MOTOR_HALF = (0.018, 0.018, 0.010)
MOTOR_Z = 0.030
MOTOR_CTR = 0.22
ROTOR_R, ROTOR_T, ROTOR_Z = 0.060, 0.004, 0.050
ROTOR_CTR = 0.22
ARM_THETAS = (45.0, 135.0)   # y>=0 半区（45/135；225/315 由 PMC 镜像）


def add_box(prop, center, half, priority):
    p1 = [c - h for c, h in zip(center, half)]
    p2 = [c + h for c, h in zip(center, half)]
    prop.AddBox(p1, p2, priority=priority)


def add_cyl_z(prop, center, radius, length, priority):
    prop.AddCylinder([center[0], center[1], center[2] - length / 2.0],
                     [center[0], center[1], center[2] + length / 2.0],
                     radius, priority=priority)


def add_arm_linpoly(prop, theta_deg, inflate, priority):
    th = np.deg2rad(theta_deg)
    cx, cy = ARM_CTR * np.cos(th), ARM_CTR * np.sin(th)
    hl, hw = ARM_L / 2.0 + inflate, ARM_W / 2.0 + inflate
    t = ARM_T + 2.0 * inflate

    def rot(sx, sy):
        return [cx + sx * np.cos(th) - sy * np.sin(th),
                cy + sx * np.sin(th) + sy * np.cos(th)]

    # CSXCAD LinPoly 两点 = 对角矩形
    prop.AddLinPoly([rot(-hl, -hw), rot(hl, hw)], "z",
                    ARM_Z - t / 2.0, t, priority=priority)


def build_geometry(CSX, fp_ghz):
    """PEC 核（priority 10）+ 占位等离子材料壳（priority 5，后注入 Drude）。"""
    metal = CSX.AddMetal("core")
    add_box(metal, (0.0, 0.0, BODY_Z), BODY_HALF, priority=10)
    for th in ARM_THETAS:
        add_arm_linpoly(metal, th, 0.0, priority=10)
    for th in ARM_THETAS:
        cx, cy = MOTOR_CTR * np.cos(np.deg2rad(th)), \
                 MOTOR_CTR * np.sin(np.deg2rad(th))
        add_box(metal, (cx, cy, MOTOR_Z), MOTOR_HALF, priority=10)
        add_cyl_z(metal, (cx, cy, ROTOR_Z), ROTOR_R, ROTOR_T, priority=10)

    plasma = CSX.AddMaterial("plasma")
    add_box(plasma, (0.0, 0.0, BODY_Z),
            [h + SHELL_M for h in BODY_HALF], priority=5)
    for th in ARM_THETAS:
        add_arm_linpoly(plasma, th, SHELL_M, priority=5)
    for th in ARM_THETAS:
        cx, cy = MOTOR_CTR * np.cos(np.deg2rad(th)), \
                 MOTOR_CTR * np.sin(np.deg2rad(th))
        add_box(plasma, (cx, cy, MOTOR_Z),
                [h + SHELL_M for h in MOTOR_HALF], priority=5)
        add_cyl_z(plasma, (cx, cy, ROTOR_Z), ROTOR_R + SHELL_M,
                  ROTOR_T + 2.0 * SHELL_M, priority=5)
    return metal, plasma


def run_drone_rcs(fp_ghz, sim_dir, res_per_lambda, tsf, endcrit):
    CSX = ContinuousStructure()
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(1.0)          # 单位：米
    half = 0.46                     # 无人机半径 0.28 m + 壳 + 余量
    cell = C0 / F_STOP / res_per_lambda
    mesh.SetLines("x", [-half, 0.0, half])
    mesh.SmoothMeshLines("x", cell)
    mesh.SetLines("y", [0.0, half])
    mesh.SmoothMeshLines("y", cell)
    mesh.SetLines("z", [-half, 0.0, half])
    mesh.SmoothMeshLines("z", cell)

    build_geometry(CSX, fp_ghz)

    pw = CSX.AddExcitation("plane_wave", exc_type=10,
                           exc_val=[0.0, 0.0, 1.0])
    pw.SetPropagationDir([1.0, 0.0, 0.0])
    pw.SetFrequency(F0)
    hw = 0.36
    pw.AddBox([-hw, 0.0, -hw], [hw, hw, hw])

    FDTD = openEMS(EndCriteria=endcrit, TimeStepFactor=tsf)
    FDTD.SetGaussExcite(F0, 0.5 * (F_STOP - F_START))
    FDTD.SetBoundaryCond(["PML_8", "PML_8", "PMC", "PML_8",
                          "PML_8", "PML_8"])
    FDTD.SetCSX(CSX)

    xml_path = os.path.join(sim_dir, "csx_fp%g.xml" % fp_ghz)
    CSX.Write2XML(xml_path)
    inject_lorentz(xml_path, fp_ghz)

    CSX2 = ContinuousStructure()
    CSX2.ReadFromXML(xml_path)
    FDTD.SetCSX(CSX2)
    nf = FDTD.CreateNF2FFBox()
    FDTD.Run(sim_dir, cleanup=True)

    freqs = np.array([F0])
    ef = UI_data("et", sim_dir, freq=freqs)
    E_dir = np.array([0.0, 0.0, 1.0])
    Pin = (0.5 * np.linalg.norm(E_dir) ** 2 / Z0
           * np.abs(np.array(ef.ui_f_val[0])) ** 2)
    nres = nf.CalcNF2FF(sim_dir, freqs, 90.0, 180.0, outfile="back.h5")
    sigma = 4.0 * np.pi / Pin[0] * nres.P_rad[0][0][0]
    # 注意：不做显式 del/gc —— openEMS pyd 的 Cython 析构可能崩溃/死锁，
    # 由调用方（--one 子进程）在数据落盘后 os._exit(0) 统一绕过。
    return float(sigma)


def inject_lorentz(xml_path, fp_ghz):
    """把占位 Material 改写成 LorentzMaterial（Drude），注入色散参数。"""
    txt = open(xml_path, encoding="utf-8").read()
    m = re.search(r'<Material ID="(\d+)" Name="plasma"', txt)
    if not m:
        raise SystemExit("XML 中找不到 plasma Material")
    pid = m.group(1)
    # 找到该属性块
    start = txt.index(m.group(0))
    end = txt.index("</Material>", start) + len("</Material>")
    block = txt[start:end]
    tau = 1.0 / (2.0 * np.pi * NU_GHz * 1e9)
    new_prop = ('<Property Epsilon="1.000000e+00,1.000000e+00,'
                '1.000000e+00" Mue="1.000000e+00,1.000000e+00,'
                '1.000000e+00" Kappa="0.000000e+00,0.000000e+00,'
                '0.000000e+00" Sigma="0.000000e+00,0.000000e+00,'
                '0.000000e+00" EpsilonPlasmaFrequency_1="%.6e" '
                'EpsilonRelaxTime_1="%.6e" '
                'EpsilonLorPoleFrequency_1="0.000000e+00" '
                'MuePlasmaFrequency_1="0.000000e+00" '
                'MueRelaxTime_1="%.6e" />') % (fp_ghz * 1e9, tau, tau)
    block2 = block.replace("<Material", "<LorentzMaterial", 1)
    block2 = block2.replace("</Material>", "</LorentzMaterial>", 1)
    block2 = re.sub(r"<Property[^>]*/>", new_prop, block2, count=1)
    txt = txt[:start] + block2 + txt[end:]
    open(xml_path, "w", encoding="utf-8").write(txt)


def po_reference():
    """3D PO 参考：6 GHz 鼻向（yaw=0, khat=x, E=z）。"""
    v, f, n, _ = quadrotor_mesh(yaw_deg=0.0)
    k = 2.0 * np.pi * F0 / C0_PROJ
    sig = po_backscatter_sigma(v, f, k, khat=np.array([1.0, 0.0, 0.0]),
                               normals=n, e0=np.array([0.0, 0.0, 1.0]),
                               subdiv=32)
    return float(sig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=int, default=12)
    ap.add_argument("--fp", nargs="*", type=float, default=None)
    ap.add_argument("--tsf", type=float, default=TSF)
    ap.add_argument("--endcrit", type=float, default=ENDCRIT)
    ap.add_argument("--replot", action="store_true")
    ap.add_argument("--one", type=float, default=None,
                    help="只算单个 fp（子进程模式，结果落盘后 os._exit）")
    ap.add_argument("--out", default=None, help="缓存文件路径（--one 用）")
    args = ap.parse_args()

    cache_path = os.path.join(DATADIR, "openems_drone_shell.json")
    if args.out:
        cache_path = os.path.abspath(args.out)
    if args.replot:
        with open(cache_path, encoding="utf-8") as fh:
            cache = json.load(fh)
        plot_figure(cache)
        print("已重画 figures/fig49_openems_drone_shell.png")
        return

    if args.one is not None:
        # 子进程模式：单 fp，先合并旧缓存，落盘后立即退出（绕过 Cython 析构）
        cache = {}
        if os.path.exists(cache_path):
            with open(cache_path, encoding="utf-8") as fh:
                cache = json.load(fh)
        sim_dir = tempfile.mkdtemp(prefix="EMVision_drone_fp%g_" % args.one)
        print("== fp=%.1f GHz（res=%d, tsf=%.2f）=="
              % (args.one, args.res, args.tsf), flush=True)
        sig = run_drone_rcs(args.one, sim_dir, args.res, args.tsf,
                            args.endcrit)
        db = 10.0 * np.log10(max(sig, 1e-300))
        print("   sigma=%.5f m^2  %.2f dBsm" % (sig, db), flush=True)
        cache["shell_rcs_m2"] = dict(cache.get("shell_rcs_m2", {}),
                                     **{str(args.one): sig})
        cache["shell_rcs_db"] = dict(cache.get("shell_rcs_db", {}),
                                     **{str(args.one): db})
        cache.setdefault("f_inc_hz", F0)
        cache.setdefault("nu_ghz", NU_GHz)
        cache.setdefault("shell_m", SHELL_M)
        cache.setdefault("res_per_lambda", args.res)
        cache.setdefault("tsf", args.tsf)
        cache.setdefault("endcrit", args.endcrit)
        cache.setdefault("po_rcs_m2", po_reference())
        cache.setdefault("fig34", load_fig34())
        cache.setdefault("meta", dict(
            solver="openEMS v0.0.35-110",
            geometry="src/target3d 同构型，y=0 对称面 PMC",
            stability_note="TimeStepFactor=%.2f" % args.tsf))
        with open(cache_path, "w", encoding="utf-8") as fh:
            json.dump(cache, fh, ensure_ascii=False, indent=2)
        print("已缓存 %s" % cache_path, flush=True)
        os._exit(0)   # 绕过 Cython 析构（避免崩溃/死锁），数据已落盘

    fp_list = tuple(args.fp) if args.fp else FP_LIST
    for fp in fp_list:
        subprocess.run([sys.executable, os.path.abspath(__file__),
                        "--one", str(fp), "--res", str(args.res),
                        "--tsf", str(args.tsf), "--endcrit",
                        str(args.endcrit), "--out", cache_path],
                       check=True)
    with open(cache_path, encoding="utf-8") as fh:
        cache = json.load(fh)
    plot_figure(cache)
    print("已保存 figures/fig49_openems_drone_shell.png")
    print("已缓存 data/openems_drone_shell.json")


def load_fig34():
    with open(os.path.join(DATADIR, "drone_plasma_shell.json"),
              encoding="utf-8") as fh:
        return json.load(fh)


def plot_figure(cache):
    db = cache["shell_rcs_db"]
    fpx = [db[k]["fp_ghz"] if isinstance(db[k], dict) else float(k)
           for k in db]
    sdb = [db[k]["rcs_db"] if isinstance(db[k], dict) else db[k]
           for k in db]
    po_db = 10.0 * np.log10(max(cache["po_rcs_m2"], 1e-300))
    fig34 = cache.get("fig34", {})
    fig34_db = fig34.get("shell_rcs_db", {})
    fig34_bare = fig34.get("bare_db", np.nan)

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.6))
    ax = axes[0]
    ax.axhline(po_db, color="#1f77b4", ls="--", lw=1.2,
               label="3D PO 参考（fp=0 同构型）")
    ax.plot(fpx, sdb, "o-", ms=7, lw=1.8, color="#d62728",
            label="openEMS 共形壳全波")
    ax.set_xlabel("电子密度 fp (GHz)")
    ax.set_ylabel("背向 RCS (dBsm)")
    ax.set_title("(a) 6 GHz 鼻向背向 RCS vs fp")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    base3d = sdb[0]
    x34 = sorted((float(k) for k in fig34_db), key=float)
    y34 = [fig34_db[str(k)] - fig34_bare for k in x34]
    ax.plot(x34, y34, "s--", ms=5, lw=1.2, color="#7f7f7f",
            label="2D FDTD（fig34，ΔRCS）")
    ax.plot(fpx, [s - base3d for s in sdb], "o-", ms=6, lw=1.6,
            color="#d62728", label="openEMS 3D（ΔRCS）")
    ax.axhline(0.0, color="k", lw=0.8)
    ax.set_xlabel("电子密度 fp (GHz)")
    ax.set_ylabel("ΔRCS 相对 fp=0 (dB)")
    ax.set_title("(b) 等离子体效应：2D vs 3D 归一化对照")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    fig.suptitle("openEMS 3D 全波：四旋翼共形等离子体壳（6 GHz 鼻向）",
                 y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig49_openems_drone_shell.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
