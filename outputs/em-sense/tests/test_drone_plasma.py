# -*- coding: utf-8 -*-
"""FDTD 共形等离子体壳包覆任意几何目标（复核 I1）测试。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.fdtd2d import dilate_mask, simulate_cylinder_rcs
from src.target_geometry import DroneModel

F = 6e9
CPL = 30


def _mono_db(res):
    phi = res["phi_deg"]
    i = int(np.argmin(np.abs(phi - 180.0)))
    return 10.0 * np.log10(res["sigma_fdtd"][F][i])


def _run(model, fp=None):
    kw = dict(radius=model.max_radius, f_peak=F, freqs=(F,),
              cells_per_lambda=CPL, nsteps=700,
              target_geometry=model, target_yaw=0.0)
    if fp is None:
        kw["pec"] = True
    else:
        kw["pec"] = False
        kw["plasma_omega_p"] = 2.0 * np.pi * fp * 1e9
        kw["plasma_nu"] = 2.0 * np.pi * 2e9
        kw["plasma_shell_cells"] = 4
    return _mono_db(simulate_cylinder_rcs(**kw))


def test_dilate_mask():
    core = np.zeros((20, 20), dtype=bool)
    core[8:12, 8:12] = True
    shell = dilate_mask(core, 2) & ~core
    assert shell.any()
    assert not (shell & core).any()
    assert (dilate_mask(core, 2) >= core).all()   # 膨胀包含原核


def test_plasma_shell_fp0_equals_bare():
    """fp=0 的等离子体壳应退化为真空，RCS 与裸机一致。"""
    model = DroneModel(body_half=0.03, arm_len=0.05, rotor_r=0.03)
    bare = _run(model)
    shell0 = _run(model, fp=0.0)
    assert abs(bare - shell0) < 0.5, (bare, shell0)


if __name__ == "__main__":
    test_dilate_mask()
    test_plasma_shell_fp0_equals_bare()
    print("drone plasma tests passed")
