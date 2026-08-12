# -*- coding: utf-8 -*-
"""分层鞘套模型（复核 I3，fig38）。

把"均匀平板鞘套"升级为电子密度沿厚度分层的 TMM 模型
（ABCD 转移矩阵，与单层解析解验证一致）。
剖面参照张海峰（2022）的 NASA RAMC 数据形态：
电子密度在近壁面最高、向外指数衰减。
对比：分层 TMM vs 均匀峰值近似 vs 均匀 RMS 近似。
"""

import os
import sys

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
os.makedirs(FIGDIR, exist_ok=True)

FP_PEAK = 9.5e9          # 71 km 峰值电子密度对应 fp
NU = 2.4e9
TOTAL_M = 0.020
N_LAYER = 20


def ramc_like_profile():
    """近壁面峰值、向外指数衰减的 20 层剖面。"""
    i = np.arange(N_LAYER) + 0.5
    return FP_PEAK * np.exp(-3.5 * (i / N_LAYER) ** 2)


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


if __name__ == "__main__":
    main()
