# -*- coding: utf-8 -*-
"""纯 NumPy 实现的圆柱贝塞尔函数 J_n / Y_n（不依赖 SciPy）。

用途：为 PEC 圆柱体二维 Mie 级数解析解提供 J_n、Y_n 与 H_n^(1)。
方法：
  - J_n(x)：Miller 下递推（数值上稳定），x 较小时改用幂级数；
  - Y_0、Y_1：积分表示 + Gauss-Legendre 数值积分；
  - Y_n(n>=2)：由 Y_0、Y_1 上递推（对 Y 稳定）。
"""

import math

import numpy as np

EULER_GAMMA = 0.57721566490153286060651209


def _simpson(f, a, b, n):
    """向量化复合 Simpson 积分 ∫_a^b f(x) dx（n 为偶数区间数）。"""
    x = np.linspace(a, b, n + 1)
    y = np.asarray(f(x), dtype=float)
    h = (b - a) / n
    s = y[0] + y[-1] + 4.0 * np.sum(y[1:-1:2]) + 2.0 * np.sum(y[2:-2:2])
    return h * s / 3.0


def _j_series(n_max, x):
    """小参数 x 时用幂级数求 J_0..J_nmax：
    J_n(x) = Σ_k (-1)^k (x/2)^(2k+n) / (k! (k+n)!)
    """
    out = np.zeros(n_max + 1)
    kmax = 60
    half = x / 2.0
    for k in range(kmax):
        fk = math.factorial(k)
        for n in range(n_max + 1):
            term = half ** (2 * k + n) / (fk * math.factorial(k + n))
            out[n] += (-1.0) ** k * term
    return out


def _j_miller(n_max, x):
    """Miller 下递推求 J_0..J_nmax（对大参数稳定）。"""
    nstart = n_max + 40
    j = np.zeros(nstart + 2)
    j[nstart] = 0.0
    j[nstart - 1] = 1e-300
    for n in range(nstart - 1, 0, -1):
        j[n - 1] = (2.0 * n / x) * j[n] - j[n + 1]
    # 用 J_0 + 2 Σ J_{2k} = 1 归一化
    s = j[0] + 2.0 * np.sum(j[2:nstart + 1:2])
    return j[:n_max + 1] / s


def bessel_jn(n_max, x):
    """返回 J_0(x)..J_nmax(x) 数组。"""
    x = float(x)
    if x < 0:
        raise ValueError("x 必须非负")
    if x == 0:
        out = np.zeros(n_max + 1)
        out[0] = 1.0
        return out
    if x < 1.0:
        return _j_series(n_max, x)
    return _j_miller(n_max, x)


def _y0y1(x):
    """积分表示求 Y_0(x)、Y_1(x)：
    Y_n(x) = (1/π)∫_0^π sin(x sinθ - nθ) dθ
           - (1/π)∫_0^∞ [e^{nt} + (-1)^n e^{-nt}] e^{-x sinh t} dt
    第二项代换 u = sinh t 后数值积分。
    """
    a0 = _simpson(lambda th: np.sin(x * np.sin(th)), 0.0, np.pi, 40000)
    a1 = _simpson(lambda th: np.sin(x * np.sin(th) - th), 0.0, np.pi, 40000)
    u_max = 45.0 / max(x, 1e-9)
    b0 = _simpson(lambda u: np.exp(-x * u) / np.sqrt(1.0 + u * u), 0.0, u_max, 400000)
    b1 = _simpson(lambda u: u * np.exp(-x * u) / np.sqrt(1.0 + u * u), 0.0, u_max, 400000)
    return a0 / np.pi - 2.0 * b0 / np.pi, a1 / np.pi - 2.0 * b1 / np.pi


def bessel_yn(n_max, x):
    """返回 Y_0(x)..Y_nmax(x) 数组（Y 的上递推数值稳定）。"""
    x = float(x)
    if x <= 0:
        raise ValueError("x 必须大于 0")
    y0, y1 = _y0y1(x)
    out = np.zeros(n_max + 1)
    out[0] = y0
    if n_max >= 1:
        out[1] = y1
    for n in range(1, n_max):
        out[n + 1] = (2.0 * n / x) * out[n] - out[n - 1]
    return out


def bessel_hn1(n_max, x):
    """返回 H_n^(1)(x) = J_n(x) + i Y_n(x)，n=0..n_max。"""
    return bessel_jn(n_max, x) + 1j * bessel_yn(n_max, x)


def _simpson_complex(f, a, b, n):
    """向量化复合 Simpson 积分（复值被积函数，实自变量）。"""
    x = np.linspace(a, b, n + 1)
    y = np.asarray(f(x))
    h = (b - a) / n
    s = y[0] + y[-1] + 4.0 * np.sum(y[1:-1:2], axis=0) \
        + 2.0 * np.sum(y[2:-2:2], axis=0)
    return h * s / 3.0


def bessel_jn_complex(n_max, z):
    """复参数 J_0(z)..J_nmax(z)，幂级数展开（|z| 适中时收敛良好）。

    J_n(z) = Σ_k (-1)^k (z/2)^(2k+n) / (k! (k+n)!)
    用递推逐项累加，避免大阶乘中间量溢出：
      term_{k+1} = term_k · (-(z/2)^2) / ((k+1)(k+n+1))
    """
    z = complex(z)
    n_max = int(n_max)
    az = abs(z)
    half = z / 2.0
    half2 = half * half
    n = np.arange(n_max + 1, dtype=float)
    # k=0 项：term_0(n) = (z/2)^n / n!（用递推计算，避免大阶乘）
    pows = np.empty(n_max + 1, dtype=complex)
    pows[0] = 1.0 + 0.0j
    for nn in range(1, n_max + 1):
        pows[nn] = pows[nn - 1] * half / nn
    out = pows.copy()
    term = pows.copy()
    # k > (e|z|+n)/2 后项快速衰减；给足裕量
    kmax = int(1.5 * az + 0.5 * n_max + 60)
    kmax = min(kmax, 2000)
    for k in range(1, kmax + 1):
        term = -term * half2 / (k * (k + n))
        out += term
    return out


def bessel_yn_complex(n_max, z):
    """复参数 Y_0(z)..Y_nmax(z)，要求 Re(z) > 0。

    用积分表示求 Y_0、Y_1，再上递推（对 Y 稳定）：
      Y_n(z) = (1/π)∫_0^π sin(z sinθ - nθ)dθ
             - (1/π)∫_0^∞ [e^{nt}+(-1)^n e^{-nt}] e^{-z sinh t} dt
    """
    z = complex(z)
    if z.real <= 0:
        raise ValueError("积分表示要求 Re(z) > 0")
    a0 = _simpson_complex(lambda th: np.sin(z * np.sin(th)), 0.0, np.pi, 40000)
    a1 = _simpson_complex(lambda th: np.sin(z * np.sin(th) - th), 0.0,
                          np.pi, 40000)
    u_max = 45.0 / z.real
    b0 = _simpson_complex(lambda u: np.exp(-z * u) / np.sqrt(1.0 + u * u),
                          0.0, u_max, 200000)
    b1 = _simpson_complex(lambda u: u * np.exp(-z * u) / np.sqrt(1.0 + u * u),
                          0.0, u_max, 200000)
    y0 = a0 / np.pi - 2.0 * b0 / np.pi
    y1 = a1 / np.pi - 2.0 * b1 / np.pi
    out = np.zeros(n_max + 1, dtype=complex)
    out[0] = y0
    if n_max >= 1:
        out[1] = y1
    for n in range(1, n_max):
        out[n + 1] = (2.0 * n / z) * out[n] - out[n - 1]
    return out
