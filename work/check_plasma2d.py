# -*- coding: utf-8 -*-
"""2D 等离子体圆柱 RCS 方向图对比。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_plasma_cylinder_rcs


def main():
    omega_p = 2 * np.pi * 5e9
    nu = 2 * np.pi * 2e9
    res = simulate_cylinder_rcs(
        radius=0.10, f_peak=6e9, freqs=(6e9,), cells_per_lambda=30,
        nsteps=780, pec=False, plasma_omega_p=omega_p, plasma_nu=nu,
    )
    phi = res["phi_deg"]
    f = 6e9
    k0a = 2 * np.pi * f / C0 * 0.10
    mie = 10 * np.log10(mie_plasma_cylinder_rcs(
        k0a, 2 * np.pi * f, omega_p, nu, phi, radius=0.10))
    fdtd = 10 * np.log10(res["sigma_fdtd"][f])
    print("f=6 GHz 方向图 (FDTD vs Mie 等离子体):")
    for ang in range(0, 361, 30):
        idx = int(np.argmin(np.abs(phi - ang)))
        print("  %3d: FDTD %7.2f  Mie %7.2f  diff %+6.2f"
              % (ang, float(fdtd[idx]), float(mie[idx]),
                 float(fdtd[idx] - mie[idx])))


if __name__ == "__main__":
    main()
