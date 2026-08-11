# -*- coding: utf-8 -*-
"""1D FDTD 演示：CPML 吸收边界与介质分界面反射/透射。

用于展示 FDTD 的基本原理（Yee 格式、稳定性、吸收边界），
也是 2D 仿真前最容易理解的入门实验。
"""

import numpy as np

from .constants import C0, MU0, EPS0
from .fdtd2d import cpml_profile


def _ricker(t, fp, t0):
    u = np.pi * fp * (t - t0)
    return (1.0 - 2.0 * u * u) * np.exp(-u * u)


def run_pml_absorption(nx=1600, ds=5e-3, pml=80, f_peak=3e9, nsteps=1800):
    """脉冲向两侧传播并进入 CPML，验证吸收效果。"""
    dt = 0.99 * ds / C0
    kap, b, c = cpml_profile(nx, pml, ds, dt)
    ez = np.zeros(nx)
    hy = np.zeros(nx)
    psi_e = np.zeros(nx)
    psi_h = np.zeros(nx)
    k_src = nx // 2
    t0 = 1.2 / f_peak
    peak0 = 0.0
    for n in range(nsteps):
        dE = ez[1:] - ez[:-1]
        hy[:-1] += (dt / MU0) * (dE / (ds * kap[:-1]) + psi_h[:-1])
        psi_h[:-1] = b[:-1] * psi_h[:-1] + c[:-1] * dE / ds
        dH = hy[1:] - hy[:-1]
        ez[1:-1] += (dt / EPS0) * (dH[:-1] / (ds * kap[1:-1]) + psi_e[1:-1])
        psi_e[1:-1] = b[1:-1] * psi_e[1:-1] + c[1:-1] * dH[:-1] / ds
        t = (n + 0.5) * dt
        ez[k_src] += _ricker(t, f_peak, t0)
        peak0 = max(peak0, float(np.max(np.abs(ez))))
    residual = float(np.max(np.abs(ez)))
    return dict(
        ez=ez, residual=residual, peak=peak0,
        attenuation_db=20.0 * np.log10(residual / peak0),
        nx=nx, ds=ds, pml=pml, nsteps=nsteps,
    )


def run_dielectric_reflection(
    nx=2400,
    ds=2.5e-3,
    pml=80,
    f_peak=3e9,
    nsteps=900,
    eps_r=4.0,
    source_cell=900,
    interface_cell=1200,
    probe_cell=1000,
):
    """介质半空间（右侧 eps_r）反射实验，测量反射系数并与 Fresnel 理论比较。"""
    dt = 0.99 * ds / C0
    kap, b, c = cpml_profile(nx, pml, ds, dt)
    ez = np.zeros(nx)
    hy = np.zeros(nx)
    psi_e = np.zeros(nx)
    psi_h = np.zeros(nx)
    eps_r_arr = np.ones(nx)
    eps_r_arr[interface_cell:] = eps_r
    t0 = 1.2 / f_peak
    probe_hist = np.zeros(nsteps)

    for n in range(nsteps):
        dE = ez[1:] - ez[:-1]
        hy[:-1] += (dt / MU0) * (dE / (ds * kap[:-1]) + psi_h[:-1])
        psi_h[:-1] = b[:-1] * psi_h[:-1] + c[:-1] * dE / ds
        dH = hy[1:] - hy[:-1]
        ez[1:-1] += (dt / (EPS0 * eps_r_arr[1:-1])) * (
            dH[:-1] / (ds * kap[1:-1]) + psi_e[1:-1]
        )
        psi_e[1:-1] = b[1:-1] * psi_e[1:-1] + c[1:-1] * dH[:-1] / ds
        t = (n + 0.5) * dt
        ez[source_cell] += _ricker(t, f_peak, t0)
        probe_hist[n] = ez[probe_cell]

    # 入射脉冲到达探针的时刻与反射脉冲到达时刻
    t0 = 1.2 / f_peak  # Ricker 峰值时刻（源延时）
    t_inc = t0 + (probe_cell - source_cell) * ds / C0
    t_ref = t0 + (probe_cell - source_cell + 2 * (interface_cell - probe_cell)) * ds / C0
    win = int(1.5 * (1.0 / f_peak) / dt) + 20
    n_inc = int(round(t_inc / dt))
    n_ref = int(round(t_ref / dt))
    amp_inc = float(np.max(np.abs(probe_hist[max(n_inc - win, 0):n_inc + win])))
    amp_ref = float(np.max(np.abs(probe_hist[max(n_ref - win, 0):n_ref + win])))
    r_meas = amp_ref / amp_inc
    n_medium = np.sqrt(eps_r)
    r_theory = (1.0 - n_medium) / (1.0 + n_medium)
    return dict(
        ez=ez, probe_hist=probe_hist, r_meas=r_meas, r_theory=r_theory,
        amp_inc=amp_inc, amp_ref=amp_ref, dt=dt, nsteps=nsteps,
        source_cell=source_cell, interface_cell=interface_cell,
        probe_cell=probe_cell, eps_r=eps_r, nx=nx, ds=ds,
        n_inc=n_inc, n_ref=n_ref,
    )
