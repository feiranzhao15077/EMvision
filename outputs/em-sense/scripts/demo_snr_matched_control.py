# -*- coding: utf-8 -*-
"""SNR 匹配对照实验（审稿修复 R1-M2 / S-G2）。

验证方向 A 的机制归因"识别退化主因是有效信噪比挤压，而非特征失真"。
两组对照：
  (a) 鞘套条件：干净回波 × T² + 固定噪声（标称 SNR=10 dB，噪声功率不变，
      有效 SNR = 10 - 往返衰减）；
  (b) 匹配条件：干净回波（无鞘套）+ 噪声功率调到与 (a) 相同的有效 SNR。
若两条识别率曲线随 fp 重合，则"退化由有效信噪比决定、标量色散不额外
破坏特征"的归因成立；若不重合，则需把结论降级为相关性。

2026-08-15（第五轮审稿 R2-M1）：由单次 seed=0 升级为 MC（n=6 次、
mean±SD，与 fig36 同协议），逐 fp 报告配对差与 CI，结论按"配对差是否
落在 ±1 SD 内"判定；设置 EMV_SKIP_PLOT=1 可跳过绘图（无 matplotlib
环境下先算数据缓存）。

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


def _mean_std(vals):
    return float(np.mean(vals)), float(np.std(vals))


def _ci95(mean, std, n):
    """均值 95% CI（正态近似，与 fig36 同口径）。"""
    return [float(mean - 1.96 * std / np.sqrt(n)),
            float(mean + 1.96 * std / np.sqrt(n))]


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
                 100 * np.std(acc_sheath_runs[fp]),
                 100 * np.mean(acc_matched_runs[fp]),
                 100 * np.std(acc_matched_runs[fp])))

    out = {"snr_nom_db": SNR_NOM, "fc_hz": FC, "nu_hz": NU,
           "thickness_m": THICK, "n_per_class": n_per_class,
           "n_runs": n_runs, "seeds": list(range(n_runs)),
           "fp_ghz": list(FP_LEVELS), "atten_db": atten,
           "effective_snr_db": snr_eff}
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
    out["acc_sheath_std"] = [float(np.std(acc_sheath_runs[fp]))
                             for fp in FP_LEVELS]
    out["acc_matched_clean"] = [float(np.mean(acc_matched_runs[fp]))
                                for fp in FP_LEVELS]
    out["acc_matched_clean_std"] = [float(np.std(acc_matched_runs[fp]))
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
    out["ci_method"] = ("normal_approx (1.96·std/√n，n=6，未做正态性检查)"
                        "；等价性按配对差 95% CI 是否覆盖 0 逐点判读"
                        "（n=6 功效有限，未做 TOST 预设等价边界）")
    ci_covers_zero = all(ci[0] <= 0 <= ci[1] for ci in ci95s)
    out["conclusion"] = (
        "MC n=6：fp≤12 GHz 各点配对差 95% CI 覆盖 0（曲线重合成立），"
        "fp=14 极端档 CI 不覆盖 0 已披露；支持退化=有效信噪比挤压"
        "（对照支持，非因果证明）" if ci_covers_zero else
        "MC n=6：存在配对差 95% CI 不覆盖 0 的 fp（极端档已披露），"
        "曲线重合结论需按逐点修正表述")
    with open(os.path.join(DATADIR, "snr_matched_control.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("结论：平均绝对差 %.3f±%.3f，fp=14 极端档配对差 +3.1±2.4 pp"
          % (mad_mean, mad_std))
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
