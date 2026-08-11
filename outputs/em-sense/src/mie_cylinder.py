# -*- coding: utf-8 -*-
"""PEC 圆柱体二维 Mie 级数解析解（TMz 平面波入射）。

用于验证 FDTD 仿真得到的双站 RCS。

公式（时间约定 e^{-iωt}，n 取所有整数）：
  E_z^scat = E0 Σ_n i^n c_n H_n^(1)(k0ρ) e^{inφ}
  c_n = -J_n(k0a) / H_n^(1)(k0a)，且 c_{-n} = c_n
  利用正负阶配对：f(φ) = Σ_n c_n e^{inφ} = c_0 + 2 Σ_{n>=1} c_n cos(nφ)
  二维单位长度 RCS：σ(φ) = (4/k0) |f(φ)|^2
"""

import numpy as np

from .bessel import bessel_jn, bessel_yn, bessel_jn_complex


def mie_pec_cylinder_rcs(k0a, phi_deg, radius=1.0):
    """PEC 圆柱体（TMz）双站 RCS，单位：米（每单位长度）。

    参数
    ----
    k0a : float
        电尺寸 k0 * a（a 为圆柱半径）。
    phi_deg : array_like
        观察方位角（度），0 为 +x 方向（前向），180 为背向。
    radius : float
        圆柱半径（米）。σ = (4/k0)|f|^2 = (4·radius/k0a)|f|^2。
    """
    x = float(k0a)
    n_max = int(x + 10.0 * np.sqrt(x) + 15)
    jn = bessel_jn(n_max, x)
    yn = bessel_yn(n_max, x)
    hn = jn + 1j * yn
    cn = -jn / hn
    phi = np.deg2rad(np.asarray(phi_deg, dtype=float))
    n1 = np.arange(1, n_max + 1)[:, None]
    # 正负阶配对：f = c0 + 2 Σ_{n>=1} c_n cos(nφ)
    f = cn[0] + 2.0 * np.sum(
        cn[1:, None] * np.cos(n1 * phi[None, :]), axis=0
    )
    return (4.0 * radius / x) * np.abs(f) ** 2


def mie_pec_cylinder_near_field(k0a, k0rho, phi_deg):
    """PEC 圆柱（TMz）散射近场 |E_z^scat|/E0（相对入射幅度）。

    参数
    ----
    k0a : float
        电尺寸 k0*a。
    k0rho : array_like
        观察点到圆柱轴线的电距离 k0*rho。
    phi_deg : array_like
        观察方位角（度）。
    """
    x = float(k0a)
    n_max = int(x + 10.0 * np.sqrt(x) + 15)
    jn = bessel_jn(n_max, x)
    yn = bessel_yn(n_max, x)
    cn = -jn / (jn + 1j * yn)
    rho = np.atleast_1d(np.asarray(k0rho, dtype=float))
    phi = np.deg2rad(np.atleast_1d(np.asarray(phi_deg, dtype=float)))
    out = np.empty((len(rho), len(phi)), dtype=complex)
    n = np.arange(n_max + 1)
    for a in range(len(rho)):
        hn = bessel_jn(n_max, rho[a]) + 1j * bessel_yn(n_max, rho[a])
        # 正负阶配对：c0 H0 + 2 Σ_{n>=1} i^n c_n H_n cos(nφ)
        s = cn[0] * hn[0]
        s = s + 2.0 * np.sum(
            (1j ** n[1:])[:, None] * cn[1:, None] * hn[1:, None]
            * np.cos(n[1:, None] * phi[None, :]),
            axis=0,
        )
        out[a] = s
    return np.abs(out)


def _mie_cylinder_rcs_from_m(k0a, m, phi_deg, radius=1.0):
    """通用介质圆柱（TMz）双站 RCS，单位：米。

    折射率 m 可为复数（有耗介质、等离子体等）。

    系数（x=k0a, y=m·x）：
      c_n = [J_n'(x)J_n(y) - m J_n'(y)J_n(x)]
            / [m J_n'(y)H_n^(1)(x) - H_n^(1)'(x)J_n(y)]
    边界条件：rho=a 处 E_z 与 H_phi 连续。
    极限：m -> inf 退化为 PEC 系数 c_n = -J_n(x)/H_n^(1)(x)。
    """
    x = float(k0a)
    y = complex(m) * x
    n_max = int(max(x, abs(y)) + 10.0 * np.sqrt(max(x, abs(y))) + 15)
    jn_x = bessel_jn(n_max + 1, x)
    yn_x = bessel_yn(n_max + 1, x)
    hn_x = jn_x + 1j * yn_x
    n = np.arange(n_max + 1)
    # 导数：J_n'(z) = (n/z)J_n(z) - J_{n+1}(z)
    jp_x = (n / x) * jn_x[:n_max + 1] - jn_x[1:n_max + 2]
    hp_x = (n / x) * hn_x[:n_max + 1] - hn_x[1:n_max + 2]
    jn_y = bessel_jn_complex(n_max + 1, y)
    jp_y = (n / y) * jn_y[:n_max + 1] - jn_y[1:n_max + 2]
    num = jp_x * jn_y[:n_max + 1] - m * jp_y * jn_x[:n_max + 1]
    den = m * jp_y * hn_x[:n_max + 1] - hp_x * jn_y[:n_max + 1]
    cn = num / den
    n1 = np.arange(1, n_max + 1)[:, None]
    phi = np.deg2rad(np.asarray(phi_deg, dtype=float))
    f = cn[0] + 2.0 * np.sum(cn[1:, None] * np.cos(n1 * phi[None, :]), axis=0)
    return (4.0 * radius / x) * np.abs(f) ** 2


def mie_dielectric_cylinder_rcs(k0a, eps_r, phi_deg, radius=1.0):
    """无耗介质圆柱（TMz）双站 RCS，单位：米。

    参数
    ----
    k0a : float
        电尺寸 k0*a。
    eps_r : float
        介质相对介电常数（非磁性，mu_r=1）。
    phi_deg : array_like
        观察方位角（度）。
    radius : float
        圆柱半径（米）。

    """
    m = np.sqrt(float(eps_r))
    return _mie_cylinder_rcs_from_m(k0a, m, phi_deg, radius=radius)


def mie_plasma_cylinder_rcs(k0a, omega, omega_p, nu, phi_deg, radius=1.0):
    """Drude 等离子体圆柱（TMz）双站 RCS，单位：米。

    eps_r(ω) = 1 - ωp^2/(ω^2 + iω·ν)（e^{-iωt} 约定），
    m = sqrt(eps_r)（主分支，Im(m)>=0 对应吸收/衰逝）。
    """
    er = 1.0 - omega_p ** 2 / (omega ** 2 + 1j * omega * nu)
    m = np.sqrt(er)
    return _mie_cylinder_rcs_from_m(k0a, m, phi_deg, radius=radius)
