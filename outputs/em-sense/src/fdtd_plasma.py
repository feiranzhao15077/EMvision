# -*- coding: utf-8 -*-
"""Drude 等离子体平板 1D FDTD 仿真与解析解验证。

对应"等离子体鞘套中电磁波传播"方向（高超音速飞行器通信黑障）。
等离子体用 Drude 色散模型：eps_r(ω) = 1 - ωp^2/(ω^2 + iω·ν)，
FDTD 中通过辅助微分方程（ADE）实现：
  ∂J/∂t + νJ = ε0·ωp^2·E
  ∂E/∂t = (1/ε0)(∂H/∂x - J)

验证：平板透射系数 T(ω) 与反射系数 R(ω) 对解析 Airy 公式。
"""

import numpy as np

from .constants import C0, MU0, EPS0
from .fdtd2d import cpml_profile


def _ricker(t, fp, t0):
    u = np.pi * fp * (t - t0)
    return (1.0 - 2.0 * u * u) * np.exp(-u * u)


def plasma_eps_r(omega, omega_p, nu):
    """Drude 相对介电常数（e^{-iωt} 约定）。"""
    return 1.0 - omega_p ** 2 / (omega ** 2 + 1j * omega * nu)


def slab_t_r(n, k0, d):
    """平板透射/反射复系数（两侧同为真空，e^{-iωt} 约定）。

    返回 (t, r)，T=|t|^2，R=|r|^2。
    """
    k1 = k0 * n
    denom = 2.0 * n * np.cos(k1 * d) - 1j * (n ** 2 + 1.0) * np.sin(k1 * d)
    t = 2.0 * n / denom
    r = 1j * (n ** 2 - 1.0) * np.sin(k1 * d) / denom
    return t, r


def simulate_plasma_slab(
    omega_p,
    nu,
    thickness,
    freqs,
    f_peak=8e9,
    cells_per_lambda=40,
    pml=60,
    nsteps=None,
    source_offset=260,
    tr_margin=380,
):
    """1D FDTD 仿真 Drude 等离子体平板，返回 FDTD 与解析的 T/R。

    参数
    ----
    omega_p : float
        等离子体频率 [rad/s]。
    nu : float
        碰撞频率 [rad/s]。
    thickness : float
        平板厚度 [m]。
    freqs : array_like
        需要提取 T/R 的频率 [Hz]。
    """
    freqs = np.asarray(freqs, dtype=float)
    ds = C0 / (f_peak * cells_per_lambda)
    dt = 0.99 * ds / C0
    n_slab = max(1, int(round(thickness / ds)))
    nx = pml + source_offset + n_slab + tr_margin + pml
    x_start = pml + source_offset
    slab_cells = np.arange(x_start, x_start + n_slab)
    k_src = pml + 40
    p_left = x_start - 120          # 板前探针（入射+反射）
    p_tr = x_start + n_slab + 140   # 板后探针（透射）
    if nsteps is None:
        # 脉冲穿越全域 + 余振余量
        nsteps = int(2.5 * nx / 0.99) + 400

    t0_src = 1.2 / f_peak
    kp = (1.0 - nu * dt / 2.0) / (1.0 + nu * dt / 2.0)
    bp = EPS0 * omega_p ** 2 * dt / (1.0 + nu * dt / 2.0)

    def run(vacuum):
        kap, b, c = cpml_profile(nx, pml, ds, dt)
        ez = np.zeros(nx)
        hy = np.zeros(nx)
        jz = np.zeros(nx)
        psi_e = np.zeros(nx)
        psi_h = np.zeros(nx)
        hist_l = np.zeros(nsteps)
        hist_t = np.zeros(nsteps)
        snap = None
        for n in range(nsteps):
            t = (n + 1) * dt
            dE = ez[1:] - ez[:-1]
            hy[:-1] += (dt / MU0) * (dE / (ds * kap[:-1]) + psi_h[:-1])
            psi_h[:-1] = b[:-1] * psi_h[:-1] + c[:-1] * dE / ds
            if not vacuum:
                jz[slab_cells] = kp * jz[slab_cells] + bp * ez[slab_cells]
            dH = hy[1:] - hy[:-1]
            ez[1:-1] += (dt / EPS0) * (
                dH[:-1] / (ds * kap[1:-1]) + psi_e[1:-1]
            )
            if not vacuum:
                ez[1:-1] -= (dt / EPS0) * jz[1:-1]
            psi_e[1:-1] = b[1:-1] * psi_e[1:-1] + c[1:-1] * dH[:-1] / ds
            ez[k_src] += _ricker(t, f_peak, t0_src)
            hist_l[n] = ez[p_left]
            hist_t[n] = ez[p_tr]
            if n == nsteps // 2:
                snap = ez.copy()
        return hist_l, hist_t, snap

    hl_v, ht_v, snap_v = run(vacuum=True)
    hl_p, ht_p, snap_p = run(vacuum=False)

    # DFT
    nf = len(freqs)
    t_arr = np.arange(1, nsteps + 1) * dt
    E_inc = np.zeros(nf, dtype=complex)
    E_ref = np.zeros(nf, dtype=complex)
    E_tr = np.zeros(nf, dtype=complex)
    for fi, f in enumerate(freqs):
        w = np.exp(1j * 2 * np.pi * f * t_arr) * dt
        E_inc[fi] = np.sum(hl_v * w)
        E_ref[fi] = np.sum((hl_p - hl_v) * w)
        E_tr[fi] = np.sum(ht_p * w)

    T_fdtd = np.abs(E_tr) ** 2 / np.abs(E_inc) ** 2
    R_fdtd = np.abs(E_ref) ** 2 / np.abs(E_inc) ** 2

    # 解析解
    omega = 2 * np.pi * freqs
    er = plasma_eps_r(omega, omega_p, nu)
    n = np.sqrt(er)
    k0 = omega / C0
    t, r = slab_t_r(n, k0, thickness)
    T_an = np.abs(t) ** 2
    R_an = np.abs(r) ** 2

    return dict(
        freqs=freqs, T_fdtd=T_fdtd, R_fdtd=R_fdtd,
        T_an=T_an, R_an=R_an, snap_vacuum=snap_v, snap_plasma=snap_p,
        ds=ds, dt=dt, nx=nx, n_slab=n_slab, x_start=x_start,
        omega_p=omega_p, nu=nu, thickness=thickness, p_left=p_left, p_tr=p_tr,
    )
