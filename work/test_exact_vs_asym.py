# -*- coding: utf-8 -*-
"""单角度对比：精确辐射积分 vs 渐近 NFFF 公式（都用 Mie 近场输入）。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_rcs
from src.bessel import bessel_jn, bessel_yn


def mie_fields(k0a, kr, phi):
    """返回 (Ez, Hx, Hy) 散射场（E0=1, e^{-iωt} 相位量）。"""
    n_max = int(k0a + 10 * np.sqrt(k0a) + 15)
    jn = bessel_jn(n_max, k0a)
    yn = bessel_yn(n_max, k0a)
    cn = -jn / (jn + 1j * yn)
    nn = np.arange(n_max + 1)
    hn = bessel_jn(n_max, kr) + 1j * bessel_yn(n_max, kr)
    hn1 = bessel_jn(n_max + 1, kr) + 1j * bessel_yn(n_max + 1, kr)
    hp = (nn / kr) * hn - hn1[1:n_max + 2]
    ez = cn[0] * hn[0] + 2 * np.sum(
        (1j ** nn[1:]) * cn[1:] * hn[1:] * np.cos(nn[1:] * phi))
    s = cn[0] * hp[0] + 2 * np.sum(
        (1j ** nn[1:]) * cn[1:] * hp[1:] * np.cos(nn[1:] * phi))
    hphi = (1j / ETA0) * s
    return ez, -hphi * np.sin(phi), hphi * np.cos(phi)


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
    ncell = len(xc)
    Ez = np.empty(ncell, dtype=complex)
    Hx = np.empty(ncell, dtype=complex)
    Hy = np.empty(ncell, dtype=complex)
    for c in range(ncell):
        rho = np.hypot(xc[c] - ic * ds, yc[c] - jc * ds)
        ph = np.arctan2(yc[c] - jc * ds, xc[c] - ic * ds)
        Ez[c], Hx[c], Hy[c] = mie_fields(k0a, k0a / r_cells * rho / ds, ph)

    Jz = np.where(vert, Hy, Hx) * Jcoef
    Mx = Mxcoef * Ez
    My = Mycoef * Ez

    ang = 90.0
    ph = np.deg2rad(ang)
    rho_obs = 100.0 / k  # k*rho = 100
    xo, yo = rho_obs * np.cos(ph), rho_obs * np.sin(ph)

    # 精确辐射积分
    E_exact = 0j
    for c in range(ncell):
        R = np.hypot(xo - xc[c], yo - yc[c])
        kr = k * R
        h0 = (bessel_jn(0, kr) + 1j * bessel_yn(0, kr))[0]
        h1 = (bessel_jn(1, kr) + 1j * bessel_yn(1, kr))[0]
        G = 0.25j * h0
        dGdx = -(0.25j * k) * h1 * (xo - xc[c]) / R
        dGdy = -(0.25j * k) * h1 * (yo - yc[c]) / R
        E_exact += (-1j * 2 * np.pi * f * 4e-7 * np.pi * Jz[c] * G
                    - My[c] * dGdx + Mx[c] * dGdy) * ds

    # 渐近公式（扫描组合）
    for ja in (1.0, -1.0):
        for mb in (1.0, -1.0):
            for es in (1.0, -1.0):
                phase = np.exp(es * 1j * k * (
                    xc * np.cos(ph) + yc * np.sin(ph)))
                I = np.sum(
                    (ja * Jz + mb * (Mx * np.sin(ph) - My * np.cos(ph)) / ETA0)
                    * phase * ds)
                Gf = 0.25j * np.sqrt(2 / (np.pi * k * rho_obs)) * np.exp(
                    1j * (k * rho_obs - np.pi / 4))
                E_asym = 1j * k * ETA0 * Gf * I
                print("ja=%+d mb=%+d es=%+d: |E_asym|/|E_exact| = %.4f"
                      % (ja, mb, es, abs(E_asym / E_exact)))
    print("|E_exact| =", abs(E_exact))


if __name__ == "__main__":
    main()
