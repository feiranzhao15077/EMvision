# -*- coding: utf-8 -*-
"""第 3 步：CST 全波 RCS 序列接入 3D 识别链路（对照 PO 序列）。

协议完全复刻 demo_drone3d_recognition（200/类、hidden=32、lr=0.08、
epochs=150、batch=32、n=6、|T|⁴ fp 扫描、-40 dBsm 噪声地板），
仅把“四旋翼”类的 RCS 序列替换为 CST 10.01 GHz 原生 MLFMM 单站序列，
固定翼/球保持 PO。对照组应复现 data/drone3d_recognition.json 头条数字。

输出：docs/validation/cst_3d_recognition.json
      docs/assets/cst_3d_recognition.png
"""

import io
import json
import os
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
os.environ.setdefault("MPLCONFIGDIR", os.path.join(ROOT, ".mplcache"))
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.experiment_protocol import receiver_sigma, HRRP_REFERENCE_AMPLITUDE, sample_sd, mean_ci95
from src.recognition import MLP, accuracy
from src.recognition_data import standardize, train_test_split
import demo_drone3d_recognition as demo

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

CST_JSON = os.path.join(ROOT, "docs", "validation",
                        "cst_multi_freq_crosscheck.json")
OUT_JSON = os.path.join(ROOT, "docs", "validation",
                        "cst_3d_recognition.json")
OUT_PNG = os.path.join(ROOT, "docs", "assets", "cst_3d_recognition.png")


def run_pipeline(clean):
    accs, stds = [], []
    for fp in demo.FP_LIST:
        run_accs = []
        for r in range(demo.N_RUNS):
            X, y, _ = demo.gen_dataset(clean, fp, demo.N_PER_CLASS, seed=r)
            Xtr, ytr, Xte, yte = train_test_split(X, y, test_frac=0.2,
                                                  seed=r)
            Xtr, Xte, _ = standardize(Xtr, Xte)
            m = MLP(3, hidden=32, lr=0.08, epochs=150, batch=32,
                    seed=r).fit(Xtr, ytr)
            run_accs.append(accuracy(yte, m.predict(Xte)))
        accs.append(float(np.mean(run_accs)))
        stds.append(float(sample_sd(run_accs)))
    return accs, stds


def main():
    with open(CST_JSON, encoding="utf-8") as fh:
        cst = json.load(fh)
    cst_quad = np.array(cst["cst"]["10.01"]["monostatic_dBsm"],
                        dtype=float)

    clean_po = demo.build_clean_sequences()
    clean_cst = clean_po.copy()
    clean_cst[0] = cst_quad

    print("四旋翼干净序列：PO %.1f~%.1f dBsm | CST %.1f~%.1f dBsm"
          % (clean_po[0].min(), clean_po[0].max(),
             clean_cst[0].min(), clean_cst[0].max()))

    po_accs, po_stds = run_pipeline(clean_po)
    cst_accs, cst_stds = run_pipeline(clean_cst)
    print("PO 四旋翼  : %s" % ["%.1f±%.1f" % (100 * m, 100 * s)
                               for m, s in zip(po_accs, po_stds)])
    print("CST 四旋翼 : %s" % ["%.1f±%.1f" % (100 * m, 100 * s)
                               for m, s in zip(cst_accs, cst_stds)])

    # 对照组与官方缓存对账
    main_path = os.path.join(ROOT, "data", "drone3d_recognition.json")
    check = None
    if os.path.exists(main_path):
        with open(main_path, encoding="utf-8") as fh:
            base = json.load(fh)
        diff = [100 * abs(a - b) for a, b in
                zip(po_accs, base["accuracy_mean"])]
        check = dict(published_accuracy_mean=base["accuracy_mean"],
                     control_accuracy_mean=po_accs,
                     max_abs_diff_pp=float(max(diff)))
        print("对照组 vs 官方缓存最大差 %.3f pp" % max(diff))

    out = dict(
        note="CST 全波（MLFMM，10.01 GHz 原生单站序列）替换四旋翼类 RCS "
             "序列；固定翼/球仍为 PO；识别协议与 demo_drone3d_recognition "
             "完全一致（200/类、hidden=32、epochs=150、batch=32、n=6、"
             "|T|⁴ fp 扫描、-40 dBsm 地板）。对照组应复现官方头条数字。",
        fp_ghz=list(demo.FP_LIST),
        control_po_quad=dict(accuracy_mean=po_accs, accuracy_std=po_stds),
        cst_quad=dict(accuracy_mean=cst_accs, accuracy_std=cst_stds),
        diff_pp=[100 * (c - p) for c, p in zip(cst_accs, po_accs)],
        clean_sequences_db=dict(
            po_quad=clean_po[0].tolist(),
            cst_quad=clean_cst[0].tolist(),
            wing=clean_po[1].tolist(),
            sphere=clean_po[2].tolist()),
        control_vs_published=check,
        cst_quad_source="cst_multi_freq_crosscheck.json -> cst['10.01'].monostatic_dBsm（原生 GetList）",
    )
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("saved", OUT_JSON)

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.0))
    ax = axes[0]
    yaw = np.arange(0, 360, 10)
    ax.plot(yaw, clean_po[0], "o-", ms=3, lw=1.2, color="#888888",
            label="四旋翼 PO（对照）")
    ax.plot(yaw, clean_cst[0], "s-", ms=3, lw=1.2, color="#d62728",
            label="四旋翼 CST MLFMM（全波）")
    ax.plot(yaw, clean_po[1], "^-", ms=3, lw=1.0, color="#2ca02c",
            label="固定翼 PO")
    ax.plot(yaw, clean_po[2], "D-", ms=3, lw=1.0, color="#1f77b4",
            label="球 PO")
    ax.set_xlabel("偏航角 (deg)")
    ax.set_ylabel("RCS (dBsm)")
    ax.set_title("(a) 四旋翼序列：CST 全波 vs PO（10 GHz，Eθ）")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax = axes[1]
    ax.errorbar(demo.FP_LIST, [100 * m for m in po_accs],
                yerr=[100 * s for s in po_stds], fmt="o-", lw=1.4,
                capsize=4, color="#888888", label="四旋翼 PO（对照组）")
    ax.errorbar(demo.FP_LIST, [100 * m for m in cst_accs],
                yerr=[100 * s for s in cst_stds], fmt="s-", lw=1.4,
                capsize=4, color="#d62728",
                label="四旋翼 CST 全波")
    ax.axhline(100.0 / 3, color="k", ls="--", lw=1.0, label="随机 33%")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("识别率 (%)")
    ax.set_ylim(0, 105)
    ax.set_title("(b) 3D 识别率 vs fp（|T|⁴ 衰减，6 次重复 mean±std）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.suptitle("第 3 步：CST 全波 RCS 序列接入 3D 识别链路（对照 PO）",
                 y=1.02)
    fig.tight_layout()
    fig.savefig(OUT_PNG, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print("saved", OUT_PNG)


if __name__ == "__main__":
    main()
