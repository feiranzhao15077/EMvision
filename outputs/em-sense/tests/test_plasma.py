# -*- coding: utf-8 -*-
"""Drude 等离子体平板 T/R 验证（FDTD vs 解析 Airy 公式）。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.fdtd_plasma import simulate_plasma_slab


def test_plasma_slab():
    omega_p = 2 * np.pi * 5e9
    nu = 2 * np.pi * 1e9
    freqs = np.linspace(2e9, 11e9, 19)
    r = simulate_plasma_slab(
        omega_p=omega_p, nu=nu, thickness=0.02,
        freqs=freqs, nsteps=1800,
    )
    err_t = np.abs(10 * np.log10(r["T_fdtd"] / r["T_an"]))
    err_r = np.abs(10 * np.log10(r["R_fdtd"] / r["R_an"]))
    # 透射/反射系数中位误差 < 1.5 dB
    assert np.median(err_t) < 1.5, np.median(err_t)
    assert np.median(err_r) < 1.5, np.median(err_r)
    # 能量守恒检查（有耗介质 T+R <= 1）
    assert np.all(r["T_fdtd"] + r["R_fdtd"] < 1.05)


if __name__ == "__main__":
    test_plasma_slab()
    print("plasma tests passed")
