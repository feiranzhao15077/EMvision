# -*- coding: utf-8 -*-
"""3D RCS 序列识别管道冒烟测试（阶段 5.4）。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))

from demo_drone3d_recognition import (
    N_RUNS, NOISE_FLOOR_DBSM, _fluctuation, gen_dataset,
)
from src.recognition import MLP, accuracy
from src.recognition_data import standardize, train_test_split


def test_pipeline_recognizes_clean_sequences():
    """合成三分类序列：fp=0 时识别率应很高；衰减增大后下降。"""
    rng = np.random.default_rng(0)
    clean = np.array([
        rng.normal(-20, 3, 36) + 0.0,
        rng.normal(-10, 3, 36) + 0.0,
        rng.normal(-15, 0.2, 36) + 0.0,
    ])
    X0, y0, shift0 = gen_dataset(clean, 0.0, 80, seed=0)
    X1, y1, shift1 = gen_dataset(clean, 12.0, 80, seed=0)
    assert abs(shift0) < 1e-6
    assert shift1 < shift0
    assert NOISE_FLOOR_DBSM < 0.0
    accs = []
    for X, y in ((X0, y0), (X1, y1)):
        Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=1)
        Xtr, Xte, _ = standardize(Xtr, Xte)
        m = MLP(3, hidden=16, lr=0.08, epochs=120, batch=32,
                seed=0).fit(Xtr, ytr)
        accs.append(accuracy(yte, m.predict(Xte)))
    assert accs[0] > 0.85, accs[0]
    assert accs[1] < accs[0], accs


def test_mc_seed_reproducible():
    """同一种子生成完全一致的数据（MC 可复现契约）。"""
    clean = np.array([np.full(36, -20.0), np.full(36, -10.0),
                      np.full(36, -15.0)])
    X1, y1, _ = gen_dataset(clean, 8.0, 30, seed=3)
    X2, y2, _ = gen_dataset(clean, 8.0, 30, seed=3)
    assert np.array_equal(X1, X2) and np.array_equal(y1, y2)


def test_mc_run_count():
    """MC 重复次数应 ≥3（当前 6）。"""
    assert N_RUNS >= 3


def test_fluctuation_models():
    """起伏因子均值 ≈1、恒正；chi2/对数正态与 fixed 不同。"""
    rng = np.random.default_rng(0)
    for kind in ("chi2", "lognormal"):
        f = _fluctuation(rng, kind, 20000)
        assert f.min() > 0.0
        assert abs(f.mean() - 1.0) < 0.05, (kind, f.mean())
    assert np.allclose(_fluctuation(rng, "fixed", 10), 1.0)


def test_gen_dataset_fluct_shapes():
    """三种噪声模型的输出形状一致；fixed 与默认路径一致。"""
    clean = np.array([np.full(36, -20.0), np.full(36, -10.0),
                      np.full(36, -15.0)])
    X0, y0, _ = gen_dataset(clean, 8.0, 30, seed=1)
    Xf, yf, _ = gen_dataset(clean, 8.0, 30, seed=1, fluct="fixed")
    assert np.array_equal(X0, Xf)
    for kind in ("chi2", "lognormal"):
        X, y, _ = gen_dataset(clean, 8.0, 30, seed=1, fluct=kind)
        assert X.shape == X0.shape and y.shape == y0.shape
        assert np.all(np.isfinite(X))



def test_cst_rejects_observation_scan_as_monostatic():
    from cst_3d_recognition import validate_monostatic_provenance
    for data in ({"phi_deg":list(range(0,360,10))},
                 {"observation_kind":"monostatic_target_yaw","observations":[{"incident_k":[1,0,0],"receive_direction":[1,0,0]}]}):
        try:
            validate_monostatic_provenance(data)
        except ValueError:
            pass
        else:
            raise AssertionError("unverified observation data accepted as monostatic")

def test_carrier_is_used_for_plasma_factor():
    clean=np.full((3,36),-20.)
    _,_,a=gen_dataset(clean,9.5,2,seed=0,carrier_hz=10e9)
    _,_,b=gen_dataset(clean,9.5,2,seed=0,carrier_hz=12e9)
    assert a != b

if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_") and callable(test):
            test()
    print("drone3d recognition tests passed")
