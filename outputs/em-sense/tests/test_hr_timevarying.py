# -*- coding: utf-8 -*-
"""时变鞘套 × HRRP（方向 D）测试：假目标恶化 + 识别退化。"""

import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from src.hr_profile import profile_metrics, range_profile
from demo_hr_timevarying import (
    FC, BW, NU, THICK, FP0, N_FREQ, TARGET, _fp_sweep,
    _gen_hrrp_fmod_set,
)


def test_timevarying_ghost_degradation():
    """时变鞘套（f_mod=5 kHz）应使 PSLR 显著恶化（假目标出现）。"""
    r, p0 = range_profile(TARGET, FC, BW, n_freq=N_FREQ,
                          fp=FP0, nu=NU, thickness=THICK)
    r, p1 = range_profile(TARGET, FC, BW, n_freq=N_FREQ,
                          fp=FP0, nu=NU, thickness=THICK,
                          fp_per_freq=_fp_sweep(5000.0))
    pslr0 = profile_metrics(r, p0)["pslr_db"]
    pslr1 = profile_metrics(r, p1)["pslr_db"]
    assert pslr1 > pslr0 + 20.0, (pslr0, pslr1)


def test_fp_per_freq_constant_equals_static():
    """fp_per_freq 取常数时应退化为静态鞘套。"""
    r, p_static = range_profile(TARGET, FC, BW, n_freq=N_FREQ,
                                fp=FP0, nu=NU, thickness=THICK)
    r, p_dyn = range_profile(TARGET, FC, BW, n_freq=N_FREQ,
                             fp=FP0, nu=NU, thickness=THICK,
                             fp_per_freq=np.full(N_FREQ, FP0))
    assert np.max(np.abs(p_static - p_dyn)) < 1e-12


def test_hrrp_fmod_dataset_pairing_and_reproducibility():
    """Keep latent labels paired across conditions; do not hardcode accuracy."""
    a = _gen_hrrp_fmod_set(10, 0.0, seed=0)
    repeat = _gen_hrrp_fmod_set(10, 0.0, seed=0)
    fast = _gen_hrrp_fmod_set(10, 5000.0, seed=0)
    assert all(np.array_equal(x, y) for x, y in zip(a, repeat))
    assert np.array_equal(a[1], fast[1])
    assert np.array_equal(np.bincount(a[1]), [10, 10, 10])
    assert not np.array_equal(a[2], fast[2])  # first return is a compatibility placeholder; counts are observed
    assert np.all(np.isfinite(fast[0]))
    assert np.all(fast[2] >= 0)

if __name__ == "__main__":
    test_timevarying_ghost_degradation()
    test_fp_per_freq_constant_equals_static()
    test_hrrp_fmod_dataset_pairing_and_reproducibility()
    print("hr timevarying tests passed")
