# -*- coding: utf-8 -*-
"""复参数贝塞尔函数验证：Wronskian、实参数一致性、渐近。"""

import sys

import numpy as np

sys.path.insert(0, r"C:\Users\15077\Documents\Codex\2026-08-08\zh-2\outputs\em-sense")

from src.bessel import (bessel_jn, bessel_yn, bessel_jn_complex,
                        bessel_yn_complex)


def main():
    print("1) 与实参数函数一致性（z 为实数时）：")
    for z in (1.0, 3.0, 8.0):
        n_max = 12
        dj = np.max(np.abs(bessel_jn_complex(n_max, z) - bessel_jn(n_max, z)))
        dy = np.max(np.abs(bessel_yn_complex(n_max, z) - bessel_yn(n_max, z)))
        print("  z=%.1f: ΔJ=%.2e  ΔY=%.2e" % (z, dj, dy))

    print("2) Wronskian J_1 Y_0 - J_0 Y_1 = 2/(πz)：")
    for z in (2.0 + 1.0j, 8.0 + 2.0j, 5.0 + 0.3j):
        j0, j1 = bessel_jn_complex(1, z)
        y0, y1 = bessel_yn_complex(1, z)
        w = j1 * y0 - j0 * y1
        ref = 2.0 / (np.pi * z)
        print("  z=%s: 残差=%.2e" % (z, abs(w - ref)))

    print("3) 大参数渐近 Y_n(z) ≈ sqrt(2/(πz)) sin(z - nπ/2 - π/4)：")
    z = 30.0 + 5.0j
    y = bessel_yn_complex(2, z)
    asy = np.sqrt(2.0 / (np.pi * z)) * np.sin(z - np.pi / 4)
    print("  Y_0(30+5i) =", y[0], " 渐近 =", asy, " 相对差 =",
          abs(y[0] - asy) / abs(y[0]))

    print("4) 小参数渐近 Y_0(z) ≈ (2/π)(ln(z/2)+γ)：")
    z = 0.05 + 0.05j
    y0 = bessel_yn_complex(1, z)[0]
    asy = (2.0 / np.pi) * (np.log(z / 2) + 0.5772156649015329)
    print("  Y_0(%s) = %s  渐近 = %s  相对差 = %.3f"
          % (z, y0, asy, abs(y0 - asy) / abs(y0)))


if __name__ == "__main__":
    main()
