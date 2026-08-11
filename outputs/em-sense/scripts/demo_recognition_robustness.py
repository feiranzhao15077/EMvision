# -*- coding: utf-8 -*-
"""识别鲁棒性曲线：微多普勒叶片数分类准确率 vs SNR。

在固定 SNR（5~30 dB）下分别生成数据集并训练 Softmax / MLP，
输出 fig25_recognition_snr.png：准确率随信噪比变化曲线。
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

from src.recognition import MLP, SoftmaxRegression, accuracy
from src.recognition_data import (
    generate_dataset, standardize, train_test_split,
)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)

N_PER_CLASS = 400
SNR_LEVELS = (5.0, 10.0, 15.0, 20.0, 25.0, 30.0)


def train_eval_at_snr(snr_db, seed=0):
    X, y, _ = generate_dataset(N_PER_CLASS, seed=seed,
                               snr_db_range=(snr_db, snr_db))
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=1)
    Xtr, Xte, _ = standardize(Xtr, Xte)
    sm = SoftmaxRegression(3, lr=0.3, epochs=250, batch=64,
                           seed=0).fit(Xtr, ytr)
    mlp = MLP(3, hidden=48, lr=0.08, epochs=250, batch=64,
              seed=0).fit(Xtr, ytr)
    return accuracy(yte, sm.predict(Xte)), accuracy(yte, mlp.predict(Xte))


def main():
    acc_sm, acc_mlp = [], []
    for snr in SNR_LEVELS:
        a_s, a_m = train_eval_at_snr(snr)
        acc_sm.append(a_s)
        acc_mlp.append(a_m)
        print("SNR=%2.0f dB -> Softmax %.1f%%, MLP %.1f%%"
              % (snr, 100 * a_s, 100 * a_m))

    fig, ax = plt.subplots(figsize=(7.6, 4.8))
    ax.plot(SNR_LEVELS, [100 * v for v in acc_sm], "o-", lw=1.6,
            label="Softmax 回归", color="#1f77b4")
    ax.plot(SNR_LEVELS, [100 * v for v in acc_mlp], "s-", lw=1.6,
            label="MLP（隐藏层 48）", color="#d62728")
    ax.set_xlabel("信噪比 SNR (dB)")
    ax.set_ylabel("测试准确率 (%)")
    ax.set_ylim(50, 100)
    ax.set_title("微多普勒叶片数分类：准确率随信噪比变化（每点 1200 样本）")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig25_recognition_snr.png"), dpi=150,
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig25_recognition_snr.png")


if __name__ == "__main__":
    main()
