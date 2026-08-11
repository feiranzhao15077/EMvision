# -*- coding: utf-8 -*-
"""检查 FDTD J/M 相位量与 Mie 总场的复数一致性（相对相位）。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.bessel import bessel_jn, bessel_yn


def main():
    radius, f = 0.10, 3e9
    res = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520)
    info = res["info"]
    ic, jc, r_cells, ds = info["ic"], info["jc"], info["r_cells"], info["ds"]
    xc, yc = res["xc"], res["yc"]
    ic0, ic1, jc0, jc1 = info["ic0"], info["ic1"], info["jc0"], info["jc1"]
    Jcoef, Mxcoef, Mycoef, vert = [], [], [], []
    for j in range(jc0, jc1 + 1):
        Jcoef.append(1.0); Mxcoef.append(0.0); Mycoef.append(1.0); vert.append(True)
    for j in range(jc0, jc1 + 1):
        Jcoef.append(-1.0); Mxcoef.append(0.0); Mycoef.append(-1.0); vert.append(True)
    for i in range(ic0 + 1, ic1):
        Jcoef.append(-1.0); Mxcoef.append(-1.0); Mycoef.append(0.0); vert.append(False)
    for i in range(ic0 + 1, ic1):
        Jcoef.append(1.0); Mxcoef.append(1.0); Mycoef.append(0.0); vert.append(False)
    Jcoef = np.array(Jcoef); Mxcoef = np.array(Mxcoef)
    Mycoef = np.array(Mycoef); vert = np.array(vert)

    k = 2 * np.pi * f / C0
    k0a = k * radius
    n_max = int(k0a + 10 * np.sqrt(k0a) + 15)
    jn = bessel_jn(n_max, k0a)
    yn = bessel_yn(n_max, k0a)
    cn = -jn / (jn + 1j * yn)
    nn = np.arange(n_max + 1)

    ncell = len(xc)
    Ez_t = np.empty(ncell, dtype=complex)
    Hy_t = np.empty(ncell, dtype=complex)
    Hx_t = np.empty(ncell, dtype=complex)
    for c in range(ncell):
        rho = np.hypot(xc[c] - ic * ds, yc[c] - jc * ds)
        ph = np.arctan2(yc[c] - jc * ds, xc[c] - ic * ds)
        kr = k0a / r_cells * rho / ds
        hn = bessel_jn(n_max, kr) + 1j * bessel_yn(n_max, kr)
        hn1 = bessel_jn(n_max + 1, kr) + 1j * bessel_yn(n_max + 1, kr)
        ez = cn[0] * hn[0] + 2 * np.sum(
            (1j ** nn[1:]) * cn[1:] * hn[1:] * np.cos(nn[1:] * ph))
        hp = (nn / kr) * hn - hn1[1:n_max + 2]
        s = cn[0] * hp[0] + 2 * np.sum(
            (1j ** nn[1:]) * cn[1:] * hp[1:] * np.cos(nn[1:] * ph))
        hphi = (1j / ETA0) * s
        Ez_t[c] = ez + np.exp(-1j * k * xc[c])
        Hy_t[c] = hphi * np.cos(ph) + np.exp(-1j * k * xc[c]) / ETA0
        Hx_t[c] = -hphi * np.sin(ph)

    # FDTD 总场相位量（含半时间步修正后的 J）
    einc = res["E_inc_ph"][0]
    J_fd = res["J_ph"][:, 0] / np.where(Jcoef != 0, Jcoef, 1) / einc
    Ez_fd = np.where(
        vert,
        res["My_ph"][:, 0] / np.where(Mycoef != 0, Mycoef, 1),
        res["Mx_ph"][:, 0] / np.where(Mxcoef != 0, Mxcoef, 1),
    ) / einc
    J_mie = np.where(vert, Hy_t, Hx_t)
    M_mie = Ez_t

    # 比值应聚集在同一复常数（DFT 共轭 + 归一化），J 与 M 的比值应一致
    rJ = J_fd / J_mie
    rM = Ez_fd / M_mie
    g = np.exp(1j * np.angle(np.median(rM)))  # 全局相位取 M 的中位数
    rJn = rJ * np.exp(-1j * np.angle(np.median(rJ)))
    rMn = rM * np.exp(-1j * np.angle(np.median(rM)))
    print("J 比值: |mean| %.3f |median| %.3f, 相位散布 std %.3f"
          % (np.abs(rJ).mean(), np.abs(np.median(rJ)), np.angle(rJn).std()))
    print("M 比值: |mean| %.3f |median| %.3f, 相位散布 std %.3f"
          % (np.abs(rM).mean(), np.abs(np.median(rM)), np.angle(rMn).std()))
    # J 与 M 的相对相位差（应一致）
    rel = rJ / rM
    reln = rel * np.exp(-1j * np.angle(np.median(rel)))
    print("J/M 相对比值: |median| %.3f, 相位散布 std %.3f"
          % (np.abs(np.median(rel)), np.angle(reln).std()))


if __name__ == "__main__":
    main()
