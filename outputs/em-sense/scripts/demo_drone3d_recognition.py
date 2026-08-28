# -*- coding: utf-8 -*-
"""阶段 5.3/5.4：3D 等离子体因子 + RCS 序列接入识别（fig44）。

三类目标（四旋翼 / 固定翼 / 球）的 RCS-vs-偏航序列（10 GHz，36 点），
乘以等离子体往返因子 |T|⁴（fp 扫描），叠加测量噪声后训练 MLP 分类。
与 2D 方向 A 的机制一致：透过鞘套识别退化来自有效信噪比挤压
（本实验为一致性推断，非匹配对照）。

产出：fig44_drone3d_recognition.png + fig45_drone3d_fluctuation.png +
fig46_drone3d_floor_sensitivity.png + data/drone3d_recognition.json +
data/drone3d_fluctuation.json + data/drone3d_floor_sensitivity.json
"""

import json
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
from src.po3d import (
    plasma_roundtrip_factor, po_backscatter_sigma, radial_normals,
    uv_sphere_mesh,
)
from src.recognition import MLP, accuracy, confusion_matrix
from src.recognition_data import standardize, train_test_split
from src.target3d import fixed_wing_mesh, quadrotor_mesh

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

FC = 10e9
KC = 2.0 * np.pi * FC / 299792458.0
KHAT = np.array([1.0, 0.0, 0.0])
E0 = np.array([0.0, 0.0, 1.0])
YAW = np.arange(0, 360, 10)
NU = 2.4e9
THICK = 0.020
FP_LIST = (0.0, 8.0, 9.5, 12.0, 14.0)
N_PER_CLASS = 200
NOISE_FLOOR_DBSM = -40.0
N_RUNS = 6
FLUCT_MODELS = ("fixed", "chi2", "lognormal")
LOG_SIGMA = 0.5
FLOOR_SCAN_DBSM = (-50.0, -45.0, -40.0, -35.0, -30.0)


def _db(sigma):
    return 10.0 * np.log10(sigma + 1e-30)


def _rcs_seq(mesh_builder, carrier_hz=FC):
    res = mesh_builder()
    verts, faces, normals = res[0], res[1], res[2]
    subdiv = 8 if mesh_builder.__name__ == "sphere" else 32
    seq = []
    for yaw in YAW:
        if mesh_builder.__name__ == "sphere":
            v, f, n = verts, faces, normals
        else:
            v, f, n, _ = mesh_builder(yaw_deg=yaw)
        seq.append(_db(po_backscatter_sigma(
            v, f, 2*np.pi*carrier_hz/299792458.0, khat=KHAT, normals=n, e0=E0, subdiv=subdiv)))
    return np.array(seq)


def sphere():
    v, f = uv_sphere_mesh(48, 72, radius=0.12)
    return v, f, radial_normals(v)


def build_clean_sequences(carrier_hz=FC):
    """三类目标的干净 RCS 序列（dBsm，36 点）。"""
    quad = _rcs_seq(quadrotor_mesh, carrier_hz)
    wing = _rcs_seq(fixed_wing_mesh, carrier_hz)
    sph = _rcs_seq(sphere, carrier_hz)
    return np.vstack([quad, wing, sph])


def _fluctuation(rng, kind, n):
    """均值 1 的正值 RCS 起伏因子。

    fixed=1；chi2=χ²₂/2（Swerling I 指数型）；lognormal=对数正态（均值 1）。
    参照黄勇等（2011）对无人机动态 RCS 的 χ²/对数正态统计建模。
    """
    if kind == "fixed":
        return np.ones(n)
    if kind == "chi2":
        return rng.chisquare(2, n) / 2.0
    if kind == "lognormal":
        return np.exp(rng.normal(-0.5 * LOG_SIGMA ** 2, LOG_SIGMA, n))
    raise ValueError(kind)


def gen_dataset(clean, fp_ghz, n_per_class, seed=0, fluct="fixed",
                noise_floor_dbsm=None, carrier_hz=FC):
    """等离子体衰减 + 接收机噪声 + 目标 RCS 起伏（线性功率域）。

    噪声地板固定为 noise_floor_dbsm（默认 NOISE_FLOOR_DBSM，接收机噪声
    等效 RCS 的工程设定，无实测标定；电平敏感性扫描见
    run_floor_sensitivity），鞘套衰减直接挤压有效信噪比。
    fluct 选择目标起伏模型：fixed（固定地板，
    相干噪声）/ chi2（Swerling I）/ lognormal（对数正态），
    参照黄勇等（2011）动态 RCS 统计建模。返回 (X, y, shift_dB)。
    """
    if noise_floor_dbsm is None:
        noise_floor_dbsm = NOISE_FLOOR_DBSM
    rng = np.random.default_rng(seed)
    factor = plasma_roundtrip_factor(carrier_hz, fp_ghz * 1e9, NU, THICK)
    shift = 10.0 * np.log10(factor + 1e-30)
    clean_lin = 10.0 ** (clean / 10.0)          # (3,36) m²
    noise_lin = 10.0 ** (noise_floor_dbsm / 10.0)
    sigma_n = np.sqrt(noise_lin)
    X, y = [], []
    for ci in range(3):
        power = clean_lin[ci] * factor
        for _ in range(n_per_class):
            nz = (rng.standard_normal(len(YAW))
                  + 1j * rng.standard_normal(len(YAW))) / np.sqrt(2.0)
            if fluct == "fixed":
                obs = np.abs(np.sqrt(power) + sigma_n * nz) ** 2
            else:
                f = _fluctuation(rng, fluct, len(YAW))
                obs = power * f + noise_lin * np.abs(nz) ** 2
            X.append(10.0 * np.log10(obs + 1e-30))
            y.append(ci)
    return np.array(X), np.array(y), shift


def run_fluctuation_comparison(clean):
    """固定地板 vs χ² vs 对数正态：识别率 vs fp（6 次重复），fig45。"""
    out = dict(fp_ghz=list(FP_LIST), n_runs=N_RUNS,
               noise_floor_dbsm=NOISE_FLOOR_DBSM,
               lognormal_sigma=LOG_SIGMA, models={})
    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    colors = {"fixed": "#1f77b4", "chi2": "#2ca02c",
              "lognormal": "#d62728"}
    labels = {"fixed": "固定地板", "chi2": "χ² 起伏 (Swerling I)",
              "lognormal": "对数正态起伏"}
    for kind in FLUCT_MODELS:
        means, stds = [], []
        for fp in FP_LIST:
            accs = []
            for r in range(N_RUNS):
                X, y, _ = gen_dataset(clean, fp, N_PER_CLASS, seed=r,
                                      fluct=kind)
                Xtr, ytr, Xte, yte = train_test_split(X, y,
                                                      test_frac=0.2,
                                                      seed=r)
                Xtr, Xte, _ = standardize(Xtr, Xte)
                m = MLP(3, hidden=32, lr=0.08, epochs=150, batch=32,
                        seed=r).fit(Xtr, ytr)
                accs.append(accuracy(yte, m.predict(Xte)))
            means.append(float(np.mean(accs)))
            stds.append(float(sample_sd(accs)))
        out["models"][kind] = dict(accuracy_mean=means,
                                   accuracy_std=stds)
        ax.errorbar(FP_LIST, [100 * m for m in means],
                    yerr=[100 * s for s in stds], fmt="o-", lw=1.4,
                    capsize=4, color=colors[kind], label=labels[kind])
        print("起伏模型 %-8s: %s"
              % (kind, ["%.1f±%.1f" % (100 * m, 100 * s)
                        for m, s in zip(means, stds)]))
    ax.axhline(100.0 / 3, color="k", ls="--", lw=1.0,
               label="随机水平 33%")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.set_title("3D 识别对噪声模型稳健性（6 次重复 mean±std）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig45_drone3d_fluctuation.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    with open(os.path.join(DATADIR, "drone3d_fluctuation.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("已保存 figures/fig45_drone3d_fluctuation.png")
    print("已缓存 data/drone3d_fluctuation.json")


def run_floor_sensitivity(clean):
    """噪声地板电平敏感性扫描（固定起伏协议，MC n=6），fig46。

    第六轮审稿 R1-M1 的正式补齐：-40 dBsm 为工程设定、无实测标定，
    这里扫描 -50/-45/-40/-35/-30 dBsm 五档，检验"fp=9.5 高位、
    fp>=12 下降"的方向性结论对地板电平是否稳健，并量化退化曲线的
    平移范围。-40 dBsm 档应与 data/drone3d_recognition.json 头条
    数字一致（同种子同协议，确定性复现）。
    """
    out = dict(fc_hz=FC, nu_hz=NU, thickness_m=THICK,
               fp_ghz=list(FP_LIST), floors=list(FLOOR_SCAN_DBSM),
               n_runs=N_RUNS, fluct="fixed",
               accuracy={})
    out["roundtrip_atten_db"] = []
    for fp in FP_LIST:
        factor = plasma_roundtrip_factor(FC, fp * 1e9, NU, THICK)
        out["roundtrip_atten_db"].append(
            float(-10.0 * np.log10(factor + 1e-30)))

    cmap = plt.cm.viridis(np.linspace(0.0, 1.0, len(FLOOR_SCAN_DBSM)))
    fig, ax = plt.subplots(figsize=(7.8, 4.8))
    for i, floor in enumerate(FLOOR_SCAN_DBSM):
        means, stds = [], []
        for fp in FP_LIST:
            accs = []
            for r in range(N_RUNS):
                X, y, _ = gen_dataset(clean, fp, N_PER_CLASS, seed=r,
                                      fluct="fixed",
                                      noise_floor_dbsm=floor)
                Xtr, ytr, Xte, yte = train_test_split(
                    X, y, test_frac=0.2, seed=r)
                Xtr, Xte, _ = standardize(Xtr, Xte)
                m = MLP(3, hidden=32, lr=0.08, epochs=150, batch=32,
                        seed=r).fit(Xtr, ytr)
                accs.append(accuracy(yte, m.predict(Xte)))
            means.append(float(np.mean(accs)))
            stds.append(float(sample_sd(accs)))
        out["accuracy"][str(floor)] = dict(accuracy_mean=means,
                                           accuracy_std=stds)
        base_line = floor == NOISE_FLOOR_DBSM
        ax.errorbar(FP_LIST, [100 * m for m in means],
                    yerr=[100 * s for s in stds], fmt="o-", lw=2.8 if
                    base_line else 1.4, capsize=4,
                    color="k" if base_line else cmap[i],
                    label="地板 %d dBsm%s" % (int(floor),
                                              "（基准）" if base_line
                                              else ""))
        print("地板 %4d dBsm: %s"
              % (int(floor), ["%.1f±%.1f" % (100 * m, 100 * s)
                              for m, s in zip(means, stds)]))
    ax.axhline(100.0 / 3, color="k", ls="--", lw=1.0,
               label="随机水平 33%")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.set_title("3D 识别率 vs fp：噪声地板电平敏感性"
                 "（固定起伏，6 次重复 mean±std）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR,
                             "fig46_drone3d_floor_sensitivity.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)

    # 一致性校验：-40 dBsm 档应复现主缓存头条数字（确定性同种子）。
    main_path = os.path.join(DATADIR, "drone3d_recognition.json")
    out["validation_vs_main"] = None
    if os.path.exists(main_path):
        with open(main_path, encoding="utf-8") as fh:
            base = json.load(fh)
        s40 = out["accuracy"][str(NOISE_FLOOR_DBSM)]["accuracy_mean"]
        diff_pp = [100.0 * abs(a - b)
                   for a, b in zip(s40, base["accuracy_mean"])]
        out["validation_vs_main"] = dict(
            main_accuracy_mean=base["accuracy_mean"],
            floor_minus40_accuracy_mean=s40,
            max_abs_diff_pp=float(max(diff_pp)))
        print("校验：-40 dBsm 档 vs 主缓存头条数字最大绝对差 %.2f pp"
              % max(diff_pp))
    with open(os.path.join(DATADIR,
                           "drone3d_floor_sensitivity.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("已保存 figures/fig46_drone3d_floor_sensitivity.png")
    print("已缓存 data/drone3d_floor_sensitivity.json")


def main():
    clean = build_clean_sequences()
    print("三类目标干净 RCS 序列（dBsm）:")
    for i, name in enumerate(("quad", "wing", "sphere")):
        print("  %-7s %.1f ~ %.1f" % (name, clean[i].min(),
                                      clean[i].max()))

    accs, acc_stds, shifts = [], [], []
    cm0 = None
    for fp in FP_LIST:
        run_accs = []
        for r in range(N_RUNS):
            X, y, shift = gen_dataset(clean, fp, N_PER_CLASS, seed=r)
            Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2,
                                                  seed=r)
            Xtr, Xte, _ = standardize(Xtr, Xte)
            m = MLP(3, hidden=32, lr=0.08, epochs=150, batch=32,
                    seed=r).fit(Xtr, ytr)
            a = accuracy(yte, m.predict(Xte))
            run_accs.append(a)
            if fp == 0.0 and r == 0:
                cm0 = confusion_matrix(yte, m.predict(Xte), 3)
        accs.append(float(np.mean(run_accs)))
        acc_stds.append(float(sample_sd(run_accs)))
        shifts.append(shift)
        print("fp=%5.1f GHz  衰减 %.1f dB -> 识别率 %.1f±%.1f%%"
              % (fp, -shift, 100 * accs[-1], 100 * acc_stds[-1]))

    ci95 = [mean_ci95(m, s, N_RUNS) for m, s in zip(accs, acc_stds)]
    out = dict(fc_hz=FC, nu_hz=NU, thickness_m=THICK,
               n_per_class=N_PER_CLASS, yaw_deg=list(map(int, YAW)),
               clean_sequences_db={n: clean[i].tolist()
                                   for i, n in enumerate(
                                       ("quad", "wing", "sphere"))},
               fp_ghz=list(FP_LIST),
               roundtrip_atten_db=[-s for s in shifts],
               accuracy_mean=[float(a) for a in accs],
               accuracy_std=acc_stds,
               accuracy_ci95=ci95,
               ci_method="Student-t; sample SD ddof=1; normality assumed",
               n_runs=N_RUNS,
               confusion_fp0=cm0.tolist() if cm0 is not None else None,
               noise_floor_dbsm=NOISE_FLOOR_DBSM,
               note="3D RCS 序列(36 点) + |T|^4 等离子体往返因子（与 2D "
                    "方向 A 的因子口径一致）；噪声协议为固定 -40 dBsm 地板"
                    "（与 2D 的标称 SNR 协议不同）；MLP %d 次重复 mean±std"
                    "；机制结论为一致性推断，非匹配对照" % N_RUNS)
    with open(os.path.join(DATADIR, "drone3d_recognition.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.6))
    ax = axes[0]
    names = ("四旋翼", "固定翼", "球")
    colors = ("#1f77b4", "#2ca02c", "#d62728")
    for i, (n, c) in enumerate(zip(names, colors)):
        ax.plot(YAW, clean[i], "o-", ms=3, lw=1.3, color=c, label=n)
    ax.set_xlabel("偏航角 (deg)")
    ax.set_ylabel("RCS (dBsm)")
    ax.set_title("(a) 三类目标干净 RCS 序列")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[1]
    ax.errorbar(FP_LIST, [100 * a for a in accs],
                yerr=[100 * s for s in acc_stds], fmt="o-", lw=1.6,
                capsize=4, color="#d62728")
    ax.axhline(100.0 / 3, color="k", ls="--", lw=1.0,
               label="随机水平 33%")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.set_title("(b) 透过 3D 鞘套识别率（|T|⁴ 衰减，%d 次重复 mean±std）"
                 % N_RUNS)
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    ax = axes[2]
    im = ax.imshow(cm0, cmap="Blues")
    ax.set_xticks(range(3)); ax.set_yticks(range(3))
    ax.set_xticklabels(names); ax.set_yticklabels(names)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, "%d" % cm0[i, j], ha="center", va="center")
    ax.set_xlabel("预测"); ax.set_ylabel("真实")
    ax.set_title("(c) 无鞘套混淆矩阵（seed=0 运行，测试集 %d 样本）"
                 % int(N_PER_CLASS * 3 * 0.2))
    fig.suptitle("3D RCS 序列识别：等离子体衰减 vs 目标类型（10 GHz）",
                 y=1.03)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig44_drone3d_recognition.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig44_drone3d_recognition.png")
    print("已缓存 data/drone3d_recognition.json")

    run_fluctuation_comparison(clean)
    run_floor_sensitivity(clean)


if __name__ == "__main__":
    main()
