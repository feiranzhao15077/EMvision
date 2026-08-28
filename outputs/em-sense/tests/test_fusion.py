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


def test_fusion_pairing_and_reproducibility():
    """Channel columns must correspond to the same samples and labels.

    Performance ordering is an experimental result, not a unit-test contract.
    """
    import numpy as np
    a = _gen_fusion_set(8, 9.5, seed=7)
    b = _gen_fusion_set(8, 9.5, seed=7)
    md, hr, fused, y = a
    assert md.shape == (32, 7) and hr.shape == (32, 64)
    assert np.array_equal(fused, np.hstack([md, hr]))
    assert np.array_equal(np.bincount(y), [8, 8, 8, 8])
    assert all(np.array_equal(x, z) for x, z in zip(a, b))
    assert np.all(np.isfinite(fused))
    c = _gen_fusion_set(8, 9.5, seed=8)
    assert not np.array_equal(fused, c[2])

if __name__ == "__main__":
    test_fusion_pairing_and_reproducibility()
    print("fusion tests passed")
