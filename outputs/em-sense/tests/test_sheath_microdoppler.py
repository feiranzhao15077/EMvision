# -*- coding: utf-8 -*-
"""鞘套 × 旋翼微多普勒复合回波（方向 A）测试。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.micro_doppler import estimate_flash_freq, rotor_echo
from src.sheath_microdoppler import (
    apply_sheath, round_trip_atten_db, sheath_rotor_echo, slab_transmission,
)
from src.constants import C0

FC = 10e9
NU = 2.4e9
THICK = 0.020
FS = 200_000
TS = np.arange(0.0, 0.05, 1.0 / FS)


def test_vacuum_identity():
    """fp=0 时鞘套透明：T=e^{+jk0d}（幅度 1，单程传播延迟）。"""
    t = slab_transmission(FC, 0.0, NU, THICK)
    k0 = 2.0 * np.pi * FC / C0
    assert np.allclose(t, np.exp(1j * k0 * THICK), atol=1e-9)
    s = rotor_echo(TS, 100.0, 0.060, 2, 100.0, np.pi / 2, 0.0, 0.0, FC)
    s_sh = apply_sheath(s, FC, 0.0, NU, THICK)
    assert np.max(np.abs(s_sh - np.exp(2j * k0 * THICK) * s)) < 1e-9


def test_sheath_rotor_echo_honors_phase_argument():
    t = np.arange(32, dtype=float) / 32000.0
    out = sheath_rotor_echo(t, FC, 0.0, NU, THICK, 100.0, 0.1,
                            2, 120.0, 0.2, 0.1, 0.0, phase0_deg=17.0)
    clean = rotor_echo(t, 100.0, 0.1, 2, 120.0, 0.2, 0.1, 0.0, FC,
                       phase0_deg=17.0)
    assert np.allclose(out, apply_sheath(clean, FC, 0.0, NU, THICK))


def test_attenuation_increases_with_fp():
    """fp 增大 → 往返衰减增大；高 fp 时严重衰减。"""
    a_low = round_trip_atten_db(FC, 4e9, NU, THICK)
    a_high = round_trip_atten_db(FC, 14e9, NU, THICK)
    assert a_high > a_low + 20.0, (a_low, a_high)
    assert a_high > 40.0


def test_flash_freq_preserved():
    """标量衰减不改变闪烁频率（包络 FFT 峰位稳健）。"""
    s = rotor_echo(TS, 100.0, 0.060, 2, 100.0, np.pi / 2, 0.0, 0.0, FC)
    s_sh = apply_sheath(s, FC, 12e9, NU, THICK)
    f0 = estimate_flash_freq(s, FS)
    f1 = estimate_flash_freq(s_sh, FS)
    assert f0 == f1 == 200.0, (f0, f1)


def test_transmission_bounded():
    """单程透射幅度不超过 1（无源介质）。"""
    for fp in (4e9, 8e9, 9.5e9, 12e9, 14e9):
        t = slab_transmission(FC, fp, NU, THICK)
        assert abs(t) <= 1.0 + 1e-9, (fp, abs(t))


def test_sideband_vacuum_response_has_only_return_path_frequency_shift():
    from scripts.check_sideband_flatness import calculate
    from src.constants import C0
    config, bands, rows, arrays = calculate()
    for name in bands:
        prefix = name + "__fp_0.0"
        offset = arrays[prefix + "__offset_hz"]
        expected = np.exp(1j * 2*np.pi * offset * config["thickness_m"] / C0)
        assert np.allclose(arrays[prefix + "__relative_response"], expected,
                           rtol=0, atol=5e-14)
    assert all(max(row["uniform_tmm_relative_errors"]) < 1e-9 for row in rows)


if __name__ == "__main__":
    test_vacuum_identity()
    test_attenuation_increases_with_fp()
    test_flash_freq_preserved()
    test_transmission_bounded()
    test_sideband_vacuum_response_has_only_return_path_frequency_shift()
    print("sheath microdoppler tests passed")
