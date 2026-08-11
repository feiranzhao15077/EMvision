# -*- coding: utf-8 -*-
"""网格分辨率与误差检查。"""

import sys
import time

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_rcs


def main():
    phi = np.linspace(0, 360, 721)
    for cpl in (20, 30, 40):
        t0 = time.time()
        res = simulate_cylinder_rcs(
            radius=0.10, f_peak=3e9, freqs=(2e9, 3e9, 4e9),
            cells_per_lambda=cpl, nsteps=520, snapshot_step=185,
        )
        s0 = res["sigma_fdtd"][3e9]
        e0 = float(np.max(10 * np.log10(np.maximum(s0, 1e-30))))
        print("cpl=%d: empty max %.1f dB, runtime %.1fs, grid %d"
              % (cpl, e0, time.time() - t0, res["info"]["nx"]))
        for f in (2e9, 3e9, 4e9):
            k0a = 2 * np.pi * f / C0 * 0.10
            err = np.abs(10 * np.log10(
                res["sigma_fdtd"][f] / mie_pec_cylinder_rcs(k0a, phi, radius=0.10)))
            print("  f=%.1f: mean %.2f median %.2f max %.2f dB"
                  % (f / 1e9, np.mean(err), np.median(err), np.max(err)))


if __name__ == "__main__":
    main()
