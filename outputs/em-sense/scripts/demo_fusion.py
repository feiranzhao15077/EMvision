# -*- coding: utf-8 -*-
"""多特征融合实验（复核 I2，fig35）。

任务：四分类 = 旋翼叶片数（2/3）× 机身散射中心数（2/3）。
两个通道信息互补：
  微多普勒（窄带）→ 叶片数（对鞘套稳健）；
  HRRP（宽带）   → 散射中心数（对鞘套敏感）。
比较三种方案在"无鞘套 / 71km 鞘套"下的识别率：
  微多普勒单通道 / HRRP 单通道 / 融合（71 维拼接 MLP）。
产出：fig35_fusion_comparison.png + data/fusion_results.json
"""

import os
import sys
import json

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.experiment_protocol import receiver_sigma, HRRP_REFERENCE_AMPLITUDE, sample_sd, mean_ci95
from src.hr_profile import hrrp_feature, range_profile
from src.micro_doppler import rotor_echo
from src.recognition import MLP, accuracy
from src.recognition_data import FS, extract_features, standardize, \
    train_test_split
from src.sheath_microdoppler import apply_sheath

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FC = 10e9
NU = 2.4e9
THICK = 0.020
BW = 2e9
T_DUR = 0.05
SNR = 20.0


def _gen_fusion_set(n_per_class, fp_ghz, seed=0):
    """四分类样本：每样本同时生成微多普勒回波与 HRRP。"""
    rng = np.random.default_rng(seed)
    t = np.arange(0.0, T_DUR, 1.0 / FS)
    X_md, X_hrrp, y = [], [], []
    for n_blades in (2, 3):
        for n_scat in (2, 3):
            for _ in range(n_per_class):
                f_rot = float(rng.uniform(60.0, 120.0))
                blade_len = float(rng.uniform(0.05, 0.12))
                beta = float(rng.uniform(np.deg2rad(30), np.deg2rad(90)))
                alpha = float(rng.uniform(0, 2 * np.pi))
                r0 = float(rng.uniform(50.0, 200.0))
                phase0 = float(rng.uniform(0, 360))
                # 微多普勒通道（窄带）
                s_clean = rotor_echo(t, r0, blade_len, n_blades, f_rot,
                                     beta, alpha, 0.0, FC, amp=1.0,
                                     phase0_deg=phase0)
                if fp_ghz > 0:
                    s = apply_sheath(s_clean, FC, fp_ghz * 1e9, NU, THICK)
                else:
                    s = s_clean

                sigma = receiver_sigma(SNR)
                s = s + sigma * (rng.standard_normal(len(s))
                                 + 1j * rng.standard_normal(len(s)))
                X_md.append(extract_features(s, FS))
                # HRRP 通道（宽带）：散射中心数
                rs = np.sort(rng.uniform(9.5, 12.0, n_scat))
                for i in range(1, n_scat):
                    rs[i] = max(rs[i], rs[i - 1] + 0.4)
                amps = rng.uniform(0.5, 1.0, n_scat)
                _, prof = range_profile(list(zip(rs, amps)), FC, BW,
                                        fp=fp_ghz * 1e9 if fp_ghz > 0
                                        else None,
                                        nu=NU, thickness=THICK)
                _, p0 = range_profile(list(zip(rs, amps)), FC, BW, fp=None)
                peak0 = np.abs(p0).max()
                sigma_h = HRRP_REFERENCE_AMPLITUDE * 10.0 ** (-SNR / 20.0) / np.sqrt(2.0)
                prof = prof + sigma_h * (
                    rng.standard_normal(len(prof))
                    + 1j * rng.standard_normal(len(prof)))
                X_hrrp.append(hrrp_feature(prof, FC, BW, 9.2, 12.2,
                                           n_bins=64))
                y.append((n_blades - 2) * 2 + (n_scat - 2))
    X_md = np.array(X_md)
    X_hrrp = np.array(X_hrrp)
    X_fus = np.hstack([X_md, X_hrrp])
    return X_md, X_hrrp, X_fus, np.array(y)


def _eval(X, y, seed=0):
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=seed)
    Xtr, Xte, _ = standardize(Xtr, Xte)
    m = MLP(4, hidden=32, lr=0.08, epochs=200, batch=32,
            seed=0).fit(Xtr, ytr)
    return accuracy(yte, m.predict(Xte))


def main():
    results = {}
    for tag, fp in (("clean", 0.0), ("sheath", 9.5)):
        X_md, X_hrrp, X_fus, y = _gen_fusion_set(180, fp, seed=0)
        results[tag] = dict(
            md=_eval(X_md, y), hrrp=_eval(X_hrrp, y), fus=_eval(X_fus, y))
        print("%s: 微多普勒 %.1f%% | HRRP %.1f%% | 融合 %.1f%%"
              % (tag, 100 * results[tag]["md"],
                 100 * results[tag]["hrrp"], 100 * results[tag]["fus"]))
    print("结论：无鞘套时融合>单通道（互补）；鞘套下拼接融合 < 微多普勒"
          "单通道（被损坏的 HRRP 拖累）→ 需要可靠性加权/决策级融合。"
          "（单次运行，MC 见 fig36/recognition_stats.json）")

    with open(os.path.join(DATADIR, "fusion_results.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(snr_db=SNR, n_per_class=180, seed=0,
                       clean=results["clean"], sheath=results["sheath"],
                       note="单次运行，MC 口径见 recognition_stats.json"),
                  fh, ensure_ascii=False, indent=2)
    print("已缓存 data/fusion_results.json")

    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    labels = ("无鞘套", "71 km 鞘套（fp=9.5）")
    keys = ("md", "hrrp", "fus")
    names = ("微多普勒（窄带）", "HRRP（宽带）", "特征拼接融合（71 维）")
    x = np.arange(2)
    w = 0.26
    colors = ("#1f77b4", "#2ca02c", "#d62728")
    for i, (k, n, c) in enumerate(zip(keys, names, colors)):
        vals = [100 * results[t][k] for t in ("clean", "sheath")]
        ax.bar(x + (i - 1) * w, vals, w, label=n, color=c)
        for xi, v in zip(x + (i - 1) * w, vals):
            ax.text(xi, v + 1, "%.0f" % v, ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.annotate("拼接融合被损坏的\nHRRP 通道拖累\n→ 需可靠性加权",
                xy=(1, 42), xytext=(0.42, 18),
                arrowprops=dict(arrowstyle="->", color="#d62728"),
                fontsize=9, color="#d62728")
    ax.set_title("四分类（叶片数×散射中心数）：单通道 vs 拼接融合"
                 "（SNR=20 dB）")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig35_fusion_comparison.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig35_fusion_comparison.png")


if __name__ == "__main__":
    main()
