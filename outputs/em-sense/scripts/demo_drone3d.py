# -*- coding: utf-8 -*-
"""阶段 5.1/5.2：3D 四旋翼无人机网格 + PO 背向 RCS 方向图。

产出：
  fig42_drone3d_mesh.png       3D 网格（按部件着色）
  fig43_drone3d_rcs.png        RCS vs 偏航 + RCS vs 俯仰
  data/drone3d_rcs.json        网格统计与 RCS 序列
"""

import json
import os
import sys

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from src.po3d import po_backscatter_sigma
from src.target3d import quadrotor_mesh

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FC = 10e9
KC = 2.0 * np.pi * FC / 299792458.0
KHAT = np.array([1.0, 0.0, 0.0])          # 水平入射
E0 = np.array([0.0, 0.0, 1.0])            # 垂直极化
SUBDIV = 32                                # 面内子分（≈λ/5.7@10 GHz）


def _db(sigma):
    return 10.0 * np.log10(sigma + 1e-30)


def fig42_mesh():
    verts, faces, normals, parts = quadrotor_mesh()
    colors = {"body": "#9aa5b1", "arm": "#1f77b4", "motor": "#2f3a4a",
              "rotor": "#d62728"}
    fig = plt.figure(figsize=(7.2, 6.2))
    ax = fig.add_subplot(111, projection="3d")
    for name, fidx in parts:
        tris = verts[faces[fidx]]
        pc = Poly3DCollection(tris, facecolor=colors.get(
            name.split("0")[0], "#888888"), edgecolor="k", linewidths=0.15,
            alpha=0.85)
        ax.add_collection3d(pc)
    lim = 0.30
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_zlim(-lim, lim)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_zlabel("z (m)")
    ax.set_title("3D 四旋翼三角网格（%d 顶点 / %d 面片）"
                 % (len(verts), len(faces)))
    ax.view_init(elev=28, azim=-55)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig42_drone3d_mesh.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    return verts, faces, normals, parts


def rcs_vs_yaw():
    yaws = np.arange(0, 360, 10)
    sig = []
    for yaw in yaws:
        v, f, n, _ = quadrotor_mesh(yaw_deg=yaw)
        sig.append(po_backscatter_sigma(v, f, KC, khat=KHAT,
                                        normals=n, e0=E0, subdiv=SUBDIV))
    return list(yaws), sig


def rcs_vs_elev():
    els = np.arange(0, 75, 15)
    sig = []
    for el in els:
        elr = np.deg2rad(el)
        khat = np.array([np.cos(elr), 0.0, np.sin(elr)])
        v, f, n, _ = quadrotor_mesh()
        sig.append(po_backscatter_sigma(v, f, KC, khat=khat,
                                        normals=n, e0=E0, subdiv=SUBDIV))
    return list(els), sig


def fig43_rcs(yaws, sig_yaw, els, sig_el):
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.6))
    ax = axes[0]
    ax.plot(yaws, [_db(s) for s in sig_yaw], "o-", lw=1.4, ms=4,
            color="#1f77b4")
    ax.set_xlabel("偏航角 (deg)")
    ax.set_ylabel("单站 RCS (dBsm)")
    ax.set_title("(a) RCS vs 偏航 @10 GHz（水平入射，垂直极化）")
    ax.grid(alpha=0.3)
    ax = axes[1]
    ax.plot(els, [_db(s) for s in sig_el], "s-", lw=1.6, color="#d62728")
    ax.set_xlabel("俯仰角 (deg)")
    ax.set_ylabel("单站 RCS (dBsm)")
    ax.set_title("(b) RCS vs 俯仰（偏航 0°）")
    ax.grid(alpha=0.3)
    fig.suptitle("3D 四旋翼 PO 背向 RCS（物理光学，一阶近似）", y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig43_drone3d_rcs.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)


def main():
    verts, faces, normals, parts = fig42_mesh()
    print("网格：%d 顶点 / %d 面片" % (len(verts), len(faces)))
    for name, fidx in parts:
        print("  %-8s %4d 面片" % (name, len(fidx)))

    yaws, sig_yaw = rcs_vs_yaw()
    els, sig_el = rcs_vs_elev()
    print("RCS vs 偏航：%.1f ~ %.1f dBsm" % (min(_db(s) for s in sig_yaw),
                                            max(_db(s) for s in sig_yaw)))
    print("RCS vs 俯仰：%.1f ~ %.1f dBsm" % (min(_db(s) for s in sig_el),
                                            max(_db(s) for s in sig_el)))
    fig43_rcs(yaws, sig_yaw, els, sig_el)

    out = dict(fc_hz=FC, k=KC, khat=list(KHAT), e0=list(E0),
               mesh=dict(verts=len(verts), faces=len(faces),
                         parts=[dict(name=n, faces=len(i))
                                for n, i in parts]),
               rcs_yaw=dict(deg=[int(x) for x in yaws],
                            sigma_m2=[float(s) for s in sig_yaw],
                            dBsm=[float(_db(s)) for s in sig_yaw]),
               rcs_elev=dict(deg=[int(x) for x in els],
                             sigma_m2=[float(s) for s in sig_el],
                             dBsm=[float(_db(s)) for s in sig_el]),
               note="PO 一阶近似：旋翼用实心盘近似（正入射会高估镜面），"
                    "不含多次散射与边缘绕射；面片相位用面内 32×32 子分"
                    "积分（≈λ/5.7）")
    with open(os.path.join(DATADIR, "drone3d_rcs.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("已保存 figures/fig42/fig43 + data/drone3d_rcs.json")


if __name__ == "__main__":
    main()
