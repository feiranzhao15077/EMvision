# -*- coding: utf-8 -*-
"""3D PEC 球 Mie 级数精确解（纯 NumPy）。

阶段 5（3D 高频散射）的解析锚点。时谐因子 e^{-iωt}，
远场约定 E_s = S(θ)·e^{ikr}/(kr)，则
    RCS:  σ(θ) = (4π/k²)|S(θ)|²
    背向: σ_back = (π/k²)|Σ_n (2n+1)(-1)^n (a_n - b_n)|²
自校验：PEC 无吸收，光学定理要求 C_ext = C_sca：
    C_sca/(πa²) = (2/ka²)·Σ(2n+1)(|a_n|²+|b_n|²)
    C_ext/(πa²) = (4/ka²)·Re S(0)，S(0) = (1/2)Σ(2n+1)(a_n+b_n)
"""

import numpy as np


def _sb_series(x, nmax):
    """j_n(x), y_n(x)，n=0..nmax，向上递推（x 为标量）。"""
    x = float(x)
    j = np.empty(nmax + 1)
    y = np.empty(nmax + 1)
    j[0] = np.sin(x) / x
    y[0] = -np.cos(x) / x
    if nmax >= 1:
        j[1] = np.sin(x) / x ** 2 - np.cos(x) / x
        y[1] = -np.cos(x) / x ** 2 - np.sin(x) / x
    for n in range(2, nmax + 1):
        j[n] = (2 * n - 1) / x * j[n - 1] - j[n - 2]
        y[n] = (2 * n - 1) / x * y[n - 1] - y[n - 2]
    return j, y


def mie_pec_coeffs(ka, nmax=None):
    """PEC 球 Mie 系数 a_n, b_n（介质公式 m→∞ 极限）。

    返回数组 a[0..nmax-1] 对应 n=1..nmax。
    """
    if nmax is None:
        nmax = max(8, int(ka + 4.05 * ka ** (1.0 / 3.0) + 2))
    x = float(ka)
    j, y = _sb_series(x, nmax + 2)
    h = j + 1j * y
    psi = x * j
    xi = x * h
    psi_p = np.empty(nmax + 1)
    xi_p = np.empty(nmax + 1, dtype=complex)
    for n in range(1, nmax + 1):
        psi_p[n] = x * j[n - 1] - n * j[n]
        xi_p[n] = x * h[n - 1] - n * h[n]
    a = psi_p[1:] / xi_p[1:]
    b = psi[1:nmax + 1] / xi[1:nmax + 1]
    return a, b


def backscatter_sigma(ka, radius=1.0):
    """PEC 球背向 RCS [m²]。"""
    a, b = mie_pec_coeffs(ka)
    n = np.arange(1, len(a) + 1)
    S = 0.5 * np.sum((2 * n + 1) * (-1.0) ** n * (a - b))
    k = ka / radius
    return (4.0 * np.pi / k ** 2) * abs(S) ** 2


def cross_sections(ka, radius=1.0):
    """返回 (C_sca, C_ext) [m²]。PEC 无吸收，二者应相等。"""
    a, b = mie_pec_coeffs(ka)
    n = np.arange(1, len(a) + 1)
    c_sca = (2.0 * np.pi / ka ** 2) * np.sum(
        (2 * n + 1) * (abs(a) ** 2 + abs(b) ** 2)) * radius ** 2
    s0 = 0.5 * np.sum((2 * n + 1) * (a + b))
    k = ka / radius
    c_ext = (4.0 * np.pi / k ** 2) * np.real(s0)
    return c_sca, c_ext
