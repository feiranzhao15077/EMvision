# -*- coding: utf-8 -*-
"""1D FDTD 演示结果检验。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.fdtd1d import run_pml_absorption, run_dielectric_reflection


def test_pml():
    r = run_pml_absorption(nsteps=1600)
    # CPML 应把脉冲衰减到 -40 dB 以下
    assert r["attenuation_db"] < -40, r["attenuation_db"]


def test_dielectric():
    r = run_dielectric_reflection()
    assert abs(r["r_meas"] - abs(r["r_theory"])) < 0.02


if __name__ == "__main__":
    test_pml()
    test_dielectric()
    print("fdtd1d tests passed")
