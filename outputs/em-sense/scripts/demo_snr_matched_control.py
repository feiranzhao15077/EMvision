# -*- coding: utf-8 -*-
"""SNR 匹配对照实验（审稿修复 R1-M2 / S-G2）。

验证方向 A 的机制归因"识别退化主因是有效信噪比挤压，而非特征失真"。
两组对照：
  (a) 鞘套条件：干净回波 × T² + 固定噪声（标称 SNR=10 dB，噪声功率不变，
      有效 SNR = 10 - 往返衰减）；
  (b) 匹配条件：干净回波（无鞘套）+ 噪声功率调到与 (a) 相同的有效 SNR。
若两条识别率曲线随 fp 重合，则"退化由有效信噪比决定、标量色散不额外
破坏特征"的归因成立；若不重合，则需把结论降级为相关性。

产出：fig40_snr_matched_control.png + data/snr_matched_control.json
"""

import json
import os
import sys

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.micro_doppler import rotor_echo
from src.recognition import MLP, accuracy
from src.recognition_data import FS, extract_features, standardize, \
    train_test_split
from src.sheath_microdoppler import round_trip_atten_db
from demo_sheath_microdoppler import T_DUR, _gen_sheath_set

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FC = 10e9
NU = 2.4e9
THICK = 0.020
SNR_NOM = 10.0
FP_LEVELS = (0.0, 4.0, 8.0, 9.5, 12.0, 14.0)


def _gen_clean_set(n_per_class, snr_db, seed=0):
    """无鞘套回波 + 指定 SNR 噪声（与 _gen_sheath_set 同抽样协议）。"""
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
            sig_pow = np.mean(np.abs(s_clean) ** 2)
            sigma = np.sqrt(sig_pow / 2.0 / 10.0 ** (snr_db / 10.0))
            s = s_clean + sigma * (rng.standard_normal(len(s_clean))
                                   + 1j * rng.standard_normal(len(s_clean)))
            X.append(extract_features(s, FS))
            y.append(nb - 2)
    return np.array(X), np.array(y)


def _train_acc(X, y, seed=0):
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=seed)
    Xtr, Xte, _ = standardize(Xtr, Xte)
    m = MLP(3, hidden=32, lr=0.08, epochs=200, batch=32,
            seed=seed).fit(Xtr, ytr)
    return accuracy(yte, m.predict(Xte))


def main():
    out = {"snr_nom_db": SNR_NOM, "fc_hz": FC, "nu_hz": NU,
           "thickness_m": THICK, "n_per_class": 250, "seed": 0}
    acc_sheath, acc_matched, snr_eff, atten = [], [], [], []
    for fp in FP_LEVELS:
        a = round_trip_atten_db(FC, fp * 1e9, NU, THICK) if fp > 0 else 0.0
        s_eff = SNR_NOM - a
        Xs, ys = _gen_sheath_set(250, fp, NU / 1e9, seed=0)
        Xc, yc = _gen_clean_set(250, s_eff, seed=0)
        acc_sheath.append(_train_acc(Xs, ys))
        acc_matched.append(_train_acc(Xc, yc))
        snr_eff.append(s_eff)
        atten.append(a)
        print("fp=%4.1f GHz, 衰减 %5.1f dB, 有效SNR %5.1f dB -> "
              "鞘套条件 %.1f%%, 匹配条件 %.1f%%"
              % (fp, a, s_eff, 100 * acc_sheath[-1],
                 100 * acc_matched[-1]))

    out["fp_ghz"] = list(FP_LEVELS)
    out["atten_db"] = atten
    out["effective_snr_db"] = snr_eff
    out["acc_sheath"] = acc_sheath
    out["acc_matched_clean"] = acc_matched
    diff = np.mean(np.abs(np.array(acc_sheath) - np.array(acc_matched)))
    out["mean_abs_diff"] = float(diff)
    out["conclusion"] = (
        "曲线重合则归因成立（退化=有效信噪比挤压，标量色散不额外破坏特征）"
        if diff < 0.05 else
        "曲线不重合，归因需降级为'识别率与衰减强相关，机制待定'")
    with open(os.path.join(DATADIR, "snr_matched_control.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("结论：平均绝对差 %.3f -> %s" % (diff, out["conclusion"]))

    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    ax.plot(FP_LEVELS, [100 * v for v in acc_sheath], "o-", lw=1.6,
            color="#d62728", label="鞘套衰减 + 固定噪声")
    ax.plot(FP_LEVELS, [100 * v for v in acc_matched], "s--", lw=1.6,
            color="#1f77b4", label="无鞘套 + 匹配有效SNR噪声")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.axvline(FC / 1e9, color="k", ls=":", lw=1.0)
    ax.text(FC / 1e9 + 0.15, 8, "f_c=10 GHz", fontsize=8)
    ax.set_title("SNR 匹配对照：鞘套条件 vs 等有效信噪比干净条件"
                 "（标称 SNR=10 dB）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig40_snr_matched_control.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig40_snr_matched_control.png")


if __name__ == "__main__":
    main()
