# -*- coding: utf-8 -*-
"""介质圆柱误差随仿真时长的变化（检验内部谐振余振）。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_dielectric_cylinder_rcs


def main():
    phi = np.linspace(0, 360, 721)
    for ns in (520, 900, 1500, 2500):
        res = simulate_cylinder_rcs(
            radius=0.10, freqs=(3e9,), nsteps=ns, pec=False, eps_r=4.0
        )
        k0a = 2 * np.pi * 3e9 / C0 * 0.10
        err = np.abs(10 * np.log10(
            res["sigma_fdtd"][3e9]
            / mie_dielectric_cylinder_rcs(k0a, 4.0, phi, radius=0.10)))
        print("nsteps=%d: mean %.2f median %.2f dB, residual %.2e"
              % (ns, np.mean(err), np.median(err),
                 res["info"]["contour_residual"]))


if __name__ == "__main__":
    main()
