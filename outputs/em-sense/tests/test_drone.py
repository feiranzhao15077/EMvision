# -*- coding: utf-8 -*-
"""无人机目标仿真冒烟测试：可运行性 + RCS 对称性自洽。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.fdtd2d import simulate_cylinder_rcs
from src.target_geometry import DroneModel


def test_drone_rcs():
    model = DroneModel()
    res = simulate_cylinder_rcs(
        radius=model.max_radius, f_peak=6e9, freqs=(6e9,),
        cells_per_lambda=20, nsteps=700, contour_margin=10,
        target_geometry=model, target_yaw=0.0,
    )
    phi = res["phi_deg"]
    s = res["sigma_fdtd"][6e9]
    # 模型关于 x 轴对称 → σ(φ) ≈ σ(-φ)
    err = np.abs(10 * np.log10(s / s[::-1]))
    assert np.mean(err[err < 15]) < 2.0
    # 背向 RCS 应为有限正值
    idx = int(np.argmin(np.abs(phi - 180.0)))
    assert s[idx] > 0


def test_drone_yaw_symmetry():
    """偏航 0° 与 90° 的单站 RCS 应一致（4 重对称）。"""
    model = DroneModel()
    vals = []
    for yaw in (0.0, 90.0):
        res = simulate_cylinder_rcs(
            radius=model.max_radius, f_peak=6e9, freqs=(6e9,),
            cells_per_lambda=20, nsteps=700, contour_margin=10,
            target_geometry=model, target_yaw=yaw,
        )
        phi = res["phi_deg"]
        s = res["sigma_fdtd"][6e9]
        idx = int(np.argmin(np.abs(phi - 180.0)))
        vals.append(10 * np.log10(s[idx]))
    assert abs(vals[0] - vals[1]) < 1.0, vals


if __name__ == "__main__":
    test_drone_rcs()
    test_drone_yaw_symmetry()
    print("drone tests passed")
