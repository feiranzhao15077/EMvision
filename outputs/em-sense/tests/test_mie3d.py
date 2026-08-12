# -*- coding: utf-8 -*-
"""3D PEC 球 Mie 精确解测试（阶段 5 解析锚点）。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.mie3d import backscatter_sigma, cross_sections


def test_optical_theorem():
    """PEC 无吸收：C_ext == C_sca（相对差 <1e-9）。"""
    for ka in (1.0, 3.0, 10.0, 30.0):
        cs, ce = cross_sections(ka)
        assert abs(cs - ce) / cs < 1e-9, (ka, cs, ce)


def test_backscatter_around_pia2():
    """ka=5~40 背向 RCS 应围绕 πa² 振荡（0.5~1.5 πa²）。"""
    for ka in (5.0, 10.0, 20.0, 40.0):
        s = backscatter_sigma(ka) / np.pi
        assert 0.5 < s < 1.5, (ka, s)


if __name__ == "__main__":
    test_optical_theorem()
    test_backscatter_around_pia2()
    print("mie3d tests passed")
