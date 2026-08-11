# -*- coding: utf-8 -*-
"""旋翼微多普勒回波模型验证（刘鲁涛 2025 叶片积分模型）。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.micro_doppler import (
    estimate_flash_freq, fft_comb_spacing, max_inst_freq,
    max_micro_doppler, point_scatterer_echo, quadrotor_echo,
    rotor_echo, spectrogram_db,
)

FC = 35e9
FS = 200_000
T = 0.10
TS = np.arange(0.0, T, 1.0 / FS)


def test_point_scatterer_max_doppler():
    """点散射子（叶尖）最大瞬时频率 == 4π·f·L·sinβ/λ（严格验证）。"""
    fr, L, beta = 100.0, 0.060, np.pi / 2
    s = point_scatterer_echo(TS, 100.0, L, fr, beta, 0.0, 0.0, FC)
    theory = max_micro_doppler(fr, L, beta, FC)
    est = max_inst_freq(s, FS)
    assert abs(est - theory) / theory < 0.01, (est, theory)


def test_blade_flash_freq():
    """2 叶片旋翼：包络闪烁频率 = M·f_rot。"""
    fr, L, beta = 100.0, 0.060, np.pi / 2
    s = rotor_echo(TS, 100.0, L, 2, fr, beta, 0.0, 0.0, FC)
    est = estimate_flash_freq(s, FS)
    theory = 2.0 * fr
    assert abs(est - theory) / theory < 0.02, (est, theory)


def test_comb_spacing():
    """叶片积分回波频谱梳状间隔 = M·f_rot。"""
    fr, L, beta = 100.0, 0.060, np.pi / 2
    s = rotor_echo(TS, 100.0, L, 2, fr, beta, 0.0, 0.0, FC)
    est = fft_comb_spacing(s, FS)
    theory = 2.0 * fr
    assert abs(est - theory) / theory < 0.02, (est, theory)


def test_quadrotor_and_stft():
    """四旋翼回波有限且时频图维度正确；STFT 多普勒范围与理论同量级。"""
    frs = (95.0, 100.0, 105.0, 90.0)
    s = quadrotor_echo(TS, FC, r0=100.0, beta=np.pi / 3, alpha=0.0,
                       f_rot=frs, body_amp=1.0, blade_amp=0.08)
    assert np.all(np.isfinite(s))
    t, f, Sdb = spectrogram_db(s, FS, 2048, 256, nfft=4096)
    assert Sdb.shape == (len(t), len(f))
    # 机身直流分量太强，会淹没 -40 dB 阈值下的旋翼边带；
    # 多普勒范围验证改用纯旋翼回波（去掉机身）
    s_rotor = quadrotor_echo(TS, FC, r0=100.0, beta=np.pi / 3, alpha=0.0,
                             f_rot=frs, body_amp=0.0, blade_amp=0.08)
    t, f, Sdb = spectrogram_db(s_rotor, FS, 2048, 256, nfft=4096)
    fd_max = max(max_micro_doppler(fr, 0.060, np.pi / 3, FC) for fr in frs)
    active = Sdb > Sdb.max() - 40.0
    est = float(np.max(np.abs(f[active.any(axis=0)])))
    # 叶片 sinc 包络使时频图范围比理论略宽，取 25% 容差做冒烟验证
    assert abs(est - fd_max) / fd_max < 0.25, (est, fd_max)


if __name__ == "__main__":
    test_point_scatterer_max_doppler()
    test_blade_flash_freq()
    test_comb_spacing()
    test_quadrotor_and_stft()
    print("micro doppler tests passed")
