# -*- coding: utf-8 -*-
"""创新方向 A：鞘套 × 旋翼微多普勒复合回波与"透过鞘套识别"。

产出：
  fig26_sheath_microdoppler.png  衰减曲线 + 穿过鞘套前后时频图
  fig27_recognition_vs_sheath.png 叶片数识别率 vs 电子密度（fp）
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

from src.experiment_protocol import receiver_sigma, HRRP_REFERENCE_AMPLITUDE, sample_sd, mean_ci95
from src.micro_doppler import max_micro_doppler, spectrogram_db
from src.recognition import MLP, accuracy
from src.recognition_data import (
    FS, add_noise, extract_features, rotor_echo as _re, standardize,
    train_test_split,
)
from src.sheath_microdoppler import (
    apply_sheath, round_trip_atten_db, sheath_quadrotor_echo,
    slab_transmission,
)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
os.makedirs(FIGDIR, exist_ok=True)

FC = 10e9          # 载频（10 GHz，鞘套 fp 与之同量级时效应显著）
NU_SHEATH = 2.4e9  # 董畅 71 km 碰撞频率
THICK = 0.020      # 鞘套厚度 20 mm
T_DUR = 0.05


def fig26_composite():
    # (a) 往返衰减 vs fp
    fp_arr = np.linspace(0.0, 16.0, 161)
    atten = np.array([round_trip_atten_db(FC, fp * 1e9, NU_SHEATH, THICK)
                      for fp in fp_arr])

    # (b)(c) 干净 vs 穿过鞘套的四旋翼时频图
    t = np.arange(0.0, T_DUR, 1.0 / FS)
    kw = dict(r0=100.0, beta=np.pi / 3, alpha=0.0, rotor_offset=0.205,
              blade_len=0.060, n_blades=2,
              f_rot=(95.0, 100.0, 105.0, 90.0),
              body_amp=1.0, blade_amp=0.08)
    s_clean = sheath_quadrotor_echo(t, FC, 0.0, 1.0, THICK, **kw)
    s_sh = sheath_quadrotor_echo(t, FC, 9.5e9, NU_SHEATH, THICK, **kw)

    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.4))
    ax = axes[0]
    ax.plot(fp_arr, atten, lw=1.6, color="#1f77b4")
    ax.axvline(FC / 1e9, color="r", ls=":", lw=1.0)
    ax.text(FC / 1e9 + 0.2, 2, "f=10 GHz", color="r", fontsize=8)
    atten95 = round_trip_atten_db(FC, 9.5e9, NU_SHEATH, THICK)
    ax.plot([9.5], [atten95], "s", color="#d62728", ms=8)
    ax.annotate("71 km 工况\nfp=9.5 GHz", xy=(9.5, atten95),
                xytext=(10.5, 8),
                arrowprops=dict(arrowstyle="->", color="#d62728"),
                fontsize=8, color="#d62728")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("往返衰减 (dB)")
    ax.set_title("(a) 鞘套往返衰减 |T|⁴（ν=2.4 GHz，厚 20 mm）")
    ax.grid(alpha=0.3)

    sdb_clean = spectrogram_db(s_clean, FS, 1024, 128, nfft=2048)
    tt, f, Sdb = sdb_clean
    vmax = Sdb.max()
    for ax, s, title in (
            (axes[1], s_clean, "(b) 无鞘套（干净）"),
            (axes[2], s_sh,
             "(c) 穿过鞘套（fp=9.5 GHz，衰减 %.0f dB）" % atten95)):
        tt, f, Sdb = spectrogram_db(s, FS, 1024, 128, nfft=2048)
        im = ax.imshow(Sdb, aspect="auto", origin="lower",
                       extent=[tt[0] * 1e3, tt[-1] * 1e3,
                               f[0] / 1e3, f[-1] / 1e3],
                       cmap="jet", vmin=vmax - 50, vmax=vmax)
        ax.set_xlabel("时间 (ms)")
        ax.set_ylabel("频率 (kHz)")
        ax.set_title(title)
    fig.suptitle("鞘套 × 旋翼微多普勒复合回波（10 GHz，四旋翼 90~105 Hz）",
                 y=1.03)
    fig.savefig(os.path.join(FIGDIR, "fig26_sheath_microdoppler.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig26_sheath_microdoppler.png")


def _gen_sheath_set(n_per_class, fp_ghz, nu_ghz, seed=0, signal_gain=1.0):
    """单旋翼回波 × 鞘套 + 固定功率噪声（真实场景：噪声在接收端）。

    噪声功率按固定参考功率 1e-3 的标称 SNR=10 dB 固定；鞘套衰减会直接降低
    有效信噪比，模拟"透过鞘套识别"的真实退化。
    """
    rng = np.random.default_rng(seed)
    t = np.arange(0.0, T_DUR, 1.0 / FS)
    fc = float(FC)
    X, y = [], []
    for nb in (2, 3, 4):
        for _ in range(n_per_class):
            f_rot = float(rng.uniform(60.0, 120.0))
            blade_len = float(rng.uniform(0.05, 0.12))
            beta = float(rng.uniform(np.deg2rad(30), np.deg2rad(90)))
            alpha = float(rng.uniform(0, 2 * np.pi))
            r0 = float(rng.uniform(50.0, 200.0))
            phase0 = float(rng.uniform(0, 360))
            s_clean = _re(t, r0, blade_len, nb, f_rot, beta, alpha, 0.0,
                          fc, amp=1.0, phase0_deg=phase0)
            s = signal_gain * apply_sheath(s_clean, fc, fp_ghz * 1e9, nu_ghz * 1e9, THICK)
            # 固定噪声功率：相对固定参考功率 1e-3，标称 SNR=10 dB

            sigma = receiver_sigma(10.0)
            s = s + sigma * (rng.standard_normal(len(s))
                             + 1j * rng.standard_normal(len(s)))
            X.append(extract_features(s, FS))
            y.append(nb - 2)
    return np.array(X), np.array(y)


def fig27_recognition_vs_sheath():
    fp_levels = (0.0, 4.0, 8.0, 9.5, 12.0, 14.0)
    nu = NU_SHEATH / 1e9
    accs, attens = [], []
    for fp in fp_levels:
        X, y = _gen_sheath_set(250, fp, nu, seed=0)
        Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2, seed=1)
        Xtr, Xte, _ = standardize(Xtr, Xte)
        m = MLP(3, hidden=32, lr=0.08, epochs=200, batch=32,
                seed=0).fit(Xtr, ytr)
        a = accuracy(yte, m.predict(Xte))
        accs.append(a)
        attens.append(round_trip_atten_db(FC, fp * 1e9, nu * 1e9, THICK)
                      if fp > 0 else 0.0)
        print("fp=%4.1f GHz, 往返衰减 %5.1f dB -> 识别率 %.1f%%"
              % (fp, attens[-1], 100 * a))

    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    ax.plot(fp_levels, [100 * v for v in accs], "o-", lw=1.6,
            color="#d62728", label="叶片数识别率")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.grid(alpha=0.3)
    ax2 = ax.twinx()
    ax2.plot(fp_levels, attens, "s--", lw=1.2, color="#1f77b4",
             label="鞘套往返衰减")
    ax2.set_ylabel("往返衰减 (dB)")
    ax2.grid(alpha=0.15)
    ax.axvline(FC / 1e9, color="r", ls=":", lw=1.0)
    ax.text(FC / 1e9 + 0.15, 55, "f=10 GHz", color="r", fontsize=8)
    ax.set_title("透过鞘套识别：叶片数分类率 vs fp（SNR=10 dB 固定）")
    fig.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig27_recognition_vs_sheath.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig27_recognition_vs_sheath.png")


def main():
    fig26_composite()
    fig27_recognition_vs_sheath()
    # 关键结论：闪烁频率对幅度衰减稳健（标量因子不改变包络 FFT 峰位）
    t = np.arange(0.0, T_DUR, 1.0 / FS)
    s = _re(t, 100.0, 0.060, 2, 100.0, np.pi / 2, 0.0, 0.0, FC)
    s_sh = apply_sheath(s, FC, 12.0e9, NU_SHEATH, THICK)
    from src.micro_doppler import estimate_flash_freq
    print("闪烁频率：无鞘套 %.1f Hz，穿过鞘套 %.1f Hz（应不变）"
          % (estimate_flash_freq(s, FS), estimate_flash_freq(s_sh, FS)))


if __name__ == "__main__":
    main()
