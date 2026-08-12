# -*- coding: utf-8 -*-
"""网格分辨率研究（复核 I5）冒烟测试。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from demo_convergence import _run_pec, _run_plasma


def test_pec_error_bounded():
    """PEC 圆柱阶梯近似误差应 <1.5 dB（20 cells/λ，3 频点平均）。"""
    err = _run_pec(20)
    assert err < 1.5, err


def test_plasma_error_bounded():
    """等离子体圆柱误差应 <1.5 dB（30 cells/λ，3 频点平均）。"""
    err = _run_plasma(30)
    assert err < 1.5, err


if __name__ == "__main__":
    test_pec_error_bounded()
    test_plasma_error_bounded()
    print("convergence tests passed")
