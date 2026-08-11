# -*- coding: utf-8 -*-
"""介质圆柱 RCS 方向图对比（FDTD vs Mie）。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_dielectric_cylinder_rcs


def main():
    res = simulate_cylinder_rcs(
        radius=0.10, freqs=(2e9, 3e9, 4e9), nsteps=520,
        pec=False, eps_r=4.0,
    )
    phi = res["phi_deg"]
    for f in (2e9, 3e9, 4e9):
        k0a = 2 * np.pi * f / C0 * 0.10
        mie = 10 * np.log10(mie_dielectric_cylinder_rcs(k0a, 4.0, phi, radius=0.10))
        fdtd = 10 * np.log10(res["sigma_fdtd"][f])
        print("--- f=%.1f GHz ---" % (f / 1e9))
        for ang in range(0, 361, 30):
            idx = int(np.argmin(np.abs(phi - ang)))
            print("  %3d: FDTD %7.2f  Mie %7.2f  diff %+6.2f"
                  % (ang, float(fdtd[idx]), float(mie[idx]),
                     float(fdtd[idx] - mie[idx])))


if __name__ == "__main__":
    main()
