# -*- coding: utf-8 -*-
"""分层鞘套模型（复核 I3）测试：TMM 与解析解一致性 + 近似误差方向。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.constants import C0
from src.sheath_microdoppler import (
    layered_transmission, round_trip_atten_db, slab_transmission,
)

FC = 10e9
NU = 2.4e9
TOTAL = 0.020


def _atten(t):
    return -10.0 * np.log10(abs(t) ** 4 + 1e-30)


def test_single_layer_matches_airly():
    """单层 TMM 必须与 Airy 平板解析解完全一致。"""
    t_ref = slab_transmission(FC, 9.5e9, NU, TOTAL)
    t_tmm = layered_transmission(FC, np.array([9.5e9]), NU, TOTAL)
    assert abs(t_ref - t_tmm) < 1e-9


def test_uniform_stack_matches_single_layer():
    """20 层均匀（每层 1mm）应等价于 20mm 单层。"""
    n = 20
    d = TOTAL / n
    t_ref = slab_transmission(FC, 9.5e9, NU, TOTAL)
    t_tmm = layered_transmission(FC, np.full(n, 9.5e9), NU, d)
    assert abs(t_ref - t_tmm) < 1e-8


def test_peak_approximation_overestimates_attenuation():
    """均匀峰值近似应高估分层剖面的衰减（真实剖面低得多）。"""
    i = np.arange(20) + 0.5
    prof = 9.5e9 * np.exp(-3.5 * (i / 20.0) ** 2)
    att_lay = _atten(layered_transmission(FC, prof, NU, TOTAL / 20))
    att_peak = round_trip_atten_db(FC, 9.5e9, NU, TOTAL)
    assert att_peak > att_lay + 10.0, (att_peak, att_lay)


def test_vacuum_stack_phase():
    """真空分层应退化为传播相位 e^{+jk0·total}。"""
    n = 10
    d = TOTAL / n
    t = layered_transmission(FC, np.zeros(n), NU, d)
    k0 = 2.0 * np.pi * FC / C0
    assert abs(abs(t) - 1.0) < 1e-9
    assert abs((np.angle(t) % (2 * np.pi))
               - (k0 * TOTAL) % (2 * np.pi)) < 1e-9


if __name__ == "__main__":
    test_single_layer_matches_airly()
    test_uniform_stack_matches_single_layer()
    test_peak_approximation_overestimates_attenuation()
    test_vacuum_stack_phase()
    print("layered plasma tests passed")
