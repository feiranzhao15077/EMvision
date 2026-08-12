# -*- coding: utf-8 -*-
"""分层鞘套模型（复核 I3，fig38）。

把"均匀平板鞘套"升级为电子密度沿厚度分层的 TMM 模型
（ABCD 转移矩阵，与单层解析解验证一致）。
剖面参照张海峰（2022）的 NASA RAMC 数据形态：
电子密度在近壁面最高、向外指数衰减。
对比：分层 TMM vs 均匀峰值近似 vs 均匀 RMS 近似。
2026-08-12 修订：补充剖面族敏感性扫描（指数 2~5 × 层数 10~40），
结果缓存到 data/layered_sensitivity.json。
"""

import os
import sys
import json
import itertools

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.sheath_microdoppler import (
    layered_transmission, round_trip_atten_db, slab_transmission,
)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FP_PEAK = 9.5e9          # 71 km 峰值电子密度对应 fp
NU = 2.4e9
TOTAL_M = 0.020
N_LAYER = 20


def ramc_like_profile(exponent=3.5, n_layers=N_LAYER):
    """近壁面峰值、向外指数衰减的分层剖面。"""
    i = np.arange(n_layers) + 0.5
    return FP_PEAK * np.exp(-exponent * (i / n_layers) ** 2)


def _atten(f, t):
    return -10.0 * np.log10(abs(t) ** 4 + 1e-30)


def main():
    prof = ramc_like_profile()
    d = TOTAL_M / N_LAYER
    fp_rms = float(np.sqrt(np.mean(prof ** 2)))

    freqs = np.linspace(2e9, 14e9, 121)
    att_lay = np.array([_atten(f, layered_transmission(f, prof, NU, d))
                        for f in freqs])
    att_peak = np.array([round_trip_atten_db(f, FP_PEAK, NU, TOTAL_M)
                         for f in freqs])
    att_rms = np.array([_atten(f, slab_transmission(f, fp_rms, NU, TOTAL_M))
                        for f in freqs])

    # 敏感性扫描：指数 2~5 × 层数 10~40
    exp_grid = (2.0, 3.5, 5.0)
    layer_grid = (10, 20, 40)
    att_lo = np.full_like(freqs, 1e9)
    att_hi = np.full_like(freqs, -1e9)
    scan = {}
    for e, nl in itertools.product(exp_grid, layer_grid):
        prof_scan = ramc_like_profile(exponent=e, n_layers=nl)
        a = np.array([_atten(f, layered_transmission(f, prof_scan, NU,
                                                     TOTAL_M / nl))
                      for f in freqs])
        att_lo = np.minimum(att_lo, a)
        att_hi = np.maximum(att_hi, a)
        for f in (6e9, 10e9):
            scan.setdefault(f / 1e9, []).append(
                _atten(f, layered_transmission(f, prof_scan, NU,
                                               TOTAL_M / nl)))
    for f in (6e9, 10e9):
        vals = scan[f / 1e9]
        print("敏感性 f=%.0f GHz: 分层剖面族衰减 %.1f~%.1f dB（%d 种剖面）"
              % (f / 1e9, min(vals), max(vals), len(vals)))

    for f in (6e9, 10e9):
        a_lay = _atten(f, layered_transmission(f, prof, NU, d))
        a_pk = round_trip_atten_db(f, FP_PEAK, NU, TOTAL_M)
        a_rm = _atten(f, slab_transmission(f, fp_rms, NU, TOTAL_M))
        print("f=%.0f GHz: 分层 %.1f dB | 均匀峰值 %.1f dB | 均匀RMS %.1f dB"
              % (f / 1e9, a_lay, a_pk, a_rm))

    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
    ax = axes[0]
    x = (np.arange(N_LAYER) + 0.5) * d * 1e3
    ax.plot(x, prof / 1e9, "o-", lw=1.4, color="#1f77b4")
    ax.axhline(FP_PEAK / 1e9, color="#d62728", ls="--", lw=1.0,
               label="均匀峰值近似")
    ax.axhline(fp_rms / 1e9, color="#2ca02c", ls=":", lw=1.0,
               label="均匀 RMS 近似")
    ax.set_xlabel("距壁面深度 (mm)")
    ax.set_ylabel("fp (GHz)")
    ax.set_title("(a) 电子密度剖面（近壁面峰值，指数衰减）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    ax.plot(freqs / 1e9, att_lay, lw=1.6, color="#1f77b4",
            label="分层 TMM")
    ax.plot(freqs / 1e9, att_peak, lw=1.4, ls="--", color="#d62728",
            label="均匀峰值（此前 71 km 模型）")
    ax.plot(freqs / 1e9, att_rms, lw=1.4, ls=":", color="#2ca02c",
            label="均匀 RMS")
    ax.fill_between(freqs / 1e9, att_lo, att_hi, color="#1f77b4",
                    alpha=0.15, label="分层剖面族范围（指数2~5，层数10~40）")
    ax.set_xlabel("频率 (GHz)")
    ax.set_ylabel("往返衰减 (dB)")
    ax.set_title("(b) 分层 vs 均匀近似的往返衰减")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.suptitle("分层鞘套模型（71 km 峰值 fp=9.5 GHz，ν=2.4 GHz，"
                 "厚 20 mm，20 层）", y=1.04)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig38_layered_sheath.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig38_layered_sheath.png")

    with open(os.path.join(DATADIR, "layered_sensitivity.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(fp_peak_hz=FP_PEAK, nu_hz=NU, total_m=TOTAL_M,
                       exp_grid=list(exp_grid), layer_grid=list(layer_grid),
                       atten_db_by_freq_ghz={
                           str(f / 1e9): dict(min=min(scan[f / 1e9]),
                                              max=max(scan[f / 1e9]),
                                              n=len(scan[f / 1e9]))
                           for f in (6e9, 10e9)}),
                  fh, ensure_ascii=False, indent=2)
    print("已缓存 data/layered_sensitivity.json")


if __name__ == "__main__":
    main()
