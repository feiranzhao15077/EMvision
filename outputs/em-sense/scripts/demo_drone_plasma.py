# -*- coding: utf-8 -*-
"""全波验证（复核 I1）：FDTD 共形等离子体壳包覆无人机 RCS。

弥补复核发现的缺口：此前 FDTD 不支持"鞘套包覆任意目标"（无人机），
鞘套×旋翼结论仅来自解析窄带 T² 模型。本脚本：
  1. 给 2D FDTD 增加共形等离子体壳（核=PEC 无人机，壳=膨胀核-核）；
  2. 扫描 fp 得到 RCS 从"透明（≈裸机）"到"不透明（≈PEC 外边界）"的过渡；
  3. 叠加解析"平板在前 T²"参考曲线，诚实展示共形壳与平板近似的差异。

产出：fig34_drone_plasma_shell.png
       data/drone_plasma_shell.json（RCS 序列缓存）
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

from src.fdtd2d import simulate_cylinder_rcs
from src.sheath_microdoppler import round_trip_atten_db
from src.target_geometry import DroneModel

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False

FIGDIR = os.path.join(ROOT, "figures")
DATADIR = os.path.join(ROOT, "data")
os.makedirs(FIGDIR, exist_ok=True)
os.makedirs(DATADIR, exist_ok=True)

F = 6.0e9
CPL = 35
NU = 2.0e9
SHELL_M = 0.030
FP_LIST = (0.0, 4.0, 6.0, 8.0, 9.5, 12.0)


class InflatedDrone:
    """无人机向外膨胀 inflate 米（PEC 外边界锚点用）。"""

    def __init__(self, model, inflate):
        self.model = model
        self.inflate = inflate
        self.max_radius = model.max_radius + inflate

    def sample(self, xx, yy, yaw_deg=0.0):
        out = np.zeros(np.broadcast(xx, yy).shape, dtype=bool)
        d = self.inflate
        for dx in (-d, 0.0, d):
            for dy in (-d, 0.0, d):
                out |= self.model.sample(xx + dx, yy + dy, yaw_deg=yaw_deg)
        return out


def mono_db(res):
    phi = res["phi_deg"]
    i = int(np.argmin(np.abs(phi - 180.0)))
    return 10.0 * np.log10(res["sigma_fdtd"][F][i])


def main():
    model = DroneModel()
    ds = 3e8 / (F * CPL)
    nsteps = int(2.0 * (2 * (12 + 45 + int(model.max_radius / ds) + 8 + 5))
                 / 0.99) + 80
    print("网格 ds=%.2f mm, 壳厚 %d cells, nsteps=%d"
          % (ds * 1e3, int(SHELL_M / ds), nsteps))

    rcs = {}
    cache_path = os.path.join(DATADIR, "drone_plasma_shell.json")
    use_cache = False
    if os.path.exists(cache_path):
        with open(cache_path, encoding="utf-8") as fh:
            cached = json.load(fh)
        if all(str(k) in cached["shell_rcs_db"] for k in FP_LIST if k > 0):
            rcs["bare"] = cached["bare_db"]
            rcs["opaque"] = cached["opaque_pec_db"]
            for k in FP_LIST:
                rcs[k] = cached["shell_rcs_db"][str(k)]
            use_cache = True
            print("使用缓存 FDTD 结果（裸机 %.2f, 不透明壳 %.2f）"
                  % (rcs["bare"], rcs["opaque"]))
    if not use_cache:
        rcs["bare"] = mono_db(simulate_cylinder_rcs(
            radius=model.max_radius, f_peak=F, freqs=(F,),
            cells_per_lambda=CPL, nsteps=nsteps,
            target_geometry=model, target_yaw=0.0, pec=True))
        rcs["opaque"] = mono_db(simulate_cylinder_rcs(
            radius=InflatedDrone(model, SHELL_M).max_radius, f_peak=F,
            freqs=(F,), cells_per_lambda=CPL, nsteps=nsteps,
            target_geometry=InflatedDrone(model, SHELL_M), target_yaw=0.0,
            pec=True))
        for fp in FP_LIST:
            if fp == 0.0:
                rcs[fp] = rcs["bare"]
                continue
            rcs[fp] = mono_db(simulate_cylinder_rcs(
                radius=model.max_radius, f_peak=F, freqs=(F,),
                cells_per_lambda=CPL, nsteps=nsteps,
                target_geometry=model, target_yaw=0.0, pec=False,
                plasma_omega_p=2.0 * np.pi * fp * 1e9,
                plasma_nu=2.0 * np.pi * NU,
                plasma_shell_cells=int(SHELL_M / ds)))
            print("fp=%4.1f GHz -> RCS %.2f dB·m" % (fp, rcs[fp]))
        print("裸机 %.2f, 不透明壳(PEC外边界) %.2f"
              % (rcs["bare"], rcs["opaque"]))
        with open(cache_path, "w", encoding="utf-8") as fh:
            json.dump(dict(f_hz=F, nu_hz=NU, shell_m=SHELL_M,
                           cells_per_lambda=CPL, nsteps=nsteps,
                           bare_db=rcs["bare"],
                           opaque_pec_db=rcs["opaque"],
                           shell_rcs_db={str(k): v
                                         for k, v in rcs.items()
                                         if k not in ("bare", "opaque")}),
                      fh, ensure_ascii=False, indent=2)
        print("已缓存 data/drone_plasma_shell.json")

    fps = [f for f in FP_LIST if f > 0]
    an_ref = [rcs["bare"] + round_trip_atten_db(F, fp * 1e9, NU,
                                                SHELL_M) for fp in fps]

    fig, ax = plt.subplots(figsize=(8.0, 5.0))
    ax.plot([0, 12], [rcs["bare"]] * 2, "--", color="#1f77b4", lw=1.2,
            label="裸机锚点 %.1f dB·m" % rcs["bare"])
    ax.plot([0, 12], [rcs["opaque"]] * 2, "--", color="#2ca02c", lw=1.2,
            label="不透明壳锚点(PEC外边界) %.1f dB·m" % rcs["opaque"])
    ax.plot(fps, an_ref, ":", color="#888888", lw=1.4,
            label="解析平板T²参考（裸机×|T|⁴）")
    ax.plot(fps, [rcs[f] for f in fps], "o-", lw=1.6, color="#d62728",
            label="FDTD 共形壳（全波）")
    ax.set_xlabel("等离子体频率 fp (GHz)")
    ax.set_ylabel("单站 RCS (dB·m)")
    ax.set_title("FDTD 共形等离子体壳包覆无人机 RCS @ 6 GHz"
                 "（ν=2 GHz，壳厚 3 cm）")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig34_drone_plasma_shell.png"),
                dpi=int(os.environ.get("EMVISION_FIG_DPI", "150")), bbox_inches="tight")
    plt.close(fig)
    print("已保存 figures/fig34_drone_plasma_shell.png")


if __name__ == "__main__":
    main()
