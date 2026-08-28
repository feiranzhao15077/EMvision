# -*- coding: utf-8 -*-
"""Monte-Carlo 统计（复核 I4，fig36）：关键识别率 mean±std。

此前所有识别率都是单次固定种子；本脚本重跑多遍给出误差棒：
  1. 叶片数分类：Softmax vs MLP（8 次重复）；
  2. 透过鞘套识别：MLP 识别率 vs fp（6 次重复）；
  3. 融合实验：微多普勒 / HRRP / 拼接融合（6 次重复，无鞘套 vs 鞘套）。
输出：fig36_statistics_errorbars.png + data/recognition_stats.json
2026-08-12 修订：补充 95% 置信区间与融合通道配对差异（保留旧字段兼容）。
"""

import json
import os
import sys
import time

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.experiment_protocol import receiver_sigma, HRRP_REFERENCE_AMPLITUDE, sample_sd, mean_ci95
from src.recognition import MLP, SoftmaxRegression, accuracy
from src.recognition_data import generate_dataset, standardize, \
    train_test_split
from demo_fusion import _eval, _gen_fusion_set
from demo_sheath_microdoppler import _gen_sheath_set

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)


def _mean_std(vals):
    return float(np.mean(vals)), float(sample_sd(vals))


def _ci95(mean, std, n):
    """Student-t run-level mean interval, sample SD (ddof=1)."""
    return mean_ci95(mean, std, n)


def stats_blade_classification(n_runs=8, n=250):
    acc_sm, acc_mlp = [], []
    for r in range(n_runs):
        X, y, _ = generate_dataset(n, seed=r)
        Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=r)
        Xtr, Xte, _ = standardize(Xtr, Xte)
        sm = SoftmaxRegression(3, lr=0.3, epochs=200, batch=32,
                               seed=r).fit(Xtr, ytr)
        mlp = MLP(3, hidden=32, lr=0.08, epochs=200, batch=32,
                  seed=r).fit(Xtr, ytr)
        acc_sm.append(accuracy(yte, sm.predict(Xte)))
        acc_mlp.append(accuracy(yte, mlp.predict(Xte)))
    return _mean_std(acc_sm), _mean_std(acc_mlp)


def stats_sheath_vs_fp(fps=(0.0, 8.0, 9.5, 12.0), n_runs=6, n=250):
    out = {}
    for fp in fps:
        vals = []
        for r in range(n_runs):
            X, y = _gen_sheath_set(n, fp, 2.4, seed=r)
            Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2,
                                                  seed=r)
            Xtr, Xte, _ = standardize(Xtr, Xte)
            m = MLP(3, hidden=32, lr=0.08, epochs=200, batch=32,
                    seed=r).fit(Xtr, ytr)
            vals.append(accuracy(yte, m.predict(Xte)))
        out[fp] = _mean_std(vals)
    return out


def stats_fusion(n_runs=6, n=120):
    out = {}
    paired = {}
    for tag, fp in (("clean", 0.0), ("sheath", 9.5)):
        md, hr, fu = [], [], []
        for r in range(n_runs):
            X_md, X_hrrp, X_fus, y = _gen_fusion_set(n, fp, seed=r)
            md.append(_eval(X_md, y, seed=r))
            hr.append(_eval(X_hrrp, y, seed=r))
            fu.append(_eval(X_fus, y, seed=r))
        out[tag] = dict(md=_mean_std(md), hrrp=_mean_std(hr),
                        fus=_mean_std(fu))
        paired[tag] = dict(
            fus_minus_md=_mean_std(np.array(fu) - np.array(md)),
            fus_minus_hrrp=_mean_std(np.array(fu) - np.array(hr)))
    return out, paired


def main():
    t0 = time.perf_counter()
    print("== 1/3 叶片数分类（8 次重复）==")
    (sm_m, sm_s), (mlp_m, mlp_s) = stats_blade_classification()
    print("Softmax %.1f±%.1f%% (95%%CI %.1f~%.1f) | "
          "MLP %.1f±%.1f%% (95%%CI %.1f~%.1f)"
          % (100 * sm_m, 100 * sm_s,
             100 * _ci95(sm_m, sm_s, 8)[0], 100 * _ci95(sm_m, sm_s, 8)[1],
             100 * mlp_m, 100 * mlp_s,
             100 * _ci95(mlp_m, mlp_s, 8)[0],
             100 * _ci95(mlp_m, mlp_s, 8)[1]))

    print("== 2/3 透过鞘套识别（6 次重复）==")
    sheath = stats_sheath_vs_fp()
    for fp, (m, s) in sheath.items():
        print("fp=%4.1f GHz -> %.1f±%.1f%%" % (fp, 100 * m, 100 * s))

    print("== 3/3 融合实验（6 次重复）==")
    fusion, paired = stats_fusion()
    for tag in ("clean", "sheath"):
        d = fusion[tag]
        print("%s: 微多普勒 %.1f±%.1f | HRRP %.1f±%.1f | 融合 %.1f±%.1f"
              % (tag, 100 * d["md"][0], 100 * d["md"][1],
                 100 * d["hrrp"][0], 100 * d["hrrp"][1],
                 100 * d["fus"][0], 100 * d["fus"][1]))
        p = paired[tag]
        print("  %s 配对差 融合-微多普勒 %.1f±%.1f（n=%d）"
              % (tag, 100 * p["fus_minus_md"][0],
                 100 * p["fus_minus_md"][1], 6))

    n_blade, n_sheath, n_fusion = 8, 6, 6
    ci = dict(
        blade=dict(softmax=_ci95(sm_m, sm_s, n_blade),
                   mlp=_ci95(mlp_m, mlp_s, n_blade)),
        sheath={str(k): _ci95(*v, n_sheath)
                for k, v in sheath.items()},
        fusion={tag: {k: _ci95(*v, n_fusion)
                      for k, v in fusion[tag].items()}
                for tag in ("clean", "sheath")})

    with open(os.path.join(DATADIR, "recognition_stats.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(blade=dict(
            softmax=[sm_m, sm_s], mlp=[mlp_m, mlp_s]),
            sheath={str(k): list(v) for k, v in sheath.items()},
            fusion=fusion,
            meta=dict(n_runs=dict(blade=n_blade, sheath=n_sheath,
                                  fusion=n_fusion),
                      n_per_class=dict(blade=250, sheath=250, fusion=120)),
            ci_method="Student-t (sample SD ddof=1; normality assumed; simulation runs only)",
            ci95=ci,
            fusion_paired_diff=paired), fh, ensure_ascii=False, indent=2)

    # fig36：误差棒图
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.5))
    ax = axes[0]
    ax.bar(["Softmax", "MLP"], [100 * sm_m, 100 * mlp_m],
           yerr=[100 * sm_s, 100 * mlp_s], capsize=5,
           color=("#1f77b4", "#d62728"), alpha=0.85)
    ax.set_ylim(70, 100)
    ax.set_ylabel("识别率 (%)")
    ax.set_title("(a) 叶片数分类（8 次重复）")
    ax.grid(axis="y", alpha=0.3)

    ax = axes[1]
    fps = list(sheath.keys())
    means = [100 * sheath[f][0] for f in fps]
    errs = [100 * sheath[f][1] for f in fps]
    ax.errorbar(fps, means, yerr=errs, fmt="o-", lw=1.6, capsize=5,
                color="#d62728")
    ax.set_xlabel("fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(30, 105)
    ax.set_title("(b) 透过鞘套识别（6 次重复）")
    ax.grid(alpha=0.3)

    ax = axes[2]
    names = ("微多普勒", "HRRP", "融合")
    x = np.arange(2)
    w = 0.26
    for i, (k, c) in enumerate(zip(("md", "hrrp", "fus"),
                                   ("#1f77b4", "#2ca02c", "#d62728"))):
        vals = [100 * fusion[t][k][0] for t in ("clean", "sheath")]
        errs = [100 * fusion[t][k][1] for t in ("clean", "sheath")]
        ax.bar(x + (i - 1) * w, vals, w, yerr=errs, capsize=4,
               label=names[i], color=c, alpha=0.85)
    ax.set_xticks(x)
    ax.set_xticklabels(["无鞘套", "鞘套"])
    ax.set_ylim(0, 105)
    ax.set_title("(c) 融合对比（6 次重复）")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)

    fig.suptitle("识别率 Monte-Carlo 统计：mean±std", y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig36_statistics_errorbars.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig36_statistics_errorbars.png")
    print("总耗时 %.0f s" % (time.perf_counter() - t0))


if __name__ == "__main__":
    main()
