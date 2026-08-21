# -*- coding: utf-8 -*-
"""双层球 Mie：PEC 核 + 均匀壳（介质/等离子体，复折射率），纯 NumPy。

解析锚点：openEMS 3D 共形壳球交叉验证（fig48）的精确参照。
约定与 src/mie3d.py、src/fdtd_plasma.py 一致（e^{-iωt}，远场
E_s = S(θ)·e^{ikr}/(kr)），RCS 与约定无关。

几何：PEC 核（半径 a）+ 壳（外径 b，复折射率 m=sqrt(εr)），外介质真空。
壳内径向函数 F(z)=ψ(z)+c·z·y_n(z)（ψ=z·j_n，χ̃=z·y_n）。
PEC 芯边界（切向电场为零）：TE → F(a)=0；TM → F'(a)=0。
外层匹配沿用 Bohren-Huffman 形式，D 换成芯加载对数导数：

  a_n = [ (D_tm/m + n/y) ψ_n(y) − ψ_{n−1}(y) ]
        / [ (D_tm/m + n/y) ξ_n(y) − ξ_{n−1}(y) ]
  b_n = [ (m·D_te + n/y) ψ_n(y) − ψ_{n−1}(y) ]
        / [ (m·D_te + n/y) ξ_n(y) − ξ_{n−1}(y) ]

其中 x=k0·a, y=k0·b，u_a=m·x, u_b=m·y；
  D_tm = G'(u_b)/G(u_b)，G=ψ+c_tm·χ̃，c_tm=−ψ'(u_a)/χ̃'(u_a)；
  D_te = F'(u_b)/F(u_b)，F=ψ+c_te·χ̃，c_te=−ψ(u_a)/χ̃(u_a)。

自校验：
  - m=1（真空壳）与 b→a（零厚壳）必须退化为 PEC 球（src/mie3d.py）；
  - 有耗壳（Im εr>0）满足 C_ext ≥ C_sca（能量守恒）。
"""

import numpy as np

from .fdtd_plasma import plasma_eps_r


def _spherical_h1(nmax, z):
    """球面 h_n^(1)(z)，n=0..nmax（复参数，闭式起点 + 上递推）。

    h_0^(1) = −i·e^{iz}/z；h_1^(1) = −e^{iz}(1/z + i/z²)。
    Im(z)>0 时上递推稳定（衰逝波）。
    """
    z = complex(z)
    h = np.empty(nmax + 1, dtype=complex)
    ez = np.exp(1j * z)
    h[0] = -1j * ez / z
    if nmax >= 1:
        h[1] = -ez * (1.0 / z + 1j / z ** 2)
    for n in range(1, nmax):
        h[n + 1] = (2 * n + 1) / z * h[n] - h[n - 1]
    return h


def _spherical_jn_series(nmax, z):
    """球面 j_n(z)，n=0..nmax（幂级数，全平面收敛）：
    j_n(z) = z^n Σ_k (−1)^k (z²/2)^k / (k!·(2n+2k+1)!!)。"""
    z = complex(z)
    n = np.arange(nmax + 1, dtype=float)
    out = np.zeros(nmax + 1, dtype=complex)
    # k=0 项：t0(n) = z^n/(2n+1)!!，递推 t0(n+1)=t0(n)·z/(2n+3)
    t0 = np.empty(nmax + 1, dtype=complex)
    t0[0] = 1.0 + 0.0j
    for nn in range(1, nmax + 1):
        t0[nn] = t0[nn - 1] * z / (2 * nn + 1)
    term = t0.copy()
    out += term
    half_z2 = z * z / 2.0
    kmax = int(abs(z) * abs(z) / 4.0 + 80)
    kmax = min(kmax, 3000)
    for k in range(1, kmax + 1):
        term = -term * half_z2 / (k * (2.0 * n + 2.0 * k + 1.0))
        out += term
        if np.max(np.abs(term)) < 1e-300:
            break
    return out


def _spherical_jy(nmax, z):
    """球面 j_n、y_n（复参数）：j 用幂级数，h1=j+iy 闭式递推，
    y_n = −i·(h1_n − j_n)。"""
    jn = _spherical_jn_series(nmax, z)
    h1 = _spherical_h1(nmax, z)
    yn = -1j * (h1 - jn)
    return jn, yn


def _riccati(nmax, z):
    """ψ_n=z·j_n、χ̃_n=z·y_n 及其导数（复参数）。"""
    j, y = _spherical_jy(nmax + 1, z)
    psi = z * j[:nmax + 1]
    chi = z * y[:nmax + 1]
    n = np.arange(nmax + 1, dtype=float)
    # ψ'_n = ψ_{n-1} − (n/z)ψ_n（n>=1）；n=0：ψ_0=sin z, χ̃_0=−cos z
    psi_p = np.empty(nmax + 1, dtype=complex)
    chi_p = np.empty(nmax + 1, dtype=complex)
    psi_p[1:] = psi[:-1] - (n[1:] / z) * psi[1:]
    chi_p[1:] = chi[:-1] - (n[1:] / z) * chi[1:]
    psi_p[0] = np.cos(z)
    chi_p[0] = np.sin(z)
    return psi, chi, psi_p, chi_p


def coated_coeffs(k0, a, b, m, nmax=None):
    """PEC 核+壳 Mie 系数 a_n, b_n（n=1..nmax）。"""
    m = complex(m)
    x = k0 * a
    y = k0 * b
    ua = m * x
    ub = m * y
    if nmax is None:
        zmax = max(abs(y), abs(ub))
        nmax = int(zmax + 4.05 * zmax ** (1.0 / 3.0) + 2)
    nmax = max(nmax, 8)

    psi_a, chi_a, psi_p_a, chi_p_a = _riccati(nmax, ua)
    psi_b, chi_b, psi_p_b, chi_p_b = _riccati(nmax, ub)
    psi_y, _, psi_p_y, _ = _riccati(nmax + 1, y)
    # ξ_n(y) = z·h_n^(1)(y)
    xi_y = y * _spherical_h1(nmax + 1, y)
    xi_p_y = np.empty(nmax + 1, dtype=complex)
    n1 = np.arange(nmax + 1, dtype=float)
    xi_p_y[1:] = xi_y[:nmax] - (n1[1:] / y) * xi_y[1:nmax + 1]
    xi_p_y[0] = np.exp(1j * y)

    # 芯加载对数导数（壳内，r=a 处边界条件）
    c_te = -psi_a / chi_a
    c_tm = -psi_p_a / chi_p_a
    F = psi_b + c_te * chi_b
    G = psi_b + c_tm * chi_b
    Fp = psi_p_b + c_te * chi_p_b
    Gp = psi_p_b + c_tm * chi_p_b
    d_te = Fp / F
    d_tm = Gp / G

    n = np.arange(1, nmax + 1, dtype=float)
    # 外层匹配（B&H 形式，D → 芯加载）
    a_num = (d_tm[1:] / m + n / y) * psi_y[1:nmax + 1] - psi_y[:nmax]
    a_den = (d_tm[1:] / m + n / y) * xi_y[1:nmax + 1] - xi_y[:nmax]
    b_num = (m * d_te[1:] + n / y) * psi_y[1:nmax + 1] - psi_y[:nmax]
    b_den = (m * d_te[1:] + n / y) * xi_y[1:nmax + 1] - xi_y[:nmax]
    return a_num / a_den, b_num / b_den


def coated_backscatter_sigma(k0, a, b, m):
    """PEC 核+壳背向 RCS [m²]（σ = (4π/k0²)|S(π)|²）。"""
    a_n, b_n = coated_coeffs(k0, a, b, m)
    n = np.arange(1, len(a_n) + 1)
    S = 0.5 * np.sum((2 * n + 1) * (-1.0) ** n * (a_n - b_n))
    return (4.0 * np.pi / k0 ** 2) * abs(S) ** 2


def coated_cross_sections(k0, a, b, m):
    """返回 (C_sca, C_ext) [m²]。有耗壳应满足 C_ext ≥ C_sca。"""
    a_n, b_n = coated_coeffs(k0, a, b, m)
    n = np.arange(1, len(a_n) + 1)
    c_sca = (2.0 * np.pi / k0 ** 2) * np.sum(
        (2 * n + 1) * (abs(a_n) ** 2 + abs(b_n) ** 2))
    s0 = 0.5 * np.sum((2 * n + 1) * (a_n + b_n))
    c_ext = (4.0 * np.pi / k0 ** 2) * np.real(s0)
    return c_sca, c_ext


def plasma_shell_sigma(f, a, b, fp_ghz, nu_ghz):
    """Drude 等离子体壳球背向 RCS [m²]（与项目 plasma_eps_r 同约定）。"""
    omega = 2.0 * np.pi * f
    er = plasma_eps_r(omega, 2.0 * np.pi * fp_ghz * 1e9,
                      2.0 * np.pi * nu_ghz * 1e9)
    m = np.sqrt(er)
    k0 = omega / 299792458.0
    return coated_backscatter_sigma(k0, a, b, m)
