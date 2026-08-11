# -*- coding: utf-8 -*-
"""系统测试 NFFF 远场合成式的符号/相位约定。"""

import itertools
import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs
from src.mie_cylinder import mie_pec_cylinder_rcs


def synthesize(J_ph, Mx_ph, My_ph, E_inc_ph, xc, yc, ds, f, phi, ja, mb, es):
    k = 2.0 * np.pi * f / C0
    phase = np.exp(es * 1j * k * (xc[:, None] * np.cos(phi)[None, :]
                                  + yc[:, None] * np.sin(phi)[None, :]))
    I = np.sum(
        (
            ja * J_ph[:, 0, None]
            + mb * (
                Mx_ph[:, 0, None] * np.sin(phi)[None, :]
                - My_ph[:, 0, None] * np.cos(phi)[None, :]
            ) / ETA0
        ) * phase * ds,
        axis=0,
    )
    return (k / 4.0) * ETA0 ** 2 * np.abs(I) ** 2 / np.abs(E_inc_ph[0]) ** 2


def main():
    phi = np.deg2rad(np.linspace(0.0, 360.0, 721))
    phi_deg = np.degrees(phi)

    # 空场仿真：没有目标时，等效电流积分应为 0
    r0 = simulate_cylinder_rcs(radius=0.10, freqs=(3e9,), nsteps=520, pec=False)
    # 圆柱仿真：应与 Mie 一致
    r1 = simulate_cylinder_rcs(radius=0.10, freqs=(3e9,), nsteps=520)
    k0a = 2.0 * np.pi * 3e9 / C0 * 0.10
    mie = mie_pec_cylinder_rcs(k0a, phi_deg, radius=0.10)

    variants = [(ja, mb, es)
                for ja, mb, es in itertools.product([1.0, -1.0, 1j, -1j],
                                                    [1.0, -1.0], [1.0, -1.0])]
    print(f"{'ja':>5} {'mb':>4} {'es':>4} | 空场 max(dB) | 圆柱 mean|err|(dB) | 圆柱 median")
    best = None
    for ja, mb, es in variants:
        s_empty = synthesize(r0["J_ph"], r0["Mx_ph"], r0["My_ph"], r0["E_inc_ph"],
                             r0["xc"], r0["yc"], r0["info"]["ds"], 3e9, phi, ja, mb, es)
        e_db = float(np.max(10 * np.log10(np.maximum(s_empty, 1e-30))))
        s_cyl = synthesize(r1["J_ph"], r1["Mx_ph"], r1["My_ph"], r1["E_inc_ph"],
                           r1["xc"], r1["yc"], r1["info"]["ds"], 3e9, phi, ja, mb, es)
        err = np.abs(10 * np.log10(s_cyl / mie))
        mean_e, med_e = float(np.mean(err)), float(np.median(err))
        tag = ""
        if e_db < -20 and med_e < 2.0:
            tag = "  <== 候选"
            if best is None or (e_db, med_e) < best[0]:
                best = ((e_db, med_e), (ja, mb, es))
        print(f"{ja!s:>5} {mb:>4} {es:>4} | {e_db:13.2f} | {mean_e:15.2f} | {med_e:.2f}{tag}")
    print("\n最佳候选:", best)


if __name__ == "__main__":
    main()
