# -*- coding: utf-8 -*-
"""Parseval 检验：∫|f|² 应等于 2πΣ|c_n|²，以及 RCS 积分对比。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.bessel import bessel_jn, bessel_yn


def main():
    k0a, a = 6.283, 0.10
    n_max = int(k0a + 10 * np.sqrt(k0a) + 15)
    jn = bessel_jn(n_max, k0a)
    yn = bessel_yn(n_max, k0a)
    cn = -jn / (jn + 1j * yn)

    phi = np.linspace(0, 2 * np.pi, 20001)
    n1 = np.arange(1, n_max + 1)[:, None]
    f = cn[0] + 2 * np.sum(cn[1:, None] * np.cos(n1 * phi[None, :]), axis=0)
    I_f2 = np.trapezoid(np.abs(f) ** 2, phi)
    S_all = np.abs(cn[0]) ** 2 + 2 * np.sum(np.abs(cn[1:]) ** 2)
    print("Integral|f|^2 =", I_f2, " 2pi*sum_all =", 2 * np.pi * S_all)
    print("ratio =", I_f2 / (2 * np.pi * S_all))

    sigma = (4.0 / k0a) * np.abs(f) ** 2
    print("integral sigma dphi =", np.trapezoid(sigma, phi) * a, " m")
    print("(8pi/k0)*sum_all   =", (8 * np.pi / (k0a / a)) * S_all, " m")
    print("|c0| %.4f |c1| %.4f |c5| %.4f |c10| %.4f"
          % (abs(cn[0]), abs(cn[1]), abs(cn[5]), abs(cn[10])))


if __name__ == "__main__":
    main()
