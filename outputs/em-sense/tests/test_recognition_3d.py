# -*- coding: utf-8 -*-
"""识别率曲面（fp×ν×SNR）冒烟测试：低 fp 高识别、高 fp 失效。"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from demo_recognition_3d import _acc_at


def test_surface_extremes():
    """fp=2 GHz（近透明）应远高于 fp=14 GHz（强衰减失效）。"""
    a_low = _acc_at(2.0, 2.0, 10.0)
    a_high = _acc_at(14.0, 2.0, 10.0)
    assert a_low > 0.85, a_low
    assert a_high < 0.75, a_high
    assert a_low - a_high > 0.2, (a_low, a_high)


if __name__ == "__main__":
    test_surface_extremes()
    print("recognition 3d tests passed")
