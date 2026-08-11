# -*- coding: utf-8 -*-
"""贝塞尔函数实现正确性检验（对照标准参考值）。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.bessel import bessel_jn, bessel_yn


def test_j():
    ref = {
        (0, 1.0): 0.7651976865579666,
        (1, 1.0): 0.4400505857449335,
        (2, 1.0): 0.11490348493190048,
        (0, 3.0): -0.2600519549019334,
        (1, 3.0): 0.33905895852593646,
        (2, 3.0): 0.4860912605858911,
        (0, 10.0): -0.2459357644513483,
        (1, 10.0): 0.04347274616886144,
        (2, 10.0): 0.2546303136848154,
    }
    for (n, x), v in ref.items():
        assert abs(bessel_jn(n, x)[n] - v) < 1e-12


def test_y():
    ref = {
        (0, 1.0): 0.0882569642156770,
        (1, 1.0): -0.7812128213002889,
        (2, 1.0): -1.650682606816,
        (0, 2.0): 0.510375672650,
        (1, 2.0): -0.107032431541,
        (2, 2.0): -0.617408104191,
        (0, 5.0): -0.308517625249,
        (1, 5.0): 0.147863143391,
        (2, 5.0): 0.367662882606,
    }
    for (n, x), v in ref.items():
        assert abs(bessel_yn(n, x)[n] - v) < 1e-9


def test_wronskian():
    import numpy as np

    for x in (1.0, 2.0, 3.0, 5.0, 8.0):
        j0, j1 = bessel_jn(1, x)
        y0, y1 = bessel_yn(1, x)
        assert abs((j1 * y0 - j0 * y1) - 2.0 / (np.pi * x)) < 1e-8


if __name__ == "__main__":
    test_j()
    test_y()
    test_wronskian()
    print("bessel tests passed")
