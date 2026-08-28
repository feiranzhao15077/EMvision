# -*- coding: utf-8 -*-
"""创新方向 C：时变鞘套 × 旋翼微多普勒。

物理：电子密度波动 fp(t)=fp0·(1+m·sin(2πf_mod t)) → T(t)² 时变 →
复合回波幅度/相位被动态调制。参照李小平（2025）：相干时间 τ_c≈1/f_mod。
当 τ_c 短于旋翼闪烁周期 1/(M·f_rot) 时，微多普勒特征被信道去相关。

产出：
  fig28_time_varying_sheath.png  T(t)² + 慢/快波动时频图
  fig29_recognition_vs_fmod.png  识别率 vs 波动频率（相干时间）
  data/time_varying_results.json 识别率序列缓存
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
from src.micro_doppler import rotor_echo, spectrogram_db
from src.recognition import MLP, accuracy
from src.recognition_data import FS, extract_features, standardize, \
    train_test_split
from src.sheath_microdoppler import (
    apply_time_varying_sheath, coherence_time,
    time_varying_transmission,
)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FC = 10e9
FP0 = 9.5e9        # 71 km 电子密度 1e18 m⁻³ → fp≈9 GHz，取 9.5 GHz
NU = 2.4e9
THICK = 0.020
T_DUR = 0.05
FLASH_PERIOD = 1.0 / 200.0   # 2 叶片 100 Hz → 闪烁周期 5 ms
N_RUNS = 6                     # MC 重复次数（与 fig36/39/40 同协议）


def fig28_time_varying():
    t = np.arange(0.0, T_DUR, 1.0 / FS)
    kw = dict(r_n=100.0, blade_len=0.060, n_blades=2, f_rot=100.0,
              beta=np.pi / 3, alpha=0.0, theta_deg=0.0, carrier_hz=FC)
    s_clean = rotor_echo(t, **kw)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.2))
    # (a) fp(t) 与往返衰减
    ax = axes[0]
    fmod_a = 20.0
    T2 = time_varying_transmission(t, FC, FP0, NU, THICK,
                                   mod_depth=0.3, f_mod=fmod_a)
    fp_t = FP0 * (1.0 + 0.3 * np.sin(2 * np.pi * fmod_a * t))
    ax.plot(t * 1e3, fp_t / 1e9, lw=1.4, color="#1f77b4",
            label="fp(t) (GHz)")
    ax2 = ax.twinx()
    ax2.plot(t * 1e3, -10 * np.log10(np.abs(T2) ** 2 + 1e-30),
             lw=1.2, color="#d62728", ls="--", label="往返衰减 (dB)")
    ax.set_xlabel("时间 (ms)")
    ax.set_ylabel("fp (GHz)", color="#1f77b4")
    ax2.set_ylabel("往返衰减 (dB)", color="#d62728")
    ax.set_title("(a) fp(t)=9.5·(1+0.3·sin2π·20t)")
    fig.legend(loc="upper center", ncol=2, fontsize=8,
               bbox_to_anchor=(0.35, 1.0))

    for ax, fmod, title in (
            (axes[1], 20.0, "(b) 慢波动 f_mod=20 Hz（τ_c=50 ms）"),
            (axes[2], 1000.0, "(c) 快波动 f_mod=1 kHz（τ_c=1 ms）")):
        s = apply_time_varying_sheath(s_clean, t, FC, FP0, NU, THICK,
                                      mod_depth=0.3, f_mod=fmod)
        tt, f, Sdb = spectrogram_db(s, FS, 1024, 128, nfft=2048)
        ax.imshow(Sdb, aspect="auto", origin="lower",
                  extent=[tt[0] * 1e3, tt[-1] * 1e3, f[0] / 1e3, f[-1] / 1e3],
                  cmap="jet", vmin=Sdb.max() - 50, vmax=Sdb.max())
        ax.set_xlabel("时间 (ms)")
        ax.set_ylabel("频率 (kHz)")
        ax.set_title(title)
    fig.suptitle("时变鞘套 × 旋翼微多普勒（10 GHz，fp0=9.5 GHz，ν=2.4 GHz）",
                 y=1.06)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig28_time_varying_sheath.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig28_time_varying_sheath.png")
    print("闪烁周期=%.1f ms；慢波动 τ_c=%.0f ms（>>闪烁周期），"
          "快波动 τ_c=%.1f ms（<<闪烁周期）"
          % (FLASH_PERIOD * 1e3, coherence_time(20.0) * 1e3,
             coherence_time(1000.0) * 1e3))


def _gen_fmod_set(n_per_class, f_mod, seed=0):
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
            if f_mod > 0:
                s = apply_time_varying_sheath(
                    s_clean, t, FC, FP0, NU, THICK, mod_depth=0.5,
                    f_mod=f_mod,
                    phase0=float(rng.uniform(0, 2 * np.pi)))
            else:
                from src.sheath_microdoppler import apply_sheath
                s = apply_sheath(s_clean, FC, FP0, NU, THICK)

            sigma = receiver_sigma(10.0)   # SNR=10 dB，固定噪声功率
            s = s + sigma * (rng.standard_normal(len(s))
                             + 1j * rng.standard_normal(len(s)))
            X.append(extract_features(s, FS))
            y.append(nb - 2)
    return np.array(X), np.array(y)


def fig29_recognition_vs_fmod():
    fmods = (0.0, 20.0, 50.0, 200.0, 500.0, 1000.0, 2000.0, 5000.0)
    acc_means, acc_stds, acc_runs = [], [], []
    for fm in fmods:
        runs = []
        for r in range(N_RUNS):
            X, y = _gen_fmod_set(250, fm, seed=r)
            Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2,
                                                  seed=r)
            Xtr, Xte, _ = standardize(Xtr, Xte)
            m = MLP(3, hidden=32, lr=0.08, epochs=200, batch=32,
                    seed=r).fit(Xtr, ytr)
            runs.append(accuracy(yte, m.predict(Xte)))
        arr = np.asarray(runs)
        acc_means.append(float(np.mean(arr)))
        acc_stds.append(float(sample_sd(arr)))
        acc_runs.append([float(v) for v in runs])
        print("f_mod=%5.0f Hz, tau_c=%7.2f ms -> MC n=%d 识别率 %.1f±%.1f%%"
              % (fm, coherence_time(fm) * 1e3 if fm > 0 else 0, N_RUNS,
                 100 * float(np.mean(arr)), 100 * float(sample_sd(arr))))

    lo = int(np.argmin(acc_means))
    hi = int(np.argmax(acc_means))
    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    ax.errorbar([f if f > 0 else 0.5 for f in fmods],
                [100 * v for v in acc_means],
                yerr=[100 * v for v in acc_stds],
                fmt="o-", lw=1.6, capsize=3, color="#d62728")
    ax.axvline(1.0 / FLASH_PERIOD, color="#1f77b4", ls="--", lw=1.2)
    ax.text(1.0 / FLASH_PERIOD * 1.05, 55, "闪烁频率 200 Hz\n(周期 5 ms)",
            color="#1f77b4", fontsize=8)
    ax.set_xlabel("波动频率 f_mod (Hz，对数)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.set_title("透过时变鞘套识别：识别率 vs 波动频率"
                 "（fp0=9.5 GHz，m=0.5，MC n=%d）" % N_RUNS)
    ax.text(0.6, 60,
            "闪烁频率特征对乘性时变调制稳健\n"
            "（MC n=%d：%.1f±%.1f%% ~ %.1f±%.1f%%）"
            % (N_RUNS,
               100 * acc_means[lo], 100 * acc_stds[lo],
               100 * acc_means[hi], 100 * acc_stds[hi]),
            fontsize=9, color="#333333",
            bbox=dict(boxstyle="round", fc="#fff7e0", ec="#d62728"))
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig29_recognition_vs_fmod.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")),
                bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig29_recognition_vs_fmod.png")

    with open(os.path.join(DATADIR, "time_varying_results.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(fc_hz=FC, fp0_hz=FP0, nu_hz=NU, thickness_m=THICK,
                       mod_depth=0.5, t_dur_s=T_DUR,
                       f_mods=list(fmods), n_runs=N_RUNS,
                       seeds=list(range(N_RUNS)),
                       accs=acc_means, accs_std=acc_stds,
                       accs_runs=acc_runs,
                       note="MC n=%d（seed 0-%d），mean±SD；数据生成/划分/"
                            "初始化同 seed 对齐" % (N_RUNS, N_RUNS - 1)),
                  fh, ensure_ascii=False, indent=2)
    print("已缓存 data/time_varying_results.json（MC n=%d）" % N_RUNS)

def main():
    fig28_time_varying()
    fig29_recognition_vs_fmod()


if __name__ == "__main__":
    main()
