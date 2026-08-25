# -*- coding: utf-8 -*-
"""微多普勒目标识别：数据集生成 + 纯 NumPy 分类器 + 混淆矩阵。

任务：按旋翼叶片数（2/3/4）对微多普勒回波分类。
模型：SoftmaxRegression（基线） vs MLP（一层隐藏层，手写反向传播）。
产出：
  fig22_recognition_confusion.png   MLP 混淆矩阵
  fig23_recognition_features.png    特征散点（闪烁频率 vs 多普勒带宽）
  fig24_recognition_learning.png    测试准确率学习曲线
  data/recognition_dataset.npz      X/y/meta/seed（含生成参数与种子）
"""

import os
import sys
import time

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.recognition import (
    MLP, SoftmaxRegression, accuracy, confusion_matrix,
)
from src.recognition_data import (
    generate_dataset, standardize, train_test_split,
)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

N_PER_CLASS = 250
N_BLADES = (2, 3, 4)
FEAT_NAMES = ["闪烁频率(kHz)", "多普勒带宽(kHz)", "包络均值", "包络标准差",
              "包络峰度", "频谱熵", "直流占比"]


def main():
    t0 = time.perf_counter()
    print("== 生成数据集（每类 %d 样本，共 %d）=="
          % (N_PER_CLASS, N_PER_CLASS * len(N_BLADES)))
    X, y, meta = generate_dataset(N_PER_CLASS, n_blades_list=N_BLADES, seed=0)
    np.savez(os.path.join(DATADIR, "recognition_dataset.npz"), X=X, y=y,
             meta=np.array(meta, dtype=object),
             seed=np.int64(0), n_per_class=np.int64(N_PER_CLASS))
    print("  生成耗时 %.0f s" % (time.perf_counter() - t0))

    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=1)
    Xtr, Xte, _ = standardize(Xtr, Xte)

    print("== 训练 SoftmaxRegression ==")
    sm = SoftmaxRegression(len(N_BLADES), lr=0.3, epochs=200, batch=32,
                           seed=0).fit(Xtr, ytr, Xte, yte)
    acc_sm = accuracy(yte, sm.predict(Xte))
    print("  测试准确率 %.2f%%" % (100 * acc_sm))

    print("== 训练 MLP（隐藏层 32）==")
    mlp = MLP(len(N_BLADES), hidden=32, lr=0.08, epochs=200, batch=32,
              seed=0).fit(Xtr, ytr, Xte, yte)
    acc_mlp = accuracy(yte, mlp.predict(Xte))
    print("  测试准确率 %.2f%%" % (100 * acc_mlp))

    cm = confusion_matrix(yte, mlp.predict(Xte), len(N_BLADES))
    print("MLP 混淆矩阵（行=真实，列=预测）:")
    print(cm)

    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(N_BLADES)))
    ax.set_yticks(range(len(N_BLADES)))
    ax.set_xticklabels(["%d 叶片" % k for k in N_BLADES])
    ax.set_yticklabels(["%d 叶片" % k for k in N_BLADES])
    ax.set_xlabel("预测类别")
    ax.set_ylabel("真实类别")
    for i in range(len(N_BLADES)):
        for j in range(len(N_BLADES)):
            ax.text(j, i, "%d" % cm[i, j], ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_title("MLP 微多普勒分类混淆矩阵（测试集，准确率 %.1f%%）"
                 % (100 * acc_mlp))
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig22_recognition_confusion.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig22_recognition_confusion.png")

    # 特征散点：闪烁频率 vs 多普勒带宽
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    colors = ["#1f77b4", "#2ca02c", "#d62728"]
    for ax, fi, fj in ((axes[0], 0, 1), (axes[1], 0, 4)):
        for ci, nb in enumerate(N_BLADES):
            sel = y == nb
            ax.scatter(X[sel, fi], X[sel, fj], s=6, alpha=0.45,
                       color=colors[ci], label="%d 叶片" % nb)
        ax.set_xlabel(FEAT_NAMES[fi])
        ax.set_ylabel(FEAT_NAMES[fj])
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
    axes[0].set_title("闪烁频率 vs 多普勒带宽（×1000 样本）")
    axes[1].set_title("闪烁频率 vs 包络峰度")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig23_recognition_features.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig23_recognition_features.png")

    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    ax.plot(sm.acc_hist, label="Softmax 回归", color="#1f77b4")
    ax.plot(mlp.acc_hist, label="MLP（隐藏层 32）", color="#d62728")
    ax.set_xlabel("训练轮数 (epoch)")
    ax.set_ylabel("测试准确率")
    ax.set_ylim(0.5, 1.01)
    ax.set_title("微多普勒叶片数分类：测试准确率学习曲线")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig24_recognition_learning.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig24_recognition_learning.png")

    print("== 结果汇总 ==")
    print("Softmax 测试准确率: %.2f%%" % (100 * acc_sm))
    print("MLP 测试准确率:     %.2f%%" % (100 * acc_mlp))
    print("总耗时 %.0f s" % (time.perf_counter() - t0))


if __name__ == "__main__":
    main()
