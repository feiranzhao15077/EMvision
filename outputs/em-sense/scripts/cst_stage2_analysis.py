# -*- coding: utf-8 -*-
"""第 2 步分析：双极化（Eφ）+ 俯仰（θ=60°）CST vs PO 交叉对比。

输入：D:\\cst_work\\stage2_rcs.json（原生 GetList 提取）
      STL：cst_work/drone3d_sim_mesh_s25.stl（同一几何）
输出：docs/validation/cst_stage2_crosscheck.json
      docs/assets/cst_stage2_crosscheck.png
"""

import io
import json
import os
import struct
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.po3d import po_backscatter_sigma

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

STL_PATH = os.path.join(ROOT, "cst_work", "drone3d_sim_mesh_s25.stl")
SRC_JSON = r"D:\cst_work\stage2_rcs.json"
OUT_JSON = os.path.join(ROOT, "docs", "validation",
                        "cst_stage2_crosscheck.json")
OUT_PNG = os.path.join(ROOT, "docs", "assets",
                       "cst_stage2_crosscheck.png")
C_LIGHT = 299792458.0
SUBDIV = 32
YAW = np.arange(0, 360, 10)


def read_stl(path):
    with open(path, "rb") as fh:
        head = fh.read(128)
    if not (head.lstrip().startswith(b"solid") and b"facet" in head):
        with open(path, "rb") as fh:
            fh.read(80)
            (n,) = struct.unpack("<I", fh.read(4))
            verts = np.empty((3 * n, 3), dtype=float)
            for i in range(n):
                vals = struct.unpack("<12fH", fh.read(50))
                verts[3 * i:3 * i + 3] = np.asarray(vals[3:12],
                                                    dtype=float).reshape(3, 3)
            return verts, np.arange(3 * n).reshape(n, 3)
    verts, cur = [], []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            s = line.strip()
            if s.startswith("vertex"):
                cur.append([float(x) for x in s.split()[1:4]])
                if len(cur) == 3:
                    verts.extend(cur)
                    cur = []
    verts = np.asarray(verts, dtype=float)
    return verts, np.arange(len(verts)).reshape(-1, 3)


def rotate_z(verts, yaw_deg):
    yaw = np.deg2rad(yaw_deg)
    rz = np.array([[np.cos(yaw), -np.sin(yaw), 0],
                   [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]])
    return verts @ rz.T


def po_seq(verts, faces, freq, khat, e0):
    k = 2.0 * np.pi * freq * 1e9 / C_LIGHT
    out = []
    for yaw in range(0, 360, 10):
        v = rotate_z(verts, yaw)
        out.append(10.0 * np.log10(
            po_backscatter_sigma(v, faces, k, khat=khat, normals=None,
                                 e0=e0, subdiv=SUBDIV) + 1e-30))
    return np.asarray(out, dtype=float)


def pearson(a, b):
    return float(np.corrcoef(a, b)[0, 1])


def main():
    verts, faces = read_stl(STL_PATH)
    print("STL faces:", len(faces))
    data = json.load(open(SRC_JSON, encoding="utf-8"))

    # 用例定义（khat/e0 与 CST 一致）
    cases = {
        "rcs_f6_ephi": dict(freq=6.0, pol="Ephi",
                            khat=(1.0, 0.0, 0.0), e0=(0.0, 1.0, 0.0)),
        "rcs_f8_ephi": dict(freq=8.0, pol="Ephi",
                            khat=(1.0, 0.0, 0.0), e0=(0.0, 1.0, 0.0)),
        "rcs_f10.01_ephi": dict(freq=10.01, pol="Ephi",
                                khat=(1.0, 0.0, 0.0), e0=(0.0, 1.0, 0.0)),
        "rcs_f12_ephi": dict(freq=12.0, pol="Ephi",
                             khat=(1.0, 0.0, 0.0), e0=(0.0, 1.0, 0.0)),
        "rcs_f14_ephi": dict(freq=14.0, pol="Ephi",
                             khat=(1.0, 0.0, 0.0), e0=(0.0, 1.0, 0.0)),
        "rcs_f10.01_th60": dict(freq=10.01, pol="th60",
                                khat=(0.8660254037844386, 0.0, 0.5),
                                e0=(0.5, 0.0, -0.8660254037844386)),
        "rcs_f14_th60": dict(freq=14.0, pol="th60",
                             khat=(0.8660254037844386, 0.0, 0.5),
                             e0=(0.5, 0.0, -0.8660254037844386)),
    }

    results = []
    po_store = {}
    for name, c in cases.items():
        raw = np.array(data[name]["rcs_db"])
        mono = np.roll(raw, 18)
        po = po_seq(verts, faces, c["freq"], np.array(c["khat"]),
                    np.array(c["e0"]))
        po_store[name] = po
        best = None
        for conv, p in (("same", po), ("mirror", po[::-1])):
            d = np.abs(p - mono)
            m = float(d.mean())
            if best is None or m < best["mean_abs_diff_db"]:
                best = dict(convention=conv, mean_abs_diff_db=m,
                            max_abs_diff_db=float(d.max()),
                            max_abs_diff_yaw=int(YAW[int(np.argmax(d))]),
                            pearson=pearson(p, mono))
        spec_idx = [int(np.where(YAW == y)[0][0]) for y in (0, 90, 180, 270)]
        p_use = po if best["convention"] == "same" else po[::-1]
        results.append(dict(
            case=name, freq_ghz=c["freq"], polarization=c["pol"],
            **best,
            specular_abs_diff_db=[round(float(abs(p_use[i] - mono[i])), 3)
                                  for i in spec_idx],
            cst_mono=[round(float(x), 3) for x in mono],
            po_db=[round(float(x), 3) for x in p_use]))
        print("%-16s %s freq=%5s mean=%.2f max=%.2f@%d pearson=%.2f spec=%s"
              % (name, c["pol"], c["freq"], best["mean_abs_diff_db"],
                 best["max_abs_diff_db"], best["max_abs_diff_yaw"],
                 best["pearson"], results[-1]["specular_abs_diff_db"]))

    out = dict(
        note="CST 2024 IE(MLFMM) 原生 GetList 提取 vs 同几何一阶 PO；"
             "Eφ=水平极化（θ=90°），th60=俯仰 60°（Eθ，θ_obs=120° 背向）；"
             "PO 用相同 k̂/Ê 与几何，32×32 面内子分。",
        cases=results,
    )
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("saved", OUT_JSON)

    # 出图
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.4))
    ephi = [r for r in results if r["polarization"] == "Ephi"]
    th60 = [r for r in results if r["polarization"] == "th60"]
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
    ax = axes[0]
    for i, r in enumerate(ephi):
        ax.plot(YAW, r["cst_mono"], "o-", ms=3, lw=1.1, color=colors[i],
                label="CST Eφ %s GHz" % r["freq_ghz"])
        ax.plot(YAW, r["po_db"], "--", lw=0.9, color=colors[i], alpha=0.7,
                label="PO Eφ %s GHz" % r["freq_ghz"])
    ax.set_xlabel("偏航角 (deg)")
    ax.set_ylabel("单站 RCS (dBsm)")
    ax.set_title("(a) 水平极化 Eφ：CST MLFMM vs PO（θ=90°）")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7, ncol=2)
    ax = axes[1]
    for i, r in enumerate(th60):
        ax.plot(YAW, r["cst_mono"], "o-", ms=3, lw=1.1, color=colors[i],
                label="CST th60 %s GHz" % r["freq_ghz"])
        ax.plot(YAW, r["po_db"], "--", lw=0.9, color=colors[i], alpha=0.7,
                label="PO th60 %s GHz" % r["freq_ghz"])
    ax.set_xlabel("偏航角 (deg)")
    ax.set_ylabel("单站 RCS (dBsm)")
    ax.set_title("(b) 俯仰 60°（θ_obs=120°）：CST MLFMM vs PO")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.suptitle("第 2 步：双极化 + 俯仰角交叉验证（同一 STL 几何，492 面片）",
                 y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_PNG, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("saved", OUT_PNG)


if __name__ == "__main__":
    main()
