# -*- coding: utf-8 -*-
"""复比值诊断：FDTD 散射近场（复）与 Mie 近场（复）逐点比较。"""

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
    ncell = len(xc)
    # 重新构造 M 系数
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

    # FDTD 散射 Ez 复相位（e^{iωt} 采样约定）
    ezt = np.where(vert, rt["My_ph"][:, 0] / np.where(Mycoef != 0, Mycoef, 1),
                   rt["Mx_ph"][:, 0] / np.where(Mxcoef != 0, Mxcoef, 1))
    eze = np.where(vert, re_["My_ph"][:, 0] / np.where(Mycoef != 0, Mycoef, 1),
                   re_["Mx_ph"][:, 0] / np.where(Mxcoef != 0, Mxcoef, 1))
    ez_sc = ezt - eze

    # Mie 散射近场（复，e^{-iωt} 约定）
    k0a = 2.0 * np.pi * f / C0 * radius
    n_max = int(k0a + 10.0 * np.sqrt(k0a) + 15)
    jn = bessel_jn(n_max, k0a)
    yn = bessel_yn(n_max, k0a)
    cn = -jn / (jn + 1j * yn)
    nn = np.arange(n_max + 1)
    mie = np.empty(ncell, dtype=complex)
    for c in range(ncell):
        dx, dy = (xc[c] - ic * ds), (yc[c] - jc * ds)
        rho = np.hypot(dx, dy)
        phi = np.arctan2(dy, dx)
        kr = k0a / r_cells * rho / ds
        hn = bessel_jn(n_max, kr) + 1j * bessel_yn(n_max, kr)
        mie[c] = np.sum((1j ** nn) * cn * hn * np.exp(1j * nn * phi))

    ratio = ez_sc / np.maximum(mie, 1e-30)
    # 去掉全局相位（取一个参考单元），看相位散布
    ref = ratio[ncell // 4]
    norm = ratio / ref
    print("单元数", ncell)
    print("|ratio|: mean %.3f median %.3f std %.3f min %.3f max %.3f"
          % (np.abs(ratio).mean(), np.median(np.abs(ratio)), np.abs(ratio).std(),
             np.abs(ratio).min(), np.abs(ratio).max()))
    ph = np.angle(norm)
    print("相对相位散布(rad): std %.3f  max|.| %.3f" % (ph.std(), np.abs(ph).max()))
    # 分边统计
    right = xc > ic * ds + 5 * ds
    left = xc < ic * ds - 5 * ds
    top = (yc > jc * ds + 5 * ds) & (~right) & (~left)
    bottom = (yc < jc * ds - 5 * ds) & (~right) & (~left)
    for name, m in [("右(前向)", right), ("左(背向)", left), ("上", top), ("下", bottom)]:
        r = np.abs(ratio[m])
        print(f"  {name}: |ratio| mean {r.mean():.3f} median {np.median(r):.3f}")


if __name__ == "__main__":
    main()
