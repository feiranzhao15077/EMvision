# -*- coding: utf-8 -*-
"""距离像（HRRP）模块测试：窗函数旁瓣、鞘套衰减、峰值计数、特征。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.hr_profile import (
    count_peaks, hrrp_feature, profile_metrics, range_profile,
)
from src.sheath_microdoppler import round_trip_atten_db

FC = 10e9
BW = 2e9
NU = 2.4e9
THICK = 0.020


def test_single_scatterer_pslr():
    """单散射中心 + Hann 窗：干净距离像旁瓣应很低（无假目标）。"""
    r, p = range_profile([(10.0, 1.0)], FC, BW, fp=None)
    m = profile_metrics(r, p)
    assert m["pslr_db"] < -30.0, m["pslr_db"]


def test_sheath_peak_attenuation_matches_round_trip():
    """穿鞘后主峰衰减 ≈ 解析往返衰减（±2 dB）。"""
    r, p0 = range_profile([(10.0, 1.0)], FC, BW, fp=None)
    r, p1 = range_profile([(10.0, 1.0)], FC, BW, fp=9.5e9, nu=NU,
                          thickness=THICK)
    loss = profile_metrics(r, p0)["peak_db"] - profile_metrics(r, p1)["peak_db"]
    theory = round_trip_atten_db(FC, 9.5e9, NU, THICK)
    assert abs(loss - theory) < 2.0, (loss, theory)


def test_count_peaks_clean():
    """无噪声 3 散射中心：峰值计数应为 3。"""
    sc = [(9.8, 0.9), (10.4, 0.7), (11.1, 0.5)]
    r, p = range_profile(sc, FC, BW, fp=None)
    assert count_peaks(p, FC, BW, 9.2, 12.2) == 3


def test_hrrp_feature_shape():
    """特征维度 64 且归一化。"""
    r, p = range_profile([(10.0, 1.0), (10.6, 0.7)], FC, BW, fp=None)
    x = hrrp_feature(p, FC, BW, 9.2, 12.2, n_bins=64)
    assert x.shape == (64,)
    assert abs(x.max() - 1.0) < 1e-9


if __name__ == "__main__":
    test_single_scatterer_pslr()
    test_sheath_peak_attenuation_matches_round_trip()
    test_count_peaks_clean()
    test_hrrp_feature_shape()
    print("hr profile tests passed")
