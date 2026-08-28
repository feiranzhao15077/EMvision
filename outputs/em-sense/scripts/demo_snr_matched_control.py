# -*- coding: utf-8 -*-
"""恒定标量信道的 SNR 匹配数值一致性检查。

两组分别为 y=a*s+n 与 y=s+n/|a|（圆对称复高斯噪声）。
这里没有跨微多普勒边带的频率选择性传递函数，因而不检验一般色散失真。
SNR 数值相对于固定参考功率；不是每个随机目标的实际 SNR。
每工况单独训练，报告六次配对差及 Student-t 区间；覆盖零不证明等价。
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

from src.experiment_protocol import receiver_sigma, HRRP_REFERENCE_AMPLITUDE, sample_sd, mean_ci95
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
N_RUNS = 6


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

            sigma = receiver_sigma(snr_db)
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


def _mean_std(vals):
    return float(np.mean(vals)), float(sample_sd(vals))


def _ci95(mean, std, n):
    """Student-t run-level mean interval, sample SD (ddof=1)."""
    return mean_ci95(mean, std, n)


def compute(n_runs=N_RUNS, n_per_class=250):
    """MC 计算：逐 fp 的鞘套/匹配条件识别率 mean±std 与配对差。"""
    acc_sheath_runs = {fp: [] for fp in FP_LEVELS}
    acc_matched_runs = {fp: [] for fp in FP_LEVELS}
    atten, snr_eff = [], []
    for fp in FP_LEVELS:
        a = round_trip_atten_db(FC, fp * 1e9, NU, THICK) if fp > 0 else 0.0
        atten.append(a)
        snr_eff.append(SNR_NOM - a)
        for r in range(n_runs):
            Xs, ys = _gen_sheath_set(n_per_class, fp, NU / 1e9, seed=r)
            Xc, yc = _gen_clean_set(n_per_class, SNR_NOM - a, seed=r)
            acc_sheath_runs[fp].append(_train_acc(Xs, ys, seed=r))
            acc_matched_runs[fp].append(_train_acc(Xc, yc, seed=r))
        print("fp=%4.1f GHz, 衰减 %5.1f dB, 有效SNR %5.1f dB -> "
              "鞘套 %.1f±%.1f%%, 匹配 %.1f±%.1f%%"
              % (fp, a, SNR_NOM - a,
                 100 * np.mean(acc_sheath_runs[fp]),
                 100 * sample_sd(acc_sheath_runs[fp]),
                 100 * np.mean(acc_matched_runs[fp]),
                 100 * sample_sd(acc_matched_runs[fp])))

    out = {"snr_nom_db": SNR_NOM, "fc_hz": FC, "nu_hz": NU,
           "thickness_m": THICK, "n_per_class": n_per_class,
           "n_runs": n_runs, "seeds": list(range(n_runs)),
           "fp_ghz": list(FP_LEVELS), "atten_db": atten,
           "effective_snr_db": snr_eff, "snr_definition": "reference-based nominal SNR minus attenuation; not per-sample actual SNR"}
    diff_means, diff_stds, ci95s = [], [], []
    abs_diffs_per_run = []
    for i, fp in enumerate(FP_LEVELS):
        sh = np.asarray(acc_sheath_runs[fp])
        mt = np.asarray(acc_matched_runs[fp])
        md, sd = _mean_std(sh)
        mm, sm = _mean_std(mt)
        pd_mean, pd_std = _mean_std(sh - mt)
        diff_means.append(pd_mean)
        diff_stds.append(pd_std)
        ci95s.append(_ci95(pd_mean, pd_std, n_runs))
        abs_diffs_per_run.append(list(np.abs(sh - mt)))
    out["acc_sheath"] = [float(np.mean(acc_sheath_runs[fp]))
                         for fp in FP_LEVELS]
    out["acc_sheath_std"] = [float(sample_sd(acc_sheath_runs[fp]))
                             for fp in FP_LEVELS]
    out["acc_matched_clean"] = [float(np.mean(acc_matched_runs[fp]))
                                for fp in FP_LEVELS]
    out["acc_matched_clean_std"] = [float(sample_sd(acc_matched_runs[fp]))
                                    for fp in FP_LEVELS]
    out["pairwise_diff_mean"] = diff_means
    out["pairwise_diff_std"] = diff_stds
    out["pairwise_diff_ci95"] = ci95s
    out["mean_abs_diff_per_run"] = [
        float(np.mean([abs_diffs_per_run[i][r]
                       for i in range(len(FP_LEVELS))]))
        for r in range(n_runs)]
    mad_mean, mad_std = _mean_std(out["mean_abs_diff_per_run"])
    out["mean_abs_diff"] = mad_mean
    out["mean_abs_diff_std"] = mad_std
    out["ci_method"] = "Student-t; sample SD ddof=1; normality assumed"
    out["raw_runs"] = dict(sheath={str(k): v for k, v in acc_sheath_runs.items()},
                            matched={str(k): v for k, v in acc_matched_runs.items()})
    out["conclusion"] = (
        "恒定标量信道的数值一致性检查；配对差区间不用于宣称等价，"
        "不检验频率选择性色散，也不证明一般性退化机理。")
    with open(os.path.join(DATADIR, "snr_matched_control.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("匹配对照平均绝对差 %.3f±%.3f" % (mad_mean, mad_std))
    return out


def plot(out):
    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    xs = out["fp_ghz"]
    ax.errorbar(xs, [100 * v for v in out["acc_sheath"]],
                yerr=[100 * v for v in out["acc_sheath_std"]],
                fmt="o-", lw=1.6, capsize=3, color="#d62728",
                label="鞘套衰减 + 固定噪声（n=6，mean±SD）")
    ax.errorbar(xs, [100 * v for v in out["acc_matched_clean"]],
                yerr=[100 * v for v in out["acc_matched_clean_std"]],
                fmt="s--", lw=1.6, capsize=3, color="#1f77b4",
                label="无鞘套 + 匹配有效SNR噪声（n=6，mean±SD）")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.axvline(FC / 1e9, color="k", ls=":", lw=1.0)
    ax.text(FC / 1e9 + 0.15, 8, "f_c=10 GHz", fontsize=8)
    ax.set_title("SNR 匹配对照：鞘套条件 vs 等有效信噪比干净条件"
                 "（标称 SNR=10 dB，MC n=6）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig40_snr_matched_control.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig40_snr_matched_control.png")


def main():
    out = compute()
    if os.environ.get("EMV_SKIP_PLOT") == "1":
        print("EMV_SKIP_PLOT=1：跳过绘图，仅更新数据缓存")
        return
    plot(out)


if __name__ == "__main__":
    main()
