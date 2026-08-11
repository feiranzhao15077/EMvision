# -*- coding: utf-8 -*-
"""单点符号检查：FDTD 入射 E/H 与解析解的关系。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.constants import C0, ETA0
from src.fdtd2d import simulate_cylinder_rcs


def main():
    radius, f = 0.10, 3e9
    re_ = simulate_cylinder_rcs(radius=radius, freqs=(f,), nsteps=520, pec=False)
    info = re_["info"]
    ic, jc, ds = info["ic"], info["jc"], info["ds"]
    xc, yc = re_["xc"], re_["yc"]
    ic0, ic1, jc0, jc1 = info["ic0"], info["ic1"], info["jc0"], info["jc1"]

    # 单元 0 = 右竖边第一点
    c = 0
    print("cell 0:", round(xc[c] / ds), round(yc[c] / ds), "右竖边, Jc=+1, Myc=+1")
    einc = re_["E_inc_ph"][0]
    E_fd = re_["My_ph"][c, 0] / einc          # M_y = +E_z
    H_fd = re_["J_ph"][c, 0] / einc           # J_z = +H_y
    k = 2 * np.pi * f / C0
    x = xc[c]
    print("FDTD: E = %.4f∠%.3f   H = %.4f∠%.3f" % (abs(E_fd), np.angle(E_fd),
                                                   abs(H_fd), np.angle(H_fd)))
    print("解析(DFT 相位量, +x 行波): E ∝ e^{-ikx} = ∠%.3f   H = -E/η0" % (-k * x % (2 * np.pi) - 2 * np.pi))
    print("H/E 相位差 (FDTD): %.3f rad (物理应为 -π)" % np.angle(H_fd / E_fd))
    print("E 幅度比 |E_fd|/1: %.3f ; H 幅度比 |H_fd|·η0: %.3f" % (abs(E_fd), abs(H_fd) * ETA0))


if __name__ == "__main__":
    main()
