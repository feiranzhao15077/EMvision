# -*- coding: utf-8 -*-
"""2D FDTD RCS 验证：空场自洽性与 PEC 圆柱 vs Mie。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import (mie_pec_cylinder_rcs,
                              mie_dielectric_cylinder_rcs,
                              mie_plasma_cylinder_rcs)
from src.constants import C0


def test_empty_domain():
    """无目标时 NFFF 应给出接近 0 的 RCS（Huygens 自洽性）。"""
    res = simulate_cylinder_rcs(
        pec=False, freqs=(3e9,), nsteps=520, snapshot_step=300
    )
    sigma = res["sigma_fdtd"][3e9]
    sigma_db = 10.0 * np.log10(np.maximum(sigma, 1e-30))
    # 数值色散使 Huygens 抵消不完美；-21 dB 已属良好
    assert np.max(sigma_db) < -15, np.max(sigma_db)


def test_cylinder_rcs():
    radius = 0.10
    freqs = (2e9, 3e9, 4e9)
    res = simulate_cylinder_rcs(radius=radius, freqs=freqs, nsteps=520)
    phi = res["phi_deg"]
    for f in freqs:
        k0a = 2.0 * np.pi * f / C0 * radius
        mie = mie_pec_cylinder_rcs(k0a, phi, radius=radius)
        fdtd = res["sigma_fdtd"][f]
        err_db = np.abs(10.0 * np.log10(fdtd / mie))
        # 中位误差应小于 1.5 dB（网格 20 cell/λ、PEC 阶梯近似）
        assert np.median(err_db) < 1.5, (f, np.median(err_db))


def test_dielectric_cylinder_rcs():
    """无耗介质圆柱（eps_r=4）RCS 与 Mie 对比。

    介质体的 FDTD 阶梯边界精度低于 PEC（已知难点），
    这里以中位误差 < 3.5 dB 作为冒烟测试。
    """
    radius, eps_r = 0.10, 4.0
    freqs = (2e9, 3e9, 4e9)
    res = simulate_cylinder_rcs(
        radius=radius, freqs=freqs, nsteps=520, pec=False, eps_r=eps_r
    )
    phi = res["phi_deg"]
    for f in freqs:
        k0a = 2.0 * np.pi * f / C0 * radius
        mie = mie_dielectric_cylinder_rcs(k0a, eps_r, phi, radius=radius)
        fdtd = res["sigma_fdtd"][f]
        err_db = np.abs(10.0 * np.log10(fdtd / mie))
        assert np.median(err_db) < 3.5, (f, np.median(err_db))


def test_plasma_cylinder_rcs():
    """Drude 等离子体圆柱 RCS 与复参数 Mie 对比（2D ADE 验证）。"""
    radius = 0.10
    omega_p = 2 * np.pi * 5e9
    nu = 2 * np.pi * 2e9
    freqs = (4e9, 6e9, 8e9)
    res = simulate_cylinder_rcs(
        radius=radius, f_peak=6e9, freqs=freqs, cells_per_lambda=30,
        nsteps=780, pec=False,
        plasma_omega_p=omega_p, plasma_nu=nu,
    )
    phi = res["phi_deg"]
    for f in freqs:
        k0a = 2.0 * np.pi * f / C0 * radius
        mie = mie_plasma_cylinder_rcs(k0a, 2 * np.pi * f, omega_p, nu,
                                      phi, radius=radius)
        fdtd = res["sigma_fdtd"][f]
        err_db = np.abs(10.0 * np.log10(fdtd / mie))
        assert np.median(err_db) < 2.0, (f, np.median(err_db))


if __name__ == "__main__":
    test_empty_domain()
    test_cylinder_rcs()
    test_dielectric_cylinder_rcs()
    test_plasma_cylinder_rcs()
    print("rcs tests passed")
