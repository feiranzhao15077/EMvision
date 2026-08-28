# -*- coding: utf-8 -*-
"""距离像（HRRP）域：鞘套色散造成假目标 + 距离像识别退化。

产出：
  fig30_hrrp_false_target.png  干净/穿鞘 HRRP 对比 + PSLR/衰减 vs fp
  fig31_hrrp_recognition.png   散射中心数分类率 vs fp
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

from src.experiment_protocol import receiver_sigma, HRRP_REFERENCE_AMPLITUDE, sample_sd, mean_ci95
from src.hr_profile import (
    count_peaks, hrrp_feature, profile_metrics, range_profile,
)
from src.recognition import MLP, accuracy
from src.recognition_data import standardize, train_test_split

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)

FC = 10e9
BW = 2e9
NU = 2.4e9
THICK = 0.020
TARGET = [(10.0, 1.0)]          # 单散射中心：干净时无假目标，鬼影全来自鞘套


def fig30_false_target():
    ranges, prof_clean = range_profile(TARGET, FC, BW, fp=None)
    ranges, prof_sh = range_profile(TARGET, FC, BW, fp=9.5e9, nu=NU,
                                    thickness=THICK)
    m0 = profile_metrics(ranges, prof_clean)
    m1 = profile_metrics(ranges, prof_sh)
    print("干净: 主峰 %.1f dB, PSLR %.1f dB, -3dB 宽 %.0f mm"
          % (m0["peak_db"], m0["pslr_db"], m0["width3"] * 1e3))
    print("穿鞘(fp=9.5): 主峰 %.1f dB, PSLR %.1f dB, -3dB 宽 %.0f mm"
          % (m1["peak_db"], m1["pslr_db"], m1["width3"] * 1e3))
    print("结论：静态鞘套以衰减+展宽为主，假峰轻微恶化（PSLR %.1f→%.1f dB）；"
          "显著假目标需时变鞘套（赵东生场景，见方向 C/fig28-29）"
          % (m0["pslr_db"], m1["pslr_db"]))

    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.5))
    ax = axes[0]
    db0 = 20 * np.log10(np.abs(prof_clean) + 1e-30)
    db1 = 20 * np.log10(np.abs(prof_sh) + 1e-30)
    ax.plot(ranges, db0, lw=1.2, color="#1f77b4", label="无鞘套")
    ax.plot(ranges, db1, lw=1.2, color="#d62728", label="穿过鞘套（fp=9.5）")
    ax.set_xlim(9.0, 12.0)
    ax.set_ylim(-60, 5)
    ax.set_xlabel("距离 (m)")
    ax.set_ylabel("幅度 (dB)")
    ax.set_title("(a) HRRP：鞘套衰减/展宽（单散射中心，鬼影来自色散）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    fps = np.linspace(0.0, 14.0, 29)
    pslr, loss = [], []
    for fp in fps:
        r, p = range_profile(TARGET, FC, BW, fp=fp * 1e9, nu=NU,
                             thickness=THICK)
        m = profile_metrics(r, p)
        pslr.append(m["pslr_db"])
        loss.append(m0["peak_db"] - m["peak_db"])
    ax.plot(fps, pslr, "o-", ms=3, lw=1.2, color="#2ca02c",
            label="PSLR（假目标强度，越负越好）")
    ax.plot(fps, loss, "s-", ms=3, lw=1.2, color="#d62728",
            label="主峰衰减 (dB)")
    ax.axvline(FC / 1e9, color="r", ls=":", lw=1.0)
    ax.text(FC / 1e9 + 0.15, ax.get_ylim()[1] * 0.8, "f_c=10 GHz",
            color="r", fontsize=8)
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("dB")
    ax.set_title("(b) 假目标强度(PSLR)与主峰衰减随 fp")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.suptitle("鞘套色散对一维距离像的影响（10 GHz，B=2 GHz，ν=2.4 GHz）",
                 y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig30_hrrp_false_target.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig30_hrrp_false_target.png")


def _gen_hrrp_set(n_per_class, fp_ghz, seed=0, snr_db=20.0):
    rng = np.random.default_rng(seed)
    X, y, counts = [], [], []
    for n_scat in (2, 3, 4):
        for _ in range(n_per_class):
            # 随机散射中心（距离 9.5~12 m，最小间距 0.4 m，幅度 0.3~1）
            rs = sorted(rng.uniform(9.5, 12.0, n_scat))
            for i in range(1, n_scat):
                rs[i] = max(rs[i], rs[i - 1] + 0.4)
            amps = rng.uniform(0.5, 1.0, n_scat)
            scatterers = list(zip(rs, amps))
            _, prof = range_profile(scatterers, FC, BW,
                                    fp=fp_ghz * 1e9 if fp_ghz > 0 else None,
                                    nu=NU, thickness=THICK)
            # 接收端噪声（按干净主峰 SNR=snr dB 固定）
            if fp_ghz > 0:
                _, p0 = range_profile(scatterers, FC, BW, fp=None)
                peak0 = np.abs(p0).max()
            else:
                peak0 = np.abs(prof).max()
            sigma = HRRP_REFERENCE_AMPLITUDE * 10.0 ** (-snr_db / 20.0) / np.sqrt(2.0)
            prof = prof + sigma * (rng.standard_normal(len(prof))
                                   + 1j * rng.standard_normal(len(prof)))
            X.append(hrrp_feature(prof, FC, BW, 9.2, 12.2, n_bins=64))
            y.append(n_scat - 2)
            counts.append(count_peaks(prof, FC, BW, 9.2, 12.2))
    return np.array(X), np.array(y), np.array(counts)


def fig31_hrrp_recognition():
    fps = (0.0, 8.0, 9.5, 12.0, 14.0)
    acc_peak, acc_mlp = [], []
    for fp in fps:
        X, y, _ = _gen_hrrp_set(200, fp, seed=0, snr_db=30.0)
        Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=1)
        Xtr, Xte, _ = standardize(Xtr, Xte)
        m = MLP(3, hidden=32, lr=0.05, epochs=200, batch=32,
                seed=0).fit(Xtr, ytr)
        a_mlp = accuracy(yte, m.predict(Xte))
        # 峰值计数基线：重新生成测试集用 count_peaks 估计
        _, y2, c2 = _gen_hrrp_set(100, fp, seed=7, snr_db=30.0)
        a_peak = float(np.mean(c2 == (y2 + 2)))
        acc_mlp.append(a_mlp)
        acc_peak.append(a_peak)
        print("fp=%4.1f GHz -> 峰值计数基线 %.1f%%, 原始HRRP-MLP %.1f%%"
              % (fp, 100 * a_peak, 100 * a_mlp))

    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    ax.plot(fps, [100 * v for v in acc_peak], "o-", lw=1.6,
            color="#2ca02c", label="峰值计数（经典特征）")
    ax.plot(fps, [100 * v for v in acc_mlp], "s-", lw=1.6,
            color="#d62728", label="原始 HRRP + MLP")
    ax.axvline(FC / 1e9, color="r", ls=":", lw=1.0)
    ax.text(FC / 1e9 + 0.15, 55, "f_c=10 GHz", color="r", fontsize=8)
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.set_title("HRRP 散射中心数分类率 vs fp（SNR=30 dB）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig31_hrrp_recognition.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig31_hrrp_recognition.png")


def main():
    fig30_false_target()
    fig31_hrrp_recognition()


if __name__ == "__main__":
    main()
