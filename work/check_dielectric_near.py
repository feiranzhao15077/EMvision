# -*- coding: utf-8 -*-
"""介质圆柱：FDTD 散射近场 vs Mie 介质近场。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.bessel import bessel_jn, bessel_yn


def dielectric_cn(k0a, eps_r, n_max):
    """介质圆柱散射系数 c_n。"""
    x = k0a
    m = np.sqrt(eps_r)
    y = m * x
    jn_x = bessel_jn(n_max + 1, x)
    jn_y = bessel_jn(n_max + 1, y)
    yn_x = bessel_yn(n_max + 1, x)
    hn_x = jn_x + 1j * yn_x
    n = np.arange(n_max + 1)
    jp_x = (n / x) * jn_x[:n_max + 1] - jn_x[1:n_max + 2]
    jp_y = (n / y) * jn_y[:n_max + 1] - jn_y[1:n_max + 2]
    hp_x = (n / x) * hn_x[:n_max + 1] - hn_x[1:n_max + 2]
    num = jp_x * jn_y[:n_max + 1] - m * jp_y * jn_x[:n_max + 1]
    den = m * jp_y * hn_x[:n_max + 1] - hp_x * jn_y[:n_max + 1]
    return num / den


def main():
    radius, f, eps_r = 0.10, 3e9, 4.0
    rt = simulate_cylinder_rcs(
        radius=radius, freqs=(f,), nsteps=1500, pec=False, eps_r=eps_r
    )
    re_ = simulate_cylinder_rcs(
        radius=radius, freqs=(f,), nsteps=1500, pec=False
    )
    info = rt["info"]
    ic, jc, r_cells, ds = info["ic"], info["jc"], info["r_cells"], info["ds"]
    xc, yc = rt["xc"], rt["yc"]
    ic0, ic1, jc0, jc1 = info["ic0"], info["ic1"], info["jc0"], info["jc1"]
    Myc, Mxc, vert = [], [], []
    for j in range(jc0, jc1 + 1):
        Myc.append(1.0); Mxc.append(0.0); vert.append(True)
    for j in range(jc0, jc1 + 1):
        Myc.append(-1.0); Mxc.append(0.0); vert.append(True)
    for i in range(ic0 + 1, ic1):
        Myc.append(0.0); Mxc.append(-1.0); vert.append(False)
    for i in range(ic0 + 1, ic1):
        Myc.append(0.0); Mxc.append(1.0); vert.append(False)
    Myc = np.array(Myc); Mxc = np.array(Mxc); vert = np.array(vert)

    E_t = np.where(vert, rt["My_ph"][:, 0] / np.where(Myc != 0, Myc, 1),
                   rt["Mx_ph"][:, 0] / np.where(Mxc != 0, Mxc, 1))
    E_e = np.where(vert, re_["My_ph"][:, 0] / np.where(Myc != 0, Myc, 1),
                   re_["Mx_ph"][:, 0] / np.where(Mxc != 0, Mxc, 1))
    E_sc = (E_t - E_e) / rt["E_inc_ph"][0]

    k0a = 2 * np.pi * f / C0 * radius
    n_max = int(k0a + 10 * np.sqrt(k0a) + 15)
    cn = dielectric_cn(k0a, eps_r, n_max)
    nn = np.arange(n_max + 1)
    mie = []
    for c in range(len(xc)):
        rho = np.hypot(xc[c] - ic * ds, yc[c] - jc * ds)
        ph = np.arctan2(yc[c] - jc * ds, xc[c] - ic * ds)
        kr = k0a / r_cells * rho / ds
        hn = bessel_jn(n_max, kr) + 1j * bessel_yn(n_max, kr)
        mie.append(cn[0] * hn[0] + 2 * np.sum(
            (1j ** nn[1:]) * cn[1:] * hn[1:] * np.cos(nn[1:] * ph)))
    mie = np.array(mie)
    ratio = np.abs(E_sc) / np.abs(mie)
    print("介质圆柱近场 |E_fdtd|/|E_mie|: mean %.3f median %.3f std %.3f"
          % (ratio.mean(), np.median(ratio), ratio.std()))
    ph_diff = np.angle(E_sc / mie)
    print("相位差(rad): mean %.3f std %.3f" % (np.nanmean(ph_diff),
                                               np.nanstd(ph_diff)))


if __name__ == "__main__":
    main()
