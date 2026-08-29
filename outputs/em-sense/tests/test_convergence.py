# -*- coding: utf-8 -*-
"""网格分辨率研究（复核 I5）冒烟测试。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from demo_convergence import _run_pec, _run_plasma
from src.fdtd_convergence import discretization, angular_error_metrics


def test_pec_error_bounded():
    """PEC 圆柱阶梯近似误差应 <1.5 dB（20 cells/λ，3 频点平均）。"""
    err = _run_pec(20)
    assert err < 1.5, err


def test_plasma_error_bounded():
    """等离子体圆柱误差应 <1.5 dB（30 cells/λ，3 频点平均）。"""
    err = _run_plasma(30)
    assert err < 1.5, err


def test_stage3_discretization_formula():
    d = discretization(0.1, 4e9, 20, 3.0, 0.5)
    assert d["r_cells"] == round(0.1 / d["ds_m"])
    assert d["tf_margin_cells"] == 46
    assert d["contour_margin_cells"] == 10
    assert d["source_offset_cells"] == 40
    assert d["nx"] == d["ny"]
    assert d["nsteps"] > 3.0 * d["nx"] / 0.99


def test_stage3_angular_metrics_backscatter_index():
    import numpy as np
    phi = np.array([0.0, 90.0, 180.0, 270.0, 360.0])
    ref = np.ones(5)
    fdtd = np.array([1.0, 10.0, 0.1, 1.0, 1.0])
    m = angular_error_metrics(fdtd, ref, phi)
    assert abs(m["median_absolute_error_db"]) < 1e-12
    assert abs(m["backscatter_absolute_error_db"] - 10.0) < 1e-12
    assert abs(m["fdtd_backscatter_dbm"] + 10.0) < 1e-12


if __name__ == "__main__":
    test_pec_error_bounded()
    test_plasma_error_bounded()
    test_stage3_discretization_formula()
    test_stage3_angular_metrics_backscatter_index()
    print("convergence tests passed")
