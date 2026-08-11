# -*- coding: utf-8 -*-
"""介质圆柱误差随网格分辨率的变化。"""

import sys
import time

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_dielectric_cylinder_rcs


def main():
    phi = np.linspace(0, 360, 721)
    for cpl in (20, 30, 40):
        t0 = time.time()
        nsteps = int(520 * cpl / 20)  # 保持物理时间一致（约 6 ns）
        res = simulate_cylinder_rcs(
            radius=0.10, freqs=(2e9, 3e9, 4e9), nsteps=nsteps,
            cells_per_lambda=cpl, pec=False, eps_r=4.0,
        )
        print("cpl=%d, nsteps=%d (%.1fs):" % (cpl, nsteps, time.time() - t0))
        for f in (2e9, 3e9, 4e9):
            k0a = 2 * np.pi * f / C0 * 0.10
            err = np.abs(10 * np.log10(
                res["sigma_fdtd"][f]
                / mie_dielectric_cylinder_rcs(k0a, 4.0, phi, radius=0.10)))
            print("  f=%.1f: mean %.2f median %.2f max %.2f dB"
                  % (f / 1e9, np.mean(err), np.median(err), np.max(err)))
        print("  轮廓残余场 %.2e" % res["info"]["contour_residual"])


if __name__ == "__main__":
    main()
