# -*- coding: utf-8 -*-
"""用坡印廷积分独立计算总散射截面，与 RCS 积分、Mie 对比。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_rcs


def main():
    radius, f = 0.10, 3e9
    res = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=900)
    info = res["info"]
    ic, jc, ds = info["ic"], info["jc"], info["ds"]
    xc, yc = res["xc"], res["yc"]
    ic0, ic1, jc0, jc1 = info["ic0"], info["ic1"], info["jc0"], info["jc1"]

    # 重新构造系数
    Jc, Mxc, Myc, vert = [], [], [], []
    for j in range(jc0, jc1 + 1):
        Jc.append(1.0); Mxc.append(0.0); Myc.append(1.0); vert.append(True)
    for j in range(jc0, jc1 + 1):
        Jc.append(-1.0); Mxc.append(0.0); Myc.append(-1.0); vert.append(True)
    for i in range(ic0 + 1, ic1):
        Jc.append(-1.0); Mxc.append(-1.0); Myc.append(0.0); vert.append(False)
    for i in range(ic0 + 1, ic1):
        Jc.append(1.0); Mxc.append(1.0); Myc.append(0.0); vert.append(False)
    Jc = np.array(Jc); Mxc = np.array(Mxc); Myc = np.array(Myc)
    vert = np.array(vert)

    # FDTD 总场相位量
    J_ph = res["J_ph"][:, 0] / np.where(Jc != 0, Jc, 1)
    E_ph = np.where(vert,
                    res["My_ph"][:, 0] / np.where(Myc != 0, Myc, 1),
                    res["Mx_ph"][:, 0] / np.where(Mxc != 0, Mxc, 1))
    einc = res["E_inc_ph"][0]

    # 坡印廷积分：σ_ext = -η0·Re{Σ E_z·conj(J_z)}·dl / |E_inc|²
    p = -ETA0 * np.real(np.sum(E_ph * np.conj(J_ph)) * ds) / np.abs(einc) ** 2
    print("Poynting 积分 σ_ext = %.4f m" % p)

    # FDTD RCS 积分
    phi = res["phi_deg"]
    sig = res["sigma_fdtd"][f]
    # 梯形积分 ∫σ dφ
    s_int = np.trapz(sig, np.deg2rad(phi))
    print("FDTD RCS 积分  = %.4f m" % s_int)

    # Mie 积分截面
    k0a = 2 * np.pi * f / C0 * radius
    mie = mie_pec_cylinder_rcs(k0a, phi, radius=radius)
    m_int = np.trapz(mie, np.deg2rad(phi))
    print("Mie RCS 积分    = %.4f m  (4a = %.2f m)" % (m_int, 4 * radius))


if __name__ == "__main__":
    main()
