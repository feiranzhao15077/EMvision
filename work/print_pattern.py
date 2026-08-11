# -*- coding: utf-8 -*-
"""打印 FDTD vs Mie RCS 方向图。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_rcs


def main():
    res = simulate_cylinder_rcs(
        radius=0.10, f_peak=3e9, freqs=(2e9, 3e9, 4e9),
        cells_per_lambda=20, nsteps=520,
    )
    phi = res["phi_deg"]
    for f in (2e9, 3e9, 4e9):
        k0a = 2 * np.pi * f / C0 * 0.10
        mie = 10 * np.log10(mie_pec_cylinder_rcs(k0a, phi, radius=0.10))
        fdtd = 10 * np.log10(res["sigma_fdtd"][f])
        print("--- f=%.0f GHz (k0a=%.2f) ---" % (f / 1e9, k0a))
        for ang in range(0, 361, 30):
            idx = int(np.argmin(np.abs(phi - ang)))
            print("  %3ddeg: FDTD %7.2f  Mie %7.2f  diff %+6.2f"
                  % (ang, float(fdtd[idx]), float(mie[idx]),
                     float(fdtd[idx] - mie[idx])))


if __name__ == "__main__":
    main()
