# -*- coding: utf-8 -*-
"""近场验证：FDTD 散射近场 vs Mie 近场解析解（逐点对比）。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_near_field


def main():
    radius = 0.10
    f = 3e9
    res_total = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520)
    res_empty = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520, pec=False)
    info = res_total["info"]
    ic, jc, r_cells, ds = info["ic"], info["jc"], info["r_cells"], info["ds"]

    Jt, Mxt, Myt = res_total["J_ph"][:, 0], res_total["Mx_ph"][:, 0], res_total["My_ph"][:, 0]
    Je, Mxe, Mye = res_empty["J_ph"][:, 0], res_empty["Mx_ph"][:, 0], res_empty["My_ph"][:, 0]
    Jsc, Mxsc, Mysc = Jt - Je, Mxt - Mxe, Myt - Mye

    # 每个轮廓单元的坐标与 Ez 采样（近似取 M/E 系数对应的位置）
    xc, yc = res_total["xc"], res_total["yc"]
    Jc_, Mxc_, Myc_ = None, None, None
    # 重新构造系数（与 fdtd2d 相同）
    Jcoef, Mxcoef, Mycoef = [], [], []
    ic0, ic1, jc0, jc1 = info["ic0"], info["ic1"], info["jc0"], info["jc1"]
    for j in range(jc0, jc1 + 1):
        Jcoef.append(1.0); Mxcoef.append(0.0); Mycoef.append(1.0)
    for j in range(jc0, jc1 + 1):
        Jcoef.append(-1.0); Mxcoef.append(0.0); Mycoef.append(-1.0)
    for i in range(ic0 + 1, ic1):
        Jcoef.append(-1.0); Mxcoef.append(-1.0); Mycoef.append(0.0)
    for i in range(ic0 + 1, ic1):
        Jcoef.append(1.0); Mxcoef.append(1.0); Mycoef.append(0.0)
    Jcoef = np.array(Jcoef); Mxcoef = np.array(Mxcoef); Mycoef = np.array(Mycoef)

    # 轮廓处 Ez 散射场幅度：垂直段 M_y=±E_z，水平段 M_x=±E_z
    ez_sc_ph = np.where(
        np.abs(Mycoef) > 0,
        Mysc / np.where(Mycoef != 0, Mycoef, 1),
        Mxsc / np.where(Mxcoef != 0, Mxcoef, 1),
    )

    einc = abs(res_total["E_inc_ph"][0])
    fdtd_amp = np.abs(ez_sc_ph) / einc

    # Mie 近场：轮廓点在 Ez 插值位置（用单元坐标近似）
    k0a = 2.0 * np.pi * f / C0 * radius
    rho = np.hypot(xc - ic * ds, yc - jc * ds)
    k0rho = k0a / r_cells * rho / ds
    phi_deg = np.degrees(np.arctan2(yc - jc * ds, xc - ic * ds))
    mie_amp = np.array(
        [mie_pec_cylinder_near_field(k0a, [k0rho[c]], [phi_deg[c]])[0, 0]
         for c in range(len(k0rho))]
    )

    ratio = fdtd_amp / np.maximum(mie_amp, 1e-30)
    print(f"f={f/1e9:.1f} GHz, 轮廓单元数 {len(xc)}")
    print("FDTD/Mie 近场幅度比: mean %.3f  median %.3f  std %.3f  min %.3f  max %.3f"
          % (ratio.mean(), np.median(ratio), ratio.std(), ratio.min(), ratio.max()))
    err_db = np.abs(20 * np.log10(ratio))
    print("近场幅度误差(dB): mean %.2f  median %.2f  max %.2f" %
          (err_db.mean(), np.median(err_db), err_db.max()))
    for k in range(0, len(xc), max(1, len(xc) // 12)):
        print(f"  cell({round(xc[k]/ds)},{round(yc[k]/ds)}) x={xc[k]*1e3:.0f}mm y={yc[k]*1e3:.0f}mm: "
              f"FDTD={fdtd_amp[k]:.3e} Mie={mie_amp[k]:.3e}")


if __name__ == "__main__":
    main()
