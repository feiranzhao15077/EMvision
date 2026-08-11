# -*- coding: utf-8 -*-
"""拟合 FDTD 入射波的实际波数（顶部水平段 E 相位 vs x）。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0
from src.fdtd2d import simulate_cylinder_rcs


def main():
    radius, f = 0.10, 3e9
    re_ = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520, pec=False)
    info = re_["info"]
    ic, jc, ds = info["ic"], info["jc"], info["ds"]
    xc, yc = re_["xc"], re_["yc"]
    ic0, ic1, jc0, jc1 = info["ic0"], info["ic1"], info["jc0"], info["jc1"]
    Mxcoef = []
    for _ in range(2 * (jc1 - jc0 + 1)):
        Mxcoef.append(0.0)
    for i in range(ic0 + 1, ic1):
        Mxcoef.append(-1.0)
    for i in range(ic0 + 1, ic1):
        Mxcoef.append(1.0)
    Mxcoef = np.array(Mxcoef)
    einc = re_["E_inc_ph"][0]
    E_fd = re_["Mx_ph"][:, 0] / np.where(Mxcoef != 0, Mxcoef, 1) / einc

    # 顶部水平段单元（Mx=-1 的区域）
    nvert = 2 * (jc1 - jc0 + 1)
    top = np.arange(nvert + 1, nvert + (ic1 - ic0 - 1))
    x = xc[top]
    ph = np.unwrap(np.angle(E_fd[top]))
    print("顶部段 x 范围: %.3f .. %.3f m" % (x.min(), x.max()))
    # 线性拟合 phase = a + b*x
    A = np.vstack([np.ones_like(x), x]).T
    b, a = np.linalg.lstsq(A, ph, rcond=None)[0]
    k_analytic = 2 * np.pi * f / C0
    print("拟合相位斜率 b = %.3f rad/m (解析 -k = %.3f)" % (b, -k_analytic))
    print("残差 std: %.4f rad" % np.std(ph - (a + b * x)))


if __name__ == "__main__":
    main()
