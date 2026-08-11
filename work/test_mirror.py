# -*- coding: utf-8 -*-
"""镜像对称性检查：FDTD 散射场应满足 |E(x, +y)| = |E(x, -y)|。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.bessel import bessel_jn, bessel_yn


def main():
    radius, f = 0.10, 3e9
    rt = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520)
    re_ = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520, pec=False)
    info = rt["info"]
    ic, jc, r_cells, ds = info["ic"], info["jc"], info["r_cells"], info["ds"]

    xc, yc = rt["xc"], rt["yc"]
    ic0, ic1, jc0, jc1 = info["ic0"], info["ic1"], info["jc0"], info["jc1"]
    Mycoef, Mxcoef, vert = [], [], []
    for j in range(jc0, jc1 + 1):
        Mycoef.append(1.0); Mxcoef.append(0.0); vert.append(True)
    for j in range(jc0, jc1 + 1):
        Mycoef.append(-1.0); Mxcoef.append(0.0); vert.append(True)
    for i in range(ic0 + 1, ic1):
        Mycoef.append(0.0); Mxcoef.append(-1.0); vert.append(False)
    for i in range(ic0 + 1, ic1):
        Mycoef.append(0.0); Mxcoef.append(1.0); vert.append(False)
    Mycoef = np.array(Mycoef); Mxcoef = np.array(Mxcoef); vert = np.array(vert)

    def ez_ph(res):
        return np.where(vert, res["My_ph"][:, 0] / np.where(Mycoef != 0, Mycoef, 1),
                        res["Mx_ph"][:, 0] / np.where(Mxcoef != 0, Mxcoef, 1))

    ez_sc = ez_ph(rt) - ez_ph(re_)
    mag = np.abs(ez_sc)
    einc = np.abs(rt["E_inc_ph"][0])

    # 按轮廓单元索引查镜像对
    ncell = len(xc)
    pairs = []
    for c in range(ncell):
        i = round(xc[c] / ds)
        j = round(yc[c] / ds)
        dj = j - jc
        if dj == 0:
            continue
        jm = jc - dj
        for c2 in range(ncell):
            if abs(round(xc[c2] / ds) - i) <= 0 and abs(round(yc[c2] / ds) - jm) <= 0:
                pairs.append((c, c2, dj))
                break
    print("镜像对数量:", len(pairs))
    asym = []
    for c, c2, dj in pairs:
        a1, a2 = mag[c] / einc, mag[c2] / einc
        asym.append(abs(a1 - a2))
    print("镜像对 |E| 差: mean %.4f  max %.4f" % (np.mean(asym), np.max(asym)))
    # 打印几个镜像对的原始幅度
    for c, c2, dj in pairs[:: max(1, len(pairs) // 10)][:8]:
        i = round(xc[c] / ds)
        print(f"  x={i}, y=jc±{dj}: |E+|={mag[c]/einc:.4f} |E-|={mag[c2]/einc:.4f}")


if __name__ == "__main__":
    main()
