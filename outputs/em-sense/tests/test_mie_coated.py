# -*- coding: utf-8 -*-
"""涂层球 Mie 解析解（PEC 核 + 均匀壳）自校验。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.mie3d import backscatter_sigma
from src.mie_coated import (coated_backscatter_sigma,
                            coated_cross_sections,
                            plasma_shell_sigma)
from src.fdtd_plasma import plasma_eps_r
from src.constants import C0


def test_vacuum_shell_equals_bare_pec():
    """m=1（真空壳）必须退化为裸 PEC 球（半径 a）。"""
    for f, a, b in [(6e9, 0.05, 0.07), (10e9, 0.05, 0.07),
                    (6e9, 0.10, 0.20), (12e9, 0.03, 0.05)]:
        k0 = 2.0 * np.pi * f / C0
        s_c = coated_backscatter_sigma(k0, a, b, 1.0 + 0j)
        s_p = backscatter_sigma(k0 * a, radius=a)
        assert abs(s_c - s_p) / s_p < 1e-7, (f, a, b, s_c, s_p)


def test_thin_shell_equals_bare_pec():
    """b→a（零厚壳）必须退化为裸 PEC 球（半径 a）。"""
    for f, a in [(6e9, 0.05), (10e9, 0.05)]:
        k0 = 2.0 * np.pi * f / C0
        b = a * (1.0 + 1e-9)
        s_c = coated_backscatter_sigma(k0, a, b, np.sqrt(0.5 + 0.2j))
        s_p = backscatter_sigma(k0 * a, radius=a)
        assert abs(s_c - s_p) / s_p < 1e-6, (f, a, s_c, s_p)


def test_energy_conservation_lossy_shell():
    """有耗壳满足 C_ext ≥ C_sca（能量守恒）。"""
    k0 = 2.0 * np.pi * 6e9 / C0
    om = 2.0 * np.pi * 6e9
    for fp in (4.0, 6.0, 9.5, 12.0):
        er = plasma_eps_r(om, 2.0 * np.pi * fp * 1e9,
                          2.0 * np.pi * 2.4e9)
        m = np.sqrt(er)
        cs, ce = coated_cross_sections(k0, 0.05, 0.07, m)
        assert ce >= cs - 1e-9 * max(cs, 1.0), (fp, cs, ce)


def test_plasma_shell_sigma_finite():
    """Drude 壳背向 RCS 数值有限且为正。"""
    for fp in (0.0, 4.0, 6.0, 9.5, 12.0):
        s = plasma_shell_sigma(6e9, 0.05, 0.07, fp, 2.4)
        assert np.isfinite(s) and s > 0, (fp, s)
