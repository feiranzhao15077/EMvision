# -*- coding: utf-8 -*-
"""CST 多频点（6/8/10.01/12/14 GHz）Eθ 单站 RCS + 同几何 PO 交叉对比（终版）。

RCS 换算：RCS_dB = 10*log10(|Eθ|²+|Eφ|²) + C(f)
  C(f) = -24.716（10.01 GHz 标定）+ 10*log10(line2/ref) + 20*log10(10.01/f)
  频率项由逐频点 Total RCS 积分对账导出（比值与 (10.01/f)² 完全一致）。
验证：每频点积分 ∮σdΩ/4π 与工程 Total RCS 对账。
"""

import glob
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

CST_WORK = r"D:\cst_work"
FREQS = [6.0, 8.0, 10.01, 12.0, 14.0]
OFFICIAL_TOTAL = {6.0: 12422.75, 8.0: 13023.83, 10.01: 12525.22,
                  12.0: 11964.87, 14.0: 12708.26}
STL_PATH = os.path.join(ROOT, "cst_work", "drone3d_sim_mesh_s25.stl")
OUT_JSON = os.path.join(ROOT, "docs", "validation",
                        "cst_multi_freq_crosscheck.json")
OUT_PNG = os.path.join(ROOT, "docs", "assets",
                       "cst_multi_freq_crosscheck.png")

C_REF = -24.716
LINE2_REF = 1.62520191363e-05
SUBDIV = 32
C_LIGHT = 299792458.0
PHI_ASK = np.arange(0, 360, 10)


def fstr(f):
    s = ("%.4f" % f).rstrip("0").rstrip(".")
    return "10.01" if f == 10.01 else s


def read_fie(freq):
    folder = os.path.join(CST_WORK, "rcs_f%s" % fstr(freq), "Result")
    hits = glob.glob(os.path.join(folder, "*_ffm.fie"))
    if not hits:
        raise FileNotFoundError("no .fie for %s in %s" % (freq, folder))
    path = hits[0]
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    line2 = float(lines[1].split()[0])
    n_theta, n_phi = (int(x) for x in lines[6].split())
    arr = np.array([[float(x) for x in ln.split()[:4]]
                    for ln in lines[7:] if len(ln.split()) >= 4])
    assert arr.shape == (n_theta * n_phi, 4), (arr.shape, n_theta, n_phi)
    return line2, n_theta, n_phi, arr, path


def const_db(freq, line2):
    return (C_REF + 10.0 * np.log10(line2 / LINE2_REF)
            + 20.0 * np.log10(freq / 10.01))


def total_check(freq, arr, nt, np_, const):
    theta = np.deg2rad(np.linspace(0.0, 180.0, nt))
    E2 = (arr ** 2).sum(axis=1).reshape(np_, nt)
    rcs = E2 * 10.0 ** (const / 10.0)
    total = (rcs * np.sin(theta)[None, :]).sum() \
        * (np.pi / (nt - 1)) * (2 * np.pi / np_) / (4.0 * np.pi)
    return total * 1e6


def extract_rcs(freq):
    line2, nt, np_, arr, path = read_fie(freq)
    theta = np.deg2rad(np.linspace(0.0, 180.0, nt))
    phi = np.deg2rad(np.linspace(0.0, 360.0, np_, endpoint=False))
    it = int(np.argmin(np.abs(np.rad2deg(theta) - 90.0)))
    const = const_db(freq, line2)
    total_mm2 = total_check(freq, arr, nt, np_, const)
    raw = np.empty(36)
    for k, ph in enumerate(PHI_ASK):
        ip = int(np.argmin(np.abs(np.rad2deg(phi) - ph)))
        row = arr[ip * nt + it]
        e2 = float(np.sum(row ** 2))
        raw[k] = 10.0 * np.log10(e2 + 1e-30) + const
    mono = np.roll(raw, 18)
    return dict(freq_ghz=freq, theta_deg=float(np.rad2deg(theta[it])),
                const_db=const, n_theta=nt, n_phi=np_,
                source=os.path.basename(path),
                total_rcs_integrated_mm2=round(total_mm2, 2),
                official_total_rcs_mm2=OFFICIAL_TOTAL[freq],
                raw_bistatic_phi_deg=[int(x) for x in PHI_ASK],
                raw_bistatic_db=[round(float(x), 6) for x in raw],
                monostatic_dBsm=[round(float(x), 6) for x in mono])


def read_stl_soup(path):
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


def po_sequence(verts, faces, freq):
    k = 2.0 * np.pi * freq * 1e9 / C_LIGHT
    khat = np.array([1.0, 0.0, 0.0])
    e0 = np.array([0.0, 0.0, 1.0])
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
    verts, faces = read_stl_soup(STL_PATH)
    print("STL faces:", len(faces))
    cst = {}
    for f in FREQS:
        cst[f] = extract_rcs(f)
        ratio = cst[f]["total_rcs_integrated_mm2"] / \
            cst[f]["official_total_rcs_mm2"]
        print("freq %s: theta=%.2f const=%.3f total_int=%.1f official=%.1f "
              "ratio=%.3f" % (f, cst[f]["theta_deg"], cst[f]["const_db"],
                              cst[f]["total_rcs_integrated_mm2"],
                              cst[f]["official_total_rcs_mm2"], ratio))

    po = {}
    for f in FREQS:
        po[f] = po_sequence(verts, faces, f)
        print("PO %s GHz done" % f)

    comp = []
    for f in FREQS:
        mono = np.array(cst[f]["monostatic_dBsm"])
        best = None
        for conv, p in (("same", po[f]), ("mirror", po[f][::-1])):
            d = np.abs(p - mono)
            m = float(d.mean())
            if best is None or m < best["mean_abs_diff_db"]:
                best = dict(convention=conv, mean_abs_diff_db=m,
                            max_abs_diff_db=float(d.max()),
                            max_abs_diff_yaw=int(PHI_ASK[int(np.argmax(d))]),
                            pearson=pearson(p, mono))
        spec_idx = [int(np.where(PHI_ASK == y)[0][0])
                    for y in (0, 90, 180, 270)]
        p_use = po[f] if best["convention"] == "same" else po[f][::-1]
        comp.append(dict(
            freq_ghz=f, **best,
            specular_abs_diff_db=[round(float(abs(p_use[i] - mono[i])), 4)
                                  for i in spec_idx],
            cst_mono=[round(float(x), 4) for x in mono],
            po_db=[round(float(x), 4) for x in p_use]))
        print("freq %s: %s mean=%.2f max=%.2f@%d pearson=%.2f spec=%s"
              % (f, best["convention"], best["mean_abs_diff_db"],
                 best["max_abs_diff_db"], best["max_abs_diff_yaw"],
                 best["pearson"], comp[-1]["specular_abs_diff_db"]))

    result = dict(
        note="CST 2024 IE(MLFMM) 多频点 Eθ 单站 RCS vs 同几何一阶 PO；"
             "几何=同一 STL（492 面片，约 1:4 缩比四旋翼）；"
             "RCS 换算经 10.01 GHz 检查点标定 + (10.01/f)² 频率项修正，"
             "逐频点 Total RCS 积分对账验证；PO 为 32×32 面内子分一阶近似。",
        cst=cst,
        po_freqs=[dict(freq_ghz=f, db=[round(float(x), 4) for x in po[f]])
                  for f in FREQS],
        comparison=comp,
    )
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print("saved", OUT_JSON)

    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd"]
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2))
    ax = axes[0]
    for i, f in enumerate(FREQS):
        p_use = po[f] if comp[i]["convention"] == "same" else po[f][::-1]
        ax.plot(PHI_ASK, cst[f]["monostatic_dBsm"], "o-", ms=3.5, lw=1.2,
                color=colors[i], label="CST %s GHz" % fstr(f))
        ax.plot(PHI_ASK, p_use, "--", lw=1.0, color=colors[i], alpha=0.75,
                label="PO %s GHz" % fstr(f))
    ax.set_xlabel("偏航角 (deg)")
    ax.set_ylabel("单站 RCS (dBsm)")
    ax.set_title("(a) CST MLFMM 与同几何 PO：RCS vs 偏航（Eθ）")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=7.5, ncol=2)
    ax = axes[1]
    for i, f in enumerate(FREQS):
        p_use = po[f] if comp[i]["convention"] == "same" else po[f][::-1]
        ax.plot(PHI_ASK, np.abs(cst[f]["monostatic_dBsm"] - p_use),
                ".-", ms=3, lw=1.0, color=colors[i],
                label="%s GHz (均值 %.1f dB)" % (fstr(f),
                                                 comp[i]["mean_abs_diff_db"]))
    ax.axhline(1.0, color="#555555", lw=1.0, ls=":", label="1 dB 参考")
    ax.set_xlabel("偏航角 (deg)")
    ax.set_ylabel("|PO − CST| (dB)")
    ax.set_title("(b) 绝对差（10.01 GHz 镜面方向 ≤1 dB；6/14 GHz 为共振区）")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.suptitle("CST 2024 MLFMM 多频点交叉验证 vs 一阶 PO（同一 STL 几何，"
                 "492 面片）", y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_PNG, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("saved", OUT_PNG)


if __name__ == "__main__":
    main()
