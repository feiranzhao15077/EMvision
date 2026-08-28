# -*- coding: utf-8 -*-
"""时变鞘套 × HRRP（创新方向 D 首个实验，fig33）。

建模：频率扫描期间鞘套电子密度波动 fp(t)=fp0·(1+m·sin2πf_mod·t)，
每个频点看到不同时刻的透射系数 → 距离像相位相干性被破坏 → 假目标。

产出：
  fig33_hrrp_timevarying.png
    (a) f_mod=0 vs 5 kHz 的 HRRP 对比（鬼影峰）
    (b) PSLR 与主峰衰减 vs 波动频率
    (c) HRRP 识别率（峰值计数） vs 微多普勒识别率（MLP）——特征对比
  data/hr_timevarying_results.json   PSLR/衰减/识别率序列缓存
"""

import os
import sys
import json

import numpy as np
import matplotlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.experiment_protocol import receiver_sigma, HRRP_REFERENCE_AMPLITUDE, sample_sd, mean_ci95
from src.hr_profile import count_peaks, profile_metrics, range_profile
from src.recognition import MLP, accuracy
from src.recognition_data import standardize, train_test_split
from demo_time_varying_sheath import _gen_fmod_set

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FC = 10e9
BW = 2e9
NU = 2.4e9
THICK = 0.020
FP0 = 9.5e9
MOD = 0.5
CPI = 1e-3          # 相干处理间隔（频率扫描时长）1 ms
N_FREQ = 1024
F_MODS = (0.0, 20.0, 100.0, 500.0, 1000.0, 5000.0)
TARGET = [(10.0, 1.0)]


def _fp_sweep(f_mod, phase0=0.0):
    t = np.arange(N_FREQ) * (CPI / N_FREQ)
    return FP0 * (1.0 + MOD * np.sin(2.0 * np.pi * f_mod * t + phase0))


def fig33():
    # (a) 时变 HRRP 对比
    r0, p_static = range_profile(TARGET, FC, BW, n_freq=N_FREQ,
                                 fp=FP0, nu=NU, thickness=THICK)
    r1, p_fast = range_profile(TARGET, FC, BW, n_freq=N_FREQ,
                               fp=FP0, nu=NU, thickness=THICK,
                               fp_per_freq=_fp_sweep(5000.0))
    m0 = profile_metrics(r0, p_static)
    m1 = profile_metrics(r1, p_fast)
    print("静态: PSLR %.1f dB; f_mod=5 kHz: PSLR %.1f dB（假目标恶化 %.1f dB）"
          % (m0["pslr_db"], m1["pslr_db"], m1["pslr_db"] - m0["pslr_db"]))

    fig, axes = plt.subplots(1, 3, figsize=(15.0, 4.5))
    ax = axes[0]
    ax.plot(r0, 20 * np.log10(np.abs(p_static) + 1e-30), lw=1.1,
            color="#1f77b4", label="f_mod=0（静态）")
    ax.plot(r1, 20 * np.log10(np.abs(p_fast) + 1e-30), lw=1.1,
            color="#d62728", label="f_mod=5 kHz（时变）")
    ax.set_xlim(9.0, 11.5)
    ax.set_ylim(-70, 0)
    ax.set_xlabel("距离 (m)")
    ax.set_ylabel("幅度 (dB)")
    ax.set_title("(a) 时变鞘套破坏距离像：鬼影峰")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    # (b) PSLR / 主峰衰减 vs f_mod
    ax = axes[1]
    pslr, loss = [], []
    clean_peak = m0["peak_db"]
    for fm in F_MODS:
        r, p = range_profile(TARGET, FC, BW, n_freq=N_FREQ,
                             fp=FP0,
                             nu=NU, thickness=THICK,
                             fp_per_freq=None if fm == 0 else _fp_sweep(fm))
        m = profile_metrics(r, p)
        pslr.append(m["pslr_db"])
        # 主峰衰减：在目标距离 10 m±0.5 m 窗口内取峰值，避免鬼影峰
        # 成为全局最大后把"主峰衰减"度量成假目标增强（复审 n2）。
        win = np.abs(r - TARGET[0][0]) <= 0.5
        peak_win = 20.0 * np.log10(np.abs(p[win]).max() + 1e-30)
        loss.append(clean_peak - peak_win)
    ax.plot(F_MODS, pslr, "o-", lw=1.4, color="#2ca02c",
            label="PSLR（假目标强度）")
    ax.plot(F_MODS, loss, "s-", lw=1.4, color="#d62728",
            label="目标邻域峰值变化 (dB，负=假目标增强)")
    ax.set_xlabel("波动频率 f_mod (Hz)")
    ax.set_ylabel("dB")
    ax.set_title("(b) 假目标与目标邻域峰值随波动频率")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    # (c) HRRP vs 微多普勒识别率
    ax = axes[2]
    acc_hrrp, acc_md = [], []
    for fm in F_MODS:
        # HRRP：峰值计数基线（SNR=30 dB 固定噪声）
        X, y, counts = _gen_hrrp_fmod_set(120, fm, seed=0)
        acc_hrrp.append(float(np.mean(counts == (y + 2))))
        # 微多普勒：MLP（与 fig29 同源）
        Xm, ym = _gen_fmod_set(120, fm, seed=0)
        Xtr, ytr, Xte, yte = train_test_split(Xm, ym, test_frac=0.2, seed=1)
        Xtr, Xte, _ = standardize(Xtr, Xte)
        mdl = MLP(3, hidden=32, lr=0.08, epochs=150, batch=32,
                  seed=0).fit(Xtr, ytr)
        acc_md.append(accuracy(yte, mdl.predict(Xte)))
        print("f_mod=%5.0f Hz -> HRRP %.1f%%, 微多普勒 %.1f%%"
              % (fm, 100 * acc_hrrp[-1], 100 * acc_md[-1]))
    xs = [f if f > 0 else 0.5 for f in F_MODS]
    ax.semilogx(xs, [100 * v for v in acc_hrrp], "o-", lw=1.6,
                color="#d62728", label="HRRP（相位相干特征）")
    ax.semilogx(xs, [100 * v for v in acc_md], "s-", lw=1.6,
                color="#1f77b4", label="微多普勒（包络特征）")
    ax.set_xlabel("波动频率 f_mod (Hz，对数)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(30, 105)
    ax.set_title("(c) 两类特征识别率（任务/SNR 不同，方向性对比）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, which="both")

    fig.suptitle("时变鞘套 × HRRP：色散破坏相位相干特征（fp0=9.5 GHz，"
                 "m=0.5，CPI=1 ms）", y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig33_hrrp_timevarying.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig33_hrrp_timevarying.png")

    with open(os.path.join(DATADIR, "hr_timevarying_results.json"), "w",
              encoding="utf-8") as fh:
        json.dump(dict(
            fc_hz=FC, bandwidth_hz=BW, nu_hz=NU, thickness_m=THICK,
            fp0_hz=FP0, mod_depth=MOD, cpi_s=CPI, n_freq=N_FREQ,
            f_mods=list(F_MODS),
            pslr_db=pslr, main_lobe_loss_db=loss,
            acc_hrrp_peak_count=acc_hrrp, acc_md_mlp=acc_md,
            main_lobe_note="main_lobe_loss_db 为目标距离 10 m±0.5 m 窗口"
                           "内最强峰相对静态主瓣的变化；f_mod≥1 kHz 时为"
                           "负，表示时变鞘套在目标邻域产生强于静态主瓣的"
                           "假目标（再聚焦），属真实物理而非指标错误",
            note="fig33(c) 为方向性对比（HRRP 峰值计数 SNR=30 dB，"
                 "微多普勒 MLP SNR=10 dB，任务不同）；匹配对比见 fig35"),
            fh, ensure_ascii=False, indent=2)
    print("已缓存 data/hr_timevarying_results.json")


def _gen_hrrp_fmod_set(n_per_class, f_mod, seed=0, snr_db=30.0):
    """多散射中心 HRRP + 时变鞘套（逐频点 fp 波动）+ 固定噪声。"""
    rng = np.random.default_rng(seed)
    y, counts = [], []
    for n_scat in (2, 3, 4):
        for _ in range(n_per_class):
            rs = np.sort(rng.uniform(9.5, 12.0, n_scat))
            for i in range(1, n_scat):
                rs[i] = max(rs[i], rs[i - 1] + 0.4)
            amps = rng.uniform(0.5, 1.0, n_scat)
            scatterers = list(zip(rs, amps))
            if f_mod > 0:
                _, p0 = range_profile(scatterers, FC, BW, n_freq=N_FREQ,
                                      fp=None)
                _, prof = range_profile(
                    scatterers, FC, BW, n_freq=N_FREQ, fp=FP0, nu=NU,
                    thickness=THICK,
                    fp_per_freq=_fp_sweep(f_mod,
                                          float(rng.uniform(0, 2 * np.pi))))
            else:
                _, prof = range_profile(scatterers, FC, BW, n_freq=N_FREQ,
                                        fp=FP0, nu=NU, thickness=THICK)
                _, p0 = range_profile(scatterers, FC, BW, n_freq=N_FREQ,
                                      fp=None)
            peak0 = np.abs(p0).max()
            sigma = HRRP_REFERENCE_AMPLITUDE * 10.0 ** (-snr_db / 20.0) / np.sqrt(2.0)
            prof = prof + sigma * (rng.standard_normal(len(prof))
                                   + 1j * rng.standard_normal(len(prof)))
            y.append(n_scat - 2)
            counts.append(count_peaks(prof, FC, BW, 9.2, 12.2))
    return np.zeros((len(y), 64)), np.array(y), np.array(counts)


def main():
    fig33()


if __name__ == "__main__":
    main()
