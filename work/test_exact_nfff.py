# -*- coding: utf-8 -*-
"""用精确 2D 格林函数辐射积分验证 NFFF（对比渐近公式与 Mie 远场）。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, MU0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_rcs
from src.bessel import bessel_jn, bessel_yn


def green(k, rho, deriv=False):
    """G=(i/4)H0^(1)(k rho)；deriv=True 时返回 dG/drho = -(ik/4)H1^(1)。"""
    rho = np.atleast_1d(rho)
    out = np.empty(len(rho), dtype=complex)
    for a in range(len(rho)):
        jn = bessel_jn(1, k * rho[a])
        yn = bessel_yn(1, k * rho[a])
        hn = jn + 1j * yn
        out[a] = (0.25j * hn[0]) if not deriv else (-0.25j * k * hn[1])
    return out


def main():
    radius, f = 0.10, 3e9
    res = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520)
    info = res["info"]
    ds = info["ds"]
    k = 2 * np.pi * f / C0
    xc, yc = res["xc"], res["yc"]
    J_ph = res["J_ph"][:, 0]
    Mx_ph = res["Mx_ph"][:, 0]
    My_ph = res["My_ph"][:, 0]
    einc = abs(res["E_inc_ph"][0])

    # 观测：远场半径 rho_obs = 50 波长
    phi_deg = np.linspace(0, 360, 361)
    rho_obs = 50.0 * 2 * np.pi / k
    es = np.zeros(len(phi_deg), dtype=complex)
    for a, ph in enumerate(np.deg2rad(phi_deg)):
        xo, yo = rho_obs * np.cos(ph), rho_obs * np.sin(ph)
        dx, dy = xo - xc, yo - yc
        rho = np.hypot(dx, dy)
        G = green(k, rho)
        Gp = green(k, rho, deriv=True)
        # 电、磁流贡献（尝试两种符号约定）
        for s in (1.0, -1.0):
            es_i = s * 1j * 2 * np.pi * f * MU0 * np.sum(J_ph * G) * ds
            es_m = np.sum(
                (Mx_ph * (yo - yc) - My_ph * (xo - xc)) / rho * Gp
            ) * ds
            if a == 0:
                print("s=%.0f: |EsJ|=%.4e |EsM|=%.4e" % (
                    s, abs(es_i), abs(es_m)))
            es[a] = es_i + es_m
    sigma = 2 * np.pi * rho_obs * np.abs(es) ** 2 / einc ** 2
    mie = mie_pec_cylinder_rcs(k * radius, phi_deg, radius=radius)
    err = np.abs(10 * np.log10(sigma / mie))
    print("exact-NFFF vs Mie: mean %.2f median %.2f max %.2f dB"
          % (err.mean(), np.median(err), err.max()))
    for ang in (0, 45, 90, 135, 180, 270):
        a = int(round(ang))
        print("  %3d: exact %7.2f  Mie %7.2f dB"
              % (ang, 10 * np.log10(sigma[a]), 10 * np.log10(mie[a])))


if __name__ == "__main__":
    main()
