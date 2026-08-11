# -*- coding: utf-8 -*-
"""时变鞘套 × 微多普勒（方向 C）测试。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.sheath_microdoppler import (
    apply_sheath, apply_time_varying_sheath, coherence_time,
    time_varying_transmission,
)

FC = 10e9
FP0 = 9.5e9
NU = 2.4e9
THICK = 0.020
FS = 200_000
TS = np.arange(0.0, 0.05, 1.0 / FS)


def test_static_limit():
    """调制深度 m=0 时，时变模型退化为静态鞘套。"""
    s = np.ones(len(TS), dtype=complex)
    s_dyn = apply_time_varying_sheath(s, TS, FC, FP0, NU, THICK,
                                      mod_depth=0.0, f_mod=50.0)
    s_static = apply_sheath(s, FC, FP0, NU, THICK)
    assert np.max(np.abs(s_dyn - s_static)) < 1e-12


def test_transmission_bounded_and_varying():
    """时变因子 |T(t)²|≤1，且随 fp 波动确实变化。"""
    T2 = time_varying_transmission(TS, FC, FP0, NU, THICK,
                                   mod_depth=0.5, f_mod=1000.0)
    assert np.all(np.abs(T2) <= 1.0 + 1e-9)
    assert np.std(np.abs(T2)) > 1e-3    # 幅度确实随时间变化
    assert np.max(np.abs(T2)) - np.min(np.abs(T2)) > 0.05


def test_coherence_time():
    """相干时间 = 1/f_mod（李小平 2025 结论）。"""
    assert abs(coherence_time(1000.0) - 1e-3) < 1e-12
    assert abs(coherence_time(20.0) - 0.05) < 1e-12


if __name__ == "__main__":
    test_static_limit()
    test_transmission_bounded_and_varying()
    test_coherence_time()
    print("time varying sheath tests passed")
