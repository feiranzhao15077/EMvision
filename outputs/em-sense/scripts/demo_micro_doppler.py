# -*- coding: utf-8 -*-
"""旋翼微多普勒演示：单旋翼验证 + 四旋翼时频图 + 参数估计。

产出：
  fig19_microdoppler_single_rotor.png  单旋翼包络闪烁/时频图/梳状谱
  fig20_microdoppler_quadrotor.png     四旋翼（不同转速）微多普勒时频图
  fig21_microdoppler_estimation.png    闪烁频率估计 vs 理论（M·f_rot）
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

from src.micro_doppler import (
    body_echo, estimate_flash_freq, fft_comb_spacing,
    max_inst_freq, max_micro_doppler, point_scatterer_echo,
    quadrotor_echo, rotor_echo, rotor_center_range, spectrogram_db,
)
from src.constants import C0

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)

FC = 35e9          # Ka 波段载频（与刘鲁涛实测一致）
LAM = C0 / FC
FS = 200_000       # 采样率
T = 0.10           # 观测时长
TS = np.arange(0.0, T, 1.0 / FS)


def fig19_single_rotor():
    L, fr, beta, alpha, r_n = 0.060, 100.0, np.pi / 2, 0.0, 100.0
    s = rotor_echo(TS, r_n, L, 2, fr, beta, alpha, 0.0, FC, amp=1.0)

    fd_max = max_micro_doppler(fr, L, beta, FC)
    # STFT 实测最大多普勒
    t, f, Sdb = spectrogram_db(s, FS, 2048, 256, nfft=4096)
    ref = Sdb.max()
    active = Sdb > ref - 40.0
    fd_est = float(np.max(np.abs(f[active.any(axis=0)])))
    flash = estimate_flash_freq(s, FS)
    comb = fft_comb_spacing(s, FS)
    # 点散射子严格验证：叶尖处 l=L 的最大瞬时频率应等于 f_d,max
    s_pt = point_scatterer_echo(TS, r_n, L, fr, beta, alpha, 0.0, FC)
    fd_pt = max_inst_freq(s_pt, FS)
    print("单旋翼: f_d,max理论=%.0f Hz, 实测=%.0f Hz; "
          "闪烁理论=%.0f Hz, 实测=%.0f Hz; 梳状间隔理论=%.0f Hz, 实测=%.0f Hz"
          % (fd_max, fd_est, 2 * fr, flash, 2 * fr, comb))
    print("点散射子（叶尖）瞬时频率最大=%.0f Hz（理论 %.0f Hz，误差 %.2f%%）"
          % (fd_pt, fd_max, 100 * abs(fd_pt - fd_max) / fd_max))

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    # (a) 包络闪烁
    ax = axes[0]
    ax.plot(TS * 1e3, np.abs(s), lw=0.8)
    ax.set_xlim(0, 30)
    ax.set_xlabel("时间 (ms)")
    ax.set_ylabel("包络 |s(t)|")
    ax.set_title("(a) 叶片闪烁（2 叶片，闪烁频率 %.0f Hz）" % (2 * fr))
    ax.grid(alpha=0.3)
    # (b) 时频图
    ax = axes[1]
    im = ax.imshow(Sdb, aspect="auto", origin="lower",
                   extent=[t[0] * 1e3, t[-1] * 1e3, f[0] / 1e3, f[-1] / 1e3],
                   cmap="jet")
    ax.axhline(fd_max / 1e3, color="w", ls="--", lw=1.0)
    ax.axhline(-fd_max / 1e3, color="w", ls="--", lw=1.0)
    ax.text(1, fd_max / 1e3 + 0.5, "+f_d,max=%.1f kHz" % (fd_max / 1e3),
            color="w", fontsize=8)
    ax.text(1, -fd_max / 1e3 - 2.0, "−f_d,max", color="w", fontsize=8)
    ax.set_xlabel("时间 (ms)")
    ax.set_ylabel("频率 (kHz)")
    ax.set_ylim(-22, 22)
    ax.set_title("(b) 微多普勒时频图（实测最大 %.1f kHz）" % (fd_est / 1e3))
    fig.colorbar(im, ax=ax)
    # (c) 梳状谱
    ax = axes[2]
    X = np.abs(np.fft.fft(s))
    ff = np.fft.fftfreq(len(s), 1.0 / FS)
    ax.plot(ff[:len(ff) // 2] / 1e3,
            20 * np.log10(X[:len(ff) // 2] + 1e-20), lw=0.6)
    ax.set_xlim(0, 2.0)
    ax.set_xlabel("频率 (kHz)")
    ax.set_ylabel("幅度 (dB)")
    ax.set_title("(c) 频谱梳状谱（间隔 %.0f Hz）" % comb)
    ax.grid(alpha=0.3)
    fig.suptitle("单旋翼微多普勒验证（L=6 cm, f_rot=100 Hz, 35 GHz, β=90°）",
                 y=1.02)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig19_microdoppler_single_rotor.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig19_microdoppler_single_rotor.png")
    return fd_max, fd_est


def fig20_quadrotor():
    frs = (95.0, 100.0, 105.0, 90.0)
    s = quadrotor_echo(TS, FC, r0=100.0, beta=np.pi / 3, alpha=0.0,
                       rotor_offset=0.205, blade_len=0.060, n_blades=2,
                       f_rot=frs, body_amp=1.0, blade_amp=0.08)
    t, f, Sdb = spectrogram_db(s, FS, 2048, 256, nfft=4096)

    fig, ax = plt.subplots(figsize=(9.5, 5.0))
    im = ax.imshow(Sdb, aspect="auto", origin="lower",
                   extent=[t[0] * 1e3, t[-1] * 1e3, f[0] / 1e3, f[-1] / 1e3],
                   cmap="jet")
    for i, fr in enumerate(frs):
        fd = max_micro_doppler(fr, 0.060, np.pi / 3, FC)
        ax.plot([2, 30], [fd / 1e3] * 2, "w--", lw=0.7)
        ax.plot([2, 30], [-fd / 1e3] * 2, "w--", lw=0.7)
        ax.text(32, fd / 1e3, "R%d %.0f Hz\n±%.1f kHz" % (i + 1, fr, fd / 1e3),
                fontsize=8, va="center", color="w")
    ax.axhline(0, color="w", lw=1.5, alpha=0.7)
    ax.text(2, 0.8, "机身（平动多普勒）", color="w", fontsize=9)
    ax.set_xlabel("时间 (ms)")
    ax.set_ylabel("频率 (kHz)")
    ax.set_title("四旋翼微多普勒时频图（35 GHz，β=60°，四旋翼转速 90~105 Hz）")
    fig.colorbar(im, ax=ax)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig20_microdoppler_quadrotor.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig20_microdoppler_quadrotor.png")
    return s


def fig21_estimation():
    frs = (95.0, 100.0, 105.0, 90.0)
    beta, alpha = np.pi / 3, 0.0
    truth = [2 * fr for fr in frs]
    est_flash, est_comb = [], []
    for fr in frs:
        r_n = rotor_center_range(100.0, 0.205, beta, alpha, 45.0)
        s = rotor_echo(TS, r_n, 0.060, 2, fr, beta, alpha, 45.0, FC)
        est_flash.append(estimate_flash_freq(s, FS))
        est_comb.append(fft_comb_spacing(s, FS))

    x = np.arange(4)
    w = 0.28
    fig, ax = plt.subplots(figsize=(7.6, 4.6))
    ax.bar(x - w, truth, w, label="理论 M·f_rot", color="#888888")
    ax.bar(x, est_flash, w, label="闪烁频率估计（包络自相关）", color="#1f77b4")
    ax.bar(x + w, est_comb, w, label="梳状谱间隔估计（FFT 峰）", color="#2ca02c")
    for i in range(4):
        ax.text(x[i] + w, est_comb[i] + 4, "%.0f" % est_comb[i],
                ha="center", fontsize=8)
    ax.set_xticks(x)
    ax.set_xticklabels(["R1 %.0f Hz" % frs[0], "R2 %.0f Hz" % frs[1],
                        "R3 %.0f Hz" % frs[2], "R4 %.0f Hz" % frs[3]])
    ax.set_ylabel("频率 (Hz)")
    ax.set_title("旋翼转速估计（2 叶片：闪烁/梳状间隔 = 2·f_rot）")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig21_microdoppler_estimation.png"),
                dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig21_microdoppler_estimation.png")
    print("估计: 理论=%s, 闪烁=%s, 梳状=%s"
          % (truth, ["%.0f" % v for v in est_flash],
             ["%.0f" % v for v in est_comb]))


def main():
    fd_max, fd_est = fig19_single_rotor()
    fig20_quadrotor()
    fig21_estimation()
    print("最大微多普勒: 理论 %.1f kHz, STFT 实测 %.1f kHz（相对误差 %.1f%%）"
          % (fd_max / 1e3, fd_est / 1e3,
             100 * abs(fd_est - fd_max) / fd_max))
    print("注：STFT 实测略高于理论是叶片 sinc 包络的频谱展宽（真实回波特性），"
          "严格验证见点散射子瞬时频率。")


if __name__ == "__main__":
    main()
