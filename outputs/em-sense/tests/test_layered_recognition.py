# -*- coding: utf-8 -*-
"""分层修正实验（复盘 I6）测试：分层模型识别率高于峰值近似。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from demo_layered_recognition import _acc, _atten


def test_layered_less_attenuation_than_peak():
    """分层衰减应远小于均匀峰值近似（fp=12 GHz）。"""
    a_pk = _atten(12.0, "peak")
    a_ly = _atten(12.0, "layered")
    assert a_pk > a_ly + 20.0, (a_pk, a_ly)


def test_layered_recognition_above_peak():
    """fp=12 GHz 处分层模型识别率应显著高于峰值近似。"""
    acc_pk = _acc(12.0, "peak", n=120, n_runs=3)[0]
    acc_ly = _acc(12.0, "layered", n=120, n_runs=3)[0]
    assert acc_ly > acc_pk + 0.10, (acc_pk, acc_ly)


if __name__ == "__main__":
    test_layered_less_attenuation_than_peak()
    test_layered_recognition_above_peak()
    print("layered recognition tests passed")
