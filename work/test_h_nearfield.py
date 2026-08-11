# -*- coding: utf-8 -*-
"""验证散射 H 场（J 相位量）与 Mie 近场一致（含半时间步修正是否正确的判断）。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.bessel import bessel_jn, bessel_yn


def mie_h_near(k0a, k0rho, phi_deg):
    """Mie 散射 H 场（|H_y| 或 |H_x| 分量，相对入射幅度 E0/η0 归一化）。"""
    x = float(k0a)
    n_max = int(x + 10.0 * np.sqrt(x) + 15)
    jn = bessel_jn(n_max, x)
    yn = bessel_yn(n_max, x)
    cn = -jn / (jn + 1j * yn)
    phi = np.deg2rad(np.asarray(phi_deg, dtype=float))
    out = np.empty(len(phi))
    for a in range(len(phi)):
        kr = k0rho[a]
        n = np.arange(n_max + 1)
        hn = bessel_jn(n_max, kr) + 1j * bessel_yn(n_max, kr)
        hn1 = bessel_jn(n_max + 1, kr) + 1j * bessel_yn(n_max + 1, kr)
        # H_phi = -(i/eta0) E0 Σ i^n c_n H_n'(kr) e^{inφ},  H_n' = (n/x)H_n - H_{n+1}
        hp = (n / kr) * hn - hn1
        # 正负阶配对
        s = cn[0] * hp[0]
        s = s + 2.0 * np.sum(
            (1j ** n[1:]) * cn[1:] * hp[1:] * np.cos(n[1:] * phi[a])
        )
        hphi = -(1j / ETA0) * s
        # 分量：H_x = -H_phi sinφ, H_y = H_phi cosφ
        hx = -hphi * np.sin(phi[a])
        hy = hphi * np.cos(phi[a])
        out[a] = np.abs(np.array([hx, hy]))[0]  # placeholder, 由调用方选分量
    return out, hx, hy


def main():
    radius, f = 0.10, 3e9
    rt = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520)
    re_ = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520, pec=False)
    info = rt["info"]
    ic, jc, r_cells, ds = info["ic"], info["jc"], info["r_cells"], info["ds"]
    xc, yc = rt["xc"], rt["yc"]
    ic0, ic1, jc0, jc1 = info["ic0"], info["ic1"], info["jc0"], info["jc1"]
    Jcoef, vert = [], []
    for j in range(jc0, jc1 + 1):
        Jcoef.append(1.0); vert.append(True)
    for j in range(jc0, jc1 + 1):
        Jcoef.append(-1.0); vert.append(True)
    for i in range(ic0 + 1, ic1):
        Jcoef.append(-1.0); vert.append(False)
    for i in range(ic0 + 1, ic1):
        Jcoef.append(1.0); vert.append(False)
    Jcoef = np.array(Jcoef); vert = np.array(vert)

    Jsc = rt["J_ph"][:, 0] - re_["J_ph"][:, 0]
    # FDTD：垂直段 J=H_y，水平段 J=-H_x（已含系数）
    h_fdtd = Jsc / np.where(Jcoef != 0, Jcoef, 1)
    einc = abs(rt["E_inc_ph"][0])

    k0a = 2 * np.pi * f / C0 * radius
    k0rho = k0a / r_cells * np.hypot(xc - ic * ds, yc - jc * ds) / ds
    phi = np.arctan2(yc - jc * ds, xc - ic * ds)
    n_max = int(k0a + 10 * np.sqrt(k0a) + 15)
    jn = bessel_jn(n_max, k0a)
    yn = bessel_yn(n_max, k0a)
    cn = -jn / (jn + 1j * yn)
    nn = np.arange(n_max + 1)
    ratios = []
    for c in range(len(xc)):
        kr = k0rho[c]
        hn = bessel_jn(n_max, kr) + 1j * bessel_yn(n_max, kr)
        hn1 = bessel_jn(n_max + 1, kr) + 1j * bessel_yn(n_max + 1, kr)
        hp = (nn / kr) * hn - hn1[1:n_max + 2]
        s = cn[0] * hp[0] + 2.0 * np.sum((1j ** nn[1:]) * cn[1:] * hp[1:]
                                         * np.cos(nn[1:] * phi[c]))
        hphi = -(1j / ETA0) * s
        hx = -hphi * np.sin(phi[c])
        hy = hphi * np.cos(phi[c])
        h_mie = hy if vert[c] else hx
        ratio = abs(h_fdtd[c] / einc) / abs(h_mie)
        ratios.append(ratio)
    ratios = np.array(ratios)
    print("FDTD H / Mie H 幅度比: mean %.3f median %.3f std %.3f"
          % (ratios.mean(), np.median(ratios), ratios.std()))
    err = np.abs(20 * np.log10(ratios))
    print("H 误差(dB): mean %.2f median %.2f max %.2f"
          % (err.mean(), np.median(err), err.max()))


if __name__ == "__main__":
    main()
