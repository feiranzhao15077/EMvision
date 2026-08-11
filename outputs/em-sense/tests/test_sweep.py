# -*- coding: utf-8 -*-
"""等离子体鞘套参数扫描的物理自洽性测试（三区规律）。"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.fdtd2d import simulate_cylinder_rcs

F_INC = 6.0e9
CORE_R = 0.05
SHELL_R = 0.10
CPL = 45


def _mono_db(res):
    phi = res["phi_deg"]
    i = int(np.argmin(np.abs(phi - 180.0)))
    return 10.0 * np.log10(res["sigma_fdtd"][F_INC][i])


def _sheath(fp_ghz, nu_ghz):
    res = simulate_cylinder_rcs(
        radius=SHELL_R, f_peak=F_INC, freqs=(F_INC,),
        cells_per_lambda=CPL, nsteps=780, pec=False,
        plasma_omega_p=2.0 * np.pi * fp_ghz * 1e9,
        plasma_nu=2.0 * np.pi * nu_ghz * 1e9,
        plasma_region="shell", plasma_core_radius=CORE_R,
    )
    return _mono_db(res)


def _bare():
    res = simulate_cylinder_rcs(
        radius=CORE_R, f_peak=F_INC, freqs=(F_INC,),
        cells_per_lambda=CPL, nsteps=780, pec=True,
    )
    return _mono_db(res)


def test_sheath_three_regimes():
    """三区规律：fp<f 近透明；fp≈f 强吸收凹陷；fp>f 反射主导增强。"""
    bare = _bare()
    r_transparent = _sheath(2.0, 0.2)   # fp < f，近透明
    r_dip = _sheath(4.0, 8.0)           # fp≈f 且高碰撞：强吸收
    r_reflective = _sheath(8.0, 0.2)    # fp > f 低碰撞：反射主导

    # 透明区应接近裸目标（±3 dB 内）
    assert abs(r_transparent - bare) < 3.0, (r_transparent, bare)
    # 截止吸收区应显著低于裸目标（>10 dB 抑制）
    assert r_dip < bare - 10.0, (r_dip, bare)
    # 反射主导区应高于裸目标（>3 dB 增强）
    assert r_reflective > bare + 3.0, (r_reflective, bare)


if __name__ == "__main__":
    test_sheath_three_regimes()
    print("sweep tests passed")
