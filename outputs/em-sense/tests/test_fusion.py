# -*- coding: utf-8 -*-
"""多特征融合实验（复核 I2）测试：互补性 + 鞘套下的通道不对称。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from demo_fusion import _eval, _gen_fusion_set


def _acc(fp_ghz, n=60, seed=0):
    X_md, X_hrrp, X_fus, y = _gen_fusion_set(n, fp_ghz, seed=seed)
    return (_eval(X_md, y), _eval(X_hrrp, y), _eval(X_fus, y))


def test_fusion_complementarity_and_asymmetry():
    md0, hr0, fus0 = _acc(0.0)
    md1, hr1, fus1 = _acc(9.5)
    # 无鞘套：融合应优于任一单通道（互补信息）
    assert fus0 > md0 + 0.05, (md0, hr0, fus0)
    assert fus0 > hr0 + 0.05, (md0, hr0, fus0)
    # 鞘套下：HRRP（相位相干）明显退化，微多普勒（包络）稳健
    assert hr0 - hr1 > 0.10, (hr0, hr1)
    assert md1 > hr1 + 0.10, (md1, hr1)


if __name__ == "__main__":
    test_fusion_complementarity_and_asymmetry()
    print("fusion tests passed")
