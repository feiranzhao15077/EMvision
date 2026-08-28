# -*- coding: utf-8 -*-
"""分层修正实验（复盘 I6，fig39）。

方向 A 的"透过鞘套识别率 vs fp"此前用**均匀峰值**近似（保守上限）；
I3 证明分层 TMM 与均匀 RMS 的衰减远小于峰值近似。
本脚本用三种鞘套模型（均匀峰值 / 均匀 RMS / 分层 TMM）重跑
识别率曲线，量化修正量，使方向 A 结论与分层模型自洽。
2026-08-12 修订：识别率改为 6 次重复 mean±std（误差棒），
结果缓存到 data/layered_recognition_stats.json。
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
from src.micro_doppler import rotor_echo
from src.recognition import MLP, accuracy
from src.recognition_data import FS, extract_features, standardize, \
    train_test_split
from src.sheath_microdoppler import (
    layered_transmission, round_trip_atten_db, slab_transmission,
)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FC = 10e9
NU = 2.4e9
THICK = 0.020
N_LAYER = 20
T_DUR = 0.05
FP_LIST = (4.0, 6.0, 8.0, 9.5, 12.0, 14.0)


def _profile(peak):
    i = np.arange(N_LAYER) + 0.5
    return peak * np.exp(-3.5 * (i / N_LAYER) ** 2)


def _factor(fp_peak, model):
    """三种模型的窄带往返因子 T²（fp_peak 单位 GHz）。"""
    prof = _profile(fp_peak * 1e9)
    if model == "peak":
        t = slab_transmission(FC, fp_peak * 1e9, NU, THICK)
    elif model == "rms":
        fp_rms = float(np.sqrt(np.mean(prof ** 2)))
        t = slab_transmission(FC, fp_rms, NU, THICK)
    else:
        t = layered_transmission(FC, prof, NU, THICK / N_LAYER)
    return t * t


def _atten(fp_peak, model):
    t2 = _factor(fp_peak, model)
    return -10.0 * np.log10(abs(t2) ** 2 + 1e-30)


def _gen_set(n_per_class, fp_peak, model, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(0.0, T_DUR, 1.0 / FS)
    X, y = [], []
    for nb in (2, 3, 4):
        for _ in range(n_per_class):
            f_rot = float(rng.uniform(60.0, 120.0))
            blade_len = float(rng.uniform(0.05, 0.12))
            beta = float(rng.uniform(np.deg2rad(30), np.deg2rad(90)))
            alpha = float(rng.uniform(0, 2 * np.pi))
            r0 = float(rng.uniform(50.0, 200.0))
            phase0 = float(rng.uniform(0, 360))
            s_clean = rotor_echo(t, r0, blade_len, nb, f_rot, beta, alpha,
                                 0.0, FC, amp=1.0, phase0_deg=phase0)
            s = _factor(fp_peak, model) * s_clean

            sigma = receiver_sigma(10.0)
            s = s + sigma * (rng.standard_normal(len(s))
                             + 1j * rng.standard_normal(len(s)))
            X.append(extract_features(s, FS))
            y.append(nb - 2)
    return np.array(X), np.array(y)


def _acc(fp_peak, model, n=250, n_runs=6):
    """多种子重复识别率，返回 (mean, std)。"""
    vals = []
    for seed in range(n_runs):
        X, y = _gen_set(n, fp_peak, model, seed=seed)
        Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2,
                                              seed=seed)
        Xtr, Xte, _ = standardize(Xtr, Xte)
        m = MLP(3, hidden=32, lr=0.08, epochs=200, batch=32,
                seed=seed).fit(Xtr, ytr)
        vals.append(accuracy(yte, m.predict(Xte)))
    return float(np.mean(vals)), float(sample_sd(vals))


def main():
    models = ("peak", "rms", "layered")
    atten = {m: [] for m in models}
    acc = {m: [] for m in models}
    for fp in FP_LIST:
        for m in models:
            atten[m].append(_atten(fp, m))
            acc[m].append(_acc(fp, m))
        print("fp=%4.1f GHz -> 峰值 %.1f dB/%.1f±%.1f%% | "
              "RMS %.1f dB/%.1f±%.1f%% | 分层 %.1f dB/%.1f±%.1f%%"
              % (fp, atten["peak"][-1],
                 100 * acc["peak"][-1][0], 100 * acc["peak"][-1][1],
                 atten["rms"][-1],
                 100 * acc["rms"][-1][0], 100 * acc["rms"][-1][1],
                 atten["layered"][-1],
                 100 * acc["layered"][-1][0], 100 * acc["layered"][-1][1]))

    with open(os.path.join(DATADIR, "layered_recognition_stats.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(fc_hz=FC, nu_hz=NU, thickness_m=THICK,
                       n_layer=N_LAYER, n_per_class=250, n_runs=6,
                       fp_list=list(FP_LIST),
                       atten={m: atten[m] for m in models},
                       acc={m: [[a[0], a[1]] for a in acc[m]]
                            for m in models}),
                  fh, ensure_ascii=False, indent=2)
    print("已缓存 data/layered_recognition_stats.json")

    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.6))
    ax = axes[0]
    for m, c, ls in (("peak", "#d62728", "--"),
                     ("rms", "#2ca02c", ":"),
                     ("layered", "#1f77b4", "-")):
        ax.plot(FP_LIST, atten[m], lw=1.5, color=c, ls=ls,
                label={"peak": "均匀峰值", "rms": "均匀 RMS",
                       "layered": "分层 TMM"}[m])
    ax.axvline(FC / 1e9, color="k", ls=":", lw=1.0)
    ax.text(FC / 1e9 + 0.15, 2, "f_c=10 GHz", fontsize=8)
    ax.set_xlabel("峰值 fp (GHz)")
    ax.set_ylabel("往返衰减 (dB)")
    ax.set_title("(a) 三种鞘套模型的衰减")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    for m, c, ls in (("peak", "#d62728", "--"),
                     ("rms", "#2ca02c", ":"),
                     ("layered", "#1f77b4", "-")):
        means = [100 * v[0] for v in acc[m]]
        errs = [100 * v[1] for v in acc[m]]
        ax.errorbar(FP_LIST, means, yerr=errs, lw=1.6, color=c,
                    ls=ls, marker="o", ms=4, capsize=4,
                    label={"peak": "均匀峰值", "rms": "均匀 RMS",
                           "layered": "分层 TMM"}[m])
    ax.axvline(FC / 1e9, color="k", ls=":", lw=1.0)
    ax.set_xlabel("峰值 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(30, 105)
    ax.set_title("(b) 透过鞘套识别率（三种模型，SNR=10 dB，mean±std）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    fig.suptitle("分层修正：均匀峰值近似高估衰减 → 识别率曲线右移"
                 "（71 km 峰值 fp=9.5 GHz，ν=2.4 GHz）", y=1.04)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig39_layered_recognition.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig39_layered_recognition.png")


if __name__ == "__main__":
    main()
