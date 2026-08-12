# -*- coding: utf-8 -*-
"""宽带一维距离像（HRRP）与鞘套色散效应（对照赵东生 2026 假目标现象）。

模型：
  散射中心目标 H(f) = Σ A_k·exp(-j4π f R_k/c)
  鞘套往返色散 T(f)²（逐频点，Drude 平板解析解）
  距离像 = IFFT(H(f)·T(f)²·W(f))，W 为窗函数
  距离轴 R(n) = c·n/(2B)

鞘套色散使宽带信号各频率相位失真 → 主峰展宽/衰减、出现假目标（鬼影峰），
度量：峰值旁瓣比 PSLR、主峰衰减、-3 dB 宽度。
参照：赵东生等《等离子鞘套包覆目标雷达探测假目标抑制技术》（电子科技 2026）。
"""

import numpy as np

from .constants import C0
from .sheath_microdoppler import slab_transmission


def range_profile(scatterers, fc=10e9, bandwidth=2e9, n_freq=1024,
                  fp=None, nu=2.4e9, thickness=0.020, window="hann",
                  phase0_deg=0.0, fp_per_freq=None):
    """返回 (ranges, prof_complex)。

    scatterers : list[(R_m, A)]，散射中心距离与幅度。
    fp_per_freq : array_like，可选；每个频点对应的等离子体频率
        （模拟时变鞘套在频率扫描期间的波动，破坏距离像相位相干性）。
    """
    freqs = fc - bandwidth / 2.0 + np.arange(n_freq) * bandwidth / n_freq
    H = np.zeros(n_freq, dtype=complex)
    for r, a in scatterers:
        H += a * np.exp(-1j * 4.0 * np.pi * freqs * r / C0)
    if fp_per_freq is not None and fp is None:
        raise ValueError("fp_per_freq 需要同时提供 fp（非 None）")
    if fp is not None:
        if fp_per_freq is not None:
            if len(fp_per_freq) != n_freq:
                raise ValueError("fp_per_freq 长度必须等于 n_freq")
            H = H * slab_transmission(freqs, np.asarray(fp_per_freq),
                                      nu, thickness) ** 2
        else:
            H = H * slab_transmission(freqs, fp, nu, thickness) ** 2
    if window == "hann":
        W = np.hanning(n_freq)
    elif window == "rect":
        W = np.ones(n_freq)
    else:
        raise ValueError(window)
    prof = np.fft.ifft(H * W)
    ranges = np.arange(n_freq) * C0 / (2.0 * bandwidth)
    return ranges, prof


def profile_metrics(ranges, prof, main_r=None, main_r_lo=None, main_r_hi=None):
    """主峰衰减、-3dB 宽度、峰值旁瓣比 PSLR（假目标强度）。

    main_r 为主峰所在距离（未给则取幅度最大值）；旁瓣区为主峰两侧。
    """
    mag = np.abs(prof)
    idx = int(np.argmax(mag))
    r_peak = ranges[idx]
    peak_db = 20.0 * np.log10(mag[idx] + 1e-30)
    # 主瓣半宽：从峰值向两侧找 -3 dB 交叉点
    thr = mag[idx] * 10.0 ** (-3.0 / 20.0)
    lo, hi = idx, idx
    while lo > 0 and mag[lo] >= thr:
        lo -= 1
    while hi < len(mag) - 1 and mag[hi] >= thr:
        hi += 1
    width3 = ranges[hi] - ranges[lo]
    # PSLR：主瓣区外的最大峰（假目标/旁瓣）
    main_lo = max(0, lo - 1)
    main_hi = min(len(mag) - 1, hi + 1)
    outside = np.ones(len(mag), dtype=bool)
    outside[main_lo:main_hi + 1] = False
    if not outside.any():
        pslr_db = 0.0
    else:
        ghost_db = 20.0 * np.log10(mag[outside].max() + 1e-30)
        pslr_db = ghost_db - peak_db
    return dict(r_peak=r_peak, peak_db=peak_db, width3=width3,
                pslr_db=pslr_db, main_idx=idx)


def hrrp_feature(prof, fc, bandwidth, r_lo, r_hi, n_bins=64):
    """取目标距离窗内幅度谱作为分类特征（归一化）。"""
    ranges = np.arange(len(prof)) * C0 / (2.0 * bandwidth)
    sel = (ranges >= r_lo) & (ranges <= r_hi)
    x = np.abs(prof[sel])
    if len(x) > n_bins:
        # 线性重采样到 n_bins
        x = np.interp(np.linspace(0, 1, n_bins),
                      np.linspace(0, 1, len(x)), x)
    else:
        x = np.pad(x, (0, n_bins - len(x)))
    x = x / (x.max() + 1e-30)
    return x


def count_peaks(prof, fc, bandwidth, r_lo, r_hi, thr_db=-12.0,
                min_sep_m=0.20):
    """目标窗内显著峰计数（经典特征：散射中心数估计）。

    阈值相对窗内最大值；间距小于 min_sep_m 的相邻峰合并。
    """
    ranges = np.arange(len(prof)) * C0 / (2.0 * bandwidth)
    sel = (ranges >= r_lo) & (ranges <= r_hi)
    mag = np.abs(prof[sel])
    if len(mag) == 0 or mag.max() <= 0:
        return 0
    # CFAR 式自适应阈值：峰值阈值与噪声地板取大者
    thr = max(mag.max() * 10.0 ** (thr_db / 20.0),
              np.median(mag) * 10.0 ** (6.0 / 20.0))
    idxs = np.where(mag > thr)[0]
    # 局部极大
    peaks = []
    for i in idxs:
        if i > 0 and mag[i] < mag[i - 1]:
            continue
        if i < len(mag) - 1 and mag[i] < mag[i + 1]:
            continue
        peaks.append(i)
    if not peaks:
        return 0
    # 合并
    dr = C0 / (2.0 * bandwidth)
    merged = [peaks[0]]
    for p in peaks[1:]:
        if (p - merged[-1]) * dr < min_sep_m:
            continue
        merged.append(p)
    return len(merged)
