# -*- coding: utf-8 -*-
"""识别率三维曲面：微多普勒叶片数分类率 vs (fp, ν)，三个 SNR 档位。

在每格 (fp, ν, SNR) 生成 450 个样本训练 MLP，得到识别率曲面；
同时把鞘套往返衰减等值线投影到曲面底部，检验"识别失效边界 ≈
衰减等值线（有效信噪比挤压）"。

产出：fig32_recognition_surface.png + data/recognition_surface.npz
      data/recognition_surface_meta.json（失效定义与训练口径）
"""

import os
import sys
import time
import json

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.experiment_protocol import PROTOCOL_VERSION, receiver_sigma, HRRP_REFERENCE_AMPLITUDE, sample_sd, mean_ci95
from src.micro_doppler import rotor_echo
from src.recognition import MLP, accuracy
from src.recognition_data import FS, extract_features, standardize, \
    train_test_split
from src.sheath_microdoppler import apply_sheath, round_trip_atten_db

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FC = 10e9
THICK = 0.020
T_DUR = 0.05
N_PER_CLASS = 150
FP_GRID = np.array([2.0, 4.0, 6.0, 8.0, 9.5, 12.0, 14.0])
NU_GRID = np.array([0.5, 1.0, 2.0, 4.0, 8.0])
SNR_GRID = (5.0, 10.0, 20.0)


def _gen_set(n_per_class, fp_ghz, nu_ghz, snr_db, seed=0):
    """固定 (fp, ν, SNR)：单旋翼 × 鞘套 + 固定噪声功率。"""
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
            sc = rotor_echo(t, r0, blade_len, nb, f_rot, beta, alpha, 0.0,
                            FC, amp=1.0, phase0_deg=phase0)
            if fp_ghz > 0:
                s = apply_sheath(sc, FC, fp_ghz * 1e9, nu_ghz * 1e9, THICK)
            else:
                s = sc

            sigma = receiver_sigma(snr_db)
            s = s + sigma * (rng.standard_normal(len(s))
                             + 1j * rng.standard_normal(len(s)))
            X.append(extract_features(s, FS))
            y.append(nb - 2)
    return np.array(X), np.array(y)


def _acc_at(fp_ghz, nu_ghz, snr_db):
    X, y = _gen_set(N_PER_CLASS, fp_ghz, nu_ghz, snr_db, seed=0)
    Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=1)
    Xtr, Xte, _ = standardize(Xtr, Xte)
    m = MLP(3, hidden=32, lr=0.08, epochs=150, batch=32,
            seed=0).fit(Xtr, ytr)
    return accuracy(yte, m.predict(Xte))


def main():
    npz_path = os.path.join(DATADIR, "recognition_surface.npz")
    t0 = time.perf_counter()
    cache_valid = False
    if os.path.exists(npz_path):
        with np.load(npz_path) as existing:
            cache_valid = "protocol_version" in existing and str(existing["protocol_version"]) == PROTOCOL_VERSION
    if cache_valid:
        d = np.load(npz_path)
        FP_GRID_l, NU_GRID_l = d["fp"], d["nu"]
        acc, atten = d["acc"], d["atten"]
        print("读取缓存 %s" % npz_path)
    else:
        acc = np.empty((len(FP_GRID), len(NU_GRID), len(SNR_GRID)))
        atten = np.empty((len(FP_GRID), len(NU_GRID)))
        for i, fp in enumerate(FP_GRID):
            for j, nu in enumerate(NU_GRID):
                atten[i, j] = round_trip_atten_db(FC, fp * 1e9, nu * 1e9,
                                                  THICK)
                for k, snr in enumerate(SNR_GRID):
                    acc[i, j, k] = _acc_at(fp, nu, snr)
                    print("fp=%4.1f ν=%3.1f SNR=%2.0f -> %.1f%% (%.0f s)"
                          % (fp, nu, snr, 100 * acc[i, j, k],
                             time.perf_counter() - t0))
        np.savez(npz_path, protocol_version=PROTOCOL_VERSION, fp=FP_GRID, nu=NU_GRID,
                 snr=np.array(SNR_GRID), acc=acc, atten=atten)

    fig = plt.figure(figsize=(15.5, 5.0))
    colors = ["#d62728", "#2ca02c", "#1f77b4"]
    Y = np.log10(NU_GRID)
    X, YG = np.meshgrid(FP_GRID, Y, indexing="ij")
    for k, (snr, c) in enumerate(zip(SNR_GRID, colors)):
        ax = fig.add_subplot(1, 3, k + 1, projection="3d")
        Z = acc[:, :, k]
        ax.plot_surface(X, YG, Z, cmap="viridis", edgecolor="none",
                        alpha=0.95)
        # 衰减等值线投影到底部（z=0.45）
        ax.contour(X, YG, atten, levels=[10.0, 20.0, 30.0, 40.0],
                   zdir="z", offset=0.45, colors="k", linewidths=0.8,
                   alpha=0.6)
        ax.contourf(X, YG, atten, levels=[0, 10, 20, 30, 40, 100],
                    zdir="z", offset=0.45, cmap="Reds", alpha=0.35)
        ax.set_xlabel("fp (GHz)")
        ax.set_ylabel("ν (GHz)")
        ax.set_zlabel("识别率")
        ax.set_zlim(0.45, 1.0)
        ax.set_yticks(Y)
        ax.set_yticklabels(["%.1f" % v for v in NU_GRID])
        ax.set_title("SNR=%2.0f dB（底部：衰减等值线 10/20/30/40 dB）" % snr)
        ax.view_init(elev=24, azim=-130)
    fig.suptitle("微多普勒叶片数识别率曲面：fp×ν×SNR"
                 "（失效=识别率<50%，单次 seed=0，每格 450 样本）", y=1.02)
    fig.savefig(os.path.join(FIGDIR, "fig32_recognition_surface.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig32_recognition_surface.png")
    print("总耗时 %.0f s" % (time.perf_counter() - t0))

    with open(os.path.join(DATADIR, "recognition_surface_meta.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(fail_definition="acc < 0.5",
                       n_per_class=int(N_PER_CLASS),
                       n_train=int(N_PER_CLASS * 3 * 0.8),
                       n_test=int(N_PER_CLASS * 3 * 0.2),
                       seed_data=0, seed_split=1, seed_model=0,
                       mlp=dict(hidden=32, lr=0.08, epochs=150, batch=32),
                       fc_hz=FC, thickness_m=THICK,
                       fp_ghz=list(map(float, FP_GRID)),
                       nu_ghz=list(map(float, NU_GRID)),
                       snr_db=list(map(float, SNR_GRID))),
                  fh, ensure_ascii=False, indent=2)
    print("已缓存 data/recognition_surface_meta.json")

    # 量化：失效边界与衰减的关系
    for k, snr in enumerate(SNR_GRID):
        fail = acc[:, :, k] < 0.5
        if fail.any():
            atten_fail = atten[fail]
            print("SNR=%2.0f dB: 识别失效(acc<0.5)区平均衰减 %.1f dB, "
                  "最小 %.1f dB" % (snr, atten_fail.mean(),
                                    atten_fail.min()))


if __name__ == "__main__":
    main()
