# -*- coding: utf-8 -*-
"""用 Mie 解析近场（E 和 H）输入 NFFF 公式，检验公式本身是否正确。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_rcs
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
    Ez = np.empty(ncell, dtype=complex)   # 散射 E_z（相对 E0）
    Hy = np.empty(ncell, dtype=complex)   # 散射 H_y（相对 E0/η0）
    Hx = np.empty(ncell, dtype=complex)   # 散射 H_x
    for c in range(ncell):
        rho = np.hypot(xc[c] - ic * ds, yc[c] - jc * ds)
        ph = np.arctan2(yc[c] - jc * ds, xc[c] - ic * ds)
        kr = k0a / r_cells * rho / ds
        hn = bessel_jn(n_max, kr) + 1j * bessel_yn(n_max, kr)
        hn1 = bessel_jn(n_max + 1, kr) + 1j * bessel_yn(n_max + 1, kr)
        Ez[c] = cn[0] * hn[0] + 2.0 * np.sum(
            (1j ** nn[1:]) * cn[1:] * hn[1:] * np.cos(nn[1:] * ph))
        hp = (nn / kr) * hn - hn1[1:n_max + 2]
        hphi = (1j / ETA0) * (
            cn[0] * hp[0] + 2.0 * np.sum(
                (1j ** nn[1:]) * cn[1:] * hp[1:] * np.cos(nn[1:] * ph)))
        Hx[c] = -hphi * np.sin(ph)
        Hy[c] = hphi * np.cos(ph)

    # 等效电流（散射场）：J_z = Jcoef·(Hy或Hx)，M = Mcoef·Ez
    # 加入入射波（E_inc = e^{-jkx}, H_y = -E/η0, H_x = 0）→ 总场
    e_inc = np.exp(-1j * k * xc)
    h_inc = -e_inc / ETA0
    Jz = (np.where(vert, Hy + h_inc, Hx) * Jcoef)
    Mx = Mxcoef * (Ez + e_inc)
    My = Mycoef * (Ez + e_inc)

    phi_deg = np.linspace(0, 360, 361)
    phi = np.deg2rad(phi_deg)
    mie = mie_pec_cylinder_rcs(k0a, phi_deg, radius=radius)
    best = None
    for ja in (1.0, -1.0):
        for mb in (1.0, -1.0):
            for es in (1.0, -1.0):
                phase = np.exp(es * 1j * k * (
                    xc[:, None] * np.cos(phi)[None, :]
                    + yc[:, None] * np.sin(phi)[None, :]))
                I = np.sum(
                    (ja * Jz[:, None] + mb * (
                        Mx[:, None] * np.sin(phi)[None, :]
                        - My[:, None] * np.cos(phi)[None, :]) / ETA0)
                    * phase * ds,
                    axis=0,
                )
                sigma = (k / 4.0) * ETA0 ** 2 * np.abs(I) ** 2
                err = np.abs(10 * np.log10(sigma / mie))
                print("ja=%+d mb=%+d es=%+d: mean %.2f median %.2f dB"
                      % (ja, mb, es, err.mean(), np.median(err)))
                if best is None or (np.median(err), err.mean()) < (best[0], best[1]):
                    best = (np.median(err), err.mean(), ja, mb, es, sigma)
    print("最佳:", best[:5])
    if best is not None:
        for ang in (0, 45, 90, 135, 180, 270):
            a = int(round(ang / 2))
            print("  %3d: NFFF %7.2f  Mie %7.2f dB"
                  % (ang, 10 * np.log10(best[5][a]), 10 * np.log10(mie[a])))


if __name__ == "__main__":
    main()
